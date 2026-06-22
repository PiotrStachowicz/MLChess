import chess

from app.models.game import SkillLevel
from app.services.agents.evaluation import HeuristicSet, evaluate
from app.services.agents.opening_book import choose_book_move
from app.services.agents.search import (
    SearchBudget,
    SearchLimitReached,
    TranspositionBound,
    TranspositionEntry,
    UnlimitedSearchBudget,
    think_time_budget,
    transposition_key,
)

ALPHA_BETA_CONFIG: dict[SkillLevel, tuple[int, HeuristicSet, float]] = {
    SkillLevel.EASY: (3, HeuristicSet.MATERIAL, 0.3),
    SkillLevel.MEDIUM: (4, HeuristicSet.POSITIONAL, 0.9),
    SkillLevel.HARD: (5, HeuristicSet.FULL, 2.0),
}


class AlphaBetaAgent:
    def __init__(self, skill_level: SkillLevel = SkillLevel.MEDIUM) -> None:
        self.skill_level = skill_level
        self.depth, self.heuristics, self.skill_cap_seconds = ALPHA_BETA_CONFIG[skill_level]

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
            raise ValueError("The Alpha-Beta agent cannot move because the game is over.")

        root_color = board.turn
        self._table: dict[tuple[object, ...], TranspositionEntry] = {}
        self._budget = UnlimitedSearchBudget()
        best_move = self._root_search(board, 1, root_color, legal_moves[0])
        self._budget = SearchBudget(
            think_time_budget(time_left_seconds, increment_seconds, self.skill_cap_seconds)
        )
        for depth in range(2, self.depth + 1):
            try:
                best_move = self._root_search(board, depth, root_color, best_move)
            except SearchLimitReached:
                break
        return best_move

    def _root_search(
        self, board: chess.Board, depth: int, root_color: chess.Color, fallback: chess.Move
    ) -> chess.Move:
        best_move = fallback
        best_score = float("-inf")
        alpha = float("-inf")
        for move in board.legal_moves:
            self._budget.visit()
            board.push(move)
            try:
                score = self._search(board, depth - 1, root_color, alpha, float("inf"))
            finally:
                board.pop()
            if score > best_score:
                best_score, best_move = score, move
            alpha = max(alpha, best_score)
        return best_move

    def _search(
        self,
        board: chess.Board,
        depth: int,
        root_color: chess.Color,
        alpha: float,
        beta: float,
    ) -> int:
        self._budget.visit()
        if (
            depth == 0
            or board.is_checkmate()
            or board.is_stalemate()
            or board.is_insufficient_material()
        ):
            return evaluate(board, root_color, self.heuristics)

        key = transposition_key(board)
        alpha_original, beta_original = alpha, beta
        entry = self._table.get(key) if not board.is_repetition(2) else None
        if entry is not None and entry.depth >= depth:
            if entry.bound is TranspositionBound.EXACT:
                return entry.score
            if entry.bound is TranspositionBound.LOWER:
                alpha = max(alpha, entry.score)
            else:
                beta = min(beta, entry.score)
            if alpha >= beta:
                return entry.score

        if board.turn == root_color:
            best_score = float("-inf")

            for move in board.legal_moves:
                board.push(move)
                try:
                    score = self._search(board, depth - 1, root_color, alpha, beta)
                finally:
                    board.pop()
                best_score = max(best_score, score)
                alpha = max(alpha, best_score)

                if alpha >= beta:
                    break

        else:
            best_score = float("inf")

            for move in board.legal_moves:
                board.push(move)
                try:
                    score = self._search(board, depth - 1, root_color, alpha, beta)
                finally:
                    board.pop()
                best_score = min(best_score, score)
                beta = min(beta, best_score)

                if alpha >= beta:
                    break

        score = int(best_score)
        if not board.is_repetition(2):
            bound = (
                TranspositionBound.UPPER
                if score <= alpha_original
                else TranspositionBound.LOWER
                if score >= beta_original
                else TranspositionBound.EXACT
            )
            self._table[key] = TranspositionEntry(depth, score, bound)
        return score
