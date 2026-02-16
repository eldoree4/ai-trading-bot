from sqlalchemy.orm import Session
from models.account import Account
from core.broker.mt5_adapter import MT5Adapter
import logging

logger = logging.getLogger(__name__)


class RiskManager:
    def __init__(self, account_id: int, db: Session):
        self.account = db.get(Account, account_id)
        if not self.account:
            raise ValueError("Account not found")
        self.db = db
        self.mt5 = MT5Adapter(account_id)

    def can_trade(self) -> bool:
        if self.account.kill_switch_active:
            return False
        # check max positions
        if self.get_open_positions_count() >= self.account.max_positions:
            logger.warning("Max positions reached")
            return False
        # check daily loss
        if self.get_daily_loss() >= self.account.max_daily_loss * self.get_balance():
            logger.warning("Max daily loss reached")
            return False
        return True

    def get_open_positions_count(self) -> int:
        return self.mt5.get_positions_count(magic=self.account.magic_number)

    def get_daily_loss(self) -> float:
        # fetch from db trades today with profit < 0, sum absolute
        return 0.0  # placeholder

    def get_balance(self) -> float:
        return self.mt5.get_balance()

    def calculate_position_size(self, symbol: str, side: str, stop_loss_pips: float | None) -> float | None:
        if stop_loss_pips is None:
            stop_loss_pips = self.account.stop_loss_atr_multiplier * 10  # simplified
        balance = self.get_balance()
        risk_amount = balance * self.account.risk_per_trade
        # estimate loss per lot
        point_value = self.mt5.get_point_value(symbol)
        if point_value <= 0:
            return None
        loss_per_lot = stop_loss_pips * point_value
        if loss_per_lot <= 0:
            return None
        volume = risk_amount / loss_per_lot
        volume = max(0.01, round(volume, 2))
        max_vol = self.mt5.get_max_volume(symbol)
        if max_vol:
            volume = min(volume, max_vol)
        return volume
