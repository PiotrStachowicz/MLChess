from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from app.models.game import GameTerminationReason, PlayerColor, TimeControl
from app.models.statistics import AgentGameStatistics, AgentKind
from pydantic import ValidationError


def test_agent_game_statistics_captures_completed_agent_game() -> None:
    started_at = datetime(2026, 6, 21, 12, 0, tzinfo=UTC)
    finished_at = started_at + timedelta(seconds=95)

    statistics = AgentGameStatistics(
        game_id=uuid4(),
        player_id=uuid4(),
        agent=AgentKind.ALPHA_BETA,
        time_control=TimeControl.BLITZ_3_2,
        human_color=PlayerColor.WHITE,
        winner=PlayerColor.BLACK,
        termination_reason=GameTerminationReason.CHECKMATE,
        total_plies=38,
        total_moves=19,
        outcome_ply=38,
        started_at=started_at,
        finished_at=finished_at,
        duration_seconds=95,
        final_fen="r1bqkbnr/pppp1ppp/2n5/4p3/6P1/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3",
        white_time_seconds=122.5,
        black_time_seconds=171.2,
    )

    assert statistics.agent is AgentKind.ALPHA_BETA
    assert statistics.outcome_ply == 38


def test_agent_game_statistics_requires_a_winner_ply_for_decisive_games() -> None:
    with pytest.raises(ValidationError, match="outcome_ply is required"):
        AgentGameStatistics(
            game_id=uuid4(),
            player_id=uuid4(),
            agent=AgentKind.MINIMAX,
            time_control=TimeControl.BLITZ_3_0,
            human_color=PlayerColor.WHITE,
            winner=PlayerColor.BLACK,
            termination_reason=GameTerminationReason.RESIGNATION,
            total_plies=12,
            total_moves=6,
            started_at=datetime.now(UTC),
            finished_at=datetime.now(UTC),
            duration_seconds=0,
            final_fen="8/8/8/8/8/8/8/K6k w - - 0 1",
            white_time_seconds=120,
            black_time_seconds=180,
        )
