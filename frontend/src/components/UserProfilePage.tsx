import { useEffect, useState } from "react";

import { api } from "../api";
import type { UserGameHistoryEntry, UserProfileResponse } from "../types";

type TimelinePreset = "today" | "week" | "fortnight" | "month" | "all" | "custom";
type MatchupView = "bots" | "players";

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

function getTimelineRange(preset: Exclude<TimelinePreset, "custom">): { fromDate: string; toDate: string } {
  const today = new Date();
  if (preset === "all") {
    return { fromDate: "", toDate: "" };
  }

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

function getResult(game: UserGameHistoryEntry): string {
  if (game.winner === null) {
    return "Draw";
  }

  return game.winner === game.player_color ? "Win" : "Loss";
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

function percentage(value: number, total: number): string {
  return total === 0 ? "0%" : `${Math.round((value / total) * 100)}%`;
}

function getBestWinStreak(games: UserGameHistoryEntry[]): number {
  let best = 0;
  let current = 0;

  for (const game of [...games].sort((first, second) => first.finished_at.localeCompare(second.finished_at))) {
    if (game.winner === game.player_color) {
      current += 1;
      best = Math.max(best, current);
    } else {
      current = 0;
    }
  }

  return best;
}

function getMostCommonEnding(games: UserGameHistoryEntry[]): string {
  const counts = new Map<string, number>();
  for (const game of games) {
    counts.set(game.termination_reason, (counts.get(game.termination_reason) ?? 0) + 1);
  }

  const reason = [...counts.entries()].sort(([, first], [, second]) => second - first)[0]?.[0];
  return reason ? formatTermination(reason) : "—";
}

function getFavoriteOpponent(games: UserGameHistoryEntry[]): string {
  const counts = new Map<string, number>();
  for (const game of games) {
    counts.set(game.opponent, (counts.get(game.opponent) ?? 0) + 1);
  }

  return [...counts.entries()].sort(([, first], [, second]) => second - first)[0]?.[0] ?? "—";
}

function ResultChart({ summary }: { summary: UserProfileResponse["summary"] }) {
  const results = [
    { label: "Wins", value: summary.wins, color: "#b9da76" },
    { label: "Losses", value: summary.losses, color: "#ec785b" },
    { label: "Draws", value: summary.draws, color: "#78c4ff" },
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

function LengthTrend({ games }: { games: UserGameHistoryEntry[] }) {
  const points = [...games].sort((first, second) => first.finished_at.localeCompare(second.finished_at)).slice(-12);
  const maxMoves = Math.max(...points.map((game) => game.total_moves), 1);
  const path = points.map((game, index) => {
    const x = points.length === 1 ? 50 : 5 + (index / (points.length - 1)) * 90;
    const y = 88 - (game.total_moves / maxMoves) * 74;
    return `${index === 0 ? "M" : "L"}${x} ${y}`;
  }).join(" ");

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
          return <span aria-hidden="true" className="trend-point" key={game.game_id} style={{ left: `${x}%`, top: `${y}%` }} />;
        })}
      </div>
      <div className="trend-labels"><span>Older</span><span>Peak: {maxMoves} moves</span><span>Newest</span></div>
    </section>
  );
}

function TimeControlChart({ games }: { games: UserGameHistoryEntry[] }) {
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

export function UserProfilePage() {
  const [userProfile, setUserProfile] = useState<UserProfileResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [matchupView, setMatchupView] = useState<MatchupView>("bots");
  const [opponent, setOpponent] = useState("all");
  const [timeline, setTimeline] = useState<TimelinePreset>("all");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");

  useEffect(() => {
    let isCurrent = true;

    void api
      .getCurrentProfile()
      .then((response) => {
        if (isCurrent) {
          setUserProfile(response);
        }
      })
      .catch((requestError: unknown) => {
        if (isCurrent) {
          setError(requestError instanceof Error ? requestError.message : "Could not load your profile.");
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
  }, []);

  if (isLoading) {
    return <p className="profile-loading">Loading your profile…</p>;
  }

  if (error || !userProfile) {
    return <p className="notice profile-loading">{error ?? "Your profile is unavailable."}</p>;
  }

  const { games, profile } = userProfile;
  const matchupGames = games.filter((game) => (
    matchupView === "players"
      ? game.mode === "human_vs_human"
      : game.mode !== "human_vs_human"
  ));
  const opponents = [...new Set(matchupGames.map((game) => game.opponent))].sort();
  const filteredGames = matchupGames.filter((game) => {
    const finishedDate = game.finished_at.slice(0, 10);
    return (opponent === "all" || game.opponent === opponent)
      && (!fromDate || finishedDate >= fromDate)
      && (!toDate || finishedDate <= toDate);
  });
  const summary = {
    total_games: filteredGames.length,
    wins: filteredGames.filter((game) => game.winner === game.player_color).length,
    losses: filteredGames.filter((game) => game.winner !== null && game.winner !== game.player_color).length,
    draws: filteredGames.filter((game) => game.winner === null).length,
    average_moves: filteredGames.reduce((total, game) => total + game.total_moves, 0) / (filteredGames.length || 1),
    average_duration_seconds: filteredGames.reduce((total, game) => total + game.duration_seconds, 0) / (filteredGames.length || 1),
  };
  const fastestWin = filteredGames
    .filter((game) => game.winner === game.player_color)
    .reduce<UserGameHistoryEntry | null>((fastest, game) => !fastest || game.total_moves < fastest.total_moves ? game : fastest, null);
  const longestGame = filteredGames
    .reduce<UserGameHistoryEntry | null>((longest, game) => !longest || game.total_moves > longest.total_moves ? game : longest, null);

  function selectTimeline(preset: Exclude<TimelinePreset, "custom">): void {
    const range = getTimelineRange(preset);
    setTimeline(preset);
    setFromDate(range.fromDate);
    setToDate(range.toDate);
  }

  function selectMatchupView(view: MatchupView): void {
    setMatchupView(view);
    setOpponent("all");
  }

  return (
    <section className="user-profile">
      <header className="user-profile-header">
        <p className="eyebrow">Player profile</p>
        <h1>{profile.display_name}</h1>
        <p>Member since {new Date(profile.created_at).toLocaleDateString()}.</p>
      </header>

      <div className="statistics-controls profile-statistics-controls" aria-label="Profile statistic filters">
        <section>
          <h2>Games</h2>
          <div className="statistics-choice-row">
            <button aria-pressed={matchupView === "bots"} className={matchupView === "bots" ? "statistics-choice-selected" : ""} onClick={() => selectMatchupView("bots")} type="button">Vs bots</button>
            <button aria-pressed={matchupView === "players"} className={matchupView === "players" ? "statistics-choice-selected" : ""} onClick={() => selectMatchupView("players")} type="button">Vs players</button>
          </div>
        </section>

        <section>
          <h2>{matchupView === "bots" ? "Bot" : "Player"}</h2>
          <div className="statistics-choice-row">
            <button aria-pressed={opponent === "all"} className={opponent === "all" ? "statistics-choice-selected" : ""} onClick={() => setOpponent("all")} type="button">All</button>
            {opponents.map((choice) => (
              <button aria-pressed={opponent === choice} className={opponent === choice ? "statistics-choice-selected" : ""} key={choice} onClick={() => setOpponent(choice)} type="button">{matchupView === "bots" ? choice.replace(" agent", "") : choice}</button>
            ))}
          </div>
        </section>

        <section>
          <h2>Timeline</h2>
          <div className="statistics-choice-row">
            {timelines.map((choice) => (
              <button aria-pressed={timeline === choice.value} className={timeline === choice.value ? "statistics-choice-selected" : ""} key={choice.value} onClick={() => selectTimeline(choice.value)} type="button">{choice.label}</button>
            ))}
          </div>
          <div className="statistics-date-range">
            <label>From<input max={toDate || undefined} onChange={(event) => { setTimeline("custom"); setFromDate(event.target.value); }} type="date" value={fromDate} /></label>
            <label>To<input min={fromDate || undefined} onChange={(event) => { setTimeline("custom"); setToDate(event.target.value); }} type="date" value={toDate} /></label>
          </div>
        </section>
      </div>

      <div className="profile-summary" aria-label="Match statistics">
        <div><span>Games played</span><strong>{summary.total_games}</strong></div>
        <div><span>Wins</span><strong>{summary.wins}</strong></div>
        <div><span>Losses</span><strong>{summary.losses}</strong></div>
        <div><span>Draws</span><strong>{summary.draws}</strong></div>
        <div><span>Win rate</span><strong>{percentage(summary.wins, summary.total_games)}</strong></div>
        <div><span>Avg. moves</span><strong>{summary.average_moves.toFixed(1)}</strong></div>
        <div><span>Avg. length</span><strong>{formatDuration(summary.average_duration_seconds)}</strong></div>
        <div><span>Fastest win</span><strong>{fastestWin ? `${fastestWin.total_moves} moves` : "—"}</strong></div>
        <div><span>Longest game</span><strong>{longestGame ? `${longestGame.total_moves} moves` : "—"}</strong></div>
        <div><span>Best win streak</span><strong>{getBestWinStreak(filteredGames)}</strong></div>
        <div><span>Common ending</span><strong>{getMostCommonEnding(filteredGames)}</strong></div>
        <div><span>Favorite opponent</span><strong>{getFavoriteOpponent(filteredGames)}</strong></div>
      </div>

      {filteredGames.length > 0 && (
        <div className="statistics-charts">
          <ResultChart summary={summary} />
          <LengthTrend games={filteredGames} />
          <TimeControlChart games={filteredGames} />
        </div>
      )}

      <section className="match-history" aria-labelledby="match-history-title">
        <div className="match-history-heading">
          <div>
            <p className="eyebrow">Match history</p>
            <h2 id="match-history-title">Your completed games</h2>
          </div>
          <span>{summary.total_games} total</span>
        </div>

        {filteredGames.length === 0 ? (
          <p className="statistics-empty">No games match these filters yet.</p>
        ) : (
          <ul className="match-history-list">
            {filteredGames.map((game) => (
              <li key={game.game_id}>
                <time dateTime={game.finished_at}>{new Date(game.finished_at).toLocaleDateString()}</time>
                <div>
                  <strong>{getResult(game)}</strong>
                  <span>vs. {game.opponent}</span>
                </div>
                <span>{game.time_control}</span>
                <span>{game.total_moves} moves</span>
                <span>{formatTermination(game.termination_reason)}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </section>
  );
}
