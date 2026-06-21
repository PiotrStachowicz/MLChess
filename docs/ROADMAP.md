# MLChess Roadmap

This roadmap is ordered around one simple idea: first build a complete chess application that feels good to use, then add a deliberately simple AI opponent, then grow the project into serious chess/deep-learning research.

## Vision

MLChess should become a full-stack chess playground where you can:

- play a correct chess game in the browser;
- connect the frontend to a clean backend game API;
- plug in different move-selection agents;
- start with a random-move dummy model;
- later study and implement stronger chess AI methods using deep learning, search, and game theory.

## Phase 0: Project foundation

Goal: make the repository easy to run, test, and extend before the real features grow.

### Backend foundation

- Choose and document the backend stack.
  - Recommended starting point: Python + FastAPI.
  - Use python-chess for legal move validation, board state, FEN, PGN, checkmate, stalemate, castling, promotion, and draw rules.
- Create a minimal API app in backend/.
- Add backend dependency management.
  - Example: requirements.txt, pyproject.toml, or similar.
- Add basic backend tests.
- Add local run instructions.

### Frontend foundation

- Choose and document the frontend stack.
  - Recommended starting point: React + TypeScript + Vite.
- Create the frontend app in frontend/.
- Add basic styling structure.
- Add local run instructions.

### Shared contracts

- Define shared chess/game concepts:
  - game id;
  - player color;
  - move format;
  - board state format;
  - game status;
  - error responses.
- Decide the primary move notation.
  - Recommended: UCI internally, optional SAN for display.

### Done when

- A developer can clone the repo and run backend and frontend locally.
- Backend has at least one health-check endpoint.
- Frontend can render a basic app shell.
- README links to setup and roadmap docs.

## Phase 1: Working chess game

Goal: build a correct human-vs-human chess game with frontend and backend working together.

### Backend game engine

- Create game sessions.
- Store board state for active games.
  - Start with in-memory storage.
  - Move to database only when needed.
- Validate legal moves using the chess engine/library.
- Return updated board state after every move.
- Detect game-ending states:
  - checkmate;
  - stalemate;
  - insufficient material;
  - threefold repetition;
  - fifty-move rule;
  - resignation, if implemented.
- Support pawn promotion.
- Expose API endpoints such as:
  - GET /health
  - POST /games
  - GET /games/{game_id}
  - POST /games/{game_id}/moves
  - POST /games/{game_id}/resign

### Frontend chessboard

- Render an interactive chessboard.
- Support drag-and-drop or click-to-move.
- Highlight:
  - selected square;
  - legal destination squares;
  - last move;
  - check.
- Show captured pieces.
- Show whose turn it is.
- Show game result and reason.
- Support board orientation for White and Black.
- Handle pawn promotion with a clear UI.
- Display friendly invalid-move messages.

### Frontend/backend integration

- Create a new game from the frontend.
- Send moves to the backend.
- Update the board from backend responses.
- Keep frontend state aligned with backend truth.
- Handle loading and error states.

### Testing

- Backend tests for:
  - legal moves;
  - illegal moves;
  - checkmate;
  - stalemate;
  - promotion;
  - castling;
  - en passant.
- Frontend tests for core board interactions.
- Manual test checklist for full games.

### Done when

- Two humans can play a complete legal chess game in the browser.
- The backend is the source of truth.
- The frontend feels smooth, clear, and hard to break.

## Phase 2: Polish the perfect app experience

Goal: make the chess app pleasant enough that future AI work has a strong interface to plug into.

### UX polish

- Improve board visuals, spacing, and responsiveness.
- Add move history.
- Show moves in SAN notation.
- Add undo/reset options if desired.
- Add game timers later, not before the basic game is excellent.
- Add keyboard/accessibility basics.
- Add mobile layout support.

### Game review basics

- Allow stepping through move history.
- Export PGN.
- Import FEN or PGN if useful.
- Show current FEN for debugging and study.

### Architecture polish

- Separate frontend concerns:
  - API client;
  - board component;
  - game state hooks/store;
  - UI components.
- Separate backend concerns:
  - routes;
  - game service;
  - chess logic wrapper;
  - models/schemas;
  - storage.

### Done when

- The app is not just functional; it feels like a proper chess product prototype.
- The codebase has obvious extension points for AI players and analysis tools.

## Phase 3: Dummy model that plays random legal moves

Goal: add the first computer opponent without pretending it is intelligent yet.

### Backend agent abstraction

- Create a common interface for move-selection agents.
  - Example: select_move(board_state) -> move.
- Add a RandomMoveAgent.
- The random agent must choose only legal moves.
- Make agent color configurable.
- Support human-vs-random games.

### API changes

- Add game mode when creating a game:
  - human vs human;
  - human vs random.
- If it is the AI turn, backend should generate and apply the random move.
- Return both the human move and AI reply when appropriate.

### Frontend changes

- Add game setup screen:
  - choose side;
  - choose opponent type.
- Show when the AI is thinking.
- Make random AI moves visible in move history.

### Evaluation basics

- Add tests that confirm:
  - random moves are legal;
  - random agent handles check;
  - random agent handles checkmate/stalemate gracefully.
- Add simple logging for AI move choices.

### Done when

- A human can play a complete game against a random legal-move bot.
- The AI system is pluggable enough to replace random moves with stronger algorithms later.

## Phase 4: Classical chess AI and game theory study

Goal: understand strong non-neural chess methods before deep learning, because deep chess learning makes more sense when search is already familiar.

### Topics to study

- Game trees.
- Minimax.
- Alpha-beta pruning.
- Evaluation functions.
- Move ordering.
- Quiescence search.
- Transposition tables.
- Opening books.
- Endgame tablebases.
- Monte Carlo Tree Search.

### Implementation milestones

- Build a material-count evaluation bot.
- Add minimax with shallow depth.
- Add alpha-beta pruning.
- Add simple move ordering.
- Compare:
  - random agent;
  - material agent;
  - minimax agent;
  - alpha-beta agent.

### Study outputs

- Keep notes in study/reports/.
- Keep experiments in study/experiments/.
- Track each algorithm with:
  - explanation;
  - implementation notes;
  - limitations;
  - test games;
  - next improvements.

### Done when

- You can explain why search matters in chess AI.
- The project contains at least one stronger-than-random classical bot.

## Phase 5: Chess deep learning foundations

Goal: prepare for model-based chess AI without jumping straight into a giant AlphaZero-style project.

### Topics to study

- Board representation for neural networks.
- Policy networks.
- Value networks.
- Supervised learning from games.
- Self-play.
- Reinforcement learning basics.
- Exploration vs exploitation.
- Loss functions for policy/value training.
- Dataset quality and bias.
- Evaluation methods for chess engines.

### Data milestones

- Learn PGN parsing.
- Create a dataset pipeline.
- Convert board positions into tensors.
- Create train/validation splits.
- Store experiment metadata.
- Build small reproducible training scripts.

### Model milestones

- Train a tiny supervised model to predict moves from positions.
- Evaluate top-k move prediction accuracy.
- Plug the model into the same agent interface used by the random bot.
- Compare model moves against legal moves.
- Add legal-move masking if needed.

### Done when

- A simple neural model can suggest legal chess moves.
- The training pipeline is reproducible.
- The model can be connected to the playable app.

## Phase 6: Search + deep learning

Goal: combine what was learned from game theory algorithms with learned models.

### Possible directions

- Neural evaluation function inside alpha-beta search.
- Policy model for move ordering.
- Value model for leaf evaluation.
- MCTS guided by policy/value networks.
- Self-play data generation.
- Elo-style bot comparison.

### Done when

- The project can compare multiple AI agents in repeatable matches.
- You have a clear path toward a serious chess-learning system.

## Recommended first implementation order

1. Backend health check.
2. Backend game creation.
3. Backend legal move endpoint.
4. Frontend app shell.
5. Frontend chessboard rendering.
6. Frontend move input.
7. Full human-vs-human game.
8. Game status and end conditions.
9. Frontend polish.
10. Random legal-move agent.
11. Human-vs-random mode.
12. Classical AI study and implementation.
13. Deep learning data pipeline.
14. First neural move model.

## Near-term task checklist

Use this as the first sprint.

- [ ] Pick backend stack and dependency manager.
- [ ] Pick frontend stack.
- [ ] Add backend health endpoint.
- [ ] Add backend tests.
- [ ] Add chess library dependency.
- [ ] Implement game creation.
- [ ] Implement legal move validation.
- [ ] Define API response schemas.
- [ ] Scaffold frontend app.
- [ ] Render chessboard.
- [ ] Connect frontend to backend.
- [ ] Play a legal move through the full stack.

## Notes

- Keep the backend as the source of truth for game rules.
- Do not train models before the app can play a correct game.
- Do not optimize AI before the agent interface exists.
- Keep every bot behind the same interface so random, minimax, neural, and future agents can all plug into the same app.
- Prefer small, testable milestones. Chess projects can become huge quickly; the trick is making each layer useful before climbing to the next.
