from app.main import create_app
from fastapi.testclient import TestClient


def test_full_game_smoke_fools_mate_then_respects_finished_state() -> None:
    client = TestClient(create_app())
    game = client.post(
        "/games",
        json={"mode": "human_vs_human", "time_control": "5+0"},
    ).json()

    for move in ("f2f3", "e7e5", "g2g4", "d8h4"):
        response = client.post(f"/games/{game['id']}/moves", json={"uci": move})
        assert response.status_code == 200
        game = response.json()["game"]

    assert game["status"] == "checkmate"
    assert game["winner"] == "black"
    assert game["termination_reason"] == "checkmate"

    finished_game = client.get(f"/games/{game['id']}")
    rejected_move = client.post(f"/games/{game['id']}/moves", json={"uci": "a2a3"})

    assert finished_game.status_code == 200
    assert finished_game.json()["status"] == "checkmate"
    assert rejected_move.status_code == 409
