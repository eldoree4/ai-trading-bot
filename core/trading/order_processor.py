import threading
import time
from queue import Queue, Empty
from dataclasses import dataclass
from enum import Enum
import logging
from core.broker.mt5_adapter import MT5Adapter
from core.utils.retry import retry
from core.utils.circuit_breaker import circuit_breaker

logger = logging.getLogger(__name__)


class OrderType(Enum):
    BUY = "BUY"
    SELL = "SELL"


@dataclass
class OrderRequest:
    symbol: str
    order_type: OrderType
    volume: float
    sl: float | None
    tp: float | None
    ml_confidence: float
    account_id: int


class OrderProcessor:
    def __init__(self, account_id: int, db_session_factory=None):
        self.account_id = account_id
        self.db_session_factory = db_session_factory
        self.order_queue = Queue()
        self.running = True
        self.thread = threading.Thread(target=self._process_orders, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread.is_alive():
            self.thread.join(timeout=5)

    def add_order(self, symbol: str, order_type: OrderType, volume: float, sl: float | None, tp: float | None, ml_confidence: float):
        req = OrderRequest(
            symbol=symbol,
            order_type=order_type,
            volume=volume,
            sl=sl,
            tp=tp,
            ml_confidence=ml_confidence,
            account_id=self.account_id,
        )
        self.order_queue.put(req)
        logger.info(f"Order queued: {order_type.value} {volume} {symbol}")

    def _process_orders(self):
        mt5 = MT5Adapter(self.account_id)
        while self.running:
            try:
                req = self.order_queue.get(timeout=1)
                self._execute_order(req, mt5)
                self.order_queue.task_done()
            except Empty:
                continue
            except Exception as e:
                logger.error(f"Order processing error: {e}")

    @circuit_breaker(failure_threshold=5, reset_timeout=60)
    @retry(max_attempts=3, delay=1)
    def _execute_order(self, req: OrderRequest, mt5: MT5Adapter):
        result = mt5.place_order(
            symbol=req.symbol,
            order_type=req.order_type,
            volume=req.volume,
            sl=req.sl,
            tp=req.tp,
            comment=f"MLConf{req.ml_confidence:.2f}",
        )
        if result and result.get("retcode") == 10009:  # TRADE_RETCODE_DONE
            logger.info(f"Order successful: {result}")
            # persist trade to db
            if self.db_session_factory:
                self._save_trade(req, result)
        else:
            logger.error(f"Order failed: {result}")

    def _save_trade(self, req: OrderRequest, result: dict):
        # use session factory to insert trade record
        pass
