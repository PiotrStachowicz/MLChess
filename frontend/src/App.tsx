import { useEffect, useRef, useState } from "react";

import { api } from "./api";
import { ChessBoard } from "./components/ChessBoard";
import { GameClocks } from "./components/GameClocks";
import { MoveList } from "./components/MoveList";
import { ProfilePage } from "./components/ProfilePage";
import { SimulationPanel } from "./components/SimulationPanel";
import { UserProfilePage } from "./components/UserProfilePage";
import type {
  Game,
  MoveHistoryEntry,
  PlayerColor,
  ProfileSession,
  SkillLevel,
  TimeControl,
} from "./types";

const timeControls: { value: TimeControl; category: string }[] = [
  { value: "1+0", category: "Bullet" },
  { value: "3+0", category: "Blitz" },
  { value: "3+2", category: "Blitz" },
  { value: "5+0", category: "Rapid" },
  { value: "10+0", category: "Rapid" },
  { value: "15+10", category: "Rapid" },
];

const skillLevels: { value: SkillLevel; label: string; detail: string }[] = [
  { value: "easy", label: "Easy", detail: "Depth 2–3, basic material" },
  { value: "medium", label: "Medium", detail: "Depth 3–4, positional play" },
  { value: "hard", label: "Hard", detail: "Depth 4–5, full evaluation" },
];

const computerOpponentNames: Partial<Record<Game["mode"], string>> = {
  human_vs_random: "Random agent",
  human_vs_minimax: "MinMax",
  human_vs_alpha_beta: "Alpha-Beta",
};

const profileStorageKey = "mlchess-profile-session";

function loadProfileSession(): ProfileSession | null {
  try {
    const storedSession = window.localStorage.getItem(profileStorageKey);
    return storedSession ? (JSON.parse(storedSession) as ProfileSession) : null;
  } catch {
    return null;
  }
}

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

function isComputerGame(mode: Game["mode"]): boolean {
  return mode !== "human_vs_human";
}

function formatTermination(reason: Game["termination_reason"]): string {
  const labels: Partial<Record<NonNullable<Game["termination_reason"]>, string>> = {
    checkmate: "checkmate",
    stalemate: "stalemate",
    insufficient_material: "insufficient material",
    threefold_repetition: "threefold repetition",
    fivefold_repetition: "fivefold repetition",
    fifty_move_rule: "the fifty-move rule",
    seventyfive_move_rule: "the seventy-five-move rule",
    resignation: "resignation",
    time_forfeit: "time forfeit",
  };

  return reason ? (labels[reason] ?? reason) : "game end";
}

function getGameResult(game: Game): { title: string; detail: string; tone: "win" | "loss" | "draw" } | null {
  if (game.status === "active") {
    return null;
  }

  if (game.winner === null) {
    return { title: "Draw", detail: `The game ended by ${formatTermination(game.termination_reason)}.`, tone: "draw" };
  }

  if (game.human_color === null) {
    if (game.is_online_multiplayer && game.viewer_color) {
      const won = game.winner === game.viewer_color;
      return {
        title: won ? "Victory" : "Defeat",
        detail: won
          ? `You won by ${formatTermination(game.termination_reason)}.`
          : `Your opponent won by ${formatTermination(game.termination_reason)}.`,
        tone: won ? "win" : "loss",
      };
    }
    const winner = game.winner === "white" ? "White" : "Black";
    return { title: `${winner} wins`, detail: `The game ended by ${formatTermination(game.termination_reason)}.`, tone: "win" };
  }

  const won = game.winner === game.human_color;
  return {
    title: won ? "Victory" : "Defeat",
    detail: won ? `You won by ${formatTermination(game.termination_reason)}.` : `The agent won by ${formatTermination(game.termination_reason)}.`,
    tone: won ? "win" : "loss",
  };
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

function UndoIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M9 8 5 12l4 4M5 12h8a5 5 0 1 1-5 5" />
    </svg>
  );
}

function RedoIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="m15 8 4 4-4 4M19 12h-8a5 5 0 1 0 5 5" />
    </svg>
  );
}

function ClockIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="12" cy="12" r="8" />
      <path d="M12 7v5l3 2" />
    </svg>
  );
}

export default function App() {
  const [profileSession, setProfileSession] = useState<ProfileSession | null>(loadProfileSession);
  const [game, setGame] = useState<Game | null>(null);
  const [moves, setMoves] = useState<MoveHistoryEntry[]>([]);
  const [viewedMove, setViewedMove] = useState<MoveHistoryEntry | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isBackendOnline, setIsBackendOnline] = useState<boolean | null>(null);
  const [message, setMessage] = useState("Choose an opponent to begin.");
  const [timeControl, setTimeControl] = useState<TimeControl>("3+0");
  const [skillLevel, setSkillLevel] = useState<SkillLevel>("medium");
  const [isAgentPickerOpen, setIsAgentPickerOpen] = useState(false);
  const [activeView, setActiveView] = useState<"play" | "simulations" | "user">("play");
  const [queuedPremove, setQueuedPremove] = useState<string | null>(null);
  const queuedPremoveRef = useRef<string | null>(null);

  useEffect(() => {
    void api
      .getHealth()
      .then(() => setIsBackendOnline(true))
      .catch(() => setIsBackendOnline(false));
  }, []);

  useEffect(() => {
    api.setProfileToken(profileSession?.token ?? null);
  }, [profileSession]);

  useEffect(() => {
    const inviteCode = new URLSearchParams(window.location.search).get("invite");
    if (!profileSession || !inviteCode) {
      return;
    }

    let isCurrent = true;
    setIsSubmitting(true);
    setMessage("Joining game…");

    void api
      .joinOnlineGame(inviteCode)
      .then((joinedGame) => {
        if (!isCurrent) {
          return;
        }
        setGame(joinedGame);
        setMoves([]);
        setViewedMove(null);
        setActiveView("play");
        setMessage(`Joined ${joinedGame.white_player_name}'s game. You play Black.`);
        window.history.replaceState({}, "", window.location.pathname);
      })
      .catch((error: unknown) => {
        if (isCurrent) {
          setMessage(error instanceof Error ? error.message : "Could not join this game.");
        }
      })
      .finally(() => {
        if (isCurrent) {
          setIsSubmitting(false);
        }
      });

    return () => {
      isCurrent = false;
    };
  }, [profileSession]);

  useEffect(() => {
    if (!game?.is_online_multiplayer || activeView !== "play") {
      return;
    }

    let isCurrent = true;
    const socket = api.openOnlineGameEvents(
      game.id,
      (event) => {
        if (isCurrent) {
          setGame(event.game);
          setMoves(event.moves);
          setIsBackendOnline(true);
        }
      },
      () => {
        if (isCurrent) {
          setIsBackendOnline(false);
        }
      },
    );

    return () => {
      isCurrent = false;
      socket.close();
    };
  }, [activeView, game?.id, game?.is_online_multiplayer]);

  function handleAuthenticated(session: ProfileSession): void {
    window.localStorage.setItem(profileStorageKey, JSON.stringify(session));
    setProfileSession(session);
  }

  function logout(): void {
    window.localStorage.removeItem(profileStorageKey);
    api.setProfileToken(null);
    setProfileSession(null);
    setGame(null);
    setMoves([]);
    setViewedMove(null);
    setQueuedPremove(null);
    queuedPremoveRef.current = null;
    setActiveView("play");
    setMessage("Choose an opponent to begin.");
  }

  function navigateTo(view: "play" | "simulations" | "user"): void {
    setActiveView(view);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function createGame(
    mode: Game["mode"],
    selectedTimeControl: TimeControl,
    selectedSkillLevel: SkillLevel,
  ): Promise<void> {
    setIsSubmitting(true);

    try {
      const newGame = await api.createGame(mode, selectedTimeControl, selectedSkillLevel);
      setGame(newGame);
      setMoves([]);
      setViewedMove(null);
      setQueuedPremove(null);
      queuedPremoveRef.current = null;
      setIsAgentPickerOpen(false);
      setActiveView("play");
      setMessage(
        isComputerGame(mode)
          ? `You play White. ${computerOpponentNames[mode]} plays Black.`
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
      let premoveWasRejected = false;
      const response = await api.makeMove(game.id, uci);
      setGame(response.game);
      setMoves((currentMoves) => [...currentMoves, ...response.moves]);
      setViewedMove(null);

      if (
        isComputerGame(response.game.mode) &&
        response.game.status === "active" &&
        response.game.turn !== response.game.human_color
      ) {
        setMessage(`${computerOpponentNames[response.game.mode]} is thinking...`);
        await new Promise<void>((resolve) => window.setTimeout(resolve, 250));
        const agentResponse = await api.makeAgentMove(response.game.id);
        setGame(agentResponse.game);
        setMoves((currentMoves) => [...currentMoves, ...agentResponse.moves]);

        const premove = queuedPremoveRef.current;
        queuedPremoveRef.current = null;
        setQueuedPremove(null);

        if (
          premove &&
          agentResponse.game.status === "active" &&
          agentResponse.game.turn === agentResponse.game.human_color
        ) {
          try {
            const premoveResponse = await api.makeMove(agentResponse.game.id, premove);
            setGame(premoveResponse.game);
            setMoves((currentMoves) => [...currentMoves, ...premoveResponse.moves]);

            if (
              premoveResponse.game.status === "active" &&
              premoveResponse.game.turn !== premoveResponse.game.human_color
            ) {
              setMessage(`${computerOpponentNames[premoveResponse.game.mode]} is thinking...`);
              const nextAgentResponse = await api.makeAgentMove(premoveResponse.game.id);
              setGame(nextAgentResponse.game);
              setMoves((currentMoves) => [...currentMoves, ...nextAgentResponse.moves]);
            }
          } catch {
            premoveWasRejected = true;
            setMessage("Your premove could not be played after the agent's move.");
          }
        }
      }

      if (!premoveWasRejected) {
        setMessage("");
      }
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
      const resigningColor = game.viewer_color ?? game.human_color ?? game.turn;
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

  async function createOnlineGame(selectedTimeControl = timeControl): Promise<void> {
    setIsSubmitting(true);

    try {
      const newGame = await api.createOnlineGame(selectedTimeControl);
      setGame(newGame);
      setMoves([]);
      setViewedMove(null);
      setQueuedPremove(null);
      queuedPremoveRef.current = null;
      setActiveView("play");
      setMessage("Invite ready. Share the game link; your opponent will play Black.");
      setIsBackendOnline(true);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not create an online game.");
      setIsBackendOnline(false);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function copyInviteLink(): Promise<void> {
    if (!game?.invite_code) {
      return;
    }

    const inviteLink = `${window.location.origin}${window.location.pathname}?invite=${encodeURIComponent(game.invite_code)}`;
    try {
      await navigator.clipboard.writeText(inviteLink);
      setMessage("Invite link copied. Waiting for your opponent.");
    } catch {
      setMessage(`Share this link: ${inviteLink}`);
    }
  }

  function playAgain(): void {
    if (!game) {
      return;
    }
    if (game.is_online_multiplayer) {
      void createOnlineGame(game.time_control);
      return;
    }
    void createGame(game.mode, game.time_control, game.skill_level ?? skillLevel);
  }

  function queuePremove(uci: string): void {
    queuedPremoveRef.current = uci;
    setQueuedPremove(uci);
    setMessage("Premove queued.");
  }

  function cancelPremove(): void {
    queuedPremoveRef.current = null;
    setQueuedPremove(null);
    setMessage("");
  }

  const displayedFen = viewedMove?.fen_after ?? game?.fen ?? "";
  const playerColor = game?.viewer_color ?? game?.human_color ?? "white";
  const inviteLink = game?.invite_code
    ? `${window.location.origin}${window.location.pathname}?invite=${encodeURIComponent(game.invite_code)}`
    : null;
  const materialAdvantage = game ? getMaterialAdvantage(displayedFen, playerColor) : null;
  const gameResult = game ? getGameResult(game) : null;
  const previousMoveIndex = viewedMove
    ? moves.findIndex((move) => move.ply === viewedMove.ply) - 1
    : moves.length - 2;
  const nextMoveIndex = viewedMove
    ? moves.findIndex((move) => move.ply === viewedMove.ply) + 1
    : -1;
  const displayedMoveIndex = viewedMove
    ? moves.findIndex((move) => move.ply === viewedMove.ply)
    : moves.length - 1;
  const lastEnemyMove = game && (isComputerGame(game.mode) || game.is_online_multiplayer)
    ? [...moves.slice(0, displayedMoveIndex + 1)].reverse().find((move) => move.color !== playerColor)
    : null;

  function viewPreviousMove(): void {
    if (previousMoveIndex >= 0) {
      setViewedMove(moves[previousMoveIndex] ?? null);
    }
  }

  function viewNextMove(): void {
    if (nextMoveIndex >= 0 && nextMoveIndex < moves.length) {
      setViewedMove(moves[nextMoveIndex] ?? null);
    } else if (viewedMove) {
      setViewedMove(null);
    }
  }

  if (!profileSession) {
    return <ProfilePage onAuthenticated={handleAuthenticated} />;
  }

  return (
    <main className={game ? "app app-playing" : "app"}>
      <header className="topbar">
        <a className="brand" href="/">
          ML<span>Chess</span>
        </a>
        <div className="topbar-actions">
          <nav className="topbar-nav" aria-label="Main navigation">
            <button
              className={`topbar-button ${activeView === "play" ? "topbar-button-active" : ""}`}
              onClick={() => navigateTo("play")}
              type="button"
              aria-current={activeView === "play" ? "page" : undefined}
            >
              Play
            </button>
            <button
              className={`topbar-button ${activeView === "simulations" ? "topbar-button-active" : ""}`}
              onClick={() => navigateTo("simulations")}
              type="button"
              aria-current={activeView === "simulations" ? "page" : undefined}
            >
              Simulation lab
            </button>
          </nav>
          <button
            className={`profile-name profile-link ${activeView === "user" ? "profile-link-active" : ""}`}
            onClick={() => navigateTo("user")}
            type="button"
            aria-current={activeView === "user" ? "page" : undefined}
          >
            {profileSession.profile.display_name}
          </button>
          <button className="topbar-button topbar-logout" onClick={logout} type="button">
            Log out
          </button>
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
        </div>
      </header>

      {activeView === "play" && !game && (
        <section className="hero">
          <h1>Play the game. Build the intelligence.</h1>
          <p>
            Invite another player with a game link or face the project&apos;s first, gloriously
            unpredictable chess agent.
          </p>
        </section>
      )}

      {activeView === "user" ? (
        <UserProfilePage />
      ) : activeView === "simulations" ? (
        <SimulationPanel />
      ) : game ? (
        <section className="game-layout">
          <div className="board-column">
            <GameClocks game={game} />
            <ChessBoard
              game={game}
              fen={viewedMove?.fen_after ?? game.fen}
              isSubmitting={isSubmitting}
              isReviewMode={viewedMove !== null}
              lastEnemyMoveUci={lastEnemyMove?.uci ?? null}
              onMove={makeMove}
              canQueuePremove={
                isComputerGame(game.mode) &&
                game.status === "active" &&
                game.human_color !== null &&
                game.turn !== game.human_color &&
                isSubmitting
              }
              canMakeMove={
                !game.is_online_multiplayer ||
                (!game.is_waiting_for_opponent && game.viewer_color === game.turn)
              }
              onPremove={queuePremove}
              onCancelPremove={cancelPremove}
              queuedPremove={queuedPremove}
            />
            {gameResult && (
              <section className={`game-result game-result-${gameResult.tone}`} aria-live="assertive" role="status">
                <p className="eyebrow">Game complete</p>
                <h2>{gameResult.title}</h2>
                <p>{gameResult.detail}</p>
                <button
                  className="button button-primary"
                  onClick={playAgain}
                  type="button"
                >
                  Play again
                </button>
              </section>
            )}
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
                  {game.is_online_multiplayer
                    ? "Online match"
                    : computerOpponentNames[game.mode] ?? "Local game"}
                </p>
                <div className="player-summary">
                  <h2>{isComputerGame(game.mode) ? "You" : game.is_online_multiplayer ? `You (${game.viewer_color})` : "White"}</h2>
                  <span className="time-control-badge">{game.time_control}</span>
                  {game.skill_level && (
                    <span className="skill-level-badge">{game.skill_level}</span>
                  )}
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

            {game.is_online_multiplayer && game.is_waiting_for_opponent && game.invite_code && (
              <section className="online-invite" aria-label="Game invitation">
                <p className="eyebrow">Waiting for Black</p>
                <p>Share your dedicated game link with the other player.</p>
                <input aria-label="Dedicated game link" readOnly value={inviteLink ?? ""} />
                <button className="button button-secondary" onClick={() => void copyInviteLink()} type="button">
                  Copy invite link
                </button>
              </section>
            )}

            {game.is_online_multiplayer && (
              <section className="online-players" aria-label="Online players">
                <p><span>White</span><strong>{game.white_player_name ?? "Waiting for White"}</strong></p>
                <p><span>Black</span><strong>{game.black_player_name ?? "Waiting for opponent"}</strong></p>
              </section>
            )}

            <section className="moves-section">
              <div className="section-heading">
                <h3>Move history</h3>
                {viewedMove ? (
                  <button className="text-button" onClick={() => setViewedMove(null)} type="button">
                    Live position
                  </button>
                ) : (
                  <span>{moves.length === 1 ? "1 move" : `${moves.length} moves`}</span>
                )}
              </div>
              <MoveList
                moves={moves}
                selectedPly={viewedMove?.ply ?? null}
                onSelectMove={setViewedMove}
              />
            </section>

            <div className="game-actions">
              <div className="history-nav">
                <button className="icon-button" disabled={previousMoveIndex < 0} onClick={viewPreviousMove} type="button" aria-label="View previous move" title="View previous move"><UndoIcon /></button>
                <button className="icon-button" disabled={viewedMove === null} onClick={viewNextMove} type="button" aria-label="View next move" title="View next move"><RedoIcon /></button>
              </div>
              <button
                className="icon-button"
                onClick={playAgain}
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
          <div className="time-control-picker">
            <div className="time-control-heading">
              <ClockIcon />
              <span>Time control</span>
            </div>
            <div className="time-control-options" role="group" aria-label="Time control">
              {timeControls.map((control) => (
                <button
                  aria-pressed={timeControl === control.value}
                  className={timeControl === control.value ? "selected-time-control" : ""}
                  key={control.value}
                  onClick={() => setTimeControl(control.value)}
                  type="button"
                >
                  <strong>{control.value}</strong>
                  <span>{control.category}</span>
                </button>
              ))}
            </div>
          </div>
          <div className="skill-level-picker">
            <div className="time-control-heading">
              <span>Agent skill</span>
            </div>
            <div className="skill-level-options" role="group" aria-label="Agent skill level">
              {skillLevels.map((level) => (
                <button
                  aria-pressed={skillLevel === level.value}
                  className={skillLevel === level.value ? "selected-skill-level" : ""}
                  key={level.value}
                  onClick={() => setSkillLevel(level.value)}
                  type="button"
                >
                  <strong>{level.label}</strong>
                  <span>{level.detail}</span>
                </button>
              ))}
            </div>
          </div>
          <div className="mode-actions">
            <button
              className="button button-primary"
              disabled={isSubmitting}
              onClick={() => void createOnlineGame()}
            >
              Play together
            </button>
            <div className="agent-picker">
              <button
                aria-expanded={isAgentPickerOpen}
                className="button button-secondary"
                disabled={isSubmitting}
                onClick={() => setIsAgentPickerOpen((isOpen) => !isOpen)}
                type="button"
              >
                Play an agent
              </button>
              {isAgentPickerOpen && (
                <div className="agent-menu" role="menu">
                  <button
                    onClick={() => void createGame("human_vs_random", timeControl, skillLevel)}
                    role="menuitem"
                    type="button"
                  >
                    Random agent
                  </button>
                  <button
                    onClick={() => void createGame("human_vs_minimax", timeControl, skillLevel)}
                    role="menuitem"
                    type="button"
                  >
                    MinMax
                  </button>
                  <button
                    onClick={() => void createGame("human_vs_alpha_beta", timeControl, skillLevel)}
                    role="menuitem"
                    type="button"
                  >
                    Alpha-Beta
                  </button>
                </div>
              )}
            </div>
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
