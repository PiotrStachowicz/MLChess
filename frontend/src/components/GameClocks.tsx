import { useEffect, useState } from "react";

import type { Game, PlayerColor } from "../types";

function formatClock(totalSeconds: number): string {
  const seconds = Math.max(0, Math.ceil(totalSeconds));
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

function getDisplayedTime(game: Game, color: PlayerColor, now: number): number {
  const baseTime = color === "white" ? game.white_time_seconds : game.black_time_seconds;
  if (game.status !== "active" || game.turn !== color || !game.clock_started_at) {
    return baseTime;
  }

  return baseTime - (now - new Date(game.clock_started_at).getTime()) / 1000;
}

export function GameClocks({ game }: { game: Game }) {
  const [now, setNow] = useState(Date.now());

  useEffect(() => {
    setNow(Date.now());
    const interval = window.setInterval(() => setNow(Date.now()), 250);
    return () => window.clearInterval(interval);
  }, [game.clock_started_at, game.status, game.turn]);

  const playerLabel = game.is_online_multiplayer
    ? game.white_player_name ?? "White"
    : game.mode === "human_vs_human"
      ? "White"
      : "You";
  const opponentLabel = game.is_online_multiplayer
    ? game.black_player_name ?? "Waiting for Black"
    : game.mode === "human_vs_human"
      ? "Black"
      : "Agent";

  return (
    <div className="game-clocks" aria-label="Game clocks">
      <div className={game.turn === "black" && game.status === "active" ? "game-clock game-clock-active" : "game-clock"}>
        <span>{opponentLabel}</span>
        <strong>{formatClock(getDisplayedTime(game, "black", now))}</strong>
      </div>
      <div className={game.turn === "white" && game.status === "active" ? "game-clock game-clock-active" : "game-clock"}>
        <span>{playerLabel}</span>
        <strong>{formatClock(getDisplayedTime(game, "white", now))}</strong>
      </div>
    </div>
  );
}
