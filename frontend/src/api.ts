import type {
  AgentKind,
  AgentStatisticsResponse,
  Game,
  LegalMovesResponse,
  MoveResponse,
  PlayerColor,
  ProfileSession,
  SkillLevel,
  TimeControl,
} from "./types";

const apiBaseUrl = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";
let profileToken: string | null = null;

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(apiBaseUrl + path, {
    headers: {
      "Content-Type": "application/json",
      ...(profileToken ? { "X-Profile-Token": profileToken } : {}),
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
  setProfileToken: (token: string | null) => {
    profileToken = token;
  },
  createProfile: (displayName: string, password: string) =>
    request<ProfileSession>("/profiles", {
      method: "POST",
      body: JSON.stringify({ display_name: displayName, password }),
    }),
  loginProfile: (displayName: string, password: string) =>
    request<ProfileSession>("/profiles/login", {
      method: "POST",
      body: JSON.stringify({ display_name: displayName, password }),
    }),
  createGame: (mode: Game["mode"], timeControl: TimeControl, skillLevel: SkillLevel) =>
    request<Game>("/games", {
      method: "POST",
      body: JSON.stringify({ mode, time_control: timeControl, skill_level: skillLevel }),
    }),
  getHealth: () => request<{ status: string }>("/health"),
  makeMove: (gameId: string, uci: string) =>
    request<MoveResponse>("/games/" + gameId + "/moves", {
      method: "POST",
      body: JSON.stringify({ uci }),
    }),
  makeAgentMove: (gameId: string) =>
    request<MoveResponse>("/games/" + gameId + "/agent-move", {
      method: "POST",
    }),
  getLegalMoves: (gameId: string) => request<LegalMovesResponse>("/games/" + gameId + "/legal-moves"),
  getAgentStatistics: (agent: AgentKind, fromDate: string | null, toDate: string | null) => {
    const query = new URLSearchParams();

    if (fromDate) {
      query.set("from_date", fromDate);
    }

    if (toDate) {
      query.set("to_date", toDate);
    }

    const suffix = query.size > 0 ? "?" + query.toString() : "";
    return request<AgentStatisticsResponse>("/statistics/agents/" + agent + suffix);
  },
  resignGame: (gameId: string, color: PlayerColor) =>
    request<Game>("/games/" + gameId + "/resign", {
      method: "POST",
      body: JSON.stringify({ color }),
    }),
};
