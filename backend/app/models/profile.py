from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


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
