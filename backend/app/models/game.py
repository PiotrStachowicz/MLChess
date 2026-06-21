from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PlayerColor(StrEnum):
    WHITE = "white"
    BLACK = "black"


class GameMode(StrEnum):
    HUMAN_VS_HUMAN = "human_vs_human"
    HUMAN_VS_RANDOM = "human_vs_random"


class GameStatus(StrEnum):
    ACTIVE = "active"
    CHECKMATE = "checkmate"
    STALEMATE = "stalemate"
    DRAW = "draw"
    RESIGNED = "resigned"


class GameTerminationReason(StrEnum):
    CHECKMATE = "checkmate"
    STALEMATE = "stalemate"
    INSUFFICIENT_MATERIAL = "insufficient_material"
    THREEFOLD_REPETITION = "threefold_repetition"
    FIVEFOLD_REPETITION = "fivefold_repetition"
    FIFTY_MOVE_RULE = "fifty_move_rule"
    SEVENTYFIVE_MOVE_RULE = "seventyfive_move_rule"
    RESIGNATION = "resignation"


class CreateGameRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: GameMode = GameMode.HUMAN_VS_HUMAN
    chess960: bool = False


class ResignGameRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    color: PlayerColor


class GameResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    mode: GameMode
    human_color: PlayerColor | None = None
    chess960: bool
    fen: str = Field(description="Current board position in FEN.")
    turn: PlayerColor
    status: GameStatus
    winner: PlayerColor | None = None
    termination_reason: GameTerminationReason | None = None
    created_at: datetime
    updated_at: datetime
