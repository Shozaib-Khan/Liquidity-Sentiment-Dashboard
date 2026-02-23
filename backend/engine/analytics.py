import time
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Deque
from collections import deque
from common.definitions import OrderBook, FundingRate, OpenInterest, OrderBookLevel

class AnalyticsEngine:
    def __init__(self):
        # State for calculation
        self.oi_history: Dict[str, Dict[str, Deque[tuple]]] = {} # {exchange: {symbol: deque[(ts, val)]}}
        self.oi_window_s = 60 # 1 minute for OI Delta
        
    def calculate_imbalance(self, book: OrderBook, depth_pct: float = 0.005) -> float:
        """
        Calculates Order Book Imbalance (I) = (Vb - Va) / (Vb + Va)
        Vb, Va = Cumulative volume within depth_pct (0.5%) of mid price.
        """
        if not book.bids or not book.asks:
            return 0.0
            
        best_bid = book.bids[0].price
        best_ask = book.asks[0].price
        mid_price = (best_bid + best_ask) / 2.0
        
        lower_bound = mid_price * (1 - depth_pct)
        upper_bound = mid_price * (1 + depth_pct)
        
        # Vectorized sum is faster, but simple loop is fine for depth=20
        # Assuming book is sorted (Bids DESC, Asks ASC)
        
        vb = 0.0
        for level in book.bids:
            if level.price >= lower_bound:
                vb += level.volume
            else:
                break
                
        va = 0.0
        for level in book.asks:
            if level.price <= upper_bound:
                va += level.volume
            else:
                break
                
        if vb + va == 0:
            return 0.0
            
        return (vb - va) / (vb + va)

    def calculate_funding_spread(self, funding_hl: float, funding_bn: float) -> float:
        """
        Funding Spread = HL - BN
        """
        return funding_hl - funding_bn

    def update_oi_and_get_delta(self, oi: OpenInterest) -> float:
        """
        Updates OI history and returns the % change over the last minute.
        """
        key = oi.exchange.value
        symbol = oi.symbol
        
        if key not in self.oi_history:
            self.oi_history[key] = {}
        if symbol not in self.oi_history[key]:
            self.oi_history[key][symbol] = deque()
            
        history = self.oi_history[key][symbol]
        now = time.time()
        
        # Add current obs
        history.append((now, oi.value))
        
        # Prune old obs
        while history and history[0][0] < now - self.oi_window_s:
            history.popleft()
            
        if not history:
            return 0.0
            
        # Delta = (Current - Oldest) / Oldest
        oldest_val = history[0][1]
        current_val = history[-1][1]
        
        if oldest_val == 0:
            return 0.0
            
        return (current_val - oldest_val) / oldest_val

