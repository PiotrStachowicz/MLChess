from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from app.models.profile import (
    ProfileCredentials,
    ProfileSession,
    UserGameHistorySummary,
    UserProfileResponse,
)
from app.services.db_service import DBService, ProfileAlreadyExistsError

router = APIRouter(prefix="/profiles", tags=["profiles"])


def get_db_service(request: Request) -> DBService:
    return request.app.state.db_service


DBServiceDependency = Annotated[DBService, Depends(get_db_service)]


@router.post("", response_model=ProfileSession, status_code=status.HTTP_201_CREATED)
def create_profile(
    credentials: ProfileCredentials,
    db_service: DBServiceDependency,
) -> ProfileSession:
    try:
        return db_service.create_profile(credentials.display_name, credentials.password)
    except ProfileAlreadyExistsError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.post("/login", response_model=ProfileSession)
def login_profile(
    credentials: ProfileCredentials,
    db_service: DBServiceDependency,
) -> ProfileSession:
    session = db_service.authenticate_profile(credentials.display_name, credentials.password)

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid name or password.",
        )

    return session


@router.get("/me", response_model=UserProfileResponse)
def get_current_profile(
    db_service: DBServiceDependency,
    profile_token: Annotated[str | None, Header(alias="X-Profile-Token")] = None,
) -> UserProfileResponse:
    profile = db_service.get_profile_for_session(profile_token) if profile_token else None

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Player login is required.",
        )

    games = db_service.list_user_game_history(profile.id)
    total_games = len(games)
    wins = sum(game.winner is game.player_color for game in games)
    losses = sum(game.winner is not None and game.winner is not game.player_color for game in games)
    draws = sum(game.winner is None for game in games)
    average_moves = sum(game.total_moves for game in games) / total_games if games else 0
    average_duration = sum(game.duration_seconds for game in games) / total_games if games else 0

    return UserProfileResponse(
        profile=profile,
        summary=UserGameHistorySummary(
            total_games=total_games,
            wins=wins,
            losses=losses,
            draws=draws,
            average_moves=average_moves,
            average_duration_seconds=average_duration,
        ),
        games=games,
    )
