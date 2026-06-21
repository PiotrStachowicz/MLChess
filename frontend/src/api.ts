import type { Game, LegalMovesResponse, MoveResponse, PlayerColor } from "./types";

const apiBaseUrl = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(apiBaseUrl + path, {
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new Error(body?.detail ?? "The server could not complete this request.");
  }

  return (await response.json()) as T;
}

export const api = {
  createGame: (mode: Game["mode"]) =>
    request<Game>("/games", {
      method: "POST",
      body: JSON.stringify({ mode }),
    }),
  getHealth: () => request<{ status: string }>("/health"),
  makeMove: (gameId: string, uci: string) =>
    request<MoveResponse>("/games/" + gameId + "/moves", {
      method: "POST",
      body: JSON.stringify({ uci }),
    }),
  getLegalMoves: (gameId: string) => request<LegalMovesResponse>("/games/" + gameId + "/legal-moves"),
  resignGame: (gameId: string, color: PlayerColor) =>
    request<Game>("/games/" + gameId + "/resign", {
      method: "POST",
      body: JSON.stringify({ color }),
    }),
};
