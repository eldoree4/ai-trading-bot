import MetaTrader5 as mt5
import logging
from core.utils.retry import retry
from core.utils.circuit_breaker import circuit_breaker
from app.config import settings

logger = logging.getLogger(__name__)


class MT5Adapter:
    def __init__(self, account_id: int):
        self.account_id = account_id
        self._ensure_initialized()

    def _ensure_initialized(self):
        if not mt5.initialize():
            raise ConnectionError("MT5 initialization failed")

    def _get_account_credentials(self) -> tuple[int, str, str]:
        # In a real app, fetch from DB using account_id
        return settings.MT5_LOGIN or 0, settings.MT5_PASSWORD or "", settings.MT5_SERVER or ""

    @circuit_breaker(failure_threshold=3, reset_timeout=60)
    @retry(max_attempts=2, delay=1)
    def place_order(self, symbol: str, order_type, volume: float, sl: float | None, tp: float | None, comment: str = ""):
        login, pwd, server = self._get_account_credentials()
        if login and pwd and server:
            if not mt5.login(login, pwd, server):
                raise ConnectionError(f"MT5 login failed: {mt5.last_error()}")

        symbol_info = mt5.symbol_info(symbol)
        if symbol_info is None:
            raise ValueError(f"Symbol {symbol} not found")

        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            raise ValueError(f"No tick for {symbol}")

        price = tick.ask if order_type == "BUY" else tick.bid

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": float(volume),
            "type": mt5.ORDER_TYPE_BUY if order_type == "BUY" else mt5.ORDER_TYPE_SELL,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": 20,
            "magic": 888999,  # from account config later
            "comment": comment[:31],
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_FOC,
        }
        result = mt5.order_send(request)
        if result is None:
            raise ConnectionError("MT5 order_send returned None")
        return result._asdict()

    def get_balance(self) -> float:
        info = mt5.account_info()
        if info is None:
            return 0.0
        return info.balance

    def get_positions_count(self, magic: int) -> int:
        positions = mt5.positions_get(magic=magic)
        return len(positions) if positions else 0

    def get_point_value(self, symbol: str) -> float:
        info = mt5.symbol_info(symbol)
        if info is None:
            return 0.0
        return info.trade_tick_value or 0.0

    def get_max_volume(self, symbol: str) -> float | None:
        info = mt5.symbol_info(symbol)
        if info is None:
            return None
        return info.volume_max
