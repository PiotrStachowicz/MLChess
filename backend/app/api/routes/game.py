from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Request,
    WebSocket,
    WebSocketDisconnect,
    status,
)

from app.models.game import CreateGameRequest, GameResponse, ResignGameRequest
from app.models.move import LegalMovesResponse, MoveHistoryEntry, MoveRequest, MoveResponse
from app.services.chess_service import InvalidMoveError
from app.services.db_service import DBService
from app.services.game_events import GameEventBroker
from app.services.game_service import (
    GameAccessError,
    GameFinishedError,
    GameNotFoundError,
    GameService,
    InvitationNotFoundError,
    InvitationUnavailableError,
    NotPlayerTurnError,
)

router = APIRouter(prefix="/games", tags=["games"])


def get_game_service(request: Request) -> GameService:
    return request.app.state.game_service


GameServiceDependency = Annotated[GameService, Depends(get_game_service)]


def get_db_service(request: Request) -> DBService:
    return request.app.state.db_service


DBServiceDependency = Annotated[DBService, Depends(get_db_service)]


def get_game_event_broker(request: Request) -> GameEventBroker:
    return request.app.state.game_event_broker


GameEventBrokerDependency = Annotated[GameEventBroker, Depends(get_game_event_broker)]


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


@router.post("/multiplayer", response_model=GameResponse, status_code=status.HTTP_201_CREATED)
def create_online_game(
    request: CreateGameRequest,
    game_service: GameServiceDependency,
    db_service: DBServiceDependency,
    profile_token: Annotated[str | None, Header(alias="X-Profile-Token")] = None,
) -> GameResponse:
    profile = db_service.get_profile_for_session(profile_token) if profile_token else None
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Player login is required to invite someone to a game.",
        )
    return game_service.create_online_game(request, profile)


@router.post("/invitations/{invite_code}/join", response_model=GameResponse)
async def join_online_game(
    invite_code: str,
    game_service: GameServiceDependency,
    game_event_broker: GameEventBrokerDependency,
    db_service: DBServiceDependency,
    profile_token: Annotated[str | None, Header(alias="X-Profile-Token")] = None,
) -> GameResponse:
    profile = db_service.get_profile_for_session(profile_token) if profile_token else None
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Player login is required to join a game.",
        )
    try:
        game = game_service.join_online_game(invite_code, profile)
        await game_event_broker.publish(game.id, game_service)
        return game
    except InvitationNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except InvitationUnavailableError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.get("/{game_id}", response_model=GameResponse)
def get_game(
    game_id: UUID,
    game_service: GameServiceDependency,
    db_service: DBServiceDependency,
    profile_token: Annotated[str | None, Header(alias="X-Profile-Token")] = None,
) -> GameResponse:
    profile = db_service.get_profile_for_session(profile_token) if profile_token else None
    try:
        return game_service.get_game(game_id, profile.id if profile else None)
    except GameNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except GameAccessError as error:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(error)) from error


@router.post("/{game_id}/moves", response_model=MoveResponse)
async def make_move(
    game_id: UUID,
    request: MoveRequest,
    game_service: GameServiceDependency,
    game_event_broker: GameEventBrokerDependency,
    db_service: DBServiceDependency,
    profile_token: Annotated[str | None, Header(alias="X-Profile-Token")] = None,
) -> MoveResponse:
    profile = db_service.get_profile_for_session(profile_token) if profile_token else None
    try:
        response = game_service.make_move(game_id, request, profile.id if profile else None)
        if response.game.is_online_multiplayer:
            await game_event_broker.publish(game_id, game_service)
        return response
    except GameNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except GameFinishedError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except NotPlayerTurnError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except GameAccessError as error:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(error)) from error
    except InvalidMoveError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


@router.get("/{game_id}/legal-moves", response_model=LegalMovesResponse)
def get_legal_moves(
    game_id: UUID,
    game_service: GameServiceDependency,
    db_service: DBServiceDependency,
    profile_token: Annotated[str | None, Header(alias="X-Profile-Token")] = None,
) -> LegalMovesResponse:
    profile = db_service.get_profile_for_session(profile_token) if profile_token else None
    try:
        return game_service.get_legal_moves(game_id, profile.id if profile else None)
    except GameNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except GameFinishedError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except GameAccessError as error:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(error)) from error


@router.get("/{game_id}/moves", response_model=list[MoveHistoryEntry])
def get_moves(
    game_id: UUID,
    game_service: GameServiceDependency,
    db_service: DBServiceDependency,
    profile_token: Annotated[str | None, Header(alias="X-Profile-Token")] = None,
) -> list[MoveHistoryEntry]:
    profile = db_service.get_profile_for_session(profile_token) if profile_token else None
    try:
        return game_service.get_moves(game_id, profile.id if profile else None)
    except GameNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except GameAccessError as error:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(error)) from error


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
async def resign_game(
    game_id: UUID,
    request: ResignGameRequest,
    game_service: GameServiceDependency,
    game_event_broker: GameEventBrokerDependency,
    db_service: DBServiceDependency,
    profile_token: Annotated[str | None, Header(alias="X-Profile-Token")] = None,
) -> GameResponse:
    profile = db_service.get_profile_for_session(profile_token) if profile_token else None
    try:
        game = game_service.resign_game(game_id, request.color, profile.id if profile else None)
        if game.is_online_multiplayer:
            await game_event_broker.publish(game_id, game_service)
        return game
    except GameNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except GameFinishedError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except NotPlayerTurnError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except GameAccessError as error:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(error)) from error


@router.websocket("/{game_id}/events")
async def stream_online_game_events(websocket: WebSocket, game_id: UUID) -> None:
    db_service: DBService = websocket.app.state.db_service
    game_service: GameService = websocket.app.state.game_service
    game_event_broker: GameEventBroker = websocket.app.state.game_event_broker
    token = websocket.query_params.get("token")
    profile = db_service.get_profile_for_session(token) if token else None

    if profile is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    try:
        await game_event_broker.connect(websocket, game_id, profile.id, game_service)
    except (GameAccessError, GameNotFoundError):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        game_event_broker.disconnect(websocket, game_id)
