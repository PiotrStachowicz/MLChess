from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.game import GameStatus, GameTerminationReason, PlayerColor, SkillLevel, TimeControl
from app.models.move import MoveHistoryEntry
from app.models.statistics import AgentKind


class SimulateGameRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    white_agent: AgentKind
    black_agent: AgentKind
    white_skill_level: SkillLevel = SkillLevel.MEDIUM
    black_skill_level: SkillLevel = SkillLevel.MEDIUM
    time_control: TimeControl = TimeControl.BLITZ_3_0


class SimulationState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    game_id: UUID
    white_agent: AgentKind
    black_agent: AgentKind
    white_skill_level: SkillLevel
    black_skill_level: SkillLevel
    fen: str
    turn: PlayerColor
    status: GameStatus
    winner: PlayerColor | None = None
    termination_reason: GameTerminationReason | None = None
    total_plies: int = Field(ge=0)


class SimulationMoveResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    move: MoveHistoryEntry
    simulation: SimulationState
    statistics: "BotVsBotGameStatistics | None" = None


class BotVsBotGameStatistics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    game_id: UUID
    player_id: UUID
    white_agent: AgentKind
    black_agent: AgentKind
    white_skill_level: SkillLevel
    black_skill_level: SkillLevel
    time_control: TimeControl
    opening: str = Field(min_length=1, max_length=80)
    winner: PlayerColor | None = None
    termination_reason: GameTerminationReason
    total_plies: int = Field(ge=0)
    total_moves: int = Field(ge=0)
    started_at: datetime
    finished_at: datetime
    duration_seconds: float = Field(ge=0)
    final_fen: str = Field(min_length=1)


class BotVsBotStatisticsSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_games: int = Field(ge=0)
    white_wins: int = Field(ge=0)
    black_wins: int = Field(ge=0)
    draws: int = Field(ge=0)
    average_moves: float = Field(ge=0)
    average_duration_seconds: float = Field(ge=0)


class BotVsBotStatisticsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: BotVsBotStatisticsSummary
    games: list[BotVsBotGameStatistics]
