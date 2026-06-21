import os
from pathlib import Path

BACKEND_DIRECTORY = Path(__file__).resolve().parents[2]
DEFAULT_DATABASE_URL = f"sqlite:///{(BACKEND_DIRECTORY / 'data' / 'mlchess.db').as_posix()}"
DATABASE_URL = os.getenv("MLCHESS_DATABASE_URL", DEFAULT_DATABASE_URL)
