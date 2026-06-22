from app.main import create_app
from app.models.game import CreateGameRequest, GameMode, PlayerColor
from fastapi.testclient import TestClient


def test_profile_api_creates_and_logs_in_a_player(tmp_path) -> None:
    app = create_app(f"sqlite:///{(tmp_path / 'profiles.db').as_posix()}")
    client = TestClient(app)

    create_response = client.post(
        "/profiles",
        json={"display_name": "CavePlayer", "password": "safe-password"},
    )
    login_response = client.post(
        "/profiles/login",
        json={"display_name": "CavePlayer", "password": "safe-password"},
    )

    assert create_response.status_code == 201
    assert create_response.json()["profile"]["display_name"] == "CavePlayer"
    assert create_response.json()["token"]
    assert login_response.status_code == 200
    assert login_response.json()["profile"]["id"] == create_response.json()["profile"]["id"]


def test_profile_api_rejects_duplicate_names_and_bad_passwords(tmp_path) -> None:
    app = create_app(f"sqlite:///{(tmp_path / 'profiles.db').as_posix()}")
    client = TestClient(app)
    credentials = {"display_name": "CavePlayer", "password": "safe-password"}

    client.post("/profiles", json=credentials)
    duplicate_response = client.post("/profiles", json=credentials)
    failed_login_response = client.post(
        "/profiles/login",
        json={"display_name": "CavePlayer", "password": "wrong-password"},
    )

    assert duplicate_response.status_code == 409
    assert failed_login_response.status_code == 401


def test_profile_api_returns_the_players_saved_match_history(tmp_path) -> None:
    app = create_app(f"sqlite:///{(tmp_path / 'profiles.db').as_posix()}")
    client = TestClient(app)
    session = app.state.db_service.create_profile("HistoryPlayer", "safe-password")
    game = app.state.game_service.create_game(
        CreateGameRequest(mode=GameMode.HUMAN_VS_RANDOM),
        player_id=session.profile.id,
    )
    app.state.game_service.resign_game(game.id, PlayerColor.WHITE)

    response = client.get("/profiles/me", headers={"X-Profile-Token": session.token})

    assert response.status_code == 200
    payload = response.json()
    assert payload["profile"]["display_name"] == "HistoryPlayer"
    assert payload["summary"]["total_games"] == 1
    assert payload["summary"]["wins"] == 0
    assert payload["summary"]["losses"] == 1
    assert payload["summary"]["draws"] == 0
    assert payload["summary"]["average_moves"] == 0
    assert payload["games"][0]["opponent"] == "Random agent"
