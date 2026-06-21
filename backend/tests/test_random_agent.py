import random

import chess
import pytest
from app.services.agents.random_agent import RandomAgent


def test_random_agent_selects_a_legal_move() -> None:
    agent = RandomAgent()
    board = chess.Board()

    random.seed(7)
    move = agent.select_move(board)

    assert move in board.legal_moves


def test_random_agent_rejects_finished_games() -> None:
    agent = RandomAgent()
    board = chess.Board("7k/5Q2/7K/8/8/8/8/8 b - - 0 1")

    with pytest.raises(ValueError, match="cannot move"):
        agent.select_move(board)
