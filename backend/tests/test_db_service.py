from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from app.models.game import GameTerminationReason, PlayerColor, TimeControl
from app.models.statistics import AgentGameStatistics, AgentKind
from app.services.db_service import DBService


def make_statistics(agent: AgentKind = AgentKind.MINIMAX) -> AgentGameStatistics:
    started_at = datetime(2026, 6, 21, 12, 0, tzinfo=UTC)

    return AgentGameStatistics(
        game_id=uuid4(),
        player_id=uuid4(),
        agent=agent,
        time_control=TimeControl.BLITZ_3_0,
        human_color=PlayerColor.WHITE,
        winner=PlayerColor.BLACK,
        termination_reason=GameTerminationReason.CHECKMATE,
        total_plies=32,
        total_moves=16,
        outcome_ply=32,
        started_at=started_at,
        finished_at=started_at + timedelta(seconds=88),
        duration_seconds=88,
        final_fen="r1bqkbnr/pppp1ppp/2n5/4p3/6P1/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3",
        white_time_seconds=92,
        black_time_seconds=153,
    )


def test_db_service_saves_gets_and_lists_statistics(tmp_path) -> None:
    database_url = f"sqlite:///{(tmp_path / 'statistics.db').as_posix()}"
    db_service = DBService(database_url)
    db_service.initialize()
    statistics = make_statistics()

    db_service.save_agent_game_statistics(statistics)

    assert db_service.get_agent_game_statistics(statistics.game_id) == statistics
    assert db_service.list_agent_game_statistics(agent=AgentKind.MINIMAX) == [statistics]
    assert db_service.list_agent_game_statistics(agent=AgentKind.RANDOM) == []


def test_db_service_rejects_invalid_database_urls() -> None:
    with pytest.raises(ValueError, match="sqlite"):
        DBService("postgresql://localhost/mlchess")
