from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from app.models.simulation import (
    BotVsBotStatisticsResponse,
    BotVsBotStatisticsSummary,
    SimulateGameRequest,
    SimulationMoveResponse,
    SimulationState,
)
from app.services.db_service import DBService
from app.services.game_service import GameNotFoundError, GameService

router = APIRouter(prefix="/simulations", tags=["simulations"])


def get_game_service(request: Request) -> GameService:
    return request.app.state.game_service


def get_db_service(request: Request) -> DBService:
    return request.app.state.db_service


GameServiceDependency = Annotated[GameService, Depends(get_game_service)]
DBServiceDependency = Annotated[DBService, Depends(get_db_service)]
ProfileToken = Annotated[str | None, Header(alias="X-Profile-Token")]


@router.post("", response_model=SimulationState, status_code=status.HTTP_201_CREATED)
def start_simulation(
    simulation: SimulateGameRequest,
    game_service: GameServiceDependency,
    db_service: DBServiceDependency,
    profile_token: ProfileToken = None,
):
    profile = db_service.get_profile_for_session(profile_token) if profile_token else None
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Player login is required.",
        )

    return game_service.start_simulation(simulation, profile.id)


@router.post("/{simulation_id}/moves", response_model=SimulationMoveResponse)
def play_simulation_move(
    simulation_id: UUID,
    game_service: GameServiceDependency,
    db_service: DBServiceDependency,
    profile_token: ProfileToken = None,
) -> SimulationMoveResponse:
    profile = db_service.get_profile_for_session(profile_token) if profile_token else None
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Player login is required.",
        )

    try:
        return game_service.play_simulation_move(simulation_id, profile.id)
    except GameNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error


@router.get("", response_model=BotVsBotStatisticsResponse)
def get_simulation_statistics(
    db_service: DBServiceDependency,
    profile_token: ProfileToken = None,
) -> BotVsBotStatisticsResponse:
    profile = db_service.get_profile_for_session(profile_token) if profile_token else None
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Player login is required.",
        )

    games = db_service.list_bot_vs_bot_statistics(profile.id)
    total_games = len(games)
    return BotVsBotStatisticsResponse(
        summary=BotVsBotStatisticsSummary(
            total_games=total_games,
            white_wins=sum(
                game.winner is not None and game.winner.value == "white" for game in games
            ),
            black_wins=sum(
                game.winner is not None and game.winner.value == "black" for game in games
            ),
            draws=sum(game.winner is None for game in games),
            average_moves=sum(game.total_moves for game in games) / total_games if games else 0,
            average_duration_seconds=(
                sum(game.duration_seconds for game in games) / total_games if games else 0
            ),
        ),
        games=games,
    )
