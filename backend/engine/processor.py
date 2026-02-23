
import asyncio
import logging
import time
from common.definitions import Exchange, OrderBook, OrderBookLevel, LiquiditySentimentSnapshot
from engine.analytics import AnalyticsEngine
from engine.throttler import DataThrottler

logger = logging.getLogger(__name__)

class DataProcessor: # Keep class name matching main.py usage (DataProcessor)
    def __init__(self, throttler): # Throttler is passed in main.py
        self.snapshots = {} # Symbol -> Snapshot
        self.analytics = AnalyticsEngine()
        self.throttler = throttler

    def get_or_create_snapshot(self, symbol: str) -> LiquiditySentimentSnapshot:
        if symbol not in self.snapshots:
            self.snapshots[symbol] = LiquiditySentimentSnapshot(
                symbol=symbol,
                timestamp=time.time(),
                price_binance=0.0,
                price_hyperliquid=0.0,
                funding_spread=0.0,
                funding_binance=0.0,
                funding_hyperliquid=0.0,
                imbalance_binance=0.0,
                imbalance_hyperliquid=0.0,
                heatmap_binance=[],
                heatmap_hyperliquid=[]
            )
        return self.snapshots[symbol]

    async def process_binance(self, raw_data: dict, stream: str = ""):
        """
        Routes Binance messages (depth, ticker, markPrice).
        """
        # strict symbol filtering
        ALLOWED_SYMBOLS = {"BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"}
        
        try:
            data = raw_data.get('data')
            stream_name = raw_data.get('stream', '') or stream
            
            if not data:
                return

            if '!ticker@arr' in stream_name:
                for ticker in data:
                    s = ticker['s']
                    if s in ALLOWED_SYMBOLS:
                        snapshot = self.get_or_create_snapshot(s)
                        snapshot.price_binance = float(ticker['c'])
                        await self.throttler.update(s, snapshot)
            
            elif '@depth20' in stream_name:
                symbol = stream_name.split('@')[0].upper()
                if symbol not in ALLOWED_SYMBOLS:
                    return

                # Binance Futures Depth Stream keys are 'b' and 'a'
                # Check both just in case
                bids_data = data.get('b') or data.get('bids', [])
                asks_data = data.get('a') or data.get('asks', [])

                bids = [OrderBookLevel(price=float(b[0]), volume=float(b[1])) for b in bids_data]
                asks = [OrderBookLevel(price=float(a[0]), volume=float(a[1])) for a in asks_data]
                
                book = OrderBook(
                    exchange=Exchange.BINANCE,
                    symbol=symbol,
                    bids=bids,
                    asks=asks,
                    timestamp=time.time()
                )
                
                snapshot = self.get_or_create_snapshot(symbol)
                imbalance = self.analytics.calculate_imbalance(book)
                snapshot.imbalance_binance = imbalance
                snapshot.heatmap_binance = bids + asks 
                
                await self.throttler.update(symbol, snapshot)
            
            elif '@markPrice' in stream_name:
                 # Event: { "e": "markPriceUpdate", "s": "BTCUSDT", "r": "0.00010000", ... }
                 symbol = data['s']
                 if symbol not in ALLOWED_SYMBOLS:
                     return
                 
                 funding_rate = float(data['r'])
                 snapshot = self.get_or_create_snapshot(symbol)
                 snapshot.funding_binance = funding_rate # Store Raw
                 
                 # Update spread
                 if snapshot.funding_hyperliquid is not None:
                     snapshot.funding_spread = snapshot.funding_hyperliquid - snapshot.funding_binance
                 
                 await self.throttler.update(symbol, snapshot)

        except Exception as e:
            logger.error(f"Binance Process Error: {e}")

    async def process_hyperliquid(self, raw_data: dict):
        """
        Routes Hyperliquid messages.
        """
        # Map HL coins (BTC) to our internal symbols (BTCUSDT)
        ALLOWED_COINS = {"BTC", "ETH", "SOL", "BNB", "XRP"}
        
        try:
            channel = raw_data.get('channel')
            data = raw_data.get('data')
            
            if channel == 'l2Book':
                coin = data.get('coin')
                if coin not in ALLOWED_COINS:
                    return
                    
                symbol = f"{coin}USDT"
                
                levels = data.get('levels', [])
                bids_raw = levels[0]
                asks_raw = levels[1]
                
                bids = [OrderBookLevel(price=float(l['px']), volume=float(l['sz'])) for l in bids_raw]
                asks = [OrderBookLevel(price=float(l['px']), volume=float(l['sz'])) for l in asks_raw]
                
                book = OrderBook(
                    exchange=Exchange.HYPERLIQUID,
                    symbol=symbol,
                    bids=bids,
                    asks=asks,
                    timestamp=time.time()
                )
                
                snapshot = self.get_or_create_snapshot(symbol)
                
                # Calculate Mid-Price for Snapshot
                if bids and asks:
                    best_bid = bids[0].price
                    best_ask = asks[0].price
                    snapshot.price_hyperliquid = (best_bid + best_ask) / 2.0
                
                imbalance = self.analytics.calculate_imbalance(book)
                snapshot.imbalance_hyperliquid = imbalance
                snapshot.heatmap_hyperliquid = bids[:20] + asks[:20] 
                
                await self.throttler.update(symbol, snapshot)

            elif channel == 'webData2':
                # Logic for funding
                universe = None
                asset_ctxs = None
                
                if not data: return
                
                if 'spotState' in data:
                    universe = data['spotState'].get('universe')
                elif 'meta' in data and 'universe' in data['meta']:
                     universe = data['meta']['universe']

                if 'assetCtxs' in data:
                     asset_ctxs = data['assetCtxs']
                elif 'spotState' in data and 'assetCtxs' in data['spotState']:
                     # Sometimes parallel
                     pass 
                
                # If we can't find them easily, try generic exploration
                if not universe and 'meta' in data:
                     universe = data['meta'].get('universe')
                     
                if not universe or not asset_ctxs:
                    return

                for idx, coin_meta in enumerate(universe):
                    if idx >= len(asset_ctxs): break
                    
                    coin_name = coin_meta.get('name')
                    if coin_name not in ALLOWED_COINS: continue
                    
                    ctx = asset_ctxs[idx]
                    # ctx has 'funding'
                    if 'funding' in ctx:
                        f = float(ctx['funding'])
                        symbol = f"{coin_name}USDT"
                        snapshot = self.get_or_create_snapshot(symbol)
                        snapshot.funding_hyperliquid = f
                        
                        if snapshot.funding_binance is not None:
                            snapshot.funding_spread = f - snapshot.funding_binance
                        
                        await self.throttler.update(symbol, snapshot)

        except Exception as e:
            logger.error(f"Hyperliquid Process Error: {e}")
