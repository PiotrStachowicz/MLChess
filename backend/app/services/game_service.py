import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid4

import chess

from app.models.game import (
    TIME_CONTROL_SECONDS,
    CreateGameRequest,
    GameMode,
    GameResponse,
    GameStatus,
    GameTerminationReason,
    PlayerColor,
    SkillLevel,
    TimeControl,
)
from app.models.human_game import HumanVsHumanGameStatistics
from app.models.move import LegalMovesResponse, MoveHistoryEntry, MoveRequest, MoveResponse
from app.models.profile import PlayerProfile, UserGameHistoryEntry
from app.models.simulation import (
    BotVsBotGameStatistics,
    SimulateGameRequest,
    SimulationMoveResponse,
    SimulationState,
)
from app.models.statistics import AgentGameStatistics, AgentKind
from app.services.agents.alpha_beta_agent import AlphaBetaAgent
from app.services.agents.base import ChessAgent
from app.services.agents.minimax_agent import MinimaxAgent
from app.services.agents.opening_book import get_opening_name
from app.services.agents.random_agent import RandomAgent
from app.services.chess_service import ChessService
from app.services.db_service import DBService


class GameNotFoundError(LookupError):
    pass


class GameFinishedError(ValueError):
    pass


class NotPlayerTurnError(ValueError):
    pass


class GameAccessError(PermissionError):
    pass


class InvitationNotFoundError(LookupError):
    pass


class InvitationUnavailableError(ValueError):
    pass


@dataclass
class GameSession:
    id: UUID
    mode: GameMode
    chess960: bool
    time_control: TimeControl
    skill_level: SkillLevel
    chess_service: ChessService
    created_at: datetime
    updated_at: datetime
    player_id: UUID | None = None
    human_color: PlayerColor | None = None
    white_player_id: UUID | None = None
    black_player_id: UUID | None = None
    white_player_name: str | None = None
    black_player_name: str | None = None
    invite_code: str | None = None
    computer_agent: ChessAgent | None = None
    status: GameStatus = GameStatus.ACTIVE
    winner: PlayerColor | None = None
    termination_reason: GameTerminationReason | None = None
    moves: list[MoveHistoryEntry] = field(default_factory=list)
    white_time_seconds: float = 0
    black_time_seconds: float = 0
    clock_started_at: datetime | None = None


@dataclass
class SimulationSession:
    id: UUID
    request: SimulateGameRequest
    player_id: UUID
    chess_service: ChessService
    white_agent: ChessAgent
    black_agent: ChessAgent
    started_at: datetime
    moves: list[MoveHistoryEntry] = field(default_factory=list)


class GameService:
    def __init__(self, db_service: DBService | None = None) -> None:
        self._games: dict[UUID, GameSession] = {}
        self._simulations: dict[UUID, SimulationSession] = {}
        self._db_service = db_service

    def create_game(
        self,
        request: CreateGameRequest,
        player_id: UUID | None = None,
    ) -> GameResponse:
        now = self._now()
        game_id = uuid4()
        human_color = PlayerColor.WHITE if request.mode is not GameMode.HUMAN_VS_HUMAN else None
        base_seconds, _ = TIME_CONTROL_SECONDS[request.time_control]
        session = GameSession(
            id=game_id,
            mode=request.mode,
            chess960=request.chess960,
            time_control=request.time_control,
            skill_level=request.skill_level,
            chess_service=ChessService(chess960=request.chess960),
            created_at=now,
            updated_at=now,
            player_id=player_id,
            human_color=human_color,
            computer_agent=self._create_agent(request.mode, request.skill_level),
            white_time_seconds=base_seconds,
            black_time_seconds=base_seconds,
            clock_started_at=now,
        )
        self._games[game_id] = session

        return self._to_game_response(session)

    def create_online_game(
        self,
        request: CreateGameRequest,
        creator: PlayerProfile,
    ) -> GameResponse:
        now = self._now()
        base_seconds, _ = TIME_CONTROL_SECONDS[request.time_control]
        session = GameSession(
            id=uuid4(),
            mode=GameMode.HUMAN_VS_HUMAN,
            chess960=request.chess960,
            time_control=request.time_control,
            skill_level=request.skill_level,
            chess_service=ChessService(chess960=request.chess960),
            created_at=now,
            updated_at=now,
            white_player_id=creator.id,
            white_player_name=creator.display_name,
            invite_code=secrets.token_urlsafe(18),
            white_time_seconds=base_seconds,
            black_time_seconds=base_seconds,
        )
        self._games[session.id] = session
        return self._to_game_response(session, creator.id)

    def join_online_game(self, invite_code: str, player: PlayerProfile) -> GameResponse:
        session = self._get_invitation_session(invite_code)

        if session.white_player_id == player.id:
            raise InvitationUnavailableError("Use a different player profile to join this game.")
        if session.black_player_id == player.id:
            return self._to_game_response(session, player.id)
        if session.black_player_id is not None:
            raise InvitationUnavailableError("This game already has two players.")

        session.black_player_id = player.id
        session.black_player_name = player.display_name
        started_at = self._now()
        session.created_at = started_at
        session.clock_started_at = started_at
        session.updated_at = started_at
        return self._to_game_response(session, player.id)

    def get_game(self, game_id: UUID, player_id: UUID | None = None) -> GameResponse:
        session = self._get_session(game_id)
        self._assert_game_access(session, player_id)
        self._sync_clock(session)
        return self._to_game_response(session, player_id)

    def make_move(
        self,
        game_id: UUID,
        request: MoveRequest,
        player_id: UUID | None = None,
    ) -> MoveResponse:
        session = self._get_active_session(game_id)

        if self._is_online_multiplayer(session):
            player_color = self._get_online_player_color(session, player_id)
            if player_color is not self._to_player_color(session.chess_service.turn_is_white):
                raise NotPlayerTurnError("Wait for your opponent to make their move.")

        if self._is_computer_agent_turn(session):
            raise NotPlayerTurnError("Wait for the computer player to make its move.")

        move = self._play_move(session, request.uci)
        return MoveResponse(moves=[move], game=self._to_game_response(session, player_id))

    def make_agent_move(self, game_id: UUID) -> MoveResponse:
        session = self._get_active_session(game_id)

        if not self._is_computer_agent_turn(session):
            raise NotPlayerTurnError("It is not the computer player's turn.")

        computer_move = self._select_agent_move(session)
        move = self._play_move(session, computer_move.uci())
        return MoveResponse(moves=[move], game=self._to_game_response(session))

    def simulate_game(
        self,
        request: SimulateGameRequest,
        player_id: UUID,
    ) -> BotVsBotGameStatistics:
        started_at = self._now()
        chess_service = ChessService()
        white_agent = self._create_agent_by_kind(request.white_agent, request.white_skill_level)
        black_agent = self._create_agent_by_kind(request.black_agent, request.black_skill_level)
        moves: list[MoveHistoryEntry] = []

        while chess_service.outcome() is None:
            agent = white_agent if chess_service.turn_is_white else black_agent
            uci = agent.select_move(chess_service.board).uci()
            played_by_white, san, fen_after = chess_service.play_uci_move(uci)
            moves.append(
                MoveHistoryEntry(
                    ply=chess_service.ply,
                    color=self._to_player_color(played_by_white),
                    uci=uci,
                    san=san,
                    fen_after=fen_after,
                    timestamp=self._now(),
                )
            )

        finished_at = self._now()
        outcome = chess_service.outcome()
        if outcome is None:
            raise RuntimeError("Simulation ended without a chess outcome.")

        _, termination_reason = self._to_game_end_state(outcome)
        winner = None if outcome.winner is None else self._to_player_color(outcome.winner)

        statistics = BotVsBotGameStatistics(
            game_id=uuid4(),
            player_id=player_id,
            white_agent=request.white_agent,
            black_agent=request.black_agent,
            white_skill_level=request.white_skill_level,
            black_skill_level=request.black_skill_level,
            time_control=request.time_control,
            opening=get_opening_name([move.uci for move in moves]),
            winner=winner,
            termination_reason=termination_reason,
            total_plies=len(moves),
            total_moves=(len(moves) + 1) // 2,
            started_at=started_at,
            finished_at=finished_at,
            duration_seconds=(finished_at - started_at).total_seconds(),
            final_fen=chess_service.fen,
        )
        if self._db_service is not None:
            self._db_service.save_bot_vs_bot_statistics(statistics)

        return statistics

    def start_simulation(self, request: SimulateGameRequest, player_id: UUID) -> SimulationState:
        started_at = self._now()
        session = SimulationSession(
            id=uuid4(),
            request=request,
            player_id=player_id,
            chess_service=ChessService(),
            white_agent=self._create_agent_by_kind(request.white_agent, request.white_skill_level),
            black_agent=self._create_agent_by_kind(request.black_agent, request.black_skill_level),
            started_at=started_at,
        )
        self._simulations[session.id] = session
        return self._to_simulation_state(session)

    def play_simulation_move(
        self,
        simulation_id: UUID,
        player_id: UUID,
    ) -> SimulationMoveResponse:
        session = self._get_simulation_session(simulation_id, player_id)
        agent = session.white_agent if session.chess_service.turn_is_white else session.black_agent
        uci = agent.select_move(session.chess_service.board).uci()
        played_by_white, san, fen_after = session.chess_service.play_uci_move(uci)
        move = MoveHistoryEntry(
            ply=session.chess_service.ply,
            color=self._to_player_color(played_by_white),
            uci=uci,
            san=san,
            fen_after=fen_after,
            timestamp=self._now(),
        )
        session.moves.append(move)

        outcome = session.chess_service.outcome()
        if outcome is None:
            return SimulationMoveResponse(move=move, simulation=self._to_simulation_state(session))

        statistics = self._create_simulation_statistics(session, outcome)
        if self._db_service is not None:
            self._db_service.save_bot_vs_bot_statistics(statistics)
        del self._simulations[simulation_id]
        return SimulationMoveResponse(
            move=move,
            simulation=self._to_simulation_state(session, outcome),
            statistics=statistics,
        )

    def get_legal_moves(
        self,
        game_id: UUID,
        player_id: UUID | None = None,
    ) -> LegalMovesResponse:
        session = self._get_active_session(game_id)
        self._assert_game_access(session, player_id)
        return LegalMovesResponse(moves=session.chess_service.legal_moves())

    def get_moves(
        self,
        game_id: UUID,
        player_id: UUID | None = None,
    ) -> list[MoveHistoryEntry]:
        session = self._get_session(game_id)
        self._assert_game_access(session, player_id)
        return session.moves

    def resign_game(
        self,
        game_id: UUID,
        color: PlayerColor,
        player_id: UUID | None = None,
    ) -> GameResponse:
        session = self._get_active_session(game_id)

        if self._is_online_multiplayer(session):
            player_color = self._get_online_player_color(session, player_id)
            if color is not player_color:
                raise GameAccessError("You can only resign your own side of the game.")

        if session.human_color is not None and color is not session.human_color:
            raise NotPlayerTurnError("Only the human player can resign a computer game.")

        session.status = GameStatus.RESIGNED
        session.winner = self._opposite_color(color)
        session.termination_reason = GameTerminationReason.RESIGNATION
        session.updated_at = self._now()
        self._save_completed_game(session)

        return self._to_game_response(session, player_id)

    def _get_session(self, game_id: UUID) -> GameSession:
        try:
            return self._games[game_id]
        except KeyError as error:
            raise GameNotFoundError(f"Game {game_id} was not found.") from error

    def _get_invitation_session(self, invite_code: str) -> GameSession:
        for session in self._games.values():
            if session.invite_code == invite_code and self._is_online_multiplayer(session):
                return session
        raise InvitationNotFoundError("This game invitation is invalid or has expired.")

    @staticmethod
    def _is_online_multiplayer(session: GameSession) -> bool:
        return session.mode is GameMode.HUMAN_VS_HUMAN and session.white_player_id is not None

    def _assert_game_access(self, session: GameSession, player_id: UUID | None) -> None:
        if self._is_online_multiplayer(session):
            self._get_online_player_color(session, player_id)

    def _get_online_player_color(
        self,
        session: GameSession,
        player_id: UUID | None,
    ) -> PlayerColor:
        if player_id is None:
            raise GameAccessError("Player login is required for this online game.")
        if player_id == session.white_player_id:
            return PlayerColor.WHITE
        if player_id == session.black_player_id:
            return PlayerColor.BLACK
        raise GameAccessError("You are not a player in this game.")

    def _get_simulation_session(
        self,
        simulation_id: UUID,
        player_id: UUID,
    ) -> SimulationSession:
        try:
            session = self._simulations[simulation_id]
        except KeyError as error:
            raise GameNotFoundError(f"Simulation {simulation_id} was not found.") from error

        if session.player_id != player_id:
            raise GameNotFoundError(f"Simulation {simulation_id} was not found.")

        return session

    def _get_active_session(self, game_id: UUID) -> GameSession:
        session = self._get_session(game_id)
        self._sync_clock(session)

        if session.status is not GameStatus.ACTIVE:
            raise GameFinishedError("This game has already finished.")

        if self._is_online_multiplayer(session) and session.black_player_id is None:
            raise NotPlayerTurnError("Waiting for your opponent to join this game.")

        return session

    def _sync_clock(self, session: GameSession) -> None:
        if session.status is not GameStatus.ACTIVE or session.clock_started_at is None:
            return

        now = self._now()
        elapsed_seconds = (now - session.clock_started_at).total_seconds()

        if elapsed_seconds <= 0:
            return

        active_color = self._to_player_color(session.chess_service.turn_is_white)

        if active_color is PlayerColor.WHITE:
            session.white_time_seconds = max(0, session.white_time_seconds - elapsed_seconds)
            remaining_seconds = session.white_time_seconds
        else:
            session.black_time_seconds = max(0, session.black_time_seconds - elapsed_seconds)
            remaining_seconds = session.black_time_seconds

        session.clock_started_at = now

        if remaining_seconds > 0:
            return

        session.status = GameStatus.TIME_FORFEIT
        session.winner = self._opposite_color(active_color)
        session.termination_reason = GameTerminationReason.TIME_FORFEIT
        session.updated_at = now
        self._save_completed_game(session)

    def _to_game_response(
        self,
        session: GameSession,
        viewer_id: UUID | None = None,
    ) -> GameResponse:
        viewer_color = (
            self._get_online_player_color(session, viewer_id)
            if self._is_online_multiplayer(session)
            else None
        )
        return GameResponse(
            id=session.id,
            mode=session.mode,
            human_color=session.human_color,
            chess960=session.chess960,
            time_control=session.time_control,
            skill_level=session.skill_level if session.computer_agent is not None else None,
            white_time_seconds=session.white_time_seconds,
            black_time_seconds=session.black_time_seconds,
            fen=session.chess_service.fen,
            turn=self._to_player_color(session.chess_service.turn_is_white),
            is_in_check=session.chess_service.is_in_check,
            status=session.status,
            winner=session.winner,
            termination_reason=session.termination_reason,
            created_at=session.created_at,
            updated_at=session.updated_at,
            clock_started_at=session.clock_started_at,
            is_online_multiplayer=self._is_online_multiplayer(session),
            is_waiting_for_opponent=(
                self._is_online_multiplayer(session) and session.black_player_id is None
            ),
            viewer_color=viewer_color,
            white_player_name=session.white_player_name,
            black_player_name=session.black_player_name,
            invite_code=session.invite_code,
        )

    def _to_simulation_state(
        self,
        session: SimulationSession,
        outcome: chess.Outcome | None = None,
    ) -> SimulationState:
        if outcome is None:
            status = GameStatus.ACTIVE
            winner = None
            termination_reason = None
        else:
            status, termination_reason = self._to_game_end_state(outcome)
            winner = None if outcome.winner is None else self._to_player_color(outcome.winner)

        return SimulationState(
            game_id=session.id,
            white_agent=session.request.white_agent,
            black_agent=session.request.black_agent,
            white_skill_level=session.request.white_skill_level,
            black_skill_level=session.request.black_skill_level,
            fen=session.chess_service.fen,
            turn=self._to_player_color(session.chess_service.turn_is_white),
            status=status,
            winner=winner,
            termination_reason=termination_reason,
            total_plies=len(session.moves),
        )

    def _create_simulation_statistics(
        self,
        session: SimulationSession,
        outcome: chess.Outcome,
    ) -> BotVsBotGameStatistics:
        finished_at = self._now()
        _, termination_reason = self._to_game_end_state(outcome)
        winner = None if outcome.winner is None else self._to_player_color(outcome.winner)
        return BotVsBotGameStatistics(
            game_id=session.id,
            player_id=session.player_id,
            white_agent=session.request.white_agent,
            black_agent=session.request.black_agent,
            white_skill_level=session.request.white_skill_level,
            black_skill_level=session.request.black_skill_level,
            time_control=session.request.time_control,
            opening=get_opening_name([move.uci for move in session.moves]),
            winner=winner,
            termination_reason=termination_reason,
            total_plies=len(session.moves),
            total_moves=(len(session.moves) + 1) // 2,
            started_at=session.started_at,
            finished_at=finished_at,
            duration_seconds=(finished_at - session.started_at).total_seconds(),
            final_fen=session.chess_service.fen,
        )

    def _play_move(self, session: GameSession, uci: str) -> MoveHistoryEntry:
        played_by_white, san, fen_after = session.chess_service.play_uci_move(uci)
        timestamp = self._now()
        _, increment_seconds = TIME_CONTROL_SECONDS[session.time_control]

        if played_by_white:
            session.white_time_seconds += increment_seconds
        else:
            session.black_time_seconds += increment_seconds

        session.clock_started_at = timestamp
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

    def _is_computer_agent_turn(self, session: GameSession) -> bool:
        return (
            session.computer_agent is not None
            and session.human_color is not None
            and self._to_player_color(session.chess_service.turn_is_white)
            is not session.human_color
        )

    def _select_agent_move(self, session: GameSession) -> chess.Move:
        if session.computer_agent is None:
            raise RuntimeError("This game has no computer agent.")

        time_left = (
            session.white_time_seconds
            if session.chess_service.turn_is_white
            else session.black_time_seconds
        )
        _, increment_seconds = TIME_CONTROL_SECONDS[session.time_control]
        return session.computer_agent.select_move(
            session.chess_service.board,
            time_left_seconds=time_left,
            increment_seconds=increment_seconds,
        )

    @staticmethod
    def _create_agent(mode: GameMode, skill_level: SkillLevel) -> ChessAgent | None:
        agents: dict[GameMode, ChessAgent] = {
            GameMode.HUMAN_VS_RANDOM: GameService._create_agent_by_kind(
                AgentKind.RANDOM, skill_level
            ),
            GameMode.HUMAN_VS_MINIMAX: GameService._create_agent_by_kind(
                AgentKind.MINIMAX, skill_level
            ),
            GameMode.HUMAN_VS_ALPHA_BETA: GameService._create_agent_by_kind(
                AgentKind.ALPHA_BETA, skill_level
            ),
        }

        return agents.get(mode)

    @staticmethod
    def _create_agent_by_kind(agent: AgentKind, skill_level: SkillLevel) -> ChessAgent:
        agents: dict[AgentKind, ChessAgent] = {
            AgentKind.RANDOM: RandomAgent(skill_level),
            AgentKind.MINIMAX: MinimaxAgent(skill_level),
            AgentKind.ALPHA_BETA: AlphaBetaAgent(skill_level),
        }
        return agents[agent]

    @staticmethod
    def _agent_kind(mode: GameMode) -> AgentKind | None:
        agent_kinds = {
            GameMode.HUMAN_VS_RANDOM: AgentKind.RANDOM,
            GameMode.HUMAN_VS_MINIMAX: AgentKind.MINIMAX,
            GameMode.HUMAN_VS_ALPHA_BETA: AgentKind.ALPHA_BETA,
        }

        return agent_kinds.get(mode)

    def _save_agent_statistics(self, session: GameSession) -> None:
        if (
            self._db_service is None
            or session.computer_agent is None
            or session.human_color is None
            or session.player_id is None
        ):
            return

        agent = self._agent_kind(session.mode)

        if agent is None:
            return

        total_plies = len(session.moves)
        statistics = AgentGameStatistics(
            game_id=session.id,
            player_id=session.player_id,
            agent=agent,
            opening=get_opening_name([move.uci for move in session.moves]),
            time_control=session.time_control,
            human_color=session.human_color,
            winner=session.winner,
            termination_reason=session.termination_reason,
            total_plies=total_plies,
            total_moves=(total_plies + 1) // 2,
            outcome_ply=total_plies if session.winner is not None else None,
            started_at=session.created_at,
            finished_at=session.updated_at,
            duration_seconds=(session.updated_at - session.created_at).total_seconds(),
            final_fen=session.chess_service.fen,
            white_time_seconds=session.white_time_seconds,
            black_time_seconds=session.black_time_seconds,
        )
        self._db_service.save_agent_game_statistics(statistics)

    def _save_completed_game(self, session: GameSession) -> None:
        """Persist the player's match record and agent-specific analytics at game end."""
        if self._is_online_multiplayer(session):
            self._save_online_human_game(session)
            return

        if (
            self._db_service is None
            or session.player_id is None
            or session.termination_reason is None
        ):
            return

        player_color = session.human_color or PlayerColor.WHITE
        total_plies = len(session.moves)
        history_entry = UserGameHistoryEntry(
            game_id=session.id,
            player_id=session.player_id,
            mode=session.mode,
            opponent=self._opponent_name(session.mode),
            player_color=player_color,
            time_control=session.time_control,
            skill_level=session.skill_level if session.computer_agent is not None else None,
            winner=session.winner,
            termination_reason=session.termination_reason,
            total_plies=total_plies,
            total_moves=(total_plies + 1) // 2,
            started_at=session.created_at,
            finished_at=session.updated_at,
            duration_seconds=(session.updated_at - session.created_at).total_seconds(),
            final_fen=session.chess_service.fen,
        )
        self._db_service.save_user_game_history(history_entry)
        self._save_agent_statistics(session)

    def _save_online_human_game(self, session: GameSession) -> None:
        if (
            self._db_service is None
            or session.white_player_id is None
            or session.black_player_id is None
            or session.white_player_name is None
            or session.black_player_name is None
            or session.termination_reason is None
        ):
            return

        total_plies = len(session.moves)
        total_moves = (total_plies + 1) // 2
        duration_seconds = (session.updated_at - session.created_at).total_seconds()
        statistics = HumanVsHumanGameStatistics(
            game_id=session.id,
            white_player_id=session.white_player_id,
            black_player_id=session.black_player_id,
            white_player_name=session.white_player_name,
            black_player_name=session.black_player_name,
            time_control=session.time_control,
            opening=get_opening_name([move.uci for move in session.moves]),
            winner=session.winner,
            termination_reason=session.termination_reason,
            total_plies=total_plies,
            total_moves=total_moves,
            started_at=session.created_at,
            finished_at=session.updated_at,
            duration_seconds=duration_seconds,
            final_fen=session.chess_service.fen,
        )
        self._db_service.save_human_vs_human_statistics(statistics)

        for player_id, player_color, opponent in (
            (session.white_player_id, PlayerColor.WHITE, session.black_player_name),
            (session.black_player_id, PlayerColor.BLACK, session.white_player_name),
        ):
            self._db_service.save_user_game_history(
                UserGameHistoryEntry(
                    game_id=session.id,
                    player_id=player_id,
                    mode=GameMode.HUMAN_VS_HUMAN,
                    opponent=opponent,
                    player_color=player_color,
                    time_control=session.time_control,
                    winner=session.winner,
                    termination_reason=session.termination_reason,
                    total_plies=total_plies,
                    total_moves=total_moves,
                    started_at=session.created_at,
                    finished_at=session.updated_at,
                    duration_seconds=duration_seconds,
                    final_fen=session.chess_service.fen,
                )
            )

    def _update_game_outcome(self, session: GameSession) -> None:
        outcome = session.chess_service.outcome()

        if outcome is None:
            return

        session.status, session.termination_reason = self._to_game_end_state(outcome)
        session.winner = None if outcome.winner is None else self._to_player_color(outcome.winner)
        self._save_completed_game(session)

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
    def _opponent_name(mode: GameMode) -> str:
        opponents = {
            GameMode.HUMAN_VS_HUMAN: "Local opponent",
            GameMode.HUMAN_VS_RANDOM: "Random agent",
            GameMode.HUMAN_VS_MINIMAX: "MinMax",
            GameMode.HUMAN_VS_ALPHA_BETA: "Alpha-Beta",
        }
        return opponents[mode]

    @staticmethod
    def _now() -> datetime:
        return datetime.now(UTC)
