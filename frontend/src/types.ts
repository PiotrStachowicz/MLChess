export type PlayerColor = "white" | "black";

export type GameStatus = "active" | "checkmate" | "stalemate" | "draw" | "resigned";

export type GameTerminationReason =
  | "checkmate"
  | "stalemate"
  | "insufficient_material"
  | "threefold_repetition"
  | "fivefold_repetition"
  | "fifty_move_rule"
  | "seventyfive_move_rule"
  | "resignation";

export interface Game {
  id: string;
  mode: "human_vs_human" | "human_vs_random";
  human_color: PlayerColor | null;
  chess960: boolean;
  fen: string;
  turn: PlayerColor;
  status: GameStatus;
  winner: PlayerColor | null;
  termination_reason: GameTerminationReason | null;
  created_at: string;
  updated_at: string;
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
