from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from models.base import Base


class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    organization_id = Column(Integer, ForeignKey("organizations.id"))
    name = Column(String, nullable=False)
    magic_number = Column(Integer, default=888999)

    # Risk settings
    risk_per_trade = Column(Float, default=0.02)
    max_daily_loss = Column(Float, default=0.05)
    max_daily_trades = Column(Integer, default=15)
    max_positions = Column(Integer, default=3)
    ml_min_confidence = Column(Float, default=0.65)
    stop_loss_atr_multiplier = Column(Float, default=1.5)
    take_profit_atr_multiplier = Column(Float, default=3.0)
    max_spread_pips = Column(Float, default=3.0)
    ml_lookback_window = Column(Integer, default=60)
    ml_prediction_horizon = Column(Integer, default=24)

    # Flags
    paper_trading_enabled = Column(Boolean, default=True)
    live_trading_enabled = Column(Boolean, default=False)
    kill_switch_active = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    user = relationship("User")
    organization = relationship("Organization", back_populates="accounts")
    api_keys = relationship("ApiKey", back_populates="account")
