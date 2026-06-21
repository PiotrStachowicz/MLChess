interface ChessPieceProps {
  piece: string;
}

const pieceAssetBaseUrl = "https://lichess1.org/assets/piece/cburnett";

export function ChessPiece({ piece }: ChessPieceProps) {
  const color = piece === piece.toUpperCase() ? "w" : "b";
  const type = piece.toUpperCase();

  return (
    <img
      className="piece"
      src={`${pieceAssetBaseUrl}/${color}${type}.svg`}
      alt=""
      aria-hidden="true"
      draggable="false"
    />
  );
}
