from app.main import create_app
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
