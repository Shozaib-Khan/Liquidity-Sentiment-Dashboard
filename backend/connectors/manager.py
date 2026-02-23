import asyncio
import json
import logging
import websockets
from abc import ABC, abstractmethod
from typing import List, Callable, Awaitable

logger = logging.getLogger(__name__)

class ExchangeStream(ABC):
    def __init__(self, name: str, symbols: List[str], callback: Callable[[dict], Awaitable[None]]):
        self.name = name
        self.symbols = symbols
        self.callback = callback
        self.running = False

    @abstractmethod
    async def connect(self):
        pass

    async def _handle_message(self, message: str):
        try:
            data = json.loads(message)
            await self.callback(data)
        except Exception as e:
            logger.error(f"Error parsing message from {self.name}: {e}")

class WebSocketManager:
    def __init__(self):
        self.streams: List[ExchangeStream] = []

    def add_stream(self, stream: ExchangeStream):
        self.streams.append(stream)

    async def start(self):
        await asyncio.gather(*(stream.connect() for stream in self.streams))
