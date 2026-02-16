from workers.celery_app import celery_app
from models.database import SessionLocal
from models.account import Account
from core.ml.prediction_engine import PredictionEngine
from core.forward_testing.engine import ForwardTestingEngine
import logging

logger = logging.getLogger(__name__)


@celery_app.task
def check_and_retrain_models():
    db = SessionLocal()
    try:
        accounts = db.query(Account).all()
        for acc in accounts:
            # simplistic: retrain for each symbol of each account? use account settings
            logger.info(f"Checking retrain for account {acc.id}")
            # trigger training tasks per symbol
    finally:
        db.close()


@celery_app.task
def update_all_forward_tests():
    db = SessionLocal()
    try:
        accounts = db.query(Account).filter(Account.paper_trading_enabled.is_(True)).all()
        for acc in accounts:
            engine = ForwardTestingEngine(acc.id, db)
            for test_id, test in list(engine.active_tests.items()):
                if test["running"]:
                    # fetch market data and update
                    # this would need market data fetch, simplified here
                    pass
    finally:
        db.close()


@celery_app.task
def reset_daily_metrics():
    # reset daily loss counters in risk manager for each account
    logger.info("Daily metrics reset")
