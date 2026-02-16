import hashlib
import pandas as pd
from datetime import datetime
from typing import Dict, Optional
import logging
from core.trading.strategy import BaseStrategy

logger = logging.getLogger(__name__)


class ForwardTestingEngine:
    def __init__(self, account_id: int, db_session):
        self.account_id = account_id
        self.db = db_session
        self.paper_accounts: Dict[str, Dict] = {}
        self.active_tests: Dict[str, Dict] = {}

    def start_forward_test(
        self,
        strategy_class,
        symbol: str,
        initial_balance: float = 10000.0,
        **strategy_params,
    ) -> str:
        account_id = hashlib.sha256(f"{symbol}-{datetime.now()}".encode()).hexdigest()[:8]
        strategy = strategy_class(symbol=symbol, **strategy_params)
        self.paper_accounts[account_id] = {
            "balance": initial_balance,
            "equity": initial_balance,
            "positions": {},
            "history": [],
            "strategy": strategy,
            "symbol": symbol,
            "start_time": datetime.now(),
        }
        self.active_tests[account_id] = {"running": True, "last_update": datetime.now(), "symbol": symbol}
        logger.info(f"Forward test started {symbol} id={account_id}")
        return account_id

    def update_forward_test(
        self, account_id: str, market_data: pd.DataFrame, ml_predictor
    ) -> bool:
        if account_id not in self.active_tests or not self.active_tests[account_id]["running"]:
            return False

        acc = self.paper_accounts[account_id]
        strategy = acc["strategy"]
        symbol = acc["symbol"]
        if market_data.empty or len(market_data) < 2:
            return False

        current = market_data.iloc[-1]
        previous = market_data.iloc[-2]

        strategy.ml_predictor = ml_predictor
        strategy.update_data(market_data)

        # check exits
        to_close = []
        for pos_id, pos in list(acc["positions"].items()):
            should_exit, exit_price, reason = strategy.check_exit(pos, current, previous)
            if should_exit:
                profit = self._calc_profit(pos, exit_price)
                acc["balance"] += profit
                trade = {
                    "entry_time": pos["entry_time"],
                    "exit_time": current.name,
                    "entry_price": pos["entry_price"],
                    "exit_price": exit_price,
                    "volume": pos["volume"],
                    "profit": profit,
                    "type": pos["type"],
                    "exit_reason": reason,
                }
                acc["history"].append(trade)
                to_close.append(pos_id)
        for pid in to_close:
            del acc["positions"][pid]

        # check entry
        if not acc["positions"]:
            should_enter, signal_type, ml_conf = strategy.generate_signal(current, previous)
            if should_enter and signal_type in ("BUY", "SELL"):
                volume = self._calc_position_size(acc["balance"], signal_type, current.get("atr", 0.0001))
                if volume > 0:
                    pos_id = hashlib.sha256(f"{symbol}-{current.name}".encode()).hexdigest()[:8]
                    entry_price = current["close"]
                    sl_pips = 1.5 * current.get("atr", 0.0001) / 0.0001
                    tp_pips = 3.0 * current.get("atr", 0.0001) / 0.0001
                    pip_val = 0.0001
                    sl_price = entry_price - (sl_pips * pip_val) if signal_type == "BUY" else entry_price + (sl_pips * pip_val)
                    tp_price = entry_price + (tp_pips * pip_val) if signal_type == "BUY" else entry_price - (tp_pips * pip_val)
                    pos = {
                        "type": signal_type,
                        "entry_time": current.name,
                        "entry_price": entry_price,
                        "volume": volume,
                        "sl": sl_price,
                        "tp": tp_price,
                    }
                    acc["positions"][pos_id] = pos
                    logger.info(f"FT OPEN {signal_type} {symbol} vol={volume}")

        # update equity
        floating = 0
        for pos in acc["positions"].values():
            if pos["type"] == "BUY":
                floating += (current["close"] - pos["entry_price"]) * pos["volume"] * 100000
            else:
                floating += (pos["entry_price"] - current["close"]) * pos["volume"] * 100000
        acc["equity"] = acc["balance"] + floating
        self.active_tests[account_id]["last_update"] = datetime.now()
        return True

    def _calc_profit(self, position: Dict, exit_price: float) -> float:
        if position["type"] == "BUY":
            diff = exit_price - position["entry_price"]
        else:
            diff = position["entry_price"] - exit_price
        return diff * position["volume"] * 100000

    def _calc_position_size(self, balance: float, signal_type: str, atr: float) -> float:
        risk_per_trade = 0.02
        risk_amount = balance * risk_per_trade
        stop_loss_amount = 1.5 * atr * 100000
        if stop_loss_amount <= 0:
            return 0.01
        volume = risk_amount / stop_loss_amount
        max_allowed = (balance / 1000.0) * 0.5
        volume = min(volume, max_allowed)
        return max(0.01, round(volume, 2))

    def stop_forward_test(self, account_id: str) -> Optional[Dict]:
        if account_id not in self.active_tests:
            return None
        self.active_tests[account_id]["running"] = False
        acc = self.paper_accounts[account_id]
        return {
            "account_id": account_id,
            "symbol": acc["symbol"],
            "start_time": acc["start_time"].isoformat(),
            "end_time": datetime.now().isoformat(),
            "initial_balance": acc["history"][0]["balance"] if acc["history"] else acc["balance"],
            "final_balance": acc["equity"],
            "total_pnl": acc["equity"] - (acc["history"][0]["balance"] if acc["history"] else acc["balance"]),
            "total_trades": len([t for t in acc["history"] if "exit_time" in t]),
        }

    def get_status(self, account_id: str) -> Optional[Dict]:
        if account_id not in self.paper_accounts:
            return None
        acc = self.paper_accounts[account_id]
        return {
            "id": account_id,
            "symbol": acc["symbol"],
            "running": self.active_tests[account_id]["running"],
            "balance": acc["balance"],
            "equity": acc["equity"],
            "floating_pnl": acc["equity"] - acc["balance"],
            "open_positions": list(acc["positions"].values()),
            "last_update": self.active_tests[account_id]["last_update"].isoformat(),
        }
