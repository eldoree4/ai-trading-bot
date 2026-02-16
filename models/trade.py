from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from models.base import Base


class Trade(Base):
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    symbol = Column(String, nullable=False)
    ticket = Column(Integer, unique=True)
    type = Column(String)  # BUY/SELL
    entry_time = Column(DateTime(timezone=True), nullable=False)
    exit_time = Column(DateTime(timezone=True))
    entry_price = Column(Float, nullable=False)
    exit_price = Column(Float)
    volume = Column(Float, nullable=False)
    stop_loss = Column(Float)
    take_profit = Column(Float)
    profit = Column(Float)
    commission = Column(Float)
    swap = Column(Float)
    magic_number = Column(Integer)
    comment = Column(String)
    ml_signal = Column(String)
    ml_confidence = Column(Float)
    exit_reason = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    account = relationship("Account")
