from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.game import GameTerminationReason, PlayerColor, TimeControl


class AgentKind(StrEnum):
    RANDOM = "random"
    MINIMAX = "minimax"
    ALPHA_BETA = "alpha_beta"


class AgentGameStatistics(BaseModel):
    """Completed-game facts collected when a human plays a computer agent."""

    model_config = ConfigDict(extra="forbid")

    game_id: UUID
    player_id: UUID
    agent: AgentKind
    opening: str = Field(default="Other", min_length=1, max_length=80)
    time_control: TimeControl
    human_color: PlayerColor
    winner: PlayerColor | None = None
    termination_reason: GameTerminationReason
    total_plies: int = Field(ge=0, description="Number of half-moves played.")
    total_moves: int = Field(ge=0, description="Number of completed or partial move pairs.")
    outcome_ply: int | None = Field(
        default=None,
        ge=0,
        description="Ply at which a decisive result occurred; null for drawn games.",
    )
    started_at: datetime
    finished_at: datetime
    duration_seconds: float = Field(ge=0)
    final_fen: str = Field(min_length=1)
    white_time_seconds: float = Field(ge=0)
    black_time_seconds: float = Field(ge=0)

    @model_validator(mode="after")
    def validate_result_timing(self) -> "AgentGameStatistics":
        if self.finished_at < self.started_at:
            raise ValueError("finished_at cannot be earlier than started_at.")

        if self.winner is None and self.outcome_ply is not None:
            raise ValueError("outcome_ply is only recorded for games with a winner.")

        if self.winner is not None and self.outcome_ply is None:
            raise ValueError("outcome_ply is required for games with a winner.")

        if self.outcome_ply is not None and self.outcome_ply > self.total_plies:
            raise ValueError("outcome_ply cannot be greater than total_plies.")

        return self


class AgentStatisticsSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_games: int = Field(ge=0)
    agent_wins: int = Field(ge=0)
    human_wins: int = Field(ge=0)
    draws: int = Field(ge=0)
    average_moves: float = Field(ge=0)
    average_duration_seconds: float = Field(ge=0)


class AgentStatisticsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent: AgentKind
    from_date: date | None = None
    to_date: date | None = None
    summary: AgentStatisticsSummary
    games: list[AgentGameStatistics]
