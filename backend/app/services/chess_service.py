import chess


class InvalidMoveError(ValueError):
    pass


class ChessService:
    def __init__(self, start_fen: str = chess.STARTING_FEN, chess960: bool = False):
        self.board = chess.Board(fen=start_fen, chess960=chess960)

    @property
    def fen(self) -> str:
        return self.board.fen()

    @property
    def turn_is_white(self) -> bool:
        return self.board.turn == chess.WHITE

    @property
    def ply(self) -> int:
        return len(self.board.move_stack)

    def play_uci_move(self, uci: str) -> tuple[bool, str, str]:
        try:
            move = chess.Move.from_uci(uci)
        except ValueError as error:
            raise InvalidMoveError(f"Invalid UCI move: {uci}") from error

        if move not in self.board.legal_moves:
            raise InvalidMoveError(f"Illegal move: {uci}")

        played_by_white = self.turn_is_white
        san = self.board.san(move)
        self.board.push(move)

        return played_by_white, san, self.fen

    def legal_moves(self) -> list[str]:
        return [move.uci() for move in self.board.legal_moves]

    def outcome(self) -> chess.Outcome | None:
        return self.board.outcome(claim_draw=False)

    @property
    def is_in_check(self) -> bool:
        return self.board.is_check()
