from dataclasses import dataclass
from enum import StrEnum
from time import monotonic

import chess

from app.services.agents.evaluation import PIECE_VALUES


class TranspositionBound(StrEnum):
    EXACT = "exact"
    LOWER = "lower"
    UPPER = "upper"


@dataclass(frozen=True)
class TranspositionEntry:
    depth: int
    score: int
    bound: TranspositionBound


def transposition_key(board: chess.Board) -> tuple[object, ...]:
    """Key all rule-relevant position state except repetition history.

    Repetition-prone nodes are deliberately not cached by callers, because
    identical piece placement can have different repetition rights.
    """
    return (*board._transposition_key(), board.halfmove_clock)


class SearchLimitReached(Exception):
    pass


def think_time_budget(
    time_left_seconds: float | None,
    increment_seconds: float,
    skill_cap_seconds: float,
) -> float:
    """Allocate a safe, adaptive slice of the remaining chess clock."""
    if time_left_seconds is None:
        return skill_cap_seconds

    reserve = max(0.2, min(2.0, time_left_seconds * 0.1))
    usable_time = max(0.03, time_left_seconds - reserve)
    planned_time = usable_time / 35 + increment_seconds * 0.5
    return min(skill_cap_seconds, max(0.03, planned_time))


class SearchBudget:
    def __init__(self, seconds: float) -> None:
        self.deadline = monotonic() + seconds

    def visit(self) -> None:
        if monotonic() >= self.deadline:
            raise SearchLimitReached


class UnlimitedSearchBudget:
    def visit(self) -> None:
        return


def ordered_moves(board: chess.Board) -> list[chess.Move]:
    def score(move: chess.Move) -> int:
        captured = board.piece_at(move.to_square)
        mover = board.piece_at(move.from_square)
        capture_score = 0 if captured is None else 10_000 + PIECE_VALUES[captured.piece_type]
        mover_cost = 0 if mover is None else PIECE_VALUES[mover.piece_type]
        promotion_score = 8_000 if move.promotion else 0
        return capture_score + promotion_score - mover_cost

    return sorted(board.legal_moves, key=score, reverse=True)
