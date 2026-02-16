import pytest
from core.trading.risk_manager import RiskManager
from models.account import Account

def test_position_size_calculation(db_session):
    account = Account(id=1, risk_per_trade=0.02)
    db_session.add(account)
    db_session.commit()
    class MockMT5:
        def get_balance(self): return 10000
        def get_point_value(self, symbol): return 10.0
        def get_max_volume(self, symbol): return 1.0
    rm = RiskManager(1, db_session)
    rm.mt5 = MockMT5()
    vol = rm.calculate_position_size("EURUSD", "BUY", stop_loss_pips=20)
    expected = (10000 * 0.02) / (20 * 10.0)  # 200 / 200 = 1.0
    assert vol == 1.0
