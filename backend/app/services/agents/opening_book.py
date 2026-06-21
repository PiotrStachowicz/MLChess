"""Small weighted opening book shared by every built-in agent.

Lines use UCI, so the book stays independent from notation language and can be
validated against python-chess before a move is returned.  When a game leaves
the book, agents fall back to their configured search/evaluation settings.
"""

import random
from collections import defaultdict
from dataclasses import dataclass

import chess


@dataclass(frozen=True)
class BookLine:
    name: str
    moves: tuple[str, ...]
    weight: int = 1


BOOK_LINES = (
    # Open games: Italian and Ruy Lopez.
    BookLine(
        "Italian Game",
        ("e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "f8c5", "c2c3", "g8f6", "d2d3", "d7d6"),
        3,
    ),
    BookLine(
        "Ruy Lopez",
        ("e2e4", "e7e5", "g1f3", "b8c6", "f1b5", "a7a6", "b5a4", "g8f6", "e1g1", "f8e7"),
        3,
    ),
    # Sicilian Najdorf-style development.
    BookLine(
        "Sicilian Defence",
        ("e2e4", "c7c5", "g1f3", "d7d6", "d2d4", "c5d4", "f3d4", "g8f6", "b1c3", "a7a6"),
        3,
    ),
    # Caro-Kann and French Defence.
    BookLine(
        "Caro-Kann Defence", ("e2e4", "c7c6", "d2d4", "d7d5", "b1c3", "d5e4", "c3e4", "c8f5"), 2
    ),
    BookLine("French Defence", ("e2e4", "e7e6", "d2d4", "d7d5", "b1c3", "g8f6", "c1g5", "f8e7"), 2),
    # Queen's Gambit Declined and Slav Defence.
    BookLine(
        "Queen's Gambit Declined",
        ("d2d4", "d7d5", "c2c4", "e7e6", "b1c3", "g8f6", "c1g5", "f8e7"),
        3,
    ),
    BookLine("Slav Defence", ("d2d4", "d7d5", "c2c4", "c7c6", "b1c3", "g8f6", "g1f3", "d5c4"), 2),
    # English Opening.
    BookLine(
        "English Opening", ("c2c4", "e7e5", "b1c3", "g8f6", "g2g3", "d7d5", "c4d5", "f6d5"), 2
    ),
)


def _build_book() -> dict[tuple[str, ...], list[tuple[str, int]]]:
    book: dict[tuple[str, ...], list[tuple[str, int]]] = defaultdict(list)

    for line in BOOK_LINES:
        for index, move in enumerate(line.moves):
            book[line.moves[:index]].append((move, line.weight))

    return dict(book)


OPENING_BOOK = _build_book()


def choose_book_move(board: chess.Board) -> chess.Move | None:
    """Return weighted legal book move for current move history, if one exists."""
    history = tuple(move.uci() for move in board.move_stack)
    candidates = OPENING_BOOK.get(history, [])
    legal_candidates = [
        (chess.Move.from_uci(move_uci), weight)
        for move_uci, weight in candidates
        if chess.Move.from_uci(move_uci) in board.legal_moves
    ]

    if not legal_candidates:
        return None

    moves, weights = zip(*legal_candidates, strict=True)
    return random.choices(moves, weights=weights, k=1)[0]


def get_opening_name(moves: list[str]) -> str:
    """Return most specific book opening matching completed game's moves."""
    matches: list[tuple[int, BookLine]] = []

    for line in BOOK_LINES:
        matched_moves = 0
        for played_move, book_move in zip(moves, line.moves, strict=False):
            if played_move != book_move:
                break
            matched_moves += 1
        if matched_moves >= 2:
            matches.append((matched_moves, line))

    if not matches:
        return "Other"

    return max(matches, key=lambda match: (match[0], match[1].weight))[1].name
