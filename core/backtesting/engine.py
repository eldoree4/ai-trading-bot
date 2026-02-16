import pandas as pd
import numpy as np
from datetime import datetime
from typing import List, Dict, Tuple, Optional
import logging
from core.broker.mt5_adapter import MT5Adapter
from core.trading.strategy import BaseStrategy
from core.backtesting.metrics import BacktestMetricsCalculator

logger = logging.getLogger(__name__)


class BacktestingEngine:
    def __init__(self, account_id: int, db_session):
        self.account_id = account_id
        self.db = db_session
        self.metrics_calc = BacktestMetricsCalculator()

    def run_backtest(
        self,
        strategy_class,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        timeframe: str = "H1",
        initial_balance: float = 10000.0,
        **strategy_params,
    ) -> Dict:
        logger.info(f"Backtest {symbol} {start_date} -> {end_date}")
        data = self._download_historical(symbol, timeframe, start_date, end_date)
        if data.empty:
            raise ValueError("No data")

        strategy = strategy_class(symbol=symbol, **strategy_params)
        trades, equity_curve = self._simulate(data, strategy, initial_balance)
        metrics = self.metrics_calc.calculate(trades, equity_curve, initial_balance)
        monte_carlo = self._monte_carlo(trades, initial_balance)

        return {
            "symbol": symbol,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "initial_balance": initial_balance,
            "final_balance": equity_curve[-1]["balance"] if equity_curve else initial_balance,
            "total_trades": len(trades),
            "profitable_trades": sum(1 for t in trades if t["profit"] > 0),
            "trades": trades,
            "equity_curve": equity_curve,
            "metrics": metrics,
            "monte_carlo": monte_carlo,
        }

    def _download_historical(self, symbol: str, timeframe: str, start: datetime, end: datetime) -> pd.DataFrame:
        import MetaTrader5 as mt5
        tf_map = {
            "M1": mt5.TIMEFRAME_M1,
            "M5": mt5.TIMEFRAME_M5,
            "M15": mt5.TIMEFRAME_M15,
            "M30": mt5.TIMEFRAME_M30,
            "H1": mt5.TIMEFRAME_H1,
            "H4": mt5.TIMEFRAME_H4,
            "D1": mt5.TIMEFRAME_D1,
        }
        adapter = MT5Adapter(self.account_id)
        rates = adapter.mt5_copy_rates_range(symbol, tf_map[timeframe], int(start.timestamp()), int(end.timestamp()))
        if rates is None:
            return pd.DataFrame()
        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s")
        df.set_index("time", inplace=True)
        df["spread"] = df.get("spread", 0.00005)
        return df

    def _simulate(self, data: pd.DataFrame, strategy: BaseStrategy, balance: float) -> Tuple[List[Dict], List[Dict]]:
        equity_curve = [{"timestamp": data.index[0], "balance": balance, "equity": balance, "floating_pl": 0.0}]
        trades = []
        position = None

        for i in range(1, len(data)):
            current = data.iloc[i]
            previous = data.iloc[i - 1]
            strategy.update_data(data.iloc[: i + 1])

            if position:
                should_exit, exit_price, reason = strategy.check_exit(position, current, previous)
                if should_exit:
                    profit = self._calc_profit(position, exit_price, current.get("spread", 0.00005))
                    balance += profit
                    trades.append(
                        {
                            "entry_time": position["entry_time"],
                            "exit_time": current.name,
                            "entry_price": position["entry_price"],
                            "exit_price": exit_price,
                            "volume": position["volume"],
                            "profit": profit,
                            "type": position["type"],
                            "exit_reason": reason,
                            "balance": balance,
                        }
                    )
                    position = None

            if not position:
                should_enter, signal_type, ml_conf = strategy.generate_signal(current, previous)
                if should_enter and signal_type in ("BUY", "SELL"):
                    volume = self._calc_position_size(balance, signal_type, current.get("atr", 0.0001))
                    if volume > 0:
                        entry_price = current["close"]
                        sl_pips = 1.5 * current.get("atr", 0.0001) / 0.0001
                        tp_pips = 3.0 * current.get("atr", 0.0001) / 0.0001
                        pip_val = 0.0001
                        sl_price = entry_price - (sl_pips * pip_val) if signal_type == "BUY" else entry_price + (sl_pips * pip_val)
                        tp_price = entry_price + (tp_pips * pip_val) if signal_type == "BUY" else entry_price - (tp_pips * pip_val)
                        position = {
                            "type": signal_type,
                            "entry_time": current.name,
                            "entry_price": entry_price,
                            "volume": volume,
                            "sl": sl_price,
                            "tp": tp_price,
                        }
                        logger.debug(f"OPEN {signal_type} @ {entry_price} vol {volume}")

            current_price = current["close"]
            floating = 0
            if position:
                if position["type"] == "BUY":
                    floating = (current_price - position["entry_price"]) * position["volume"] * 100000
                else:
                    floating = (position["entry_price"] - current_price) * position["volume"] * 100000
            equity_curve.append(
                {
                    "timestamp": current.name,
                    "balance": balance,
                    "equity": balance + floating,
                    "floating_pl": floating,
                }
            )

        if position:
            # close at last price
            last = data.iloc[-1]
            profit = self._calc_profit(position, last["close"], last.get("spread", 0.00005))
            balance += profit
            trades.append(
                {
                    "entry_time": position["entry_time"],
                    "exit_time": last.name,
                    "entry_price": position["entry_price"],
                    "exit_price": last["close"],
                    "volume": position["volume"],
                    "profit": profit,
                    "type": position["type"],
                    "exit_reason": "END_OF_DATA",
                    "balance": balance,
                }
            )

        return trades, equity_curve

    def _calc_profit(self, position: Dict, exit_price: float, spread: float) -> float:
        if position["type"] == "BUY":
            diff = exit_price - position["entry_price"]
        else:
            diff = position["entry_price"] - exit_price
        pnl = diff * position["volume"] * 100000
        spread_cost = spread * position["volume"] * 100000
        return pnl - spread_cost

    def _calc_position_size(self, balance: float, signal_type: str, atr: float) -> float:
        risk_per_trade = 0.02  # from account
        risk_amount = balance * risk_per_trade
        stop_loss_amount = 1.5 * atr * 100000
        if stop_loss_amount <= 0:
            return 0.0
        volume = risk_amount / stop_loss_amount
        max_allowed = (balance / 1000.0) * 0.1
        volume = min(volume, max_allowed)
        return max(0.01, round(volume, 2))

    def _monte_carlo(self, trades: List[Dict], initial_balance: float, n_simulations: int = 100) -> Dict:
        if not trades:
            return {"median_profit": 0, "worst_case_profit": 0}
        profits = [t["profit"] for t in trades]
        n = len(profits)
        final = []
        for _ in range(n_simulations):
            sim = np.random.choice(profits, size=n, replace=True)
            final.append(initial_balance + np.sum(sim))
        final = np.array(final)
        return {
            "median_profit": np.median(final) - initial_balance,
            "worst_case_profit": np.percentile(final, 5) - initial_balance,
            "best_case_profit": np.percentile(final, 95) - initial_balance,
        }
