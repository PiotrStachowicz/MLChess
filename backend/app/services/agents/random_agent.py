import random

import chess

from app.models.game import SkillLevel
from app.services.agents.evaluation import HeuristicSet, evaluate
from app.services.agents.opening_book import choose_book_move

RANDOM_HEURISTICS: dict[SkillLevel, HeuristicSet | None] = {
    SkillLevel.EASY: None,
    SkillLevel.MEDIUM: HeuristicSet.MATERIAL,
    SkillLevel.HARD: HeuristicSet.FULL,
}


class RandomAgent:
    def __init__(self, skill_level: SkillLevel = SkillLevel.MEDIUM) -> None:
        self.skill_level = skill_level
        self.depth = 0
        self.heuristics = RANDOM_HEURISTICS[skill_level]

    def select_move(
        self,
        board: chess.Board,
        time_left_seconds: float | None = None,
        increment_seconds: float = 0,
    ) -> chess.Move:
        book_move = choose_book_move(board)
        if book_move is not None:
            return book_move

        legal_moves = list(board.legal_moves)

        if not legal_moves:
            raise ValueError("The random agent cannot move because the game is over.")

        if self.heuristics is None:
            return random.choice(legal_moves)

        scored_moves: list[tuple[int, chess.Move]] = []
        for move in legal_moves:
            board.push(move)
            scored_moves.append((evaluate(board, board.turn, self.heuristics), move))
            board.pop()

        best_score = min(score for score, _ in scored_moves)
        best_moves = [move for score, move in scored_moves if score == best_score]
        return random.choice(best_moves)
