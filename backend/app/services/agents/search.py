from time import monotonic

import chess

from app.services.agents.evaluation import PIECE_VALUES


class SearchLimitReached(Exception):
    pass


def ordered_moves(board: chess.Board) -> list[chess.Move]:
    def score(move: chess.Move) -> int:
        captured = board.piece_at(move.to_square)
        mover = board.piece_at(move.from_square)
        capture_score = 0 if captured is None else 10_000 + PIECE_VALUES[captured.piece_type]
        mover_cost = 0 if mover is None else PIECE_VALUES[mover.piece_type]
        promotion_score = 8_000 if move.promotion else 0
        return capture_score + promotion_score - mover_cost

    return sorted(board.legal_moves, key=score, reverse=True)


class SearchBudget:
    def __init__(self, seconds: float, max_nodes: int) -> None:
        self.deadline = monotonic() + seconds
        self.max_nodes = max_nodes
        self.nodes = 0

    def visit(self) -> None:
        self.nodes += 1
        if self.nodes > self.max_nodes or monotonic() >= self.deadline:
            raise SearchLimitReached
