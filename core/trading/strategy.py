from abc import ABC, abstractmethod
import pandas as pd
import ta
from core.ml.prediction_engine import PredictionEngine
import logging

logger = logging.getLogger(__name__)


class BaseStrategy(ABC):
    def __init__(self, symbol: str, ml_predictor: PredictionEngine | None = None, account_settings: dict | None = None):
        self.symbol = symbol
        self.ml_predictor = ml_predictor
        self.settings = account_settings or {}
        self.data = None

    @abstractmethod
    def update_data(self, data: pd.DataFrame):
        pass

    @abstractmethod
    def generate_signal(self, current_bar: pd.Series, previous_bar: pd.Series) -> tuple[bool, str, float]:
        pass

    @abstractmethod
    def check_exit(self, position: dict, current_bar: pd.Series, previous_bar: pd.Series) -> tuple[bool, float, str]:
        pass


class RsiMlStrategy(BaseStrategy):
    def __init__(self, symbol: str, ml_predictor: PredictionEngine | None = None, account_settings: dict | None = None):
        super().__init__(symbol, ml_predictor, account_settings)
        self.rsi_period = 14
        self.rsi_oversold = 30
        self.rsi_overbought = 70
        self.ml_exit_enabled = self.settings.get("ml_exit_enabled", True)
        self.ml_exit_confidence = self.settings.get("ml_exit_confidence", 0.8)

    def update_data(self, data: pd.DataFrame):
        self.data = data.copy()
        if len(data) >= self.rsi_period:
            self.data["rsi"] = ta.momentum.rsi(data["close"], window=self.rsi_period)
        if len(data) >= 14:
            self.data["atr"] = ta.volatility.average_true_range(
                data["high"], data["low"], data["close"], window=14
            )

    def generate_signal(self, current_bar: pd.Series, previous_bar: pd.Series) -> tuple[bool, str, float]:
        if self.data is None or "rsi" not in self.data.columns:
            return False, "NEUTRAL", 0.0

        rsi = current_bar.get("rsi", 50)

        ml_result = {"signal": "NEUTRAL", "confidence": 0.0}
        if self.ml_predictor:
            ml_result = self.ml_predictor.analyze(self.symbol, self.data)
        ml_signal = ml_result.get("signal", "NEUTRAL")
        ml_confidence = ml_result.get("confidence", 0.0)

        final_signal = "NEUTRAL"
        if rsi < self.rsi_oversold and ml_signal == "BUY":
            final_signal = "BUY"
        elif rsi > self.rsi_overbought and ml_signal == "SELL":
            final_signal = "SELL"

        if final_signal != "NEUTRAL":
            return True, final_signal, ml_confidence
        return False, "NEUTRAL", 0.0

    def check_exit(self, position: dict, current_bar: pd.Series, previous_bar: pd.Series) -> tuple[bool, float, str]:
        current_price = current_bar["close"]

        if position["type"] == "BUY":
            if position.get("tp") and current_price >= position["tp"]:
                return True, position["tp"], "TAKE_PROFIT"
            if position.get("sl") and current_price <= position["sl"]:
                return True, position["sl"], "STOP_LOSS"
        else:
            if position.get("tp") and current_price <= position["tp"]:
                return True, position["tp"], "TAKE_PROFIT"
            if position.get("sl") and current_price >= position["sl"]:
                return True, position["sl"], "STOP_LOSS"

        if self.ml_exit_enabled and self.ml_predictor:
            ml_result = self.ml_predictor.analyze(self.symbol, self.data)
            ml_signal = ml_result.get("signal", "NEUTRAL")
            ml_confidence = ml_result.get("confidence", 0.0)
            if (position["type"] == "BUY" and ml_signal == "SELL" and ml_confidence >= self.ml_exit_confidence) or \
               (position["type"] == "SELL" and ml_signal == "BUY" and ml_confidence >= self.ml_exit_confidence):
                return True, current_price, "ML_REVERSE"

        rsi = current_bar.get("rsi", 50)
        if position["type"] == "BUY" and rsi > 70:
            return True, current_price, "RSI_REVERSE"
        elif position["type"] == "SELL" and rsi < 30:
            return True, current_price, "RSI_REVERSE"

        return False, current_price, None
