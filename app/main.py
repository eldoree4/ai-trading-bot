from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app
import sentry_sdk
from app.config import settings
from app.routers import auth, accounts, backtest, models, trading, metrics
from core.logger import StructuredLogger

logger = StructuredLogger("AITradingBotV8").get_logger()

if settings.SENTRY_DSN:
    sentry_sdk.init(dsn=settings.SENTRY_DSN, traces_sample_rate=1.0)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up...")
    # Any startup tasks: connect to DB, warm up models, etc.
    yield
    logger.info("Shutting down...")


app = FastAPI(title="AI Trading Bot API", version="8.0.0", lifespan=lifespan)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prometheus metrics endpoint
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

# Routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(accounts.router, prefix="/api/v1/accounts", tags=["accounts"])
app.include_router(backtest.router, prefix="/api/v1/backtest", tags=["backtest"])
app.include_router(models.router, prefix="/api/v1/models", tags=["models"])
app.include_router(trading.router, prefix="/api/v1", tags=["trading"])
app.include_router(metrics.router, prefix="/api/v1", tags=["metrics"])


@app.get("/")
async def root():
    return {"message": "AI Trading Bot v8.0"}
