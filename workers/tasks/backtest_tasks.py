from workers.celery_app import celery_app
from core.backtesting.engine import BacktestingEngine
from core.trading.strategy import RsiMlStrategy
from models.database import SessionLocal
from models.backtest import BacktestJob
import logging

logger = logging.getLogger(__name__)


@celery_app.task
def run_backtest_task(job_id: int):
    db = SessionLocal()
    try:
        job = db.get(BacktestJob, job_id)
        if not job:
            return
        job.status = "running"
        db.commit()

        engine = BacktestingEngine(account_id=job.user_id, db_session=db)
        params = job.parameters or {}
        strategy_params = {
            "ml_predictor": None,  # will be set inside if needed
            **params,
        }
        results = engine.run_backtest(
            strategy_class=RsiMlStrategy,
            symbol=job.symbol,
            start_date=job.start_date,
            end_date=job.end_date,
            initial_balance=job.initial_balance,
            **strategy_params,
        )
        job.status = "completed"
        job.metrics = results["metrics"]
        job.trades = results["trades"]
        job.equity_curve = results["equity_curve"]
        job.monte_carlo = results["monte_carlo"]
        db.commit()
    except Exception as e:
        job.status = "failed"
        job.error_message = str(e)
        db.commit()
        logger.exception("Backtest failed")
    finally:
        db.close()
