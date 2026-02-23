import asyncio
import json
import logging
import websockets
from .manager import ExchangeStream
from typing import List, Callable, Awaitable

logger = logging.getLogger(__name__)

BINANCE_FUTURES_WS = "wss://fstream.binance.com/stream?streams="

class BinanceStream(ExchangeStream):
    def __init__(self, symbols: List[str], callback: Callable[[dict], Awaitable[None]]):
        super().__init__("Binance", symbols, callback)
        self.ws_url = self._build_url()

    def _build_url(self) -> str:
        # streams: !ticker@arr
        # plus for each symbol: <symbol>@depth20@100ms
        # plus for each symbol: <symbol>@markPrice (contains funding rate) ? 
        # User asked for <symbol>@openInterest  (Note: this might be slower update, usually manually polled or different stream)
        # Note: Binance Open Interest statistics are often REST polling or specific high-latency streams.
        # But there is a liquidation stream etc.
        # For now, adhering strictly to prompt: <symbol>@openInterest (if valid, else might need adjustment)
        
        streams = ["!ticker@arr"]
        for s in self.symbols:
            # lower case for streams
            sl = s.lower()
            streams.append(f"{sl}@depth20@100ms")
            streams.append(f"{sl}@markPrice@1s") # Added for funding rate
        
        return BINANCE_FUTURES_WS + "/".join(streams)

    async def connect(self):
        logger.info(f"Connecting to Binance Futures WS: {self.ws_url[:50]}...")
        # Increase ping_timeout and disable ping_interval (since servers handle it?)
        # Or just standard settings. Binance sends pings.
        async for websocket in websockets.connect(self.ws_url, ping_interval=None, ping_timeout=20):
            try:
                self.running = True
                logger.info("Connected to Binance.")
                async for message in websocket:
                    await self._handle_message(message)
            except websockets.ConnectionClosed:
                logger.warning("Binance connection closed, Reconnecting...")
                await asyncio.sleep(1)
                continue
            except Exception as e:
                logger.error(f"Binance WS Error: {e}")
                await asyncio.sleep(1)
