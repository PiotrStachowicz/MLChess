# MLChess

Project for experimenting with machine learning models for chess.

## Project areas

- `frontend/` - user interface for playing games, viewing analysis, and exploring model results.
- `backend/` - API, chess engine integration, model serving, and game/session logic.
- `study/` - notebooks, datasets, experiments, trained models, and research reports.
- `shared/` - reusable chess-related code or schemas shared across app layers.
- `docs/` - project notes, architecture decisions, and setup documentation.
- `scripts/` - utility scripts for setup, data processing, training, or maintenance.

## Planning

- [Project roadmap](docs/ROADMAP.md)

## Python tooling

From WSL:

```bash
source .venv/bin/activate
pip install -r requirements.txt
ruff check .
ruff format .
pytest
mypy backend shared scripts
```
