import chess

from app.models.game import SkillLevel
from app.services.agents.evaluation import HeuristicSet, evaluate
from app.services.agents.opening_book import choose_book_move
from app.services.agents.search import SearchBudget, SearchLimitReached, ordered_moves

MINIMAX_CONFIG: dict[SkillLevel, tuple[int, HeuristicSet, float, int]] = {
    SkillLevel.EASY: (2, HeuristicSet.MATERIAL, 0.5, 20_000),
    SkillLevel.MEDIUM: (3, HeuristicSet.POSITIONAL, 1.5, 80_000),
    SkillLevel.HARD: (4, HeuristicSet.FULL, 4.0, 250_000),
}


class MinimaxAgent:
    def __init__(self, skill_level: SkillLevel = SkillLevel.MEDIUM) -> None:
        self.skill_level = skill_level
        self.depth, self.heuristics, self.seconds, self.max_nodes = MINIMAX_CONFIG[skill_level]

    def select_move(self, board: chess.Board) -> chess.Move:
        book_move = choose_book_move(board)
        if book_move is not None:
            return book_move

        legal_moves = list(board.legal_moves)

        if not legal_moves:
            raise ValueError("The Minimax agent cannot move because the game is over.")

        root_color = board.turn
        best_move = legal_moves[0]
        self._budget = SearchBudget(self.seconds, self.max_nodes)
        self._table: dict[tuple[object, ...], tuple[int, int]] = {}
        for depth in range(1, self.depth + 1):
            try:
                best_move = self._root_search(board, depth, root_color, best_move)
            except SearchLimitReached:
                break
        return best_move

    def _root_search(
        self, board: chess.Board, depth: int, root_color: chess.Color, fallback: chess.Move
    ) -> chess.Move:
        best_move, best_score = fallback, float("-inf")
        for move in ordered_moves(board):
            self._budget.visit()
            board.push(move)
            try:
                score = self._search(board, depth - 1, root_color)
            finally:
                board.pop()
            if score > best_score:
                best_score, best_move = score, move
        return best_move

    def _search(self, board: chess.Board, depth: int, root_color: chess.Color) -> int:
        self._budget.visit()
        if (
            depth == 0
            or board.is_checkmate()
            or board.is_stalemate()
            or board.is_insufficient_material()
        ):
            return evaluate(board, root_color, self.heuristics)

        key = board._transposition_key()
        cached = self._table.get(key)
        if cached is not None and cached[0] >= depth:
            return cached[1]

        if board.turn == root_color:
            best_score = float("-inf")

            for move in ordered_moves(board):
                board.push(move)
                try:
                    score = self._search(board, depth - 1, root_color)
                finally:
                    board.pop()
                best_score = max(best_score, score)

            self._table[key] = (depth, int(best_score))
            return int(best_score)

        best_score = float("inf")

        for move in ordered_moves(board):
            board.push(move)
            try:
                score = self._search(board, depth - 1, root_color)
            finally:
                board.pop()
            best_score = min(best_score, score)

        self._table[key] = (depth, int(best_score))
        return int(best_score)
