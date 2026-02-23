export type Exchange = "BINANCE" | "HYPERLIQUID";

export interface OrderBookLevel {
    price: number;
    volume: number;
}

export interface LiquiditySentimentSnapshot {
    symbol: string;
    timestamp: number;

    // Prices
    price_binance?: number;
    price_hyperliquid?: number;

    // Funding
    funding_binance?: number;
    funding_hyperliquid?: number;
    funding_spread?: number; // HL - BN

    // Order Book Imbalance
    imbalance_binance?: number;
    imbalance_hyperliquid?: number;

    // Open Interest
    oi_binance?: number;
    oi_hyperliquid?: number;
    oi_delta_binance?: number;
    oi_delta_hyperliquid?: number;

    // Heatmap
    heatmap_binance?: OrderBookLevel[];
    heatmap_hyperliquid?: OrderBookLevel[];
}
