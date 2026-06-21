from app.main import create_app
from fastapi.testclient import TestClient


def test_game_api_creates_a_timed_game_and_lists_legal_moves() -> None:
    client = TestClient(create_app())

    create_response = client.post(
        "/games",
        json={"mode": "human_vs_human", "time_control": "3+2"},
    )

    assert create_response.status_code == 201
    game = create_response.json()
    assert game["time_control"] == "3+2"
    assert game["white_time_seconds"] == 180
    assert game["black_time_seconds"] == 180

    legal_response = client.get(f"/games/{game['id']}/legal-moves")

    assert legal_response.status_code == 200
    assert len(legal_response.json()["moves"]) == 20
    assert "e2e4" in legal_response.json()["moves"]


def test_game_api_plays_moves_and_rejects_illegal_ones() -> None:
    client = TestClient(create_app())
    game = client.post("/games", json={"mode": "human_vs_human"}).json()

    illegal_response = client.post(f"/games/{game['id']}/moves", json={"uci": "e2e5"})
    move_response = client.post(f"/games/{game['id']}/moves", json={"uci": "e2e4"})

    assert illegal_response.status_code == 422
    assert move_response.status_code == 200
    payload = move_response.json()
    assert payload["moves"][0]["san"] == "e4"
    assert payload["game"]["turn"] == "black"


def test_game_api_plays_the_selected_computer_agent_turn() -> None:
    client = TestClient(create_app())

    for mode in ("human_vs_random", "human_vs_minimax", "human_vs_alpha_beta"):
        game = client.post("/games", json={"mode": mode}).json()
        response = client.post(f"/games/{game['id']}/moves", json={"uci": "e2e4"})

        assert response.status_code == 200
        assert len(response.json()["moves"]) == 1
        assert response.json()["game"]["turn"] == "black"

        agent_response = client.post(f"/games/{game['id']}/agent-move")

        assert agent_response.status_code == 200
        assert len(agent_response.json()["moves"]) == 1
        assert agent_response.json()["game"]["turn"] == "white"


def test_game_api_sets_the_selected_agent_skill_level() -> None:
    client = TestClient(create_app())

    response = client.post(
        "/games",
        json={"mode": "human_vs_alpha_beta", "skill_level": "hard"},
    )

    assert response.status_code == 201
    assert response.json()["skill_level"] == "hard"
