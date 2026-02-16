from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.dependencies import get_db, get_current_active_user
from models.user import User
from models.account import Account
from app.schemas.account import AccountSettings, AccountOut

router = APIRouter()


@router.get("/{account_id}", response_model=AccountOut)
def get_account(account_id: int, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    account = db.get(Account, account_id)
    if not account or account.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


@router.patch("/{account_id}/settings", response_model=AccountOut)
def update_settings(
    account_id: int,
    settings_update: AccountSettings,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    account = db.get(Account, account_id)
    if not account or account.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Account not found")
    for key, value in settings_update.model_dump(exclude_unset=True).items():
        setattr(account, key, value)
    db.commit()
    db.refresh(account)
    return account
