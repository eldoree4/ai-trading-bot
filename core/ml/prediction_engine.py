import numpy as np
import torch
from scipy import stats
from sklearn.preprocessing import RobustScaler
import joblib
from pathlib import Path
import logging
from core.ml.models import LSTMModel
from core.ml.feature_engineering import engineer_features

logger = logging.getLogger(__name__)


class PredictionEngine:
    def __init__(self, account_id: int, db_session=None):
        self.account_id = account_id
        self.db = db_session
        self.models: dict = {}
        self.scalers: dict[str, RobustScaler] = {}
        self.features: dict[str, list] = {}
        self.device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
        self.last_inference_latency: dict[str, float] = {}

    def load_models(self, symbol: str):
        model_dir = Path(f"models/account_{self.account_id}")
        scaler_path = model_dir / f"{symbol}_scaler.pkl"
        features_path = model_dir / f"{symbol}_features.pkl"
        lstm_path = model_dir / f"{symbol}_LSTM_state.pt"
        xgb_path = model_dir / f"{symbol}_XGBOOST.pkl"
        rf_path = model_dir / f"{symbol}_RANDOM_FOREST.pkl"

        if scaler_path.exists():
            self.scalers[symbol] = joblib.load(scaler_path)
        if features_path.exists():
            self.features[symbol] = joblib.load(features_path)

        # LSTM
        if lstm_path.exists() and symbol in self.features:
            input_dim = len(self.features[symbol])
            model = LSTMModel(input_dim, 64, 2).to(self.device)
            model.load_state_dict(torch.load(lstm_path, map_location=self.device))
            model.eval()
            self.models.setdefault(symbol, {})["LSTM"] = model

        # XGBoost
        if xgb_path.exists():
            import xgboost as xgb
            self.models.setdefault(symbol, {})["XGBOOST"] = xgb.XGBClassifier()
            self.models[symbol]["XGBOOST"].load_model(xgb_path)

        # RandomForest
        if rf_path.exists():
            import joblib
            self.models.setdefault(symbol, {})["RANDOM_FOREST"] = joblib.load(rf_path)

    def analyze(self, symbol: str, current_data: pd.DataFrame) -> dict:
        import time
        start = time.time()

        if symbol not in self.scalers:
            self.load_models(symbol)

        if symbol not in self.scalers or symbol not in self.models or not self.models[symbol]:
            return {"signal": "NEUTRAL", "confidence": 0.0}

        lookback = 60  # should come from account settings
        df_fe = engineer_features(current_data, lookback=lookback)
        if df_fe.empty or len(df_fe) < lookback:
            return {"signal": "NEUTRAL", "confidence": 0.0}

        features = self.features.get(symbol, [c for c in df_fe.columns if c not in ["target", "target_pct"]])
        try:
            X_scaled = self.scalers[symbol].transform(df_fe[features].values)
        except Exception as e:
            logger.error(f"Scaler transform failed: {e}")
            return {"signal": "NEUTRAL", "confidence": 0.0}

        pred_class, confidence = self._ensemble_predict(symbol, X_scaled)

        if pred_class == 1:
            signal = "BUY"
        elif pred_class == 2:
            signal = "SELL"
        else:
            signal = "NEUTRAL"

        latency = time.time() - start
        self.last_inference_latency[symbol] = latency

        return {"signal": signal, "confidence": float(confidence), "latency_ms": latency * 1000}

    def _ensemble_predict(self, symbol: str, X_scaled: np.ndarray) -> tuple[int, float]:
        votes = []
        confidences = []
        lookback = 60

        for name, model in self.models[symbol].items():
            if name == "LSTM":
                if len(X_scaled) < lookback:
                    continue
                X_seq = X_scaled[-lookback:].reshape(1, lookback, X_scaled.shape[1])
                with torch.no_grad():
                    X_tensor = torch.from_numpy(X_seq).float().to(self.device)
                    outputs = model(X_tensor)
                    probs = torch.softmax(outputs, dim=1).cpu().numpy()[0]
                    pred = int(np.argmax(probs))
                    prob = float(probs[pred])
            else:
                probs = model.predict_proba(X_scaled[-1].reshape(1, -1))[0]
                pred = int(np.argmax(probs))
                prob = float(probs[pred])

            votes.append(pred)
            confidences.append(prob)

        if votes:
            mode_result = stats.mode(votes)
            final_class = int(mode_result.mode[0])
            winning_confs = [c for v, c in zip(votes, confidences) if v == final_class]
            avg_conf = float(np.mean(winning_confs) if winning_confs else np.mean(confidences))
            return final_class, avg_conf

        return 0, 0.0
