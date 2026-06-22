from uuid import uuid4

from app.models.game import CreateGameRequest, GameMode, PlayerColor, TimeControl
from app.models.move import MoveRequest
from app.services.db_service import DBService
from app.services.game_service import GameService


def test_game_uses_selected_time_control_and_adds_increment() -> None:
    game_service = GameService()
    game = game_service.create_game(
        CreateGameRequest(
            mode=GameMode.HUMAN_VS_HUMAN,
            time_control=TimeControl.BLITZ_3_2,
        )
    )

    response = game_service.make_move(game.id, MoveRequest(uci="e2e4"))

    assert game.time_control is TimeControl.BLITZ_3_2
    assert game.white_time_seconds == 180
    assert game.black_time_seconds == 180
    assert response.game.white_time_seconds > 181


def test_finished_agent_games_are_saved_to_the_database(tmp_path) -> None:
    db_service = DBService(f"sqlite:///{(tmp_path / 'statistics.db').as_posix()}")
    db_service.initialize()
    game_service = GameService(db_service)
    player_id = uuid4()
    game = game_service.create_game(CreateGameRequest(mode=GameMode.HUMAN_VS_RANDOM), player_id)

    game_service.make_move(game.id, MoveRequest(uci="e2e4"))
    game_service.make_agent_move(game.id)
    game_service.resign_game(game.id, PlayerColor.WHITE)

    statistics = db_service.get_agent_game_statistics(game.id)
    assert statistics is not None
    assert statistics.player_id == player_id
    assert statistics.agent.value == "random"
    assert statistics.opening in {
        "Italian Game",
        "Ruy Lopez",
        "Sicilian Defence",
        "Caro-Kann Defence",
        "French Defence",
    }
    assert statistics.total_plies == 2

    history = db_service.list_user_game_history(player_id)
    assert len(history) == 1
    assert history[0].game_id == game.id
    assert history[0].opponent == "Random agent"
    assert history[0].player_color is PlayerColor.WHITE
