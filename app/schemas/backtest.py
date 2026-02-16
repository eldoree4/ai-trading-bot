from pydantic import BaseModel
from datetime import datetime
from typing import Any


class BacktestParameters(BaseModel):
    stop_loss_atr_multiplier: float = 1.5
    take_profit_atr_multiplier: float = 3.0
    max_spread_pips: float = 3.0
    ml_lookback_window: int = 60
    ml_prediction_horizon: int = 24
    ml_min_confidence: float = 0.65


class BacktestRequest(BaseModel):
    symbol: str
    start_date: datetime
    end_date: datetime
    initial_balance: float = 10000.0
    parameters: BacktestParameters = BacktestParameters()


class BacktestResponse(BaseModel):
    job_id: int
    status: str


class BacktestResult(BaseModel):
    job_id: int
    metrics: dict[str, Any]
    trades: list[dict[str, Any]]
    equity_curve: list[dict[str, Any]]
    monte_carlo: dict[str, Any]
