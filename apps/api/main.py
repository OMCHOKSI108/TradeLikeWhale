import os
import secrets

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.auth import login
from shared.config.settings import Settings
from shared.persistence.database import configure


def create_app(database_url=None):
    settings = Settings.from_env()
    configure(database_url or settings.database_url)
    app = FastAPI(title="TradeLikeWhale", version="1.0.0")
    app.state.settings = settings
    app.state.jwt_secret = settings.jwt_secret or secrets.token_urlsafe(48)
    origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
    )
    from apps.api.routes import (
        control,
        deployment,
        market_data,
        positions,
        research,
        status,
        strategies,
        symbols,
        watchlist,
    )
    from apps.api.routes.history import router as history
    from apps.api.routes.notifications import router as notifications

    app.post("/token")(login)
    app.include_router(symbols.router)
    for module in [control, market_data, positions, status]:
        app.include_router(module.router)
    for router in [
        history,
        notifications,
        strategies.router,
        deployment.router,
        research.router,
        symbols.router,
        watchlist.router,
    ]:
        app.include_router(router, prefix="/api")
    return app
