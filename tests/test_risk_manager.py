import pytest
from core.trading.risk_manager import RiskManager
from models.account import Account

def test_can_trade_when_limits_not_exceeded(db_session):
    account = Account(id=1, max_positions=3, max_daily_loss=0.05, risk_per_trade=0.02)
    db_session.add(account)
    db_session.commit()

    # mock mt5 calls
    class MockMT5:
        def get_positions_count(self, magic): return 0
        def get_balance(self): return 10000
        def get_daily_loss(self): return 0
    rm = RiskManager(1, db_session)
    rm.mt5 = MockMT5()
    assert rm.can_trade() is True

def test_can_trade_when_max_positions_reached(db_session):
    account = Account(id=1, max_positions=3)
    db_session.add(account)
    db_session.commit()
    class MockMT5:
        def get_positions_count(self, magic): return 3
        def get_balance(self): return 10000
    rm = RiskManager(1, db_session)
    rm.mt5 = MockMT5()
    assert rm.can_trade() is False
