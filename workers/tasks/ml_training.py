from workers.celery_app import celery_app
from core.ml.training import train_models_for_symbol
from models.database import SessionLocal
from models.model_registry import ModelVersion
import logging

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3)
def train_model_task(self, model_id: int, version_id: int):
    db = SessionLocal()
    try:
        version = db.get(ModelVersion, version_id)
        if not version:
            raise ValueError("Version not found")
        version.status = "training"
        db.commit()

        model = version.model
        result = train_models_for_symbol(
            symbol=model.symbol,
            account_id=model.user_id,  # simplified
            db_session=db,
            parameters=version.parameters,
        )
        version.status = "completed"
        version.accuracy = result["metrics"].get("LSTM", {}).get("accuracy")
        version.f1_score = result["metrics"].get("LSTM", {}).get("f1_score")
        version.mlflow_run_id = result["run_id"]
        db.commit()
    except Exception as e:
        version.status = "failed"
        version.parameters = version.parameters or {}
        version.parameters["error"] = str(e)
        db.commit()
        logger.exception("Training failed")
        self.retry(exc=e, countdown=60)
    finally:
        db.close()
