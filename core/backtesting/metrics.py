import numpy as np
from typing import List, Dict


class BacktestMetricsCalculator:
    def calculate(self, trades: List[Dict], equity_curve: List[Dict], initial_balance: float) -> Dict:
        if not trades:
            return self._empty()

        total = len(trades)
        winning = [t for t in trades if t["profit"] > 0]
        losing = [t for t in trades if t["profit"] < 0]
        win_rate = len(winning) / total if total > 0 else 0
        total_profit = sum(t["profit"] for t in winning)
        total_loss = sum(abs(t["profit"]) for t in losing)
        profit_factor = total_profit / total_loss if total_loss > 0 else float("inf")
        net_profit = total_profit - total_loss

        equity = [p["equity"] for p in equity_curve]
        if len(equity) < 2:
            return self._empty()
        returns = np.diff(equity) / equity[:-1]
        sharpe = np.sqrt(252) * np.mean(returns) / np.std(returns) if np.std(returns) > 0 else 0

        downside = returns[returns < 0]
        sortino = np.sqrt(252) * np.mean(returns) / np.std(downside) if len(downside) > 1 and np.std(downside) > 0 else 0

        peak = initial_balance
        max_dd = 0
        max_dd_pct = 0
        for val in equity:
            if val > peak:
                peak = val
            dd = peak - val
            dd_pct = dd / peak if peak > 0 else 0
            if dd > max_dd:
                max_dd = dd
                max_dd_pct = dd_pct

        avg_win = total_profit / len(winning) if winning else 0
        avg_loss = total_loss / len(losing) if losing else 0
        expectancy = (win_rate * avg_win) - ((1 - win_rate) * avg_loss)

        return {
            "total_trades": total,
            "profitable_trades": len(winning),
            "losing_trades": len(losing),
            "win_rate": win_rate,
            "total_net_profit": net_profit,
            "profit_factor": profit_factor,
            "max_drawdown_amount": max_dd,
            "max_drawdown_percent": max_dd_pct,
            "sharpe_ratio": sharpe,
            "sortino_ratio": sortino,
            "expectancy": expectancy,
        }

    def _empty(self):
        return {
            "total_trades": 0,
            "profitable_trades": 0,
            "losing_trades": 0,
            "win_rate": 0.0,
            "total_net_profit": 0.0,
            "profit_factor": 0.0,
            "max_drawdown_amount": 0.0,
            "max_drawdown_percent": 0.0,
            "sharpe_ratio": 0.0,
            "sortino_ratio": 0.0,
            "expectancy": 0.0,
        }
