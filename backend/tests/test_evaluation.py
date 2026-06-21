import chess
from app.services.agents.evaluation import evaluate


def test_evaluation_is_equal_in_the_starting_position() -> None:
    board = chess.Board()

    assert evaluate(board, chess.WHITE) == 0
    assert evaluate(board, chess.BLACK) == 0


def test_evaluation_rewards_extra_material_and_flips_for_perspective() -> None:
    board = chess.Board("4k3/8/8/8/8/8/4P3/4K3 w - - 0 1")

    assert evaluate(board, chess.WHITE) > 100
    assert evaluate(board, chess.BLACK) == -evaluate(board, chess.WHITE)


def test_evaluation_is_symmetric_for_mirrored_positions() -> None:
    board = chess.Board("r1bqk2r/pp3ppp/2n1pn2/2bp4/2BP4/2N1PN2/PP3PPP/R1BQK2R w KQkq - 0 7")
    mirrored_board = board.mirror()

    assert evaluate(board, chess.WHITE) == -evaluate(mirrored_board, chess.WHITE)


def test_passed_pawn_scores_more_than_blocked_pawn() -> None:
    passed_pawn = chess.Board("4k3/7p/4P3/8/8/8/8/4K3 w - - 0 1")
    blocked_pawn = chess.Board("4k3/4p2p/4P3/8/8/8/8/4K3 w - - 0 1")

    assert evaluate(passed_pawn, chess.WHITE) > evaluate(blocked_pawn, chess.WHITE)
