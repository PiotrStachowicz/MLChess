from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.main import create_app
from app.models.game import GameTerminationReason, PlayerColor, TimeControl
from app.models.statistics import AgentGameStatistics, AgentKind
from fastapi.testclient import TestClient


def test_statistics_api_returns_selected_agent_summary_for_date_range(tmp_path) -> None:
    app = create_app(f"sqlite:///{(tmp_path / 'statistics.db').as_posix()}")
    finished_at = datetime(2026, 6, 20, 15, 0, tzinfo=UTC)
    session = app.state.db_service.create_profile("StatsPlayer", "safe-password")
    app.state.db_service.save_agent_game_statistics(
        AgentGameStatistics(
            game_id=uuid4(),
            player_id=session.profile.id,
            agent=AgentKind.MINIMAX,
            time_control=TimeControl.BLITZ_3_0,
            human_color=PlayerColor.WHITE,
            winner=PlayerColor.WHITE,
            termination_reason=GameTerminationReason.CHECKMATE,
            total_plies=24,
            total_moves=12,
            outcome_ply=24,
            started_at=finished_at - timedelta(seconds=90),
            finished_at=finished_at,
            duration_seconds=90,
            final_fen="r1bqkbnr/pppp1ppp/2n5/4p3/6P1/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3",
            white_time_seconds=110,
            black_time_seconds=160,
        )
    )
    client = TestClient(app)

    response = client.get(
        "/statistics/agents/minimax?from_date=2026-06-14&to_date=2026-06-21",
        headers={"X-Profile-Token": session.token},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["summary"]["total_games"] == 1
    assert payload["summary"]["human_wins"] == 1
    assert payload["summary"]["average_moves"] == 12
    assert len(payload["games"]) == 1
