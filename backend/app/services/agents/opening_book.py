"""Opening-book loader shared by built-in agents."""

import json
import random
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import chess


@dataclass(frozen=True)
class BookLine:
    name: str
    moves: tuple[str, ...]
    weight: int = 1


def _load_book_lines() -> tuple[BookLine, ...]:
    path = Path(__file__).resolve().parents[2] / "data" / "openings.json"
    return tuple(
        BookLine(item["name"], tuple(item["moves"]), int(item.get("weight", 1)))
        for item in json.loads(path.read_text(encoding="utf-8"))
    )


BOOK_LINES = _load_book_lines()


def _build_book() -> dict[tuple[str, ...], list[tuple[str, int]]]:
    book: dict[tuple[str, ...], list[tuple[str, int]]] = defaultdict(list)
    for line in BOOK_LINES:
        for index, move in enumerate(line.moves):
            book[line.moves[:index]].append((move, line.weight))
    return dict(book)


OPENING_BOOK = _build_book()


def choose_book_move(board: chess.Board) -> chess.Move | None:
    history = tuple(move.uci() for move in board.move_stack)
    legal_candidates = [
        (chess.Move.from_uci(move_uci), weight)
        for move_uci, weight in OPENING_BOOK.get(history, [])
        if chess.Move.from_uci(move_uci) in board.legal_moves
    ]
    if not legal_candidates:
        return None

    moves, weights = zip(*legal_candidates, strict=True)
    return random.choices(moves, weights=weights, k=1)[0]


def get_opening_name(moves: list[str]) -> str:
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
