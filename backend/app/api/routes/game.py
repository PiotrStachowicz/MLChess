from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from app.models.game import CreateGameRequest, GameResponse, ResignGameRequest
from app.models.move import LegalMovesResponse, MoveRequest, MoveResponse
from app.services.chess_service import InvalidMoveError
from app.services.db_service import DBService
from app.services.game_service import (
    GameFinishedError,
    GameNotFoundError,
    GameService,
    NotPlayerTurnError,
)

router = APIRouter(prefix="/games", tags=["games"])


def get_game_service(request: Request) -> GameService:
    return request.app.state.game_service


GameServiceDependency = Annotated[GameService, Depends(get_game_service)]


def get_db_service(request: Request) -> DBService:
    return request.app.state.db_service


DBServiceDependency = Annotated[DBService, Depends(get_db_service)]


@router.post("", response_model=GameResponse, status_code=status.HTTP_201_CREATED)
def create_game(
    request: CreateGameRequest,
    game_service: GameServiceDependency,
    db_service: DBServiceDependency,
    profile_token: Annotated[str | None, Header(alias="X-Profile-Token")] = None,
) -> GameResponse:
    profile = db_service.get_profile_for_session(profile_token) if profile_token else None

    if profile_token and profile is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid player session.",
        )

    return game_service.create_game(request, player_id=profile.id if profile else None)


@router.get("/{game_id}", response_model=GameResponse)
def get_game(game_id: UUID, game_service: GameServiceDependency) -> GameResponse:
    try:
        return game_service.get_game(game_id)
    except GameNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error


@router.post("/{game_id}/moves", response_model=MoveResponse)
def make_move(
    game_id: UUID,
    request: MoveRequest,
    game_service: GameServiceDependency,
) -> MoveResponse:
    try:
        return game_service.make_move(game_id, request)
    except GameNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except GameFinishedError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except NotPlayerTurnError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except InvalidMoveError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


@router.get("/{game_id}/legal-moves", response_model=LegalMovesResponse)
def get_legal_moves(
    game_id: UUID,
    game_service: GameServiceDependency,
) -> LegalMovesResponse:
    try:
        return game_service.get_legal_moves(game_id)
    except GameNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except GameFinishedError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.post("/{game_id}/agent-move", response_model=MoveResponse)
def make_agent_move(game_id: UUID, game_service: GameServiceDependency) -> MoveResponse:
    try:
        return game_service.make_agent_move(game_id)
    except GameNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except GameFinishedError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except NotPlayerTurnError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.post("/{game_id}/resign", response_model=GameResponse)
def resign_game(
    game_id: UUID,
    request: ResignGameRequest,
    game_service: GameServiceDependency,
) -> GameResponse:
    try:
        return game_service.resign_game(game_id, request.color)
    except GameNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except GameFinishedError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except NotPlayerTurnError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
