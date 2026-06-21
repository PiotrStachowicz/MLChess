import random

import chess


class RandomAgent:
    def select_move(self, board: chess.Board) -> chess.Move:
        legal_moves = list(board.legal_moves)

        if not legal_moves:
            raise ValueError("The random agent cannot move because the game is over.")

        return random.choice(legal_moves)
