# Backend

API and model-serving layer.

The backend should be the source of truth for chess rules, game state, legal moves, AI move selection, and later model inference.

## Folder responsibilities

### `app/`

Main backend application package.

Put production backend code here. This should eventually contain the FastAPI app, API routes, chess services, app configuration, and data models.

Recommended first files:

- `app/main.py` - creates the FastAPI app.
- `app/api/routes/health.py` - health-check endpoint.
- `app/api/routes/games.py` - chess game endpoints.
- `app/services/game_service.py` - game creation, move handling, and status updates.
- `app/services/chess_service.py` - wrapper around `python-chess`.

### `app/api/`

HTTP/API layer.

This folder should only handle web concerns:

- route definitions;
- request parsing;
- response formatting;
- HTTP status codes;
- dependency injection;
- API errors.

Example endpoints that belong here:

- `GET /health`
- `POST /games`
- `GET /games/{game_id}`
- `POST /games/{game_id}/moves`
- `POST /games/{game_id}/resign`

Avoid putting chess rules directly in this folder. Routes should call services instead.

### `app/core/`

Application-wide infrastructure and configuration.

Use this for code that supports the whole backend:

- settings/configuration;
- environment variables;
- logging setup;
- app constants;
- shared exceptions;
- temporary in-memory state while the project is small.

Current file:

- `state.py` - good place for temporary in-memory game storage at the beginning.

Later, if storage grows, move persistence logic into a dedicated `storage/` or `repositories/` folder.

### `app/models/`

Python data models used by the backend.

For this project, start with Pydantic models for API requests and responses:

- create game request;
- game response;
- move request;
- move response;
- board state response;
- game status;
- player color;
- opponent type.

Important distinction:

- `backend/app/models/` is for backend data shapes.
- `study/models/` is for trained machine-learning model artifacts.

Do not store trained neural network files in `backend/app/models/`.

### `app/services/`

Business logic layer.

This is where most real backend behavior should live:

- creating games;
- validating moves;
- applying moves;
- detecting checkmate/stalemate/draws;
- generating random bot moves;
- choosing AI agents;
- converting board state to API-friendly output.

Recommended service files over time:

- `game_service.py` - coordinates full game flow.
- `chess_service.py` - uses `python-chess` for legal move logic.
- `agent_service.py` - picks and runs AI agents.
- `agents/random_agent.py` - random legal-move bot.
- `agents/minimax_agent.py` - future classical AI bot.
- `agents/model_agent.py` - future ML model-backed bot.

Routes should stay thin; services should hold the logic.

### `tests/`

Backend test suite.

Tests should mirror the backend behavior:

- API tests for endpoints;
- service tests for chess/game logic;
- agent tests for random/model move selection.

Good first test files:

- `tests/test_health.py`
- `tests/test_games_api.py`
- `tests/test_chess_service.py`
- `tests/test_random_agent.py`

Important chess cases to test:

- legal moves;
- illegal moves;
- check;
- checkmate;
- stalemate;
- castling;
- en passant;
- pawn promotion;
- random agent only returns legal moves.

## Recommended near-term backend structure

```text
backend/
  app/
    main.py
    api/
      routes/
        health.py
        games.py
    core/
      config.py
      state.py
    models/
      game.py
      move.py
    services/
      chess_service.py
      game_service.py
      agents/
        random_agent.py
  tests/
    test_health.py
    test_games_api.py
    test_chess_service.py
    test_random_agent.py
```

## Rule of thumb

- `api/` answers: how does the outside world talk to us?
- `services/` answers: what should the app do?
- `models/` answers: what shape does the data have?
- `core/` answers: what does the whole app need to run?
- `tests/` answers: how do we know it still works?
