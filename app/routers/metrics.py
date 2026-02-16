from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.dependencies import get_db, get_current_active_user
from models.user import User
from core.monitoring.performance import PerformanceMonitor
from core.monitoring.prometheus import get_latest_metrics

router = APIRouter()


@router.get("/performance")
def get_performance_metrics(current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    monitor = PerformanceMonitor()
    return monitor.get_summary_stats(user_id=current_user.id)


@router.get("/latency/{symbol}")
def get_latency_percentiles(symbol: str, current_user: User = Depends(get_current_active_user)):
    # fetch from redis or prometheus
    return {"symbol": symbol, "p50": 0.0, "p95": 0.0, "p99": 0.0}
