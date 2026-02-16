import pandas as pd
import numpy as np
import ta


def create_sequences(data: np.ndarray, targets: np.ndarray, seq_length: int) -> tuple[np.ndarray, np.ndarray]:
    X, y = [], []
    for i in range(len(data) - seq_length):
        X.append(data[i : i + seq_length])
        y.append(targets[i + seq_length])
    if not X:
        return np.array([]), np.array([])
    return np.array(X), np.array(y)


def engineer_features(df: pd.DataFrame, lookback: int = 60, horizon: int = 24) -> pd.DataFrame:
    if df.empty:
        return df

    future_close = df["close"].shift(-horizon)
    df["target_pct"] = (future_close - df["close"]) / df["close"]

    threshold = df["close"].pct_change(periods=horizon).abs().median()
    if pd.isnull(threshold) or threshold == 0:
        threshold = 1e-6

    df["target"] = 0
    df.loc[df["target_pct"] > threshold, "target"] = 1
    df.loc[df["target_pct"] < -threshold, "target"] = 2
    df.dropna(subset=["target"], inplace=True)
    df["target"] = df["target"].astype(int)

    df["range"] = df["high"] - df["low"]
    df["body"] = (df["close"] - df["open"]).abs()

    df["rsi"] = ta.momentum.rsi(df["close"], window=14)
    df["macd_diff"] = ta.trend.macd_diff(df["close"])
    df["atr"] = ta.volatility.average_true_range(df["high"], df["low"], df["close"], window=14)

    bb = ta.volatility.BollingerBands(close=df["close"], window=20, window_dev=2)
    df["bb_hband"] = bb.bollinger_hband()
    df["bb_lband"] = bb.bollinger_lband()
    df["bb_width"] = (df["bb_hband"] - df["bb_lband"]) / df["close"]

    sto = ta.momentum.StochasticOscillator(high=df["high"], low=df["low"], close=df["close"], window=14, smooth_window=3)
    df["stoch_k"] = sto.stoch()
    df["stoch_d"] = sto.stoch_signal()

    df.dropna(inplace=True)
    return df
