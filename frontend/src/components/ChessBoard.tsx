import { useEffect, useMemo, useState } from "react";

import { api } from "../api";
import type { Game, PlayerColor } from "../types";
import { ChessPiece } from "./ChessPiece";

interface ChessBoardProps {
  game: Game;
  fen: string;
  isSubmitting: boolean;
  isReviewMode: boolean;
  lastEnemyMoveUci: string | null;
  onMove: (uci: string) => void;
  canQueuePremove: boolean;
  canMakeMove: boolean;
  onPremove: (uci: string) => void;
  onCancelPremove: () => void;
  queuedPremove: string | null;
}

interface PendingPromotion {
  source: string;
  destination: string;
}

type Piece = string | null;
type PromotionPiece = "q" | "r" | "b" | "n";

const pieceNames: Record<string, string> = {
  K: "white king",
  Q: "white queen",
  R: "white rook",
  B: "white bishop",
  N: "white knight",
  P: "white pawn",
  k: "black king",
  q: "black queen",
  r: "black rook",
  b: "black bishop",
  n: "black knight",
  p: "black pawn",
};

const promotionPieces: PromotionPiece[] = ["q", "r", "b", "n"];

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

function getSquareName(index: number): string {
  const file = "abcdefgh"[index % 8];
  const rank = 8 - Math.floor(index / 8);
  return file + rank;
}

function getSquareIndex(square: string): number {
  const file = "abcdefgh".indexOf(square[0] ?? "");
  const rank = Number(square[1]);
  return (8 - rank) * 8 + file;
}

function isPieceForTurn(piece: Piece, turn: PlayerColor): boolean {
  if (!piece) {
    return false;
  }

  return turn === "white" ? piece === piece.toUpperCase() : piece === piece.toLowerCase();
}

function isPromotionMove(piece: Piece, destination: string): boolean {
  return (
    piece?.toLowerCase() === "p" &&
    ((piece === "P" && destination.endsWith("8")) ||
      (piece === "p" && destination.endsWith("1")))
  );
}

export function ChessBoard({
  game,
  fen,
  isSubmitting,
  isReviewMode,
  lastEnemyMoveUci,
  onMove,
  canQueuePremove,
  canMakeMove,
  onPremove,
  onCancelPremove,
  queuedPremove,
}: ChessBoardProps) {
  const board = useMemo(() => getBoardFromFen(fen), [fen]);
  const [selectedSquare, setSelectedSquare] = useState<string | null>(null);
  const [pendingPromotion, setPendingPromotion] = useState<PendingPromotion | null>(null);
  const [legalMoves, setLegalMoves] = useState<string[]>([]);

  const legalDestinations = useMemo(() => {
    if (!selectedSquare) {
      return new Set<string>();
    }

    return new Set(
      legalMoves
        .filter((move) => move.startsWith(selectedSquare))
        .map((move) => move.slice(2, 4)),
    );
  }, [legalMoves, selectedSquare]);

  useEffect(() => {
    setSelectedSquare(null);
    setPendingPromotion(null);
  }, [fen, isReviewMode]);

  useEffect(() => {
    let isCurrent = true;

    setLegalMoves([]);

    const canPlayCurrentTurn =
      !game.is_online_multiplayer ||
      (!game.is_waiting_for_opponent && game.viewer_color === game.turn);

    if (isReviewMode || game.status !== "active" || !canPlayCurrentTurn) {
      return () => {
        isCurrent = false;
      };
    }

    void api
      .getLegalMoves(game.id)
      .then((response) => {
        if (isCurrent) {
          setLegalMoves(response.moves);
        }
      })
      .catch(() => {
        if (isCurrent) {
          setLegalMoves([]);
        }
      });

    return () => {
      isCurrent = false;
    };
  }, [
    fen,
    game.id,
    game.is_online_multiplayer,
    game.is_waiting_for_opponent,
    game.status,
    game.turn,
    game.viewer_color,
    isReviewMode,
  ]);

  function handleSquareClick(index: number): void {
    if (
      (isSubmitting && !canQueuePremove) ||
      !canMakeMove ||
      isReviewMode ||
      game.status !== "active" ||
      pendingPromotion
    ) {
      return;
    }

    const square = getSquareName(index);
    const piece = board[index];
    const movingColor = canQueuePremove ? (game.human_color ?? game.turn) : game.turn;

    if (!selectedSquare) {
      if (isPieceForTurn(piece, movingColor)) {
        setSelectedSquare(square);
      }
      return;
    }

    if (square === selectedSquare) {
      setSelectedSquare(null);
      return;
    }

    if (isPieceForTurn(piece, movingColor)) {
      setSelectedSquare(square);
      return;
    }

    if (!canQueuePremove && !legalDestinations.has(square)) {
      return;
    }

    const sourcePiece = board[getSquareIndex(selectedSquare)];
    setSelectedSquare(null);

    if (isPromotionMove(sourcePiece, square)) {
      setPendingPromotion({ source: selectedSquare, destination: square });
      return;
    }

    if (canQueuePremove) {
      onPremove(selectedSquare + square);
    } else {
      onMove(selectedSquare + square);
    }
  }

  function choosePromotion(piece: PromotionPiece): void {
    if (!pendingPromotion) {
      return;
    }

    const uci = pendingPromotion.source + pendingPromotion.destination + piece;
    if (canQueuePremove) {
      onPremove(uci);
    } else {
      onMove(uci);
    }
    setPendingPromotion(null);
  }

  function getPromotionPiece(piece: PromotionPiece): string {
    const movingColor = canQueuePremove ? (game.human_color ?? game.turn) : game.turn;
    return movingColor === "white" ? piece.toUpperCase() : piece;
  }

  return (
    <div className="board-shell" aria-label="Chess board">
      <div className="board" role="grid">
        {board.map((piece, index) => {
          const square = getSquareName(index);
          const isSelected = square === selectedSquare;
          const isLegalMove = legalDestinations.has(square);
          const isLegalCapture = isLegalMove && piece !== null;
          const isCheckedKing =
            game.is_in_check && piece?.toLowerCase() === "k" && isPieceForTurn(piece, game.turn);
          const isLastEnemySource = square === lastEnemyMoveUci?.slice(0, 2);
          const isLastEnemyDestination = square === lastEnemyMoveUci?.slice(2, 4);
          const isPremoveSource = square === queuedPremove?.slice(0, 2);
          const isPremoveDestination = square === queuedPremove?.slice(2, 4);
          const isDark = (Math.floor(index / 8) + (index % 8)) % 2 === 1;
          const showRank = index % 8 === 0;
          const showFile = index >= 56;

          return (
            <button
              className={[
                "square",
                isDark ? "square-dark" : "square-light",
                isSelected ? "square-selected" : "",
                isLegalMove ? "square-legal-move" : "",
                isLegalCapture ? "square-legal-capture" : "",
                isCheckedKing ? "square-king-in-check" : "",
                isLastEnemySource ? "square-last-enemy-source" : "",
                isLastEnemyDestination ? "square-last-enemy-destination" : "",
                isPremoveSource ? "square-premove-source" : "",
                isPremoveDestination ? "square-premove-destination" : "",
              ]
                .filter(Boolean)
                .join(" ")}
              key={square}
              onClick={() => handleSquareClick(index)}
              type="button"
              aria-label={piece ? square + " " + pieceNames[piece] : square + " empty"}
            >
              {showRank && <span className="rank-label">{8 - Math.floor(index / 8)}</span>}
              {showFile && <span className="file-label">{"abcdefgh"[index % 8]}</span>}
              {piece && <ChessPiece piece={piece} />}
            </button>
          );
        })}
      </div>

      {queuedPremove && (
        <div className="premove-status" aria-live="polite">
          <span>Premove queued: <strong>{queuedPremove.slice(0, 2)}–{queuedPremove.slice(2, 4)}</strong></span>
          <button className="text-button" onClick={onCancelPremove} type="button">Cancel</button>
        </div>
      )}

      {pendingPromotion && (
        <div className="promotion-picker" role="dialog" aria-modal="true">
          <p>Choose a promotion piece</p>
          <div className="promotion-options">
            {promotionPieces.map((piece) => (
              <button
                className="promotion-option"
                key={piece}
                onClick={() => choosePromotion(piece)}
                type="button"
                aria-label={"Promote to " + piece}
              >
                <ChessPiece piece={getPromotionPiece(piece)} />
              </button>
            ))}
          </div>
          <button
            className="promotion-cancel"
            onClick={() => setPendingPromotion(null)}
            type="button"
          >
            Cancel
          </button>
        </div>
      )}
    </div>
  );
}
