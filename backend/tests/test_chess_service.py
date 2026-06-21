from app.services.chess_service import ChessService


def test_legal_moves_returns_the_opening_position_moves() -> None:
    chess_service = ChessService()

    legal_moves = chess_service.legal_moves()

    assert len(legal_moves) == 20
    assert "e2e4" in legal_moves
    assert "g1f3" in legal_moves
