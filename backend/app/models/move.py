import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.game import GameResponse, PlayerColor

UCI_MOVE_PATTERN = re.compile(r"^[a-h][1-8][a-h][1-8][qrbn]?$")


class MoveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    uci: str = Field(
        min_length=4,
        max_length=5,
        description="Move in UCI notation, for example e2e4 or e7e8q.",
        examples=["e2e4"],
    )

    @field_validator("uci")
    @classmethod
    def validate_uci(cls, value: str) -> str:
        normalized_value = value.lower()

        if not UCI_MOVE_PATTERN.fullmatch(normalized_value):
            raise ValueError("Move must use UCI notation, for example e2e4 or e7e8q.")

        return normalized_value


class MoveHistoryEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ply: int = Field(ge=1, description="Half-move number, starting at 1.")
    color: PlayerColor
    uci: str
    san: str
    fen_after: str
    timestamp: datetime


class MoveResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    moves: list[MoveHistoryEntry]
    game: GameResponse


class LegalMovesResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    moves: list[str] = Field(description="Legal moves for the current position in UCI notation.")
