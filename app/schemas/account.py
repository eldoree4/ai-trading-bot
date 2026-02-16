from pydantic import BaseModel
from datetime import datetime


class AccountSettings(BaseModel):
    risk_per_trade: float | None = None
    max_daily_loss: float | None = None
    max_daily_trades: int | None = None
    max_positions: int | None = None
    ml_min_confidence: float | None = None
    stop_loss_atr_multiplier: float | None = None
    take_profit_atr_multiplier: float | None = None
    max_spread_pips: float | None = None
    ml_lookback_window: int | None = None
    ml_prediction_horizon: int | None = None


class AccountOut(BaseModel):
    id: int
    user_id: int
    name: str
    paper_trading_enabled: bool
    live_trading_enabled: bool
    kill_switch_active: bool
    risk_per_trade: float
    max_daily_loss: float
    max_daily_trades: int
    max_positions: int
    ml_min_confidence: float
    stop_loss_atr_multiplier: float
    take_profit_atr_multiplier: float
    max_spread_pips: float
    ml_lookback_window: int
    ml_prediction_horizon: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
