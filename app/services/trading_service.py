from sqlalchemy.orm import Session
from models.account import Account
from core.trading.order_processor import OrderProcessor
from core.trading.risk_manager import RiskManager
from core.ml.prediction_engine import PredictionEngine
from core.broker.mt5_adapter import MT5Adapter
from app.schemas.trading import OrderSimulate, OrderSend
import logging

logger = logging.getLogger(__name__)


class TradingService:
    def __init__(self, account_id: int, db: Session):
        self.account = db.get(Account, account_id)
        if not self.account:
            raise ValueError("Account not found")
        self.db = db
        self.mt5 = MT5Adapter(account_id)
        self.risk_manager = RiskManager(account_id, db)
        self.order_processor = OrderProcessor(account_id, db)
        self.ml_predictor = PredictionEngine(account_id, db)

    def simulate_order(self, order: OrderSimulate) -> dict:
        # Basic checks
        if self.account.kill_switch_active:
            raise ValueError("Kill switch active")
        # check max positions etc.
        if not self.risk_manager.can_trade():
            raise ValueError("Risk limits exceeded")
        # calculate position size
        volume = self.risk_manager.calculate_position_size(order.symbol, order.side, order.stop_loss_pips)
        if volume is None or volume <= 0:
            raise ValueError("Position size calculation failed")
        # generate price
        price = self.mt5.get_price(order.symbol, order.side)
        # simulate order
        return {
            "simulated": True,
            "symbol": order.symbol,
            "side": order.side,
            "volume": volume,
            "price": price,
            "ml_confidence": 0.0,
        }

    def send_order(self, order: OrderSend) -> dict:
        if self.account.kill_switch_active:
            raise ValueError("Kill switch active")
        if not self.risk_manager.can_trade():
            raise ValueError("Risk limits exceeded")
        volume = self.risk_manager.calculate_position_size(order.symbol, order.side, order.stop_loss_pips)
        if volume is None or volume <= 0:
            raise ValueError("Position size calculation failed")

        # get ML signal for confirmation
        signal = self.ml_predictor.analyze(order.symbol)
        if signal["signal"] != order.side:
            logger.warning(f"ML signal {signal['signal']} does not match requested side {order.side}")
        if signal["confidence"] < self.account.ml_min_confidence:
            raise ValueError(f"Low ML confidence {signal['confidence']:.2f} < {self.account.ml_min_confidence}")

        self.order_processor.add_order(
            symbol=order.symbol,
            order_type=order.side,
            volume=volume,
            sl=None,  # calculated elsewhere
            tp=None,
            ml_confidence=signal["confidence"],
        )
        return {"status": "order_queued", "symbol": order.symbol, "side": order.side, "volume": volume}
