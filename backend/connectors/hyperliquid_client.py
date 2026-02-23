import asyncio
import json
import logging
import websockets
from .manager import ExchangeStream
from typing import List, Callable, Awaitable

logger = logging.getLogger(__name__)

HL_WS_URL = "wss://api.hyperliquid.xyz/ws"

class HyperliquidStream(ExchangeStream):
    def __init__(self, symbols: List[str], callback: Callable[[dict], Awaitable[None]]):
        super().__init__("Hyperliquid", symbols, callback)

    async def connect(self):
        logger.info("Connecting to Hyperliquid WS...")
        async for websocket in websockets.connect(HL_WS_URL):
            try:
                self.running = True
                logger.info("Connected to Hyperliquid. Subscribing...")
                
                # Subscribe to l2Book for each symbol
                for symbol in self.symbols:
                    # Hyperliquid symbols are usually just the coin name e.g. "BTC"
                    coin = symbol.replace("-PERP", "").replace("USDT", "") # Basic normalization
                    
                    sub_l2 = {
                        "method": "subscribe",
                        "subscription": {"type": "l2Book", "coin": coin}
                    }
                    await websocket.send(json.dumps(sub_l2))
                    
                # Subscribe to webData2 (often used for broader market data/funding)
                sub_web = {
                    "method": "subscribe",
                    "subscription": {"type": "webData2", "user": "0x0000000000000000000000000000000000000000"} 
                }
                # note: webData2 requires a user address usually, passing zero address or checking public topic
                # If specific global data is needed, 'activeAssetCtx' or 'allMids' might be better.
                # Sticking to prompt request: 'webData2'
                await websocket.send(json.dumps(sub_web))

                # Subscribe to mids
                sub_mids = {
                    "method": "subscribe",
                    "subscription": {"type": "allMids"}
                }
                await websocket.send(json.dumps(sub_mids))

                async for message in websocket:
                    await self._handle_message(message)
                    
            except websockets.ConnectionClosed:
                logger.warning("Hyperliquid connection closed, Reconnecting...")
                await asyncio.sleep(1)
                continue
            except Exception as e:
                logger.error(f"Hyperliquid WS Error: {e}")
                await asyncio.sleep(1)
