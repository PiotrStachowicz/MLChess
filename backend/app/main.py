from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import game, health
from app.services.game_service import GameService


def create_app() -> FastAPI:
    app = FastAPI(
        title="MLChess API",
        version="0.1.0",
        description="Backend API for the MLChess application.",
    )
    app.state.game_service = GameService()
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

    return app


app = create_app()
