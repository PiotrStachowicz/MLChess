from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.game import GameMode, GameTerminationReason, PlayerColor, SkillLevel, TimeControl


class ProfileCredentials(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    display_name: str = Field(min_length=3, max_length=24, pattern=r"^[A-Za-z0-9 _-]+$")
    password: str = Field(min_length=8, max_length=128)


class PlayerProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    display_name: str
    created_at: datetime


class ProfileSession(BaseModel):
    model_config = ConfigDict(extra="forbid")

    profile: PlayerProfile
    token: str


class UserGameHistoryEntry(BaseModel):
    """A completed game owned by a player profile."""

    model_config = ConfigDict(extra="forbid")

    game_id: UUID
    player_id: UUID
    mode: GameMode
    opponent: str = Field(min_length=1, max_length=80)
    player_color: PlayerColor
    time_control: TimeControl
    skill_level: SkillLevel | None = None
    winner: PlayerColor | None = None
    termination_reason: GameTerminationReason
    total_plies: int = Field(ge=0)
    total_moves: int = Field(ge=0)
    started_at: datetime
    finished_at: datetime
    duration_seconds: float = Field(ge=0)
    final_fen: str = Field(min_length=1)


class UserGameHistorySummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_games: int = Field(ge=0)
    wins: int = Field(ge=0)
    losses: int = Field(ge=0)
    draws: int = Field(ge=0)
    average_moves: float = Field(ge=0)
    average_duration_seconds: float = Field(ge=0)


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    profile: PlayerProfile
    summary: UserGameHistorySummary
    games: list[UserGameHistoryEntry]
