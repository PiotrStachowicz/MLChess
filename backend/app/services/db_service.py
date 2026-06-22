import hashlib
import hmac
import secrets
import sqlite3
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

from app.models.human_game import HumanVsHumanGameStatistics
from app.models.profile import PlayerProfile, ProfileSession, UserGameHistoryEntry
from app.models.simulation import BotVsBotGameStatistics
from app.models.statistics import AgentGameStatistics, AgentKind


class ProfileAlreadyExistsError(ValueError):
    pass


class DBService:
    """SQLite-backed persistence for profiles and completed game statistics."""

    def __init__(self, database_url: str) -> None:
        self._database_path = self._parse_sqlite_url(database_url)

    def initialize(self) -> None:
        if self._database_path != ":memory:":
            Path(self._database_path).parent.mkdir(parents=True, exist_ok=True)

        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS agent_game_statistics (
                    game_id TEXT PRIMARY KEY,
                    player_id TEXT,
                    agent TEXT NOT NULL,
                    opening TEXT NOT NULL DEFAULT 'Other',
                    time_control TEXT NOT NULL,
                    human_color TEXT NOT NULL,
                    winner TEXT,
                    termination_reason TEXT NOT NULL,
                    total_plies INTEGER NOT NULL,
                    total_moves INTEGER NOT NULL,
                    outcome_ply INTEGER,
                    started_at TEXT NOT NULL,
                    finished_at TEXT NOT NULL,
                    duration_seconds REAL NOT NULL,
                    final_fen TEXT NOT NULL,
                    white_time_seconds REAL NOT NULL,
                    black_time_seconds REAL NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS bot_vs_bot_statistics (
                    game_id TEXT PRIMARY KEY,
                    player_id TEXT NOT NULL,
                    white_agent TEXT NOT NULL,
                    black_agent TEXT NOT NULL,
                    white_skill_level TEXT NOT NULL,
                    black_skill_level TEXT NOT NULL,
                    time_control TEXT NOT NULL,
                    opening TEXT NOT NULL,
                    winner TEXT,
                    termination_reason TEXT NOT NULL,
                    total_plies INTEGER NOT NULL,
                    total_moves INTEGER NOT NULL,
                    started_at TEXT NOT NULL,
                    finished_at TEXT NOT NULL,
                    duration_seconds REAL NOT NULL,
                    final_fen TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS player_profiles (
                    id TEXT PRIMARY KEY,
                    display_name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS profile_sessions (
                    token TEXT PRIMARY KEY,
                    player_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (player_id) REFERENCES player_profiles(id)
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS user_game_history (
                    game_id TEXT NOT NULL,
                    player_id TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    opponent TEXT NOT NULL,
                    player_color TEXT NOT NULL,
                    time_control TEXT NOT NULL,
                    skill_level TEXT,
                    winner TEXT,
                    termination_reason TEXT NOT NULL,
                    total_plies INTEGER NOT NULL,
                    total_moves INTEGER NOT NULL,
                    started_at TEXT NOT NULL,
                    finished_at TEXT NOT NULL,
                    duration_seconds REAL NOT NULL,
                    final_fen TEXT NOT NULL,
                    FOREIGN KEY (player_id) REFERENCES player_profiles(id),
                    PRIMARY KEY (game_id, player_id)
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS human_vs_human_game_statistics (
                    game_id TEXT PRIMARY KEY,
                    white_player_id TEXT NOT NULL,
                    black_player_id TEXT NOT NULL,
                    white_player_name TEXT NOT NULL,
                    black_player_name TEXT NOT NULL,
                    time_control TEXT NOT NULL,
                    opening TEXT NOT NULL,
                    winner TEXT,
                    termination_reason TEXT NOT NULL,
                    total_plies INTEGER NOT NULL,
                    total_moves INTEGER NOT NULL,
                    started_at TEXT NOT NULL,
                    finished_at TEXT NOT NULL,
                    duration_seconds REAL NOT NULL,
                    final_fen TEXT NOT NULL,
                    FOREIGN KEY (white_player_id) REFERENCES player_profiles(id),
                    FOREIGN KEY (black_player_id) REFERENCES player_profiles(id)
                )
                """
            )
            columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(agent_game_statistics)").fetchall()
            }

            if "player_id" not in columns:
                connection.execute("ALTER TABLE agent_game_statistics ADD COLUMN player_id TEXT")

            if "opening" not in columns:
                connection.execute(
                    "ALTER TABLE agent_game_statistics "
                    "ADD COLUMN opening TEXT NOT NULL DEFAULT 'Other'"
                )

            history_primary_key_columns = [
                row["name"]
                for row in connection.execute("PRAGMA table_info(user_game_history)").fetchall()
                if row["pk"]
            ]
            if history_primary_key_columns == ["game_id"]:
                connection.execute(
                    """
                    CREATE TABLE user_game_history_migrated (
                        game_id TEXT NOT NULL,
                        player_id TEXT NOT NULL,
                        mode TEXT NOT NULL,
                        opponent TEXT NOT NULL,
                        player_color TEXT NOT NULL,
                        time_control TEXT NOT NULL,
                        skill_level TEXT,
                        winner TEXT,
                        termination_reason TEXT NOT NULL,
                        total_plies INTEGER NOT NULL,
                        total_moves INTEGER NOT NULL,
                        started_at TEXT NOT NULL,
                        finished_at TEXT NOT NULL,
                        duration_seconds REAL NOT NULL,
                        final_fen TEXT NOT NULL,
                        FOREIGN KEY (player_id) REFERENCES player_profiles(id),
                        PRIMARY KEY (game_id, player_id)
                    )
                    """
                )
                connection.execute(
                    """
                    INSERT INTO user_game_history_migrated
                    SELECT * FROM user_game_history
                    """
                )
                connection.execute("DROP TABLE user_game_history")
                connection.execute(
                    "ALTER TABLE user_game_history_migrated RENAME TO user_game_history"
                )

    def create_profile(self, display_name: str, password: str) -> ProfileSession:
        profile = PlayerProfile(id=uuid4(), display_name=display_name, created_at=datetime.now(UTC))

        try:
            with self._connect() as connection:
                connection.execute(
                    """
                    INSERT INTO player_profiles (id, display_name, password_hash, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        str(profile.id),
                        profile.display_name,
                        self._hash_password(password),
                        profile.created_at.isoformat(),
                    ),
                )
        except sqlite3.IntegrityError as error:
            raise ProfileAlreadyExistsError("That player name is already taken.") from error

        return self._create_session(profile)

    def authenticate_profile(self, display_name: str, password: str) -> ProfileSession | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT id, display_name, password_hash, created_at
                FROM player_profiles
                WHERE display_name = ?
                """,
                (display_name,),
            ).fetchone()

        if row is None or not self._verify_password(password, row["password_hash"]):
            return None

        profile = PlayerProfile.model_validate(
            {
                "id": row["id"],
                "display_name": row["display_name"],
                "created_at": row["created_at"],
            }
        )
        return self._create_session(profile)

    def get_profile_for_session(self, token: str) -> PlayerProfile | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT player_profiles.id, player_profiles.display_name, player_profiles.created_at
                FROM profile_sessions
                JOIN player_profiles ON player_profiles.id = profile_sessions.player_id
                WHERE profile_sessions.token = ?
                """,
                (token,),
            ).fetchone()

        return PlayerProfile.model_validate(dict(row)) if row is not None else None

    def save_user_game_history(self, game: UserGameHistoryEntry) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO user_game_history (
                    game_id, player_id, mode, opponent, player_color, time_control, skill_level,
                    winner, termination_reason, total_plies, total_moves, started_at, finished_at,
                    duration_seconds, final_fen
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(game_id, player_id) DO UPDATE SET
                    player_id = excluded.player_id,
                    mode = excluded.mode,
                    opponent = excluded.opponent,
                    player_color = excluded.player_color,
                    time_control = excluded.time_control,
                    skill_level = excluded.skill_level,
                    winner = excluded.winner,
                    termination_reason = excluded.termination_reason,
                    total_plies = excluded.total_plies,
                    total_moves = excluded.total_moves,
                    started_at = excluded.started_at,
                    finished_at = excluded.finished_at,
                    duration_seconds = excluded.duration_seconds,
                    final_fen = excluded.final_fen
                """,
                self._to_user_game_history_row(game),
            )

    def list_user_game_history(
        self,
        player_id: UUID,
        limit: int = 100,
    ) -> list[UserGameHistoryEntry]:
        if limit < 1:
            raise ValueError("limit must be at least 1.")

        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT * FROM user_game_history
                WHERE player_id = ?
                ORDER BY finished_at DESC
                LIMIT ?
                """,
                (str(player_id), limit),
            ).fetchall()

        return [UserGameHistoryEntry.model_validate(dict(row)) for row in rows]

    def save_human_vs_human_statistics(
        self,
        statistics: HumanVsHumanGameStatistics,
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO human_vs_human_game_statistics (
                    game_id, white_player_id, black_player_id, white_player_name,
                    black_player_name, time_control, opening, winner, termination_reason,
                    total_plies, total_moves, started_at, finished_at, duration_seconds, final_fen
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(game_id) DO UPDATE SET
                    white_player_id = excluded.white_player_id,
                    black_player_id = excluded.black_player_id,
                    white_player_name = excluded.white_player_name,
                    black_player_name = excluded.black_player_name,
                    time_control = excluded.time_control,
                    opening = excluded.opening,
                    winner = excluded.winner,
                    termination_reason = excluded.termination_reason,
                    total_plies = excluded.total_plies,
                    total_moves = excluded.total_moves,
                    started_at = excluded.started_at,
                    finished_at = excluded.finished_at,
                    duration_seconds = excluded.duration_seconds,
                    final_fen = excluded.final_fen
                """,
                self._to_human_vs_human_row(statistics),
            )

    def get_human_vs_human_statistics(
        self,
        game_id: UUID,
    ) -> HumanVsHumanGameStatistics | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM human_vs_human_game_statistics WHERE game_id = ?",
                (str(game_id),),
            ).fetchone()

        return HumanVsHumanGameStatistics.model_validate(dict(row)) if row else None

    def save_agent_game_statistics(self, statistics: AgentGameStatistics) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO agent_game_statistics (
                    game_id, player_id, agent, opening, time_control, human_color, winner,
                    termination_reason,
                    total_plies, total_moves, outcome_ply, started_at, finished_at,
                    duration_seconds, final_fen, white_time_seconds, black_time_seconds
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(game_id) DO UPDATE SET
                    player_id = excluded.player_id,
                    agent = excluded.agent,
                    opening = excluded.opening,
                    time_control = excluded.time_control,
                    human_color = excluded.human_color,
                    winner = excluded.winner,
                    termination_reason = excluded.termination_reason,
                    total_plies = excluded.total_plies,
                    total_moves = excluded.total_moves,
                    outcome_ply = excluded.outcome_ply,
                    started_at = excluded.started_at,
                    finished_at = excluded.finished_at,
                    duration_seconds = excluded.duration_seconds,
                    final_fen = excluded.final_fen,
                    white_time_seconds = excluded.white_time_seconds,
                    black_time_seconds = excluded.black_time_seconds
                """,
                self._to_row(statistics),
            )

    def get_agent_game_statistics(self, game_id: UUID) -> AgentGameStatistics | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM agent_game_statistics WHERE game_id = ?",
                (str(game_id),),
            ).fetchone()

        return self._to_statistics(row) if row is not None else None

    def save_bot_vs_bot_statistics(self, statistics: BotVsBotGameStatistics) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO bot_vs_bot_statistics (
                    game_id, player_id, white_agent, black_agent, white_skill_level,
                    black_skill_level, time_control, opening, winner, termination_reason,
                    total_plies, total_moves, started_at, finished_at, duration_seconds, final_fen
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                self._to_bot_vs_bot_row(statistics),
            )

    def list_bot_vs_bot_statistics(
        self,
        player_id: UUID,
        limit: int = 100,
    ) -> list[BotVsBotGameStatistics]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT * FROM bot_vs_bot_statistics
                WHERE player_id = ?
                ORDER BY finished_at DESC
                LIMIT ?
                """,
                (str(player_id), limit),
            ).fetchall()

        return [BotVsBotGameStatistics.model_validate(dict(row)) for row in rows]

    def list_agent_game_statistics(
        self,
        player_id: UUID | None = None,
        agent: AgentKind | None = None,
        from_date: date | None = None,
        to_date: date | None = None,
        limit: int = 100,
    ) -> list[AgentGameStatistics]:
        if limit < 1:
            raise ValueError("limit must be at least 1.")

        query = "SELECT * FROM agent_game_statistics"
        conditions: list[str] = []
        parameters: list[str | int] = []

        if player_id is not None:
            conditions.append("player_id = ?")
            parameters.append(str(player_id))

        if agent is not None:
            conditions.append("agent = ?")
            parameters.append(agent.value)

        if from_date is not None:
            conditions.append("finished_at >= ?")
            parameters.append(from_date.isoformat())

        if to_date is not None:
            conditions.append("finished_at < ?")
            parameters.append((to_date + timedelta(days=1)).isoformat())

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY finished_at DESC LIMIT ?"
        parameters.append(limit)

        with self._connect() as connection:
            rows = connection.execute(query, parameters).fetchall()

        return [self._to_statistics(row) for row in rows]

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _create_session(self, profile: PlayerProfile) -> ProfileSession:
        token = secrets.token_urlsafe(32)

        with self._connect() as connection:
            connection.execute(
                "INSERT INTO profile_sessions (token, player_id, created_at) VALUES (?, ?, ?)",
                (token, str(profile.id), datetime.now(UTC).isoformat()),
            )

        return ProfileSession(profile=profile, token=token)

    @staticmethod
    def _hash_password(password: str) -> str:
        salt = secrets.token_bytes(16)
        password_hash = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
        return f"{salt.hex()}${password_hash.hex()}"

    @staticmethod
    def _verify_password(password: str, stored_value: str) -> bool:
        salt_hex, password_hash_hex = stored_value.split("$", maxsplit=1)
        computed_hash = hashlib.scrypt(
            password.encode(),
            salt=bytes.fromhex(salt_hex),
            n=2**14,
            r=8,
            p=1,
        )
        return hmac.compare_digest(computed_hash.hex(), password_hash_hex)

    @staticmethod
    def _parse_sqlite_url(database_url: str) -> str:
        prefix = "sqlite:///"

        if not database_url.startswith(prefix):
            raise ValueError("DBService currently supports sqlite:/// database URLs only.")

        database_path = database_url.removeprefix(prefix)

        if not database_path:
            raise ValueError("SQLite database URL must include a database path.")

        return database_path

    @staticmethod
    def _to_row(statistics: AgentGameStatistics) -> tuple[object, ...]:
        return (
            str(statistics.game_id),
            str(statistics.player_id),
            statistics.agent.value,
            statistics.opening,
            statistics.time_control.value,
            statistics.human_color.value,
            statistics.winner.value if statistics.winner is not None else None,
            statistics.termination_reason.value,
            statistics.total_plies,
            statistics.total_moves,
            statistics.outcome_ply,
            statistics.started_at.isoformat(),
            statistics.finished_at.isoformat(),
            statistics.duration_seconds,
            statistics.final_fen,
            statistics.white_time_seconds,
            statistics.black_time_seconds,
        )

    @staticmethod
    def _to_statistics(row: sqlite3.Row) -> AgentGameStatistics:
        return AgentGameStatistics.model_validate(dict(row))

    @staticmethod
    def _to_user_game_history_row(game: UserGameHistoryEntry) -> tuple[object, ...]:
        return (
            str(game.game_id),
            str(game.player_id),
            game.mode.value,
            game.opponent,
            game.player_color.value,
            game.time_control.value,
            game.skill_level.value if game.skill_level is not None else None,
            game.winner.value if game.winner is not None else None,
            game.termination_reason.value,
            game.total_plies,
            game.total_moves,
            game.started_at.isoformat(),
            game.finished_at.isoformat(),
            game.duration_seconds,
            game.final_fen,
        )

    @staticmethod
    def _to_human_vs_human_row(
        statistics: HumanVsHumanGameStatistics,
    ) -> tuple[object, ...]:
        return (
            str(statistics.game_id),
            str(statistics.white_player_id),
            str(statistics.black_player_id),
            statistics.white_player_name,
            statistics.black_player_name,
            statistics.time_control.value,
            statistics.opening,
            statistics.winner.value if statistics.winner is not None else None,
            statistics.termination_reason.value,
            statistics.total_plies,
            statistics.total_moves,
            statistics.started_at.isoformat(),
            statistics.finished_at.isoformat(),
            statistics.duration_seconds,
            statistics.final_fen,
        )

    @staticmethod
    def _to_bot_vs_bot_row(statistics: BotVsBotGameStatistics) -> tuple[object, ...]:
        return (
            str(statistics.game_id),
            str(statistics.player_id),
            statistics.white_agent.value,
            statistics.black_agent.value,
            statistics.white_skill_level.value,
            statistics.black_skill_level.value,
            statistics.time_control.value,
            statistics.opening,
            statistics.winner.value if statistics.winner is not None else None,
            statistics.termination_reason.value,
            statistics.total_plies,
            statistics.total_moves,
            statistics.started_at.isoformat(),
            statistics.finished_at.isoformat(),
            statistics.duration_seconds,
            statistics.final_fen,
        )
