import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
from sklearn.preprocessing import RobustScaler
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import accuracy_score, f1_score
import xgboost as xgb
from sklearn.ensemble import RandomForestClassifier
import joblib
import mlflow
import mlflow.pytorch
from pathlib import Path
import logging
from core.ml.models import LSTMModel
from core.ml.feature_engineering import engineer_features, create_sequences
from core.broker.mt5_adapter import MT5Adapter

logger = logging.getLogger(__name__)


def train_models_for_symbol(symbol: str, account_id: int, db_session, parameters: dict) -> dict:
    with mlflow.start_run(run_name=f"{symbol}_training") as run:
        mlflow.log_params(parameters)

        adapter = MT5Adapter(account_id)
        df = download_training_data(adapter, symbol, parameters.get("bars", 5000))
        if df.empty:
            raise ValueError("No data downloaded")

        df_fe = engineer_features(df, lookback=parameters.get("lookback", 60), horizon=24)
        if df_fe.empty:
            raise ValueError("Feature engineering failed")

        features = [c for c in df_fe.columns if c not in ["target", "target_pct"]]
        X_all = df_fe[features].values
        y_all = df_fe["target"].values

        lookback = parameters.get("lookback", 60)
        X_seq_all, y_seq_all = create_sequences(X_all, y_all, lookback)
        X_non_seq = X_all[lookback:]
        y_non_seq = y_all[lookback:]

        scaler = RobustScaler()
        X_scaled = scaler.fit_transform(X_non_seq)
        X_seq_scaled = scaler.transform(X_seq_all.reshape(-1, X_all.shape[1])).reshape(X_seq_all.shape)

        tscv = TimeSeriesSplit(n_splits=5)
        metrics = {"LSTM": [], "XGBOOST": [], "RANDOM_FOREST": []}

        for fold, (train_idx, test_idx) in enumerate(tscv.split(X_seq_scaled)):
            # LSTM
            X_train_lstm = X_seq_scaled[train_idx]
            X_test_lstm = X_seq_scaled[test_idx]
            y_train_lstm = y_seq_all[train_idx]
            y_test_lstm = y_seq_all[test_idx]

            input_dim = X_train_lstm.shape[2]
            lstm_model = LSTMModel(input_dim, parameters.get("hidden_dim", 64), parameters.get("layer_dim", 2))
            lstm_model.to("cuda" if torch.cuda.is_available() else "cpu")
            criterion = nn.CrossEntropyLoss()
            optimizer = optim.Adam(lstm_model.parameters(), lr=0.001)

            train_data = TensorDataset(
                torch.from_numpy(X_train_lstm).float(),
                torch.from_numpy(y_train_lstm).long(),
            )
            train_loader = DataLoader(train_data, batch_size=64, shuffle=False)

            lstm_model.train()
            for epoch in range(parameters.get("epochs", 10)):
                for Xb, yb in train_loader:
                    optimizer.zero_grad()
                    outputs = lstm_model(Xb)
                    loss = criterion(outputs, yb)
                    loss.backward()
                    optimizer.step()

            lstm_model.eval()
            with torch.no_grad():
                X_test_t = torch.from_numpy(X_test_lstm).float()
                outputs = lstm_model(X_test_t)
                _, predicted = torch.max(outputs.data, 1)
                acc = accuracy_score(y_test_lstm, predicted.cpu().numpy())
                f1 = f1_score(y_test_lstm, predicted.cpu().numpy(), average="macro", zero_division=0)
                metrics["LSTM"].append((acc, f1))

            # XGBoost
            xgb_model = xgb.XGBClassifier(
                n_estimators=100,
                random_state=42,
                eval_metric="mlogloss",
                use_label_encoder=False,
            )
            xgb_model.fit(X_train_lstm.reshape(-1, input_dim), y_train_lstm)
            pred_xgb = xgb_model.predict(X_test_lstm.reshape(-1, input_dim))
            acc_xgb = accuracy_score(y_test_lstm, pred_xgb)
            f1_xgb = f1_score(y_test_lstm, pred_xgb, average="macro", zero_division=0)
            metrics["XGBOOST"].append((acc_xgb, f1_xgb))

            # RandomForest
            rf_model = RandomForestClassifier(n_estimators=100, random_state=42, class_weight="balanced")
            rf_model.fit(X_train_lstm.reshape(-1, input_dim), y_train_lstm)
            pred_rf = rf_model.predict(X_test_lstm.reshape(-1, input_dim))
            acc_rf = accuracy_score(y_test_lstm, pred_rf)
            f1_rf = f1_score(y_test_lstm, pred_rf, average="macro", zero_division=0)
            metrics["RANDOM_FOREST"].append((acc_rf, f1_rf))

        # average metrics
        final_metrics = {}
        for name, values in metrics.items():
            if values:
                avg_acc = np.mean([v[0] for v in values])
                avg_f1 = np.mean([v[1] for v in values])
                final_metrics[name] = {"accuracy": avg_acc, "f1_score": avg_f1}
                mlflow.log_metric(f"{name}_accuracy", avg_acc)
                mlflow.log_metric(f"{name}_f1", avg_f1)

        # train final models on all data
        lstm_final = LSTMModel(input_dim, parameters.get("hidden_dim", 64), parameters.get("layer_dim", 2))
        # train lstm_final on all data (simplified)
        # save artifacts
        model_dir = Path(f"models/account_{account_id}")
        model_dir.mkdir(parents=True, exist_ok=True)

        joblib.dump(scaler, model_dir / f"{symbol}_scaler.pkl")
        joblib.dump(features, model_dir / f"{symbol}_features.pkl")

        # retrain XGB and RF on all non-seq data
        xgb_final = xgb.XGBClassifier(n_estimators=100, random_state=42)
        xgb_final.fit(X_scaled, y_non_seq)
        xgb_final.save_model(str(model_dir / f"{symbol}_XGBOOST.pkl"))

        rf_final = RandomForestClassifier(n_estimators=100, random_state=42)
        rf_final.fit(X_scaled, y_non_seq)
        joblib.dump(rf_final, model_dir / f"{symbol}_RANDOM_FOREST.pkl")

        # LSTM final on all sequences
        # (simplified) train again on all data
        # ...

        mlflow.log_artifacts(str(model_dir), artifact_path="models")
        return {"run_id": run.info.run_id, "metrics": final_metrics}


def download_training_data(adapter: MT5Adapter, symbol: str, bars: int) -> pd.DataFrame:
    import MetaTrader5 as mt5
    rates = adapter.mt5_copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, bars)
    if rates is None:
        return pd.DataFrame()
    df = pd.DataFrame(rates)
    df["time"] = pd.to_datetime(df["time"], unit="s")
    df.set_index("time", inplace=True)
    return df
