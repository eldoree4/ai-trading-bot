from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from app.dependencies import get_db, get_current_active_user
from models.user import User
from models.backtest import BacktestJob
from app.schemas.backtest import BacktestRequest, BacktestResponse, BacktestResult
from workers.tasks.backtest_tasks import run_backtest_task

router = APIRouter()


@router.post("/", response_model=BacktestResponse)
def create_backtest(
    request: BacktestRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    job = BacktestJob(
        user_id=current_user.id,
        symbol=request.symbol,
        start_date=request.start_date,
        end_date=request.end_date,
        initial_balance=request.initial_balance,
        parameters=request.parameters.model_dump(),
        status="pending",
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    background_tasks.add_task(run_backtest_task, job.id)
    return BacktestResponse(job_id=job.id, status="pending")


@router.get("/{job_id}/results", response_model=BacktestResult)
def get_backtest_results(
    job_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    job = db.get(BacktestJob, job_id)
    if not job or job.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Backtest job not found")
    if job.status != "completed":
        raise HTTPException(status_code=400, detail="Backtest not completed yet")
    return BacktestResult(
        job_id=job.id,
        metrics=job.metrics,
        trades=job.trades,
        equity_curve=job.equity_curve,
        monte_carlo=job.monte_carlo,
    )
