from app.main import create_app
from fastapi.testclient import TestClient


def auth_header(token: str) -> dict[str, str]:
    return {"X-Profile-Token": token}


def test_online_game_invite_protects_turns_and_saves_both_player_records(tmp_path) -> None:
    app = create_app(f"sqlite:///{(tmp_path / 'online-games.db').as_posix()}")
    client = TestClient(app)
    white = app.state.db_service.create_profile("WhitePlayer", "safe-password")
    black = app.state.db_service.create_profile("BlackPlayer", "safe-password")
    outsider = app.state.db_service.create_profile("OutsidePlayer", "safe-password")

    create_response = client.post(
        "/games/multiplayer",
        json={"mode": "human_vs_human", "time_control": "3+2"},
        headers=auth_header(white.token),
    )

    assert create_response.status_code == 201
    created_game = create_response.json()
    assert created_game["is_online_multiplayer"] is True
    assert created_game["is_waiting_for_opponent"] is True
    assert created_game["viewer_color"] == "white"
    assert created_game["invite_code"]

    waiting_move = client.post(
        f"/games/{created_game['id']}/moves",
        json={"uci": "e2e4"},
        headers=auth_header(white.token),
    )
    assert waiting_move.status_code == 409

    own_invite = client.post(
        f"/games/invitations/{created_game['invite_code']}/join",
        headers=auth_header(white.token),
    )
    assert own_invite.status_code == 409

    join_response = client.post(
        f"/games/invitations/{created_game['invite_code']}/join",
        headers=auth_header(black.token),
    )
    assert join_response.status_code == 200
    joined_game = join_response.json()
    assert joined_game["viewer_color"] == "black"
    assert joined_game["white_player_name"] == "WhitePlayer"
    assert joined_game["black_player_name"] == "BlackPlayer"
    assert joined_game["is_waiting_for_opponent"] is False

    repeat_join = client.post(
        f"/games/invitations/{created_game['invite_code']}/join",
        headers=auth_header(black.token),
    )
    assert repeat_join.status_code == 200
    assert repeat_join.json()["viewer_color"] == "black"

    white_game = client.get(
        f"/games/{created_game['id']}",
        headers=auth_header(white.token),
    )
    assert white_game.status_code == 200
    assert white_game.json()["black_player_name"] == "BlackPlayer"

    legal_moves = client.get(
        f"/games/{created_game['id']}/legal-moves",
        headers=auth_header(white.token),
    )
    assert legal_moves.status_code == 200
    assert "e2e4" in legal_moves.json()["moves"]

    forbidden_game = client.get(
        f"/games/{created_game['id']}",
        headers=auth_header(outsider.token),
    )
    assert forbidden_game.status_code == 403

    white_move = client.post(
        f"/games/{created_game['id']}/moves",
        json={"uci": "e2e4"},
        headers=auth_header(white.token),
    )
    assert white_move.status_code == 200

    wrong_turn = client.post(
        f"/games/{created_game['id']}/moves",
        json={"uci": "e7e5"},
        headers=auth_header(white.token),
    )
    assert wrong_turn.status_code == 409

    black_move = client.post(
        f"/games/{created_game['id']}/moves",
        json={"uci": "e7e5"},
        headers=auth_header(black.token),
    )
    assert black_move.status_code == 200

    resign_response = client.post(
        f"/games/{created_game['id']}/resign",
        json={"color": "white"},
        headers=auth_header(white.token),
    )
    assert resign_response.status_code == 200

    saved_statistics = app.state.db_service.get_human_vs_human_statistics(created_game["id"])
    assert saved_statistics is not None
    assert saved_statistics.white_player_id == white.profile.id
    assert saved_statistics.black_player_id == black.profile.id
    assert saved_statistics.winner.value == "black"
    assert saved_statistics.total_moves == 1

    white_history = app.state.db_service.list_user_game_history(white.profile.id)
    black_history = app.state.db_service.list_user_game_history(black.profile.id)
    assert white_history[0].opponent == "BlackPlayer"
    assert white_history[0].player_color.value == "white"
    assert black_history[0].opponent == "WhitePlayer"
    assert black_history[0].player_color.value == "black"


def test_online_game_websocket_pushes_the_new_position_to_both_players(tmp_path) -> None:
    app = create_app(f"sqlite:///{(tmp_path / 'online-events.db').as_posix()}")
    client = TestClient(app)
    white = app.state.db_service.create_profile("SocketWhite", "safe-password")
    black = app.state.db_service.create_profile("SocketBlack", "safe-password")
    game = client.post(
        "/games/multiplayer",
        json={"mode": "human_vs_human"},
        headers=auth_header(white.token),
    ).json()
    client.post(
        f"/games/invitations/{game['invite_code']}/join",
        headers=auth_header(black.token),
    )

    white_events_url = f"/games/{game['id']}/events?token={white.token}"
    black_events_url = f"/games/{game['id']}/events?token={black.token}"
    with (
        client.websocket_connect(white_events_url) as white_socket,
        client.websocket_connect(black_events_url) as black_socket,
    ):
        assert white_socket.receive_json()["game"]["viewer_color"] == "white"
        assert black_socket.receive_json()["game"]["viewer_color"] == "black"

        move_response = client.post(
            f"/games/{game['id']}/moves",
            json={"uci": "e2e4"},
            headers=auth_header(white.token),
        )
        assert move_response.status_code == 200

        white_event = white_socket.receive_json()
        black_event = black_socket.receive_json()
        assert white_event["game"]["fen"] == black_event["game"]["fen"]
        assert white_event["game"]["turn"] == "black"
        assert black_event["moves"][-1]["uci"] == "e2e4"
