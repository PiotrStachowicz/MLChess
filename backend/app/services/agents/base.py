from typing import Protocol

import chess


class ChessAgent(Protocol):
    def select_move(self, board: chess.Board) -> chess.Move: ...
