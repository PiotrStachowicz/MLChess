import pytest
from app.services.chess_service import ChessService, InvalidMoveError


def test_legal_moves_returns_the_opening_position_moves() -> None:
    chess_service = ChessService()

    legal_moves = chess_service.legal_moves()

    assert len(legal_moves) == 20
    assert "e2e4" in legal_moves
    assert "g1f3" in legal_moves


def test_play_uci_move_rejects_illegal_moves() -> None:
    chess_service = ChessService()

    with pytest.raises(InvalidMoveError, match="Illegal move"):
        chess_service.play_uci_move("e2e5")


def test_play_uci_move_supports_castling() -> None:
    chess_service = ChessService(start_fen="r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")

    _, san, fen = chess_service.play_uci_move("e1g1")

    assert san == "O-O"
    assert fen.split(" ")[0] == "r3k2r/8/8/8/8/8/8/R4RK1"


def test_play_uci_move_supports_promotion() -> None:
    chess_service = ChessService(start_fen="7k/P7/8/8/8/8/8/K7 w - - 0 1")

    _, san, fen = chess_service.play_uci_move("a7a8q")

    assert san == "a8=Q+"
    assert fen.split(" ")[0] == "Q6k/8/8/8/8/8/8/K7"
