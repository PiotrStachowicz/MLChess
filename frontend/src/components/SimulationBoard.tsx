import { ChessPiece } from "./ChessPiece";

type Piece = string | null;

function getBoardFromFen(fen: string): Piece[] {
  const pieces: Piece[] = [];
  const placement = fen.split(" ")[0] ?? "";

  for (const row of placement.split("/")) {
    for (const character of row) {
      if (/^[1-8]$/.test(character)) {
        pieces.push(...Array.from({ length: Number(character) }, () => null));
      } else {
        pieces.push(character);
      }
    }
  }

  return pieces;
}

export function SimulationBoard({ fen }: { fen: string }) {
  const board = getBoardFromFen(fen);

  return (
    <div className="simulation-board" aria-label="Live simulation chess board">
      {board.map((piece, index) => {
        const isDark = (Math.floor(index / 8) + (index % 8)) % 2 === 1;
        return (
          <div className={isDark ? "simulation-square simulation-square-dark" : "simulation-square simulation-square-light"} key={index}>
            {piece && <ChessPiece piece={piece} />}
          </div>
        );
      })}
    </div>
  );
}
