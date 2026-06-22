from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.game import GameTerminationReason, PlayerColor, TimeControl


class HumanVsHumanGameStatistics(BaseModel):
    """A finished online game, stored once for its two player profiles."""

    model_config = ConfigDict(extra="forbid")

    game_id: UUID
    white_player_id: UUID
    black_player_id: UUID
    white_player_name: str = Field(min_length=1, max_length=24)
    black_player_name: str = Field(min_length=1, max_length=24)
    time_control: TimeControl
    opening: str = Field(min_length=1, max_length=120)
    winner: PlayerColor | None = None
    termination_reason: GameTerminationReason
    total_plies: int = Field(ge=0)
    total_moves: int = Field(ge=0)
    started_at: datetime
    finished_at: datetime
    duration_seconds: float = Field(ge=0)
    final_fen: str = Field(min_length=1)
