from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from models.base import Base


class ForwardTestSession(Base):
    __tablename__ = "forward_test_sessions"

    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    symbol = Column(String, nullable=False)
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True))
    initial_balance = Column(Float, nullable=False)
    final_balance = Column(Float)
    status = Column(String, default="running")
    parameters = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    account = relationship("Account")
