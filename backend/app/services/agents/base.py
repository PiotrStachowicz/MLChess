from typing import Protocol

import chess


class ChessAgent(Protocol):
    def select_move(
        self,
        board: chess.Board,
        time_left_seconds: float | None = None,
        increment_seconds: float = 0,
    ) -> chess.Move: ...
