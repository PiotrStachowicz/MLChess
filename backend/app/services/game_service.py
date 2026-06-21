from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid4

import chess

from app.models.game import (
    CreateGameRequest,
    GameMode,
    GameResponse,
    GameStatus,
    GameTerminationReason,
    PlayerColor,
)
from app.models.move import LegalMovesResponse, MoveHistoryEntry, MoveRequest, MoveResponse
from app.services.agents.random_agent import RandomAgent
from app.services.chess_service import ChessService


class GameNotFoundError(LookupError):
    pass


class GameFinishedError(ValueError):
    pass


class NotPlayerTurnError(ValueError):
    pass


@dataclass
class GameSession:
    id: UUID
    mode: GameMode
    chess960: bool
    chess_service: ChessService
    created_at: datetime
    updated_at: datetime
    human_color: PlayerColor | None = None
    random_agent: RandomAgent | None = None
    status: GameStatus = GameStatus.ACTIVE
    winner: PlayerColor | None = None
    termination_reason: GameTerminationReason | None = None
    moves: list[MoveHistoryEntry] = field(default_factory=list)


class GameService:
    def __init__(self) -> None:
        self._games: dict[UUID, GameSession] = {}

    def create_game(self, request: CreateGameRequest) -> GameResponse:
        now = self._now()
        game_id = uuid4()
        human_color = PlayerColor.WHITE if request.mode is GameMode.HUMAN_VS_RANDOM else None
        session = GameSession(
            id=game_id,
            mode=request.mode,
            chess960=request.chess960,
            chess_service=ChessService(chess960=request.chess960),
            created_at=now,
            updated_at=now,
            human_color=human_color,
            random_agent=RandomAgent() if request.mode is GameMode.HUMAN_VS_RANDOM else None,
        )
        self._games[game_id] = session

        return self._to_game_response(session)

    def get_game(self, game_id: UUID) -> GameResponse:
        return self._to_game_response(self._get_session(game_id))

    def make_move(self, game_id: UUID, request: MoveRequest) -> MoveResponse:
        session = self._get_active_session(game_id)

        if self._is_random_agent_turn(session):
            raise NotPlayerTurnError("Wait for the random agent to make its move.")

        moves = [self._play_move(session, request.uci)]

        if session.status is GameStatus.ACTIVE and self._is_random_agent_turn(session):
            random_move = session.random_agent.select_move(session.chess_service.board)
            moves.append(self._play_move(session, random_move.uci()))

        return MoveResponse(moves=moves, game=self._to_game_response(session))

    def get_legal_moves(self, game_id: UUID) -> LegalMovesResponse:
        session = self._get_active_session(game_id)
        return LegalMovesResponse(moves=session.chess_service.legal_moves())

    def resign_game(self, game_id: UUID, color: PlayerColor) -> GameResponse:
        session = self._get_active_session(game_id)

        if session.human_color is not None and color is not session.human_color:
            raise NotPlayerTurnError("Only the human player can resign a random-agent game.")

        session.status = GameStatus.RESIGNED
        session.winner = self._opposite_color(color)
        session.termination_reason = GameTerminationReason.RESIGNATION
        session.updated_at = self._now()

        return self._to_game_response(session)

    def _get_session(self, game_id: UUID) -> GameSession:
        try:
            return self._games[game_id]
        except KeyError as error:
            raise GameNotFoundError(f"Game {game_id} was not found.") from error

    def _get_active_session(self, game_id: UUID) -> GameSession:
        session = self._get_session(game_id)

        if session.status is not GameStatus.ACTIVE:
            raise GameFinishedError("This game has already finished.")

        return session

    def _to_game_response(self, session: GameSession) -> GameResponse:
        return GameResponse(
            id=session.id,
            mode=session.mode,
            human_color=session.human_color,
            chess960=session.chess960,
            fen=session.chess_service.fen,
            turn=self._to_player_color(session.chess_service.turn_is_white),
            status=session.status,
            winner=session.winner,
            termination_reason=session.termination_reason,
            created_at=session.created_at,
            updated_at=session.updated_at,
        )

    def _play_move(self, session: GameSession, uci: str) -> MoveHistoryEntry:
        played_by_white, san, fen_after = session.chess_service.play_uci_move(uci)
        timestamp = self._now()
        move = MoveHistoryEntry(
            ply=session.chess_service.ply,
            color=self._to_player_color(played_by_white),
            uci=uci,
            san=san,
            fen_after=fen_after,
            timestamp=timestamp,
        )
        session.moves.append(move)
        session.updated_at = timestamp
        self._update_game_outcome(session)

        return move

    def _is_random_agent_turn(self, session: GameSession) -> bool:
        return (
            session.random_agent is not None
            and session.human_color is not None
            and self._to_player_color(session.chess_service.turn_is_white)
            is not session.human_color
        )

    def _update_game_outcome(self, session: GameSession) -> None:
        outcome = session.chess_service.outcome()

        if outcome is None:
            return

        session.status, session.termination_reason = self._to_game_end_state(outcome)
        session.winner = None if outcome.winner is None else self._to_player_color(outcome.winner)

    @staticmethod
    def _to_game_end_state(
        outcome: chess.Outcome,
    ) -> tuple[GameStatus, GameTerminationReason]:
        states = {
            chess.Termination.CHECKMATE: (
                GameStatus.CHECKMATE,
                GameTerminationReason.CHECKMATE,
            ),
            chess.Termination.STALEMATE: (
                GameStatus.STALEMATE,
                GameTerminationReason.STALEMATE,
            ),
            chess.Termination.INSUFFICIENT_MATERIAL: (
                GameStatus.DRAW,
                GameTerminationReason.INSUFFICIENT_MATERIAL,
            ),
            chess.Termination.THREEFOLD_REPETITION: (
                GameStatus.DRAW,
                GameTerminationReason.THREEFOLD_REPETITION,
            ),
            chess.Termination.FIVEFOLD_REPETITION: (
                GameStatus.DRAW,
                GameTerminationReason.FIVEFOLD_REPETITION,
            ),
            chess.Termination.FIFTY_MOVES: (
                GameStatus.DRAW,
                GameTerminationReason.FIFTY_MOVE_RULE,
            ),
            chess.Termination.SEVENTYFIVE_MOVES: (
                GameStatus.DRAW,
                GameTerminationReason.SEVENTYFIVE_MOVE_RULE,
            ),
        }

        try:
            return states[outcome.termination]
        except KeyError as error:
            raise ValueError(f"Unsupported game outcome: {outcome.termination}") from error

    @staticmethod
    def _to_player_color(is_white: bool) -> PlayerColor:
        return PlayerColor.WHITE if is_white else PlayerColor.BLACK

    @staticmethod
    def _opposite_color(color: PlayerColor) -> PlayerColor:
        return PlayerColor.BLACK if color is PlayerColor.WHITE else PlayerColor.WHITE

    @staticmethod
    def _now() -> datetime:
        return datetime.now(UTC)
