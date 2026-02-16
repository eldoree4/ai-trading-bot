from pydantic import BaseModel
from enum import Enum


class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderSimulate(BaseModel):
    account_id: int
    symbol: str
    side: OrderSide
    volume: float
    stop_loss_pips: float | None = None
    take_profit_pips: float | None = None


class OrderSend(OrderSimulate):
    confirmed: bool = False


class KillSwitch(BaseModel):
    active: bool
