import chess
from app.models.game import SkillLevel
from app.services.agents.alpha_beta_agent import AlphaBetaAgent
from app.services.agents.minimax_agent import MinimaxAgent


def test_minimax_agent_selects_a_legal_move_without_mutating_the_board() -> None:
    board = chess.Board()
    agent = MinimaxAgent()

    move = agent.select_move(board)

    assert move in board.legal_moves
    assert board.fen() == chess.STARTING_FEN


def test_search_agent_skill_configs_increase_depth() -> None:
    for agent_type in (MinimaxAgent, AlphaBetaAgent):
        easy = agent_type(SkillLevel.EASY)
        medium = agent_type(SkillLevel.MEDIUM)
        hard = agent_type(SkillLevel.HARD)

        expected_depths = (2, 3, 4) if agent_type is MinimaxAgent else (3, 4, 5)
        assert (easy.depth, medium.depth, hard.depth) == expected_depths


def test_alpha_beta_keeps_a_forced_mate_when_deeper_search_starts() -> None:
    board = chess.Board("6k1/5Q2/6K1/8/8/8/8/8 w - - 0 1")
    agent = AlphaBetaAgent(SkillLevel.HARD)

    move = agent.select_move(board, time_left_seconds=0.01)

    board.push(move)
    assert board.is_checkmate()


def test_alpha_beta_agent_selects_a_legal_move_without_mutating_the_board() -> None:
    board = chess.Board()
    agent = AlphaBetaAgent()

    move = agent.select_move(board)

    assert move in board.legal_moves
    assert board.fen() == chess.STARTING_FEN
