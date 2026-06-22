export type PlayerColor = "white" | "black";
export type TimeControl = "1+0" | "3+0" | "3+2" | "5+0" | "10+0" | "15+10";
export type AgentKind = "random" | "minimax" | "alpha_beta";
export type SkillLevel = "easy" | "medium" | "hard";

export interface PlayerProfile {
  id: string;
  display_name: string;
  created_at: string;
}

export interface ProfileSession {
  profile: PlayerProfile;
  token: string;
}

export interface UserGameHistoryEntry {
  game_id: string;
  player_id: string;
  mode: Game["mode"];
  opponent: string;
  player_color: PlayerColor;
  time_control: TimeControl;
  skill_level: SkillLevel | null;
  winner: PlayerColor | null;
  termination_reason: GameTerminationReason;
  total_plies: number;
  total_moves: number;
  started_at: string;
  finished_at: string;
  duration_seconds: number;
  final_fen: string;
}

export interface UserGameHistorySummary {
  total_games: number;
  wins: number;
  losses: number;
  draws: number;
  average_moves: number;
  average_duration_seconds: number;
}

export interface UserProfileResponse {
  profile: PlayerProfile;
  summary: UserGameHistorySummary;
  games: UserGameHistoryEntry[];
}

export type GameStatus = "active" | "checkmate" | "stalemate" | "draw" | "resigned" | "time_forfeit";

export type GameTerminationReason =
  | "checkmate"
  | "stalemate"
  | "insufficient_material"
  | "threefold_repetition"
  | "fivefold_repetition"
  | "fifty_move_rule"
  | "seventyfive_move_rule"
  | "resignation"
  | "time_forfeit"
  | "move_limit";

export interface Game {
  id: string;
  mode: "human_vs_human" | "human_vs_random" | "human_vs_minimax" | "human_vs_alpha_beta";
  human_color: PlayerColor | null;
  chess960: boolean;
  time_control: TimeControl;
  skill_level: SkillLevel | null;
  white_time_seconds: number;
  black_time_seconds: number;
  fen: string;
  turn: PlayerColor;
  is_in_check: boolean;
  status: GameStatus;
  winner: PlayerColor | null;
  termination_reason: GameTerminationReason | null;
  created_at: string;
  updated_at: string;
  clock_started_at: string | null;
  is_online_multiplayer: boolean;
  is_waiting_for_opponent: boolean;
  viewer_color: PlayerColor | null;
  white_player_name: string | null;
  black_player_name: string | null;
  invite_code: string | null;
}

export interface MoveHistoryEntry {
  ply: number;
  color: PlayerColor;
  uci: string;
  san: string;
  fen_after: string;
  timestamp: string;
}

export interface MoveResponse {
  moves: MoveHistoryEntry[];
  game: Game;
}

export interface LegalMovesResponse {
  moves: string[];
}

export interface AgentGameStatistics {
  game_id: string;
  player_id: string;
  agent: AgentKind;
  opening: string;
  time_control: TimeControl;
  human_color: PlayerColor;
  winner: PlayerColor | null;
  termination_reason: GameTerminationReason;
  total_plies: number;
  total_moves: number;
  outcome_ply: number | null;
  started_at: string;
  finished_at: string;
  duration_seconds: number;
  final_fen: string;
  white_time_seconds: number;
  black_time_seconds: number;
}

export interface AgentStatisticsSummary {
  total_games: number;
  agent_wins: number;
  human_wins: number;
  draws: number;
  average_moves: number;
  average_duration_seconds: number;
}

export interface AgentStatisticsResponse {
  agent: AgentKind;
  from_date: string | null;
  to_date: string | null;
  summary: AgentStatisticsSummary;
  games: AgentGameStatistics[];
}

export interface BotVsBotGameStatistics {
  game_id: string;
  player_id: string;
  white_agent: AgentKind;
  black_agent: AgentKind;
  white_skill_level: SkillLevel;
  black_skill_level: SkillLevel;
  time_control: TimeControl;
  opening: string;
  winner: PlayerColor | null;
  termination_reason: GameTerminationReason;
  total_plies: number;
  total_moves: number;
  started_at: string;
  finished_at: string;
  duration_seconds: number;
  final_fen: string;
}

export interface BotVsBotStatisticsSummary {
  total_games: number;
  white_wins: number;
  black_wins: number;
  draws: number;
  average_moves: number;
  average_duration_seconds: number;
}

export interface BotVsBotStatisticsResponse {
  summary: BotVsBotStatisticsSummary;
  games: BotVsBotGameStatistics[];
}

export interface SimulationState {
  game_id: string;
  white_agent: AgentKind;
  black_agent: AgentKind;
  white_skill_level: SkillLevel;
  black_skill_level: SkillLevel;
  fen: string;
  turn: PlayerColor;
  status: GameStatus;
  winner: PlayerColor | null;
  termination_reason: GameTerminationReason | null;
  total_plies: number;
}

export interface SimulationMoveResponse {
  move: MoveHistoryEntry;
  simulation: SimulationState;
  statistics: BotVsBotGameStatistics | null;
}
