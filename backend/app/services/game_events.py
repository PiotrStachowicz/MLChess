from collections import defaultdict
from uuid import UUID

from fastapi import WebSocket

from app.services.game_service import GameAccessError, GameNotFoundError, GameService


class GameEventBroker:
    """Keeps live multiplayer clients in sync with server-pushed game state."""

    def __init__(self) -> None:
        self._listeners: dict[UUID, dict[WebSocket, UUID]] = defaultdict(dict)

    async def connect(
        self,
        websocket: WebSocket,
        game_id: UUID,
        player_id: UUID,
        game_service: GameService,
    ) -> None:
        game_service.get_game(game_id, player_id)
        await websocket.accept()
        self._listeners[game_id][websocket] = player_id
        await self._send_state(websocket, game_id, player_id, game_service)

    def disconnect(self, websocket: WebSocket, game_id: UUID) -> None:
        listeners = self._listeners.get(game_id)
        if listeners is None:
            return
        listeners.pop(websocket, None)
        if not listeners:
            self._listeners.pop(game_id, None)

    async def publish(self, game_id: UUID, game_service: GameService) -> None:
        listeners = self._listeners.get(game_id, {})
        for websocket, player_id in list(listeners.items()):
            try:
                await self._send_state(websocket, game_id, player_id, game_service)
            except (GameAccessError, GameNotFoundError):
                self.disconnect(websocket, game_id)
            except RuntimeError:
                self.disconnect(websocket, game_id)

    @staticmethod
    async def _send_state(
        websocket: WebSocket,
        game_id: UUID,
        player_id: UUID,
        game_service: GameService,
    ) -> None:
        game = game_service.get_game(game_id, player_id)
        moves = game_service.get_moves(game_id, player_id)
        await websocket.send_json(
            {
                "game": game.model_dump(mode="json"),
                "moves": [move.model_dump(mode="json") for move in moves],
            }
        )
