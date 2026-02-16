from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.dependencies import get_db, get_current_active_user
from models.user import User
from models.account import Account
from app.schemas.trading import OrderSimulate, OrderSend, KillSwitch
from core.trading.order_processor import OrderProcessor
from core.trading.risk_manager import RiskManager
from core.ml.prediction_engine import PredictionEngine
from core.broker.mt5_adapter import MT5Adapter
from app.services.trading_service import TradingService

router = APIRouter()


@router.post("/orders/simulate")
def simulate_order(order: OrderSimulate, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    account = db.get(Account, order.account_id)
    if not account or account.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Account not found")
    if not account.paper_trading_enabled:
        raise HTTPException(status_code=400, detail="Paper trading not enabled for this account")

    service = TradingService(account.id, db)
    result = service.simulate_order(order)
    return result


@router.post("/orders/send")
def send_order(order: OrderSend, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    account = db.get(Account, order.account_id)
    if not account or account.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Account not found")
    if not account.live_trading_enabled:
        raise HTTPException(status_code=400, detail="Live trading not enabled for this account")

    # 2FA confirmation would be checked here (simplified)
    if not order.confirmed:
        raise HTTPException(status_code=400, detail="Live order requires confirmation flag")

    service = TradingService(account.id, db)
    result = service.send_order(order)
    return result


@router.post("/live/enable")
def enable_live(account_id: int, confirmed: bool, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    if not confirmed:
        raise HTTPException(status_code=400, detail="Confirmation required to enable live trading")
    account = db.get(Account, account_id)
    if not account or account.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Account not found")
    account.live_trading_enabled = True
    db.commit()
    return {"message": "Live trading enabled"}


@router.post("/kill-switch")
def kill_switch(account_id: int, kill: KillSwitch, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    account = db.get(Account, account_id)
    if not account or account.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Account not found")
    account.kill_switch_active = kill.active
    db.commit()
    return {"message": "Kill switch updated", "active": kill.active}
