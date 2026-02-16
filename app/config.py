from pydantic_settings import BaseSettings
from pydantic import Field, PostgresDsn, RedisDsn, field_validator
from typing import Optional


class Settings(BaseSettings):
    # Database
    DATABASE_URL: PostgresDsn = Field(..., env="DATABASE_URL")

    # Redis
    REDIS_URL: RedisDsn = Field(..., env="REDIS_URL")

    # JWT
    JWT_SECRET_KEY: str = Field(..., env="JWT_SECRET_KEY")
    JWT_ALGORITHM: str = Field("HS256", env="JWT_ALGORITHM")
    JWT_EXPIRE_MINUTES: int = Field(1440, env="JWT_EXPIRE_MINUTES")

    # MT5 (optional at startup, used per request)
    MT5_LOGIN: Optional[int] = Field(None, env="MT5_LOGIN")
    MT5_PASSWORD: Optional[str] = Field(None, env="MT5_PASSWORD")
    MT5_SERVER: Optional[str] = Field(None, env="MT5_SERVER")

    # Telegram
    TELEGRAM_TOKEN: Optional[str] = Field(None, env="TELEGRAM_TOKEN")
    TELEGRAM_CHAT_ID: Optional[str] = Field(None, env="TELEGRAM_CHAT_ID")

    # MLflow
    MLFLOW_TRACKING_URI: str = Field("http://mlflow:5000", env="MLFLOW_TRACKING_URI")

    # Sentry
    SENTRY_DSN: Optional[str] = Field(None, env="SENTRY_DSN")

    # Default bot settings (overridable per account)
    DEFAULT_RISK_PER_TRADE: float = Field(0.02, env="DEFAULT_RISK_PER_TRADE")
    DEFAULT_MAX_DAILY_LOSS: float = Field(0.05, env="DEFAULT_MAX_DAILY_LOSS")
    DEFAULT_MAX_DAILY_TRADES: int = Field(15, env="DEFAULT_MAX_DAILY_TRADES")
    DEFAULT_MAX_POSITIONS: int = Field(3, env="DEFAULT_MAX_POSITIONS")
    DEFAULT_ML_MIN_CONFIDENCE: float = Field(0.65, env="DEFAULT_ML_MIN_CONFIDENCE")
    DEFAULT_STOP_LOSS_ATR_MULTIPLIER: float = Field(1.5, env="DEFAULT_STOP_LOSS_ATR_MULTIPLIER")
    DEFAULT_TAKE_PROFIT_ATR_MULTIPLIER: float = Field(3.0, env="DEFAULT_TAKE_PROFIT_ATR_MULTIPLIER")
    DEFAULT_MAX_SPREAD_PIPS: float = Field(3.0, env="DEFAULT_MAX_SPREAD_PIPS")
    DEFAULT_ML_LOOKBACK_WINDOW: int = Field(60, env="DEFAULT_ML_LOOKBACK_WINDOW")
    DEFAULT_ML_PREDICTION_HORIZON: int = Field(24, env="DEFAULT_ML_PREDICTION_HORIZON")

    FORWARD_TEST_INITIAL_BALANCE: float = Field(10000.0, env="FORWARD_TEST_INITIAL_BALANCE")

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
