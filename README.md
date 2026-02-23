# Liquidity Sentiment Engine

A real-time dashboard that pulls live data from **Binance** and **Hyperliquid** at the same time, crunches it, and shows you what the market looks like - side by side - right now.

---

## What It Does

- Streams live **order book depth** and **funding rates** from both exchanges
- Calculates **order book imbalance** — whether more money is sitting on the buy or sell side
- Tracks the **funding rate spread** between Hyperliquid and Binance
- Displays a **butterfly heatmap** showing liquidity depth from both exchanges
- Plots **live trend charts** for funding rates and spread over time
- Supports 5 tokens: **BTC, ETH, SOL, BNB, XRP**

---

## How It Works

```
Binance WS ──────┐
                 ├──► DataProcessor ──► DataThrottler (60fps) ──► Backend WS Server
Hyperliquid WS ──┘                         (16ms emit)                   │
                                                                          │
                                                                    React Frontend
                                                                          │
                                                          ┌───────────────┼───────────────┐
                                                          │               │               │
                                                   Price Card     Butterfly Chart   Trend Graphs
                                                   Imbalance    (Order Book Depth)  (Funding History)
```

### Data Flow

1. **Connectors** (`backend/connectors/`) open WebSocket connections to both exchanges and stream raw messages.
2. **DataProcessor** (`backend/engine/processor.py`) routes each message — ticker prices, order book depth, funding rates — to the right snapshot.
3. **AnalyticsEngine** (`backend/engine/analytics.py`) calculates imbalance using this formula:

   > `Imbalance = (Buy Volume − Sell Volume) / (Buy Volume + Sell Volume)`
   >
   > Measured within 0.5% of the mid price. Range: −1 (all sells) to +1 (all buys).

4. **DataThrottler** (`backend/engine/throttler.py`) buffers all updates and emits a clean snapshot every **16ms** (~60fps) to avoid spamming the UI.
5. **Backend WS Server** broadcasts the snapshot over a local WebSocket at `ws://localhost:8000/ws`.
6. **React Frontend** (`frontend/src/`) connects, updates state, and renders everything live.

---

## Project Structure

```
liquidity-sentiment-engine/
├── backend/
│   ├── main.py                    # Entry point — wires everything together
│   ├── requirements.txt           # Python dependencies
│   ├── connectors/
│   │   ├── manager.py             # WebSocket manager (runs all streams)
│   │   ├── binance_client.py      # Binance Futures WS connector
│   │   └── hyperliquid_client.py  # Hyperliquid WS connector
│   └── engine/
│       ├── processor.py           # Routes and parses raw data
│       ├── analytics.py           # Imbalance + funding spread calculations
│       └── throttler.py          # 60fps data emitter
└── frontend/
    ├── src/
    │   ├── App.tsx                # Main dashboard UI
    │   ├── store.ts               # Global state (Zustand)
    │   ├── types/                 # TypeScript types
    │   └── components/
    │       └── LiquidityHeatmap   # Butterfly chart component
    └── package.json
```

---

## What's on the Dashboard

| Section | What It Shows |
|---|---|
| **Price Card** | Live prices from Binance and Hyperliquid |
| **Funding Spread** | Hyperliquid rate minus Binance rate. Green = HL higher, Red = HL lower |
| **Imbalance Bars** | Buy/sell pressure on each exchange. Green = more buyers, Red = more sellers |
| **Butterfly Chart** | Order book depth from both exchanges visualised side by side |
| **Funding Rate Chart** | Historical funding rate for both exchanges over last ~5 mins |
| **Spread Trend Chart** | How the funding spread has moved over time |

---

![alt text](image.png)

## Setup

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

Runs on `ws://localhost:8000/ws`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Opens at `http://localhost:5173`

---

## Tech Stack

| Layer | Tech |
|---|---|
| Backend | Python, asyncio, aiohttp, websockets, uvloop |
| Data Models | Pydantic |
| Analytics | NumPy, Pandas |
| Frontend | React + TypeScript (Vite) |
| Charts | Recharts |
| Styling | Tailwind CSS |
