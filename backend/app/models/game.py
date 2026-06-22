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
    HUMAN_VS_MINIMAX = "human_vs_minimax"
    HUMAN_VS_ALPHA_BETA = "human_vs_alpha_beta"


class TimeControl(StrEnum):
    BULLET_1_0 = "1+0"
    BLITZ_3_0 = "3+0"
    BLITZ_3_2 = "3+2"
    RAPID_5_0 = "5+0"
    RAPID_10_0 = "10+0"
    RAPID_15_10 = "15+10"


class SkillLevel(StrEnum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


TIME_CONTROL_SECONDS: dict[TimeControl, tuple[int, int]] = {
    TimeControl.BULLET_1_0: (60, 0),
    TimeControl.BLITZ_3_0: (180, 0),
    TimeControl.BLITZ_3_2: (180, 2),
    TimeControl.RAPID_5_0: (300, 0),
    TimeControl.RAPID_10_0: (600, 0),
    TimeControl.RAPID_15_10: (900, 10),
}


class GameStatus(StrEnum):
    ACTIVE = "active"
    CHECKMATE = "checkmate"
    STALEMATE = "stalemate"
    DRAW = "draw"
    RESIGNED = "resigned"
    TIME_FORFEIT = "time_forfeit"


class GameTerminationReason(StrEnum):
    CHECKMATE = "checkmate"
    STALEMATE = "stalemate"
    INSUFFICIENT_MATERIAL = "insufficient_material"
    THREEFOLD_REPETITION = "threefold_repetition"
    FIVEFOLD_REPETITION = "fivefold_repetition"
    FIFTY_MOVE_RULE = "fifty_move_rule"
    SEVENTYFIVE_MOVE_RULE = "seventyfive_move_rule"
    RESIGNATION = "resignation"
    TIME_FORFEIT = "time_forfeit"
    MOVE_LIMIT = "move_limit"


class CreateGameRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: GameMode = GameMode.HUMAN_VS_HUMAN
    chess960: bool = False
    time_control: TimeControl = TimeControl.BLITZ_3_0
    skill_level: SkillLevel = SkillLevel.MEDIUM


class ResignGameRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    color: PlayerColor


class GameResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    mode: GameMode
    human_color: PlayerColor | None = None
    chess960: bool
    time_control: TimeControl
    skill_level: SkillLevel | None = None
    white_time_seconds: float = Field(ge=0)
    black_time_seconds: float = Field(ge=0)
    fen: str = Field(description="Current board position in FEN.")
    turn: PlayerColor
    is_in_check: bool = False
    status: GameStatus
    winner: PlayerColor | None = None
    termination_reason: GameTerminationReason | None = None
    created_at: datetime
    updated_at: datetime
    clock_started_at: datetime | None = None
    is_online_multiplayer: bool = False
    is_waiting_for_opponent: bool = False
    viewer_color: PlayerColor | None = None
    white_player_name: str | None = None
    black_player_name: str | None = None
    invite_code: str | None = None
