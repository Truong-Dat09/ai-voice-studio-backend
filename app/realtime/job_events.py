from __future__ import annotations

import asyncio
from collections import defaultdict
from uuid import UUID

from fastapi import WebSocket

from app.schemas.job_event import JobEvent


class JobEventHub:
    def __init__(self) -> None:
        self._connections: dict[UUID, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, job_id: UUID, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[job_id].add(websocket)

    async def disconnect(self, job_id: UUID, websocket: WebSocket) -> None:
        async with self._lock:
            connections = self._connections.get(job_id)
            if connections is None:
                return

            connections.discard(websocket)
            if not connections:
                self._connections.pop(job_id, None)

    async def publish(self, event: JobEvent) -> None:
        async with self._lock:
            connections = tuple(self._connections.get(event.job_id, ()))

        if not connections:
            return

        payload = event.model_dump(mode="json")
        disconnected: list[WebSocket] = []

        for websocket in connections:
            try:
                await websocket.send_json(payload)
            except RuntimeError:
                disconnected.append(websocket)

        for websocket in disconnected:
            await self.disconnect(event.job_id, websocket)

    async def close_all(self) -> None:
        async with self._lock:
            connections = [
                websocket
                for job_connections in self._connections.values()
                for websocket in job_connections
            ]
            self._connections.clear()

        for websocket in connections:
            try:
                await websocket.close(code=1001)
            except RuntimeError:
                continue

    def connection_count(self, job_id: UUID | None = None) -> int:
        if job_id is not None:
            return len(self._connections.get(job_id, ()))
        return sum(len(connections) for connections in self._connections.values())
