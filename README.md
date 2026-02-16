# AI Trading Bot v8.0 - Production SaaS

A production-grade AI-powered trading bot with MLOps, backtesting, and forward testing capabilities. Built with FastAPI, Celery, PyTorch, XGBoost, and MLflow.

## Features

- Multi-tenant architecture with JWT authentication
- Asynchronous model training (LSTM, XGBoost, Random Forest ensemble)
- Backtesting, Walk-Forward Analysis, Monte Carlo simulations
- Live/Paper trading with MT5 integration
- Advanced risk management (per account)
- Prometheus metrics, Sentry error tracking
- MLflow model registry and versioning

## Quick Start (local development)

1. Clone the repository.
2. Copy `.env.template` to `.env` and fill in your credentials.
3. Run `docker-compose up --build`.
4. Run migrations: `docker-compose exec api alembic upgrade head`.
5. Create an admin user: `docker-compose exec api python scripts/create_admin.py`.
6. Access API docs at http://localhost:8000/docs.

## API Endpoints

- `POST /api/v1/auth/login` – obtain JWT
- `GET /api/v1/accounts/{id}` – account details
- `PATCH /api/v1/accounts/{id}/settings` – update risk settings
- `POST /api/v1/backtest` – trigger backtest
- `GET /api/v1/backtest/{id}/results` – get backtest results
- `POST /api/v1/train/{symbol}` – trigger model retraining
- `GET /api/v1/models` – list models
- `POST /api/v1/live/enable` – enable live trading (2FA required)
- `POST /api/v1/orders/simulate` – paper trade
- `POST /api/v1/orders/send` – live trade
- `POST /api/v1/kill-switch` – emergency stop
- `GET /metrics` – Prometheus metrics

## Project Structure

- `app/` – FastAPI application
- `core/` – business logic (trading, ml, backtesting)
- `models/` – SQLAlchemy ORM models
- `workers/` – Celery tasks
- `alembic/` – database migrations
- `tests/` – pytest test suite
- `infra/` – Kubernetes, Prometheus, Grafana configs
- `scripts/` – utility scripts

## License

Proprietary – for internal use only.
