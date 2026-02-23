import asyncio
import logging
import json
import uvloop
from connectors.manager import WebSocketManager
from connectors.binance_client import BinanceStream
from connectors.hyperliquid_client import HyperliquidStream
from engine.throttler import DataThrottler
from common.definitions import LiquiditySentimentSnapshot

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("Main")

# Top tickers target
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"] # Start with top 5 for testing

from engine.processor import DataProcessor

from aiohttp import web, WSMsgType

# Store active frontend connections
frontend_connections = set()

async def ws_handler(request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    
    frontend_connections.add(ws)
    logger.info("Frontend connected")
    
    try:
        async for msg in ws:
            pass # We only push data, don't expect messages
    finally:
        frontend_connections.remove(ws)
        logger.info("Frontend disconnected")
    return ws

async def emit_ui_update(snapshot: dict):
    """
    Callback from DataThrottler.
    Sends the 16ms snapshot to the Frontend (via local WS).
    """
    if not frontend_connections:
        return
        
    # Serialize once
    # Use default=str to handle any non-serializable objects if necessary
    try:
        # Convert Pydantic objects to dict if they are not already
        # snapshot is Dict[str, LiquiditySentimentSnapshot]
        # We need to serialize the whole buffer
        
        # Pydantic v2 has model_dump(), v1 has dict()
        # Assuming v2 or compatible
        payload = {}
        for k, v in snapshot.items():
            if hasattr(v, 'model_dump'):
                payload[k] = v.model_dump()
            elif hasattr(v, 'dict'):
                payload[k] = v.dict()
            else:
                payload[k] = v
                
        message = json.dumps(payload)
    except Exception as e:
        logger.error(f"Serialization error: {e}")
        return

    # Broadcast
    for ws in list(frontend_connections):
        try:
            await ws.send_str(message)
        except Exception as e:
            logger.error(f"WS Send error: {e}")

async def start_server():
    app = web.Application()
    app.add_routes([web.get('/ws', ws_handler)])
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, 'localhost', 8000)
    await site.start()
    logger.info("WebSocket Server started on ws://localhost:8000/ws")

async def main():
    try:
        import uvloop
        asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
    except ImportError:
        logger.warning("uvloop not found, using default asyncio loop")

    # Start WS Server
    await start_server()

    # 1. Initialize Throttler
    throttler = DataThrottler(interval_ms=16, emit_callback=emit_ui_update)
    
    # 2. Initialize Data Processor
    processor = DataProcessor(throttler)

    # 3. Define Handlers
    async def handle_binance(data: dict):
        # logger.info(f"Binance Data: {str(data)[:50]}")
        await processor.process_binance(data)

    async def handle_hyperliquid(data: dict):
        # logger.info(f"HL Data: {str(data)[:50]}")
        await processor.process_hyperliquid(data)
    
    # 4. Initialize WebSocket Manager
    ws_manager = WebSocketManager()
    
    # Add Binance
    ws_manager.add_stream(BinanceStream(SYMBOLS, handle_binance))
    
    # Add Hyperliquid (Map symbols: BTCUSDT -> BTC)
    hl_symbols = [s.replace("USDT", "") for s in SYMBOLS]
    ws_manager.add_stream(HyperliquidStream(hl_symbols, handle_hyperliquid))
    
    # 5. Run everything
    await asyncio.gather(
        throttler.start(),
        ws_manager.start()
    )

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
