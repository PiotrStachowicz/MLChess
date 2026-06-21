import { useEffect, useState } from "react";

import { api } from "./api";
import { ChessBoard } from "./components/ChessBoard";
import { MoveList } from "./components/MoveList";
import type { Game, MoveHistoryEntry, PlayerColor } from "./types";

const pieceValues: Record<string, number> = {
  p: 1,
  n: 3,
  b: 3,
  r: 5,
  q: 9,
  k: 0,
};

function getMaterialDifference(fen: string): number {
  let difference = 0;

  for (const piece of fen.split(" ")[0] ?? "") {
    const value = pieceValues[piece.toLowerCase()];

    if (value !== undefined) {
      difference += piece === piece.toUpperCase() ? value : -value;
    }
  }

  return difference;
}

function getMaterialAdvantage(fen: string, playerColor: PlayerColor): string | null {
  const difference = getMaterialDifference(fen) * (playerColor === "white" ? 1 : -1);

  return difference === 0 ? null : `${difference > 0 ? "+" : "−"}${Math.abs(difference)} material`;
}

function PlusIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 5v14M5 12h14" />
    </svg>
  );
}

function FlagIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M6 21V4m0 1h11l-2.2 3.5L17 12H6" />
    </svg>
  );
}

export default function App() {
  const [game, setGame] = useState<Game | null>(null);
  const [moves, setMoves] = useState<MoveHistoryEntry[]>([]);
  const [viewedMove, setViewedMove] = useState<MoveHistoryEntry | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isBackendOnline, setIsBackendOnline] = useState<boolean | null>(null);
  const [message, setMessage] = useState("Choose an opponent to begin.");

  useEffect(() => {
    void api
      .getHealth()
      .then(() => setIsBackendOnline(true))
      .catch(() => setIsBackendOnline(false));
  }, []);

  async function createGame(mode: Game["mode"]): Promise<void> {
    setIsSubmitting(true);

    try {
      const newGame = await api.createGame(mode);
      setGame(newGame);
      setMoves([]);
      setViewedMove(null);
      setMessage(
        mode === "human_vs_random"
          ? "You play White. The random agent plays Black."
          : "New game ready. White moves first.",
      );
      setIsBackendOnline(true);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not create a game.");
      setIsBackendOnline(false);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function makeMove(uci: string): Promise<void> {
    if (!game) {
      return;
    }

    setIsSubmitting(true);

    if (game.mode === "human_vs_random") {
      setMessage("Random agent is thinking...");
    }

    try {
      const response = await api.makeMove(game.id, uci);
      setGame(response.game);
      setMoves((currentMoves) => [...currentMoves, ...response.moves]);
      setViewedMove(null);
      setMessage("");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not play that move.");
    } finally {
      setIsSubmitting(false);
    }
  }

  async function resignGame(): Promise<void> {
    if (!game || game.status !== "active") {
      return;
    }

    setIsSubmitting(true);

    try {
      const resigningColor = game.human_color ?? game.turn;
      const resignedGame = await api.resignGame(game.id, resigningColor);
      setGame(resignedGame);
      setViewedMove(null);
      setMessage((resigningColor === "white" ? "White" : "Black") + " resigned.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not resign this game.");
    } finally {
      setIsSubmitting(false);
    }
  }

  const displayedFen = viewedMove?.fen_after ?? game?.fen ?? "";
  const playerColor = game?.human_color ?? "white";
  const materialAdvantage = game ? getMaterialAdvantage(displayedFen, playerColor) : null;

  return (
    <main className="app">
      <header className="topbar">
        <a className="brand" href="/">
          ML<span>Chess</span>
        </a>
        <div className="backend-status" aria-live="polite">
          <span
            className={[
              "status-dot",
              isBackendOnline === true ? "status-online" : "",
              isBackendOnline === false ? "status-offline" : "",
            ]
              .filter(Boolean)
              .join(" ")}
          />
          {isBackendOnline === null
            ? "Checking API"
            : isBackendOnline
              ? "API connected"
              : "API unavailable"}
        </div>
      </header>

      <section className="hero">
        <p className="eyebrow">Full-stack chess playground</p>
        <h1>Play the game. Build the intelligence.</h1>
        <p>
          Play a local game together or face the project&apos;s first, gloriously
          unpredictable chess agent.
        </p>
      </section>

      {game ? (
        <section className="game-layout">
          <div className="board-column">
            <ChessBoard
              game={game}
              fen={viewedMove?.fen_after ?? game.fen}
              isSubmitting={isSubmitting}
              isReviewMode={viewedMove !== null}
              onMove={makeMove}
            />
            {viewedMove ? (
              <p className="board-hint">
                Viewing the position after <strong>{viewedMove.san}</strong>. Return to the live
                position to play.
              </p>
            ) : null}
          </div>

          <aside className="game-panel">
            <div className="game-panel-header">
              <div>
                <p className="eyebrow">
                  {game.mode === "human_vs_random" ? "Random agent" : "Local game"}
                </p>
                <div className="player-summary">
                  <h2>{game.mode === "human_vs_random" ? "You" : "White"}</h2>
                  {materialAdvantage && (
                    <span
                      className={[
                        "material-advantage",
                        materialAdvantage.startsWith("+") ? "material-ahead" : "material-behind",
                      ].join(" ")}
                    >
                      {materialAdvantage}
                    </span>
                  )}
                </div>
              </div>
            </div>

            {message && (
              <p className="notice" aria-live="polite">
                {message}
              </p>
            )}

            <section className="moves-section">
              <div className="section-heading">
                <h3>Move history</h3>
                {viewedMove ? (
                  <button className="text-button" onClick={() => setViewedMove(null)} type="button">
                    Live position
                  </button>
                ) : (
                  <span>{moves.length} plies</span>
                )}
              </div>
              <MoveList
                moves={moves}
                selectedPly={viewedMove?.ply ?? null}
                onSelectMove={setViewedMove}
              />
            </section>

            <div className="game-actions">
              <button
                className="icon-button"
                onClick={() => void createGame(game.mode)}
                type="button"
                aria-label="Start a new game"
                title="New game"
              >
                <PlusIcon />
              </button>
              <button
                className="icon-button icon-button-danger"
                disabled={game.status !== "active" || isSubmitting}
                onClick={() => void resignGame()}
                type="button"
                aria-label="Resign game"
                title="Resign game"
              >
                <FlagIcon />
              </button>
            </div>
          </aside>
        </section>
      ) : (
        <section className="start-card">
          <p className="eyebrow">Ready when you are</p>
          <h2>Choose your opponent</h2>
          <p>The backend creates the game and validates every move you play.</p>
          <div className="mode-actions">
            <button
              className="button button-primary"
              disabled={isSubmitting}
              onClick={() => void createGame("human_vs_human")}
            >
              Play together
            </button>
            <button
              className="button button-secondary"
              disabled={isSubmitting}
              onClick={() => void createGame("human_vs_random")}
            >
              Play random agent
            </button>
          </div>
          {message && (
            <p className="notice" aria-live="polite">
              {message}
            </p>
          )}
        </section>
      )}
    </main>
  );
}
