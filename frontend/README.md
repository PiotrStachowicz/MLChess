# Frontend

React user interface for MLChess.

## Run locally

```powershell
pnpm install
pnpm dev
```

The frontend expects the backend API at `http://127.0.0.1:8000`. To override it, create
a `.env` file in this folder:

```text
VITE_API_URL=http://127.0.0.1:8000
```

## Current features

- responsive chessboard rendered from backend FEN;
- click-to-move interaction;
- human-vs-human game creation;
- legal-move feedback from the backend;
- SAN move history for the current session;
- promotion choice;
- resignation and new-game controls;
- human-vs-random games, with automatic legal-move replies;
- backend health indicator.
