from collections import defaultdict, deque
import numpy as np


class PerformanceMonitor:
    def __init__(self, window_size: int = 100):
        self.latency_queue = defaultdict(lambda: deque(maxlen=window_size))
        self.pnl_queue = defaultdict(lambda: deque(maxlen=window_size))

    def record_latency(self, symbol: str, latency_ms: float):
        self.latency_queue[symbol].append(latency_ms)

    def record_pnl(self, symbol: str, pnl: float):
        self.pnl_queue[symbol].append(pnl)

    def get_summary_stats(self) -> dict:
        stats = {
            "ml_latency_avg": {},
            "trade_pnl_avg": {},
            "trade_win_rate": {},
        }
        for sym, q in self.latency_queue.items():
            if q:
                stats["ml_latency_avg"][sym] = np.mean(q)
        for sym, q in self.pnl_queue.items():
            if q:
                stats["trade_pnl_avg"][sym] = np.mean(q)
                stats["trade_win_rate"][sym] = np.sum(np.array(q) > 0) / len(q)
        return stats
