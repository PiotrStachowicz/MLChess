import chess

from app.models.game import SkillLevel
from app.services.agents.evaluation import HeuristicSet, evaluate
from app.services.agents.opening_book import choose_book_move

ALPHA_BETA_CONFIG: dict[SkillLevel, tuple[int, HeuristicSet]] = {
    SkillLevel.EASY: (3, HeuristicSet.MATERIAL),
    SkillLevel.MEDIUM: (4, HeuristicSet.POSITIONAL),
    SkillLevel.HARD: (5, HeuristicSet.FULL),
}


class AlphaBetaAgent:
    def __init__(self, skill_level: SkillLevel = SkillLevel.MEDIUM) -> None:
        self.skill_level = skill_level
        self.depth, self.heuristics = ALPHA_BETA_CONFIG[skill_level]

    def select_move(self, board: chess.Board) -> chess.Move:
        book_move = choose_book_move(board)
        if book_move is not None:
            return book_move

        legal_moves = list(board.legal_moves)

        if not legal_moves:
            raise ValueError("The Alpha-Beta agent cannot move because the game is over.")

        root_color = board.turn
        best_move = legal_moves[0]
        best_score = float("-inf")
        alpha = float("-inf")
        beta = float("inf")

        for move in legal_moves:
            board.push(move)
            score = self._search(board, self.depth - 1, root_color, alpha, beta)
            board.pop()

            if score > best_score:
                best_score = score
                best_move = move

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
        if depth == 0 or board.is_game_over(claim_draw=True):
            return evaluate(board, root_color, self.heuristics)

        if board.turn == root_color:
            best_score = float("-inf")

            for move in board.legal_moves:
                board.push(move)
                score = self._search(board, depth - 1, root_color, alpha, beta)
                best_score = max(best_score, score)
                board.pop()
                alpha = max(alpha, best_score)

                if alpha >= beta:
                    break

            return int(best_score)

        best_score = float("inf")

        for move in board.legal_moves:
            board.push(move)
            best_score = min(best_score, self._search(board, depth - 1, root_color, alpha, beta))
            board.pop()
            beta = min(beta, best_score)

            if alpha >= beta:
                break

        return int(best_score)
