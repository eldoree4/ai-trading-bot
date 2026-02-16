from pydantic import BaseModel
from datetime import datetime
from typing import Any


class TrainParameters(BaseModel):
    bars: int = 5000
    lookback: int | None = None
    epochs: int = 10
    hidden_dim: int = 64
    layer_dim: int = 2


class TrainRequest(BaseModel):
    parameters: TrainParameters = TrainParameters()


class ModelOut(BaseModel):
    id: int
    symbol: str
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class ModelVersionOut(BaseModel):
    id: int
    version: str
    status: str
    accuracy: float | None
    f1_score: float | None
    mlflow_run_id: str | None
    created_at: datetime

    class Config:
        from_attributes = True
