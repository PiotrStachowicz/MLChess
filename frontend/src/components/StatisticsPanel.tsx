import { useEffect, useState } from "react";

import { api } from "../api";
import type { AgentGameStatistics, AgentKind, AgentStatisticsResponse } from "../types";

type TimelinePreset = "today" | "week" | "fortnight" | "month" | "all" | "custom";

const agents: { value: AgentKind; label: string }[] = [
  { value: "random", label: "Random" },
  { value: "minimax", label: "MinMax" },
  { value: "alpha_beta", label: "Alpha-Beta" },
];

const timelines: { value: Exclude<TimelinePreset, "custom">; label: string }[] = [
  { value: "today", label: "Today" },
  { value: "week", label: "7 days" },
  { value: "fortnight", label: "2 weeks" },
  { value: "month", label: "30 days" },
  { value: "all", label: "All time" },
];

function formatDate(date: Date): string {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function getTimelineRange(
  preset: Exclude<TimelinePreset, "custom">,
): { fromDate: string | null; toDate: string | null } {
  if (preset === "all") {
    return { fromDate: null, toDate: null };
  }

  const today = new Date();
  const days = { today: 0, week: 6, fortnight: 13, month: 29 }[preset];
  const fromDate = new Date(today);
  fromDate.setDate(today.getDate() - days);

  return { fromDate: formatDate(fromDate), toDate: formatDate(today) };
}

function formatDuration(seconds: number): string {
  const roundedSeconds = Math.round(seconds);

  if (roundedSeconds < 60) {
    return `${roundedSeconds}s`;
  }

  return `${Math.floor(roundedSeconds / 60)}m ${roundedSeconds % 60}s`;
}

function getGameResult(winner: string | null, humanColor: string): string {
  if (winner === null) {
    return "Draw";
  }

  return winner === humanColor ? "You won" : "Agent won";
}

function formatTermination(reason: string): string {
  const labels: Record<string, string> = {
    checkmate: "Checkmate",
    stalemate: "Stalemate",
    insufficient_material: "Insufficient material",
    threefold_repetition: "Threefold repetition",
    fivefold_repetition: "Fivefold repetition",
    fifty_move_rule: "Fifty-move rule",
    seventyfive_move_rule: "Seventy-five-move rule",
    resignation: "Resignation",
    time_forfeit: "Time forfeit",
  };

  return labels[reason] ?? reason;
}

function getBestWinStreak(games: AgentGameStatistics[]): number {
  let best = 0;
  let current = 0;

  for (const game of [...games].sort((a, b) => a.finished_at.localeCompare(b.finished_at))) {
    if (game.winner === game.human_color) {
      current += 1;
      best = Math.max(best, current);
    } else {
      current = 0;
    }
  }

  return best;
}

function getMostCommonEnding(games: AgentGameStatistics[]): string {
  const counts = new Map<string, number>();

  for (const game of games) {
    counts.set(game.termination_reason, (counts.get(game.termination_reason) ?? 0) + 1);
  }

  const reason = [...counts.entries()].sort(([, firstCount], [, secondCount]) => secondCount - firstCount)[0]?.[0];
  return reason ? formatTermination(reason) : "—";
}

function getMostPopularOpening(games: AgentGameStatistics[]): string {
  const counts = new Map<string, number>();

  for (const game of games) {
    if (game.opening !== "Other") {
      counts.set(game.opening, (counts.get(game.opening) ?? 0) + 1);
    }
  }

  return (
    [...counts.entries()].sort(([, firstCount], [, secondCount]) => secondCount - firstCount)[0]?.[0] ??
    "—"
  );
}

function TimeControlChart({ games }: { games: AgentGameStatistics[] }) {
  const counts = new Map<string, number>();
  for (const game of games) {
    counts.set(game.time_control, (counts.get(game.time_control) ?? 0) + 1);
  }
  const entries = [...counts.entries()].sort(([first], [second]) => first.localeCompare(second));
  const maxCount = Math.max(...entries.map(([, count]) => count), 1);

  return (
    <section className="statistics-chart" aria-label="Games by time control chart">
      <div className="chart-heading"><h2>Time controls</h2><span>games played</span></div>
      <div className="result-bars time-control-bars">
        {entries.map(([timeControl, count]) => (
          <div className="result-bar-row" key={timeControl}>
            <span>{timeControl}</span>
            <div className="result-bar-track"><i style={{ width: `${Math.round((count / maxCount) * 100)}%` }} /></div>
            <strong>{count}</strong>
          </div>
        ))}
      </div>
    </section>
  );
}

function percentage(value: number, total: number): string {
  return total === 0 ? "0%" : `${Math.round((value / total) * 100)}%`;
}

function ResultChart({ summary }: { summary: NonNullable<AgentStatisticsResponse["summary"]> }) {
  const results = [
    { label: "You", value: summary.human_wins, color: "#b9da76" },
    { label: "Agent", value: summary.agent_wins, color: "#ec785b" },
    { label: "Draw", value: summary.draws, color: "#78c4ff" },
  ];

  return (
    <section className="statistics-chart" aria-label="Game results chart">
      <div className="chart-heading"><h2>Results</h2><span>{summary.total_games} games</span></div>
      <div className="result-bars">
        {results.map((result) => (
          <div className="result-bar-row" key={result.label}>
            <span>{result.label}</span>
            <div className="result-bar-track"><i style={{ width: percentage(result.value, summary.total_games), background: result.color }} /></div>
            <strong>{result.value}</strong>
          </div>
        ))}
      </div>
    </section>
  );
}

function LengthTrend({ games }: { games: AgentGameStatistics[] }) {
  const points = [...games].sort((a, b) => a.finished_at.localeCompare(b.finished_at)).slice(-12);
  const maxMoves = Math.max(...points.map((game) => game.total_moves), 1);
  const path = points
    .map((game, index) => {
      const x = points.length === 1 ? 50 : 5 + (index / (points.length - 1)) * 90;
      const y = 88 - (game.total_moves / maxMoves) * 74;
      return `${index === 0 ? "M" : "L"}${x} ${y}`;
    })
    .join(" ");

  return (
    <section className="statistics-chart" aria-label="Game length trend chart">
      <div className="chart-heading"><h2>Game length</h2><span>last {points.length} games</span></div>
      <div className="trend-plot">
        <svg className="length-trend" viewBox="0 0 100 100" preserveAspectRatio="none" role="img" aria-label="Moves played per game">
          <path className="trend-grid" d="M5 14H95M5 51H95M5 88H95" vectorEffect="non-scaling-stroke" />
          <path className="trend-line" d={path} vectorEffect="non-scaling-stroke" />
        </svg>
        {points.map((game, index) => {
          const x = points.length === 1 ? 50 : 5 + (index / (points.length - 1)) * 90;
          const y = 88 - (game.total_moves / maxMoves) * 74;
          return (
            <span
              aria-hidden="true"
              className="trend-point"
              key={game.game_id}
              style={{ left: `${x}%`, top: `${y}%` }}
            />
          );
        })}
      </div>
      <div className="trend-labels"><span>Older</span><span>Peak: {maxMoves} moves</span><span>Newest</span></div>
    </section>
  );
}

export function StatisticsPanel() {
  const initialRange = getTimelineRange("fortnight");
  const [agent, setAgent] = useState<AgentKind>("minimax");
  const [timeline, setTimeline] = useState<TimelinePreset>("fortnight");
  const [fromDate, setFromDate] = useState<string | null>(initialRange.fromDate);
  const [toDate, setToDate] = useState<string | null>(initialRange.toDate);
  const [statistics, setStatistics] = useState<AgentStatisticsResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let isCurrent = true;

    setIsLoading(true);
    setError(null);

    void api
      .getAgentStatistics(agent, fromDate, toDate)
      .then((response) => {
        if (isCurrent) {
          setStatistics(response);
        }
      })
      .catch((requestError: unknown) => {
        if (isCurrent) {
          setError(requestError instanceof Error ? requestError.message : "Could not load statistics.");
        }
      })
      .finally(() => {
        if (isCurrent) {
          setIsLoading(false);
        }
      });

    return () => {
      isCurrent = false;
    };
  }, [agent, fromDate, toDate]);

  function selectTimeline(preset: Exclude<TimelinePreset, "custom">): void {
    const range = getTimelineRange(preset);
    setTimeline(preset);
    setFromDate(range.fromDate);
    setToDate(range.toDate);
  }

  function selectCustomDate(setter: (value: string | null) => void, value: string): void {
    setTimeline("custom");
    setter(value || null);
  }

  const summary = statistics?.summary;
  const fastestHumanWin = statistics?.games
    .filter((game) => game.winner === game.human_color)
    .reduce<AgentGameStatistics | null>((fastest, game) => !fastest || game.total_moves < fastest.total_moves ? game : fastest, null);
  const longestGame = statistics?.games
    .reduce<AgentGameStatistics | null>((longest, game) => !longest || game.total_moves > longest.total_moves ? game : longest, null);
  const winStreak = statistics ? getBestWinStreak(statistics.games) : 0;
  const mostCommonEnding = statistics ? getMostCommonEnding(statistics.games) : "—";
  const mostPopularOpening = statistics ? getMostPopularOpening(statistics.games) : "—";

  return (
    <section className="statistics-panel">
      <div className="statistics-header">
        <p className="eyebrow">Agent records</p>
        <h1>See how each agent plays.</h1>
      </div>

      <div className="statistics-controls">
        <section>
          <h2>Agent</h2>
          <div className="statistics-choice-row">
            {agents.map((choice) => (
              <button
                aria-pressed={agent === choice.value}
                className={agent === choice.value ? "statistics-choice-selected" : ""}
                key={choice.value}
                onClick={() => setAgent(choice.value)}
                type="button"
              >
                {choice.label}
              </button>
            ))}
          </div>
        </section>

        <section>
          <h2>Timeline</h2>
          <div className="statistics-choice-row">
            {timelines.map((choice) => (
              <button
                aria-pressed={timeline === choice.value}
                className={timeline === choice.value ? "statistics-choice-selected" : ""}
                key={choice.value}
                onClick={() => selectTimeline(choice.value)}
                type="button"
              >
                {choice.label}
              </button>
            ))}
          </div>
          <div className="statistics-date-range">
            <label>
              From
              <input
                max={toDate ?? undefined}
                onChange={(event) => selectCustomDate(setFromDate, event.target.value)}
                type="date"
                value={fromDate ?? ""}
              />
            </label>
            <label>
              To
              <input
                min={fromDate ?? undefined}
                onChange={(event) => selectCustomDate(setToDate, event.target.value)}
                type="date"
                value={toDate ?? ""}
              />
            </label>
          </div>
        </section>
      </div>

      {isLoading && <p className="statistics-empty">Loading agent records…</p>}
      {error && <p className="notice">{error}</p>}
      {!isLoading && !error && summary && (
        <>
          <div className="statistics-summary">
            <div>
              <span>Games</span>
              <strong>{summary.total_games}</strong>
            </div>
            <div>
              <span>You won</span>
              <strong>{summary.human_wins}</strong>
            </div>
            <div>
              <span>Agent won</span>
              <strong>{summary.agent_wins}</strong>
            </div>
            <div>
              <span>Draws</span>
              <strong>{summary.draws}</strong>
            </div>
            <div>
              <span>Avg. moves</span>
              <strong>{summary.average_moves.toFixed(1)}</strong>
            </div>
            <div>
              <span>Avg. length</span>
              <strong>{formatDuration(summary.average_duration_seconds)}</strong>
            </div>
            <div>
              <span>Win rate</span>
              <strong>{percentage(summary.human_wins, summary.total_games)}</strong>
            </div>
            <div>
              <span>Fastest win</span>
              <strong>{fastestHumanWin ? `${fastestHumanWin.total_moves} moves` : "—"}</strong>
            </div>
            <div>
              <span>Longest game</span>
              <strong>{longestGame ? `${longestGame.total_moves} moves` : "—"}</strong>
            </div>
            <div>
              <span>Best win streak</span>
              <strong>{winStreak}</strong>
            </div>
            <div>
              <span>Common ending</span>
              <strong className="statistics-text-value">{mostCommonEnding}</strong>
            </div>
            <div>
              <span>Popular opening</span>
              <strong className="statistics-text-value">{mostPopularOpening}</strong>
            </div>
          </div>

          <div className="statistics-charts">
            <ResultChart summary={summary} />
            {statistics.games.length > 0 && <LengthTrend games={statistics.games} />}
            {statistics.games.length > 0 && <TimeControlChart games={statistics.games} />}
          </div>

          {statistics.games.length === 0 ? (
            <p className="statistics-empty">No completed games in this timeline yet.</p>
          ) : (
            <ul className="statistics-games">
              {statistics.games.map((game) => (
                <li key={game.game_id}>
                  <span>{new Date(game.finished_at).toLocaleDateString()}</span>
                  <strong>{getGameResult(game.winner, game.human_color)}</strong>
                  <span>{game.total_moves} moves</span>
                  <span>{formatDuration(game.duration_seconds)}</span>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </section>
  );
}
