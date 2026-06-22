from uuid import uuid4

from app.models.game import SkillLevel
from app.models.simulation import SimulateGameRequest
from app.models.statistics import AgentKind
from app.services.db_service import DBService
from app.services.game_service import GameService


def test_simulation_saves_bot_vs_bot_statistics(tmp_path) -> None:
    db_service = DBService(f"sqlite:///{(tmp_path / 'simulations.db').as_posix()}")
    db_service.initialize()
    game_service = GameService(db_service)
    player_id = uuid4()

    game = game_service.simulate_game(
        SimulateGameRequest(
            white_agent=AgentKind.RANDOM,
            black_agent=AgentKind.RANDOM,
            white_skill_level=SkillLevel.EASY,
            black_skill_level=SkillLevel.EASY,
        ),
        player_id,
    )

    saved_games = db_service.list_bot_vs_bot_statistics(player_id)

    assert game.total_plies > 0
    assert game.opening != "Other"
    assert saved_games == [game]
