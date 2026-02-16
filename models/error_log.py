from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean
from sqlalchemy.sql import func
from models.base import Base


class ErrorLog(Base):
    __tablename__ = "error_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    module = Column(String, nullable=False)
    function = Column(String, nullable=False)
    error_message = Column(Text, nullable=False)
    traceback = Column(Text)
    severity = Column(String, default="ERROR")
    resolved = Column(Boolean, default=False)
