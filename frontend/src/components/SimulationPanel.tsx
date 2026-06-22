import { useEffect, useState } from "react";

import { api } from "../api";
import { SimulationBoard } from "./SimulationBoard";
import type {
  AgentKind,
  BotVsBotGameStatistics,
  BotVsBotStatisticsResponse,
  MoveHistoryEntry,
  SkillLevel,
  TimeControl,
} from "../types";

const agents: { value: AgentKind; label: string }[] = [
  { value: "random", label: "Random" },
  { value: "minimax", label: "MinMax" },
  { value: "alpha_beta", label: "Alpha-Beta" },
];

const levels: SkillLevel[] = ["easy", "medium", "hard"];
const timeControls: TimeControl[] = ["1+0", "3+0", "3+2", "5+0", "10+0", "15+10"];

function formatResult(game: BotVsBotGameStatistics): string {
  if (game.winner === "white") {
    return "White wins";
  }
  if (game.winner === "black") {
    return "Black wins";
  }
  return "Draw";
}

function formatDuration(seconds: number): string {
  return seconds < 60
    ? `${seconds.toFixed(1)}s`
    : `${Math.floor(seconds / 60)}m ${Math.round(seconds % 60)}s`;
}

function formatTermination(reason: string): string {
  return reason.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function mostCommonValue(values: string[]): string {
  const counts = new Map<string, number>();

  for (const value of values) {
    counts.set(value, (counts.get(value) ?? 0) + 1);
  }

  return [...counts.entries()].sort(([, first], [, second]) => second - first)[0]?.[0] ?? "—";
}

export function SimulationPanel() {
  const [whiteAgent, setWhiteAgent] = useState<AgentKind>("random");
  const [blackAgent, setBlackAgent] = useState<AgentKind>("alpha_beta");
  const [whiteLevel, setWhiteLevel] = useState<SkillLevel>("easy");
  const [blackLevel, setBlackLevel] = useState<SkillLevel>("easy");
  const [timeControl, setTimeControl] = useState<TimeControl>("3+0");
  const [statistics, setStatistics] = useState<BotVsBotStatisticsResponse | null>(null);
  const [latestGame, setLatestGame] = useState<BotVsBotGameStatistics | null>(null);
  const [liveMoves, setLiveMoves] = useState<MoveHistoryEntry[]>([]);
  const [liveFen, setLiveFen] = useState("");
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function loadStatistics(): Promise<void> {
    const response = await api.getSimulationStatistics();
    setStatistics(response);
  }

  useEffect(() => {
    void loadStatistics().catch((requestError: unknown) => {
      setError(requestError instanceof Error ? requestError.message : "Could not load simulation records.");
    });
  }, []);

  async function runSimulation(): Promise<void> {
    setIsRunning(true);
    setError(null);

    try {
      const simulation = await api.simulateGame({
        white_agent: whiteAgent,
        black_agent: blackAgent,
        white_skill_level: whiteLevel,
        black_skill_level: blackLevel,
        time_control: timeControl,
      });
      setLiveMoves([]);
      setLiveFen(simulation.fen);
      let current = simulation;
      while (current.status === "active") {
        const response = await api.playSimulationMove(current.game_id);
        setLiveMoves((moves) => [...moves, response.move]);
        setLiveFen(response.simulation.fen);
        current = response.simulation;
        if (response.statistics) {
          setLatestGame(response.statistics);
          await loadStatistics();
        } else {
          await new Promise<void>((resolve) => window.setTimeout(resolve, 280));
        }
      }
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Simulation failed.");
    } finally {
      setIsRunning(false);
    }
  }

  const matchupGames = statistics?.games.filter(
    (game) =>
      game.white_agent === whiteAgent &&
      game.black_agent === blackAgent &&
      game.white_skill_level === whiteLevel &&
      game.black_skill_level === blackLevel &&
      game.time_control === timeControl,
  ) ?? [];
  const summary = matchupGames.length ? {
    total_games: matchupGames.length,
    white_wins: matchupGames.filter((game) => game.winner === "white").length,
    black_wins: matchupGames.filter((game) => game.winner === "black").length,
    draws: matchupGames.filter((game) => game.winner === null).length,
    average_moves: matchupGames.reduce((total, game) => total + game.total_moves, 0) / matchupGames.length,
    average_duration_seconds: matchupGames.reduce((total, game) => total + game.duration_seconds, 0) / matchupGames.length,
  } : null;
  const popularOpening = matchupGames.length
    ? mostCommonValue(matchupGames.map((game) => game.opening))
    : "—";
  const commonEnding = matchupGames.length
    ? mostCommonValue(matchupGames.map((game) => formatTermination(game.termination_reason)))
    : "—";

  return (
    <section className="simulation-panel">
      <div className="statistics-header">
        <p className="eyebrow">Model laboratory</p>
        <h1>Run a bot vs. bot study.</h1>
      </div>

      <div className="simulation-setup">
        <section className="simulation-side simulation-white">
          <p className="eyebrow">White model</p>
          <label>Agent<select value={whiteAgent} onChange={(event) => setWhiteAgent(event.target.value as AgentKind)}>{agents.map((agent) => <option key={agent.value} value={agent.value}>{agent.label}</option>)}</select></label>
          <label>Skill<select value={whiteLevel} onChange={(event) => setWhiteLevel(event.target.value as SkillLevel)}>{levels.map((level) => <option key={level} value={level}>{level}</option>)}</select></label>
        </section>
        <section className="simulation-side simulation-black">
          <p className="eyebrow">Black model</p>
          <label>Agent<select value={blackAgent} onChange={(event) => setBlackAgent(event.target.value as AgentKind)}>{agents.map((agent) => <option key={agent.value} value={agent.value}>{agent.label}</option>)}</select></label>
          <label>Skill<select value={blackLevel} onChange={(event) => setBlackLevel(event.target.value as SkillLevel)}>{levels.map((level) => <option key={level} value={level}>{level}</option>)}</select></label>
        </section>
        <section className="simulation-run">
          <label>
            Time control
            <select value={timeControl} onChange={(event) => setTimeControl(event.target.value as TimeControl)}>
              {timeControls.map((control) => <option key={control} value={control}>{control}</option>)}
            </select>
          </label>
          <p>Runs until checkmate or a chess draw.</p>
          <button className="button button-primary" disabled={isRunning} onClick={() => void runSimulation()} type="button">
            {isRunning ? "Simulating…" : "Run simulation"}
          </button>
        </section>
      </div>

      {error && <p className="notice">{error}</p>}
      {isRunning && liveFen && <section className="simulation-live"><SimulationBoard fen={liveFen} /><div className="simulation-live-moves"><div><strong>Live moves</strong><span>{liveMoves.length} plies</span></div><ol>{liveMoves.slice(-12).map((move) => <li key={move.ply}>{move.ply}. {move.san}</li>)}</ol></div></section>}
      {latestGame && <p className="simulation-result"><strong>{formatResult(latestGame)}</strong> · {latestGame.total_moves} moves · {latestGame.opening}</p>}

      {summary && (
        <>
          <div className="statistics-summary simulation-summary">
            <div><span>Simulations</span><strong>{summary.total_games}</strong></div>
            <div><span>White wins</span><strong>{summary.white_wins}</strong></div>
            <div><span>Black wins</span><strong>{summary.black_wins}</strong></div>
            <div><span>Draws</span><strong>{summary.draws}</strong></div>
            <div><span>Avg. moves</span><strong>{summary.average_moves.toFixed(1)}</strong></div>
            <div><span>Avg. duration</span><strong>{formatDuration(summary.average_duration_seconds)}</strong></div>
            <div><span>White win rate</span><strong>{summary.total_games ? `${Math.round((summary.white_wins / summary.total_games) * 100)}%` : "0%"}</strong></div>
            <div><span>Popular opening</span><strong className="statistics-text-value">{popularOpening}</strong></div>
            <div><span>Common ending</span><strong className="statistics-text-value">{commonEnding}</strong></div>
          </div>
          <ul className="statistics-games">
            {matchupGames.map((game) => <li key={game.game_id}><span>{game.white_agent} · {game.white_skill_level}</span><strong>{formatResult(game)}</strong><span>{game.black_agent} · {game.black_skill_level}</span><span>{game.opening}</span></li>)}
          </ul>
        </>
      )}
    </section>
  );
}
