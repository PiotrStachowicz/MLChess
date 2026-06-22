import chess
from app.services.agents.opening_book import choose_book_move, get_opening_name


def test_opening_book_selects_a_legal_first_move() -> None:
    board = chess.Board()

    move = choose_book_move(board)

    assert move in board.legal_moves
    assert move.uci() in {"e2e4", "d2d4", "c2c4"}


def test_opening_book_replies_to_kings_pawn_with_a_mainline_defence() -> None:
    board = chess.Board()
    board.push_uci("e2e4")

    move = choose_book_move(board)

    assert move in board.legal_moves
    assert move.uci() in {"e7e5", "c7c5", "c7c6", "e7e6"}


def test_opening_book_returns_none_after_an_unbooked_move() -> None:
    board = chess.Board()
    board.push_uci("a2a3")

    assert choose_book_move(board) is None


def test_opening_book_names_a_completed_mainline() -> None:
    moves = ["e2e4", "c7c5", "g1f3", "d7d6", "d2d4", "c5d4"]

    assert get_opening_name(moves) == "Sicilian Defence"
