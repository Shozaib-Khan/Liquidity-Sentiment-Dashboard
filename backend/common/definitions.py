from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from enum import Enum

class Exchange(str, Enum):
    BINANCE = "BINANCE"
    HYPERLIQUID = "HYPERLIQUID"

class OrderBookLevel(BaseModel):
    price: float
    volume: float

class OrderBook(BaseModel):
    exchange: Exchange
    symbol: str
    bids: List[OrderBookLevel]
    asks: List[OrderBookLevel]
    timestamp: float

class Ticker(BaseModel):
    exchange: Exchange
    symbol: str
    price: float
    timestamp: float

class FundingRate(BaseModel):
    exchange: Exchange
    symbol: str
    rate: float
    timestamp: float

class OpenInterest(BaseModel):
    exchange: Exchange
    symbol: str
    value: float
    timestamp: float

class LiquiditySentimentSnapshot(BaseModel):
    """
    The unified data object sent to the frontend every 16ms (approx).
    Contains the latest state for a symbol across exchanges.
    """
    symbol: str
    timestamp: float
    
    # Prices
    price_binance: Optional[float] = None
    price_hyperliquid: Optional[float] = None
    
    # Funding
    funding_binance: Optional[float] = None
    funding_hyperliquid: Optional[float] = None
    funding_spread: Optional[float] = None # HL - BN
    
    # Order Book Imbalance (Calculated)
    imbalance_binance: Optional[float] = None
    imbalance_hyperliquid: Optional[float] = None
    
    # Open Interest
    oi_binance: Optional[float] = None
    oi_hyperliquid: Optional[float] = None
    oi_delta_binance: Optional[float] = None # 1m change
    oi_delta_hyperliquid: Optional[float] = None # 1m change

    # L2 Heatmap data (Simplified for bandwidth)
    # We might send this less frequently or heavily compressed
    heatmap_binance: Optional[List[OrderBookLevel]] = None
    heatmap_hyperliquid: Optional[List[OrderBookLevel]] = None
