"""Fast, handcrafted positional evaluation for the search agents.

Scores use centipawns and are calculated from White's point of view before
being converted to the requested perspective.  Terms deliberately use board
geometry rather than a large, tuned neural network so they remain fast enough
for the Python minimax searches.
"""

from enum import StrEnum

import chess

MATE_SCORE = 100_000

# Middlegame/endgame material values.  Blending values by remaining material
# avoids treating a king in the centre the same way in move 10 and move 60.
MIDDLEGAME_VALUES: dict[chess.PieceType, int] = {
    chess.PAWN: 82,
    chess.KNIGHT: 337,
    chess.BISHOP: 365,
    chess.ROOK: 477,
    chess.QUEEN: 1_025,
    chess.KING: 0,
}
ENDGAME_VALUES: dict[chess.PieceType, int] = {
    chess.PAWN: 94,
    chess.KNIGHT: 281,
    chess.BISHOP: 297,
    chess.ROOK: 512,
    chess.QUEEN: 936,
    chess.KING: 0,
}
PIECE_VALUES = MIDDLEGAME_VALUES

PHASE_WEIGHTS: dict[chess.PieceType, int] = {
    chess.PAWN: 0,
    chess.KNIGHT: 1,
    chess.BISHOP: 1,
    chess.ROOK: 2,
    chess.QUEEN: 4,
    chess.KING: 0,
}
MAX_PHASE = 24
CENTER_SQUARES = (chess.D4, chess.E4, chess.D5, chess.E5)


class HeuristicSet(StrEnum):
    MATERIAL = "material"
    POSITIONAL = "positional"
    FULL = "full"


def evaluate(
    board: chess.Board,
    perspective: chess.Color,
    heuristics: HeuristicSet = HeuristicSet.FULL,
) -> int:
    """Return score in centipawns from ``perspective``.

    This is a tapered evaluation: material and square placement change weight
    as queens and rooks leave the board.  Expensive tactical certainty belongs
    to minimax; this function supplies a stable positional signal at leaves.
    """
    if board.is_checkmate():
        distance = len(board.move_stack)
        return -MATE_SCORE + distance if board.turn == perspective else MATE_SCORE - distance

    if board.is_stalemate() or board.is_insufficient_material():
        return 0

    middlegame_score = _material_score(board, MIDDLEGAME_VALUES)
    endgame_score = _material_score(board, ENDGAME_VALUES)
    phase = _game_phase(board)
    if heuristics is HeuristicSet.MATERIAL:
        score = (middlegame_score * phase + endgame_score * (MAX_PHASE - phase)) // MAX_PHASE
        return score if perspective == chess.WHITE else -score

    middlegame_score += _piece_square_score(board, endgame=False)
    endgame_score += _piece_square_score(board, endgame=True)

    score = (middlegame_score * phase + endgame_score * (MAX_PHASE - phase)) // MAX_PHASE
    score += _pawn_structure_score(board)
    score += _mobility_score(board)
    score += _rook_file_score(board)
    score += _bishop_pair_score(board)

    if heuristics is HeuristicSet.POSITIONAL:
        return score if perspective == chess.WHITE else -score

    score += _knight_outpost_score(board)
    score += _king_safety_score(board, phase)

    return score if perspective == chess.WHITE else -score


def _material_score(board: chess.Board, values: dict[chess.PieceType, int]) -> int:
    return sum(
        values[piece_type]
        * (len(board.pieces(piece_type, chess.WHITE)) - len(board.pieces(piece_type, chess.BLACK)))
        for piece_type in values
    )


def _game_phase(board: chess.Board) -> int:
    phase = sum(
        PHASE_WEIGHTS[piece_type]
        * (len(board.pieces(piece_type, chess.WHITE)) + len(board.pieces(piece_type, chess.BLACK)))
        for piece_type in PHASE_WEIGHTS
    )
    return min(MAX_PHASE, phase)


def _piece_square_score(board: chess.Board, *, endgame: bool) -> int:
    score = 0

    for color, direction in ((chess.WHITE, 1), (chess.BLACK, -1)):
        for square in board.pieces(chess.PAWN, color):
            rank = _relative_rank(square, color)
            score += direction * (rank * (17 if endgame else 12) + _center_bonus(square) * 2)

        for square in board.pieces(chess.KNIGHT, color):
            score += direction * (_center_bonus(square) * 8 - _edge_penalty(square) * 7)

        for square in board.pieces(chess.BISHOP, color):
            score += direction * (_center_bonus(square) * 4 + _long_diagonal_bonus(square) * 4)

        for square in board.pieces(chess.ROOK, color):
            rank = _relative_rank(square, color)
            score += direction * (18 if rank == 6 else 0)

        for square in board.pieces(chess.QUEEN, color):
            score += direction * _center_bonus(square) * (2 if endgame else 1)

        king_square = board.king(color)
        if king_square is not None:
            king_score = _center_bonus(king_square) * (8 if endgame else -6)
            score += direction * king_score

    return score


def _pawn_structure_score(board: chess.Board) -> int:
    score = 0

    for color, direction in ((chess.WHITE, 1), (chess.BLACK, -1)):
        pawns = board.pieces(chess.PAWN, color)
        enemy_pawns = board.pieces(chess.PAWN, not color)

        for file_index in range(8):
            file_pawns = pawns & chess.BB_FILES[file_index]
            pawn_count = len(file_pawns)
            if pawn_count > 1:
                score -= direction * 13 * (pawn_count - 1)

        for square in pawns:
            file_index = chess.square_file(square)
            rank = _relative_rank(square, color)
            adjacent_files = 0
            if file_index > 0:
                adjacent_files |= chess.BB_FILES[file_index - 1]
            if file_index < 7:
                adjacent_files |= chess.BB_FILES[file_index + 1]

            if not pawns & adjacent_files:
                score -= direction * 11
            else:
                score += direction * 5

            if _is_passed_pawn(square, color, enemy_pawns):
                score += direction * (12 + rank * rank * 6)

    return score


def _mobility_score(board: chess.Board) -> int:
    score = 0
    weights = {
        chess.KNIGHT: 4,
        chess.BISHOP: 4,
        chess.ROOK: 2,
        chess.QUEEN: 1,
    }

    for color, direction in ((chess.WHITE, 1), (chess.BLACK, -1)):
        for piece_type, weight in weights.items():
            for square in board.pieces(piece_type, color):
                targets = board.attacks(square) & ~board.occupied_co[color]
                score += direction * weight * len(targets)

    return score


def _rook_file_score(board: chess.Board) -> int:
    score = 0
    all_pawns = board.pieces(chess.PAWN, chess.WHITE) | board.pieces(chess.PAWN, chess.BLACK)

    for color, direction in ((chess.WHITE, 1), (chess.BLACK, -1)):
        own_pawns = board.pieces(chess.PAWN, color)
        rooks = board.pieces(chess.ROOK, color)

        for square in rooks:
            file_mask = chess.BB_FILES[chess.square_file(square)]
            if not all_pawns & file_mask:
                score += direction * 22
            elif not own_pawns & file_mask:
                score += direction * 11

        if len(rooks) >= 2:
            score += direction * 8

    return score


def _bishop_pair_score(board: chess.Board) -> int:
    return 34 * (
        int(len(board.pieces(chess.BISHOP, chess.WHITE)) >= 2)
        - int(len(board.pieces(chess.BISHOP, chess.BLACK)) >= 2)
    )


def _knight_outpost_score(board: chess.Board) -> int:
    score = 0

    for color, direction in ((chess.WHITE, 1), (chess.BLACK, -1)):
        enemy_pawns = board.pieces(chess.PAWN, not color)

        for square in board.pieces(chess.KNIGHT, color):
            rank = _relative_rank(square, color)
            if rank < 3 or not _is_central(square):
                continue

            if not _can_enemy_pawn_attack(square, color, enemy_pawns):
                score += direction * (14 + rank * 3)

    return score


def _king_safety_score(board: chess.Board, phase: int) -> int:
    score = 0

    for color, direction in ((chess.WHITE, 1), (chess.BLACK, -1)):
        king_square = board.king(color)
        if king_square is None:
            continue

        shield = _pawn_shield(board, king_square, color)
        king_ring = chess.BB_KING_ATTACKS[king_square] | chess.BB_SQUARES[king_square]
        attacked_ring_squares = sum(
            1
            for square in chess.scan_reversed(king_ring)
            if board.is_attacked_by(not color, square)
        )
        open_files = _open_files_by_king(board, king_square, color)
        safety_score = shield * 11 - attacked_ring_squares * 9 - open_files * 10
        score += direction * safety_score * phase // MAX_PHASE

    return score


def _pawn_shield(board: chess.Board, king_square: chess.Square, color: chess.Color) -> int:
    king_file = chess.square_file(king_square)
    king_rank = chess.square_rank(king_square)
    target_rank = king_rank + (1 if color == chess.WHITE else -1)

    if not 0 <= target_rank < 8:
        return 0

    return sum(
        bool(
            board.pieces(chess.PAWN, color)
            & chess.BB_SQUARES[chess.square(file_index, target_rank)]
        )
        for file_index in range(max(0, king_file - 1), min(7, king_file + 1) + 1)
    )


def _open_files_by_king(board: chess.Board, king_square: chess.Square, color: chess.Color) -> int:
    king_file = chess.square_file(king_square)
    own_pawns = board.pieces(chess.PAWN, color)
    enemy_pawns = board.pieces(chess.PAWN, not color)
    open_files = 0

    for file_index in range(max(0, king_file - 1), min(7, king_file + 1) + 1):
        file_mask = chess.BB_FILES[file_index]
        if not own_pawns & file_mask:
            open_files += 2 if not enemy_pawns & file_mask else 1

    return open_files


def _is_passed_pawn(square: chess.Square, color: chess.Color, enemy_pawns: chess.Bitboard) -> bool:
    file_index = chess.square_file(square)
    rank_index = chess.square_rank(square)
    files = range(max(0, file_index - 1), min(7, file_index + 1) + 1)

    for enemy_square in enemy_pawns:
        if chess.square_file(enemy_square) not in files:
            continue
        if color == chess.WHITE and chess.square_rank(enemy_square) > rank_index:
            return False
        if color == chess.BLACK and chess.square_rank(enemy_square) < rank_index:
            return False

    return True


def _can_enemy_pawn_attack(
    square: chess.Square,
    color: chess.Color,
    enemy_pawns: chess.Bitboard,
) -> bool:
    rank_shift = 1 if color == chess.WHITE else -1
    target_rank = chess.square_rank(square) + rank_shift

    if not 0 <= target_rank < 8:
        return False

    target_file = chess.square_file(square)
    return any(
        chess.square(enemy_file, target_rank) in enemy_pawns
        for enemy_file in (target_file - 1, target_file + 1)
        if 0 <= enemy_file < 8
    )


def _relative_rank(square: chess.Square, color: chess.Color) -> int:
    rank = chess.square_rank(square)
    return rank if color == chess.WHITE else 7 - rank


def _center_bonus(square: chess.Square) -> int:
    file_distance = abs(2 * chess.square_file(square) - 7)
    rank_distance = abs(2 * chess.square_rank(square) - 7)
    return max(0, 7 - file_distance - rank_distance)


def _edge_penalty(square: chess.Square) -> int:
    file_index = chess.square_file(square)
    rank_index = chess.square_rank(square)
    return int(file_index in (0, 7)) + int(rank_index in (0, 7))


def _long_diagonal_bonus(square: chess.Square) -> int:
    file_index = chess.square_file(square)
    rank_index = chess.square_rank(square)
    return min(file_index, rank_index, 7 - file_index, 7 - rank_index)


def _is_central(square: chess.Square) -> bool:
    return chess.square_file(square) in range(2, 6) and chess.square_rank(square) in range(2, 6)
