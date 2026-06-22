from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import game, health, profile, simulation, statistics
from app.core.config import DATABASE_URL
from app.services.db_service import DBService
from app.services.game_events import GameEventBroker
from app.services.game_service import GameService


def create_app(database_url: str = DATABASE_URL) -> FastAPI:
    app = FastAPI(
        title="MLChess API",
        version="0.1.0",
        description="Backend API for the MLChess application.",
    )
    app.state.db_service = DBService(database_url)
    app.state.db_service.initialize()
    app.state.game_service = GameService(app.state.db_service)
    app.state.game_event_broker = GameEventBroker()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_origin_regex=r"^http://(localhost|127\.0\.0\.1):\d+$",
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(game.router)
    app.include_router(profile.router)
    app.include_router(statistics.router)
    app.include_router(simulation.router)

    return app


app = create_app()
