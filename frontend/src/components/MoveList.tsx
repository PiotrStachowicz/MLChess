import type { MoveHistoryEntry } from "../types";

interface MoveListProps {
  moves: MoveHistoryEntry[];
  selectedPly: number | null;
  onSelectMove: (move: MoveHistoryEntry) => void;
}

export function MoveList({ moves, selectedPly, onSelectMove }: MoveListProps) {
  if (moves.length === 0) {
    return <p className="empty-state">The game has not started yet.</p>;
  }

  const turns: MoveHistoryEntry[][] = [];

  for (let index = 0; index < moves.length; index += 2) {
    turns.push(moves.slice(index, index + 2));
  }

  return (
    <ol className="move-list">
      {turns.map((turn, index) => (
        <li key={turn[0]?.ply ?? index}>
          <span className="move-number">{index + 1}.</span>
          {turn[0] && (
            <button
              className={turn[0].ply === selectedPly ? "history-move selected-history-move" : "history-move"}
              onClick={() => onSelectMove(turn[0])}
              type="button"
            >
              {turn[0].san}
            </button>
          )}
          {turn[1] && (
            <button
              className={turn[1].ply === selectedPly ? "history-move selected-history-move" : "history-move"}
              onClick={() => onSelectMove(turn[1])}
              type="button"
            >
              {turn[1].san}
            </button>
          )}
        </li>
      ))}
    </ol>
  );
}
