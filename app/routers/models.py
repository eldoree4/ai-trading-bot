from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from app.dependencies import get_db, get_current_active_user
from models.user import User
from models.model_registry import Model, ModelVersion
from app.schemas.model import ModelOut, ModelVersionOut, TrainRequest
from workers.tasks.ml_training import train_model_task

router = APIRouter()


@router.get("/", response_model=list[ModelOut])
def list_models(current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    models = db.query(Model).filter(Model.user_id == current_user.id).all()
    return models


@router.get("/{model_id}", response_model=ModelOut)
def get_model(model_id: int, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    model = db.get(Model, model_id)
    if not model or model.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Model not found")
    return model


@router.get("/{model_id}/versions", response_model=list[ModelVersionOut])
def list_versions(model_id: int, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    model = db.get(Model, model_id)
    if not model or model.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Model not found")
    return model.versions


@router.post("/train/{symbol}")
def trigger_training(
    symbol: str,
    train_request: TrainRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    # create model entry if not exists
    model = db.query(Model).filter(Model.symbol == symbol, Model.user_id == current_user.id).first()
    if not model:
        model = Model(symbol=symbol, user_id=current_user.id)
        db.add(model)
        db.commit()
        db.refresh(model)

    # create version placeholder
    version = ModelVersion(
        model_id=model.id,
        version="pending",
        status="pending",
        parameters=train_request.parameters.model_dump(),
    )
    db.add(version)
    db.commit()
    db.refresh(version)

    background_tasks.add_task(train_model_task, model.id, version.id)
    return {"message": f"Training triggered for {symbol}", "version_id": version.id}
