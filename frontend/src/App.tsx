
import { useEffect, useState } from 'react';
import { useStore } from './store';
import { LiquidityHeatmap } from './components/LiquidityHeatmap';
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts';

function App() {
    const updateSocket = useStore((state) => state.updateSocket);
    const sockets = useStore((state) => state.sockets);
    const [selectedSymbol, setSelectedSymbol] = useState<string>("BTCUSDT");

    // History State: Map symbol -> Array of data points
    const [history, setHistory] = useState<Record<string, any[]>>({});

    useEffect(() => {
        const wsUrl = 'ws://localhost:8000/ws';
        const ws = new WebSocket(wsUrl);

        ws.onopen = () => {
            console.log("Connected to Backend WS");
        };

        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                Object.values(data).forEach((snapshot: any) => {
                    updateSocket(snapshot);

                    // Update History (Throttled)
                    setHistory(prev => {
                        const symbol = snapshot.symbol;
                        const prevData = prev[symbol] || [];

                        const lastPoint = prevData[prevData.length - 1];
                        const now = Date.now();

                        // Throttle: 1s
                        if (lastPoint && (now - lastPoint.timestamp) < 1000) {
                            return prev;
                        }

                        const newPoint = {
                            timestamp: now,
                            time: new Date(now).toLocaleTimeString(),
                            funding_spread: snapshot.funding_spread || 0,
                            funding_binance: snapshot.funding_binance || 0,
                            funding_hyperliquid: snapshot.funding_hyperliquid || 0,
                            imbalance_binance: snapshot.imbalance_binance || 0,
                            imbalance_hyperliquid: snapshot.imbalance_hyperliquid || 0,
                            price_mid: (snapshot.price_binance + snapshot.price_hyperliquid) / 2
                        };

                        const newData = [...prevData, newPoint];
                        if (newData.length > 300) newData.shift();

                        return { ...prev, [symbol]: newData };
                    });
                });
            } catch (e) {
                console.error("Parse error", e);
            }
        };

        ws.onclose = () => {
            console.log("Backend WS Disconnected");
        };

        return () => {
            ws.close();
        };
    }, []); // Run ONCE

    const activeData = sockets[selectedSymbol] || {
        symbol: selectedSymbol,
        price_binance: 0,
        price_hyperliquid: 0,
        funding_spread: 0,
        funding_binance: 0,
        funding_hyperliquid: 0,
        imbalance_binance: 0,
        imbalance_hyperliquid: 0,
        heatmap_binance: [],
        heatmap_hyperliquid: []
    };

    const activeHistory = history[selectedSymbol] || [];

    const SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"];

    const separateBids = (levels: any[], midPrice: number) => {
        if (!levels || levels.length === 0) return [];
        return levels.filter(l => l.price < midPrice);
    };

    const separateAsks = (levels: any[], midPrice: number) => {
        if (!levels || levels.length === 0) return [];
        return levels.filter(l => l.price > midPrice);
    };

    return (
        <div className="min-h-screen bg-background text-foreground flex flex-col font-sans selection:bg-primary/20">

            {/* Navigation Bar */}
            <nav className="border-b border-border/40 bg-card/30 backdrop-blur-md sticky top-0 z-50">
                <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
                    <div className="flex items-center gap-4">
                        <div className="p-2 bg-primary/10 rounded-full text-primary">
                            <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 2v20" /><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" /></svg>
                        </div>
                        <h1 className="text-xl font-bold tracking-tight bg-gradient-to-r from-white to-white/70 bg-clip-text text-transparent hidden md:block">
                            Liquidity Sentiment Engine
                        </h1>
                    </div>

                    <div className="flex items-center gap-4">
                        <label className="text-sm text-muted-foreground mr-2">Asset:</label>
                        <div className="relative">
                            <select
                                value={selectedSymbol}
                                onChange={(e) => setSelectedSymbol(e.target.value)}
                                className="appearance-none bg-secondary/50 border border-border hover:border-primary/50 text-foreground py-2 pl-4 pr-10 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/20 transition-all cursor-pointer font-mono text-sm"
                            >
                                {SYMBOLS.map(s => (
                                    <option key={s} value={s}>{s.replace('USDT', '')}</option>
                                ))}
                            </select>
                            <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-2 text-muted-foreground">
                                <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 9l-7 7-7-7"></path></svg>
                            </div>
                        </div>
                    </div>
                </div>
            </nav>

            {/* Main Dashboard - Full Screen */}
            <main className="flex-1 flex flex-col p-6 max-w-7xl mx-auto w-full gap-6">

                {/* Top Pane: Price & Funding */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    {/* Price Card */}
                    <div className="col-span-2 bg-card/40 border border-border/40 rounded-2xl p-6 backdrop-blur-sm relative overflow-hidden flex flex-col justify-between">
                        <div className="absolute top-0 right-0 p-32 bg-primary/5 blur-3xl rounded-full -mt-10 -mr-10 pointer-events-none"></div>

                        <div className="flex justify-between items-start z-10">
                            <div>
                                <h2 className="text-4xl font-extrabold tracking-tight mb-2 flex items-center gap-3">
                                    {activeData.symbol.replace('USDT', '')}
                                    <span className="text-sm font-normal bg-secondary px-2 py-0.5 rounded-md text-muted-foreground border border-white/5">PERP</span>
                                </h2>
                            </div>
                            <div className="text-right">
                                <p className="text-xs uppercase tracking-wider text-muted-foreground mb-1">Funding Spread (HL - BN)</p>
                                <div className={`text-2xl font-mono font-bold ${(activeData.funding_spread || 0) > 0 ? "text-emerald-400" : "text-rose-400"}`}>
                                    {(activeData.funding_spread || 0).toFixed(6)}%
                                </div>
                            </div>
                        </div>

                        <div className="flex items-end gap-12 mt-6 z-10">
                            <div>
                                <p className="text-xs text-muted-foreground mb-1 uppercase">Binance Price</p>
                                <span className="text-3xl font-mono text-foreground">{activeData.price_binance?.toFixed(2)}</span>
                            </div>
                            <div>
                                <p className="text-xs text-muted-foreground mb-1 uppercase">Hyperliquid Price</p>
                                <span className="text-3xl font-mono text-foreground">{activeData.price_hyperliquid?.toFixed(2)}</span>
                            </div>
                        </div>
                    </div>

                    {/* Imbalance Stats (Moved here) */}
                    <div className="bg-card/40 border border-border/40 rounded-2xl p-6 backdrop-blur-sm flex flex-col justify-center gap-4">
                        <div className="flex justify-between items-center border-b border-white/5 pb-2 mb-1">
                            <h3 className="text-sm font-semibold text-muted-foreground uppercase tracking-widest">Imbalance</h3>
                        </div>
                        {/* Imbalance Bars */}
                        <div>
                            <div className="flex justify-between items-center mb-1">
                                <span className="text-xs uppercase text-muted-foreground">Binance</span>
                                <span className={`text-xs font-mono ${(activeData.imbalance_binance || 0) > 0 ? "text-emerald-400" : "text-rose-400"}`}>
                                    {(activeData.imbalance_binance || 0).toFixed(4)}
                                </span>
                            </div>
                            <div className="h-1.5 w-full bg-black/20 rounded-full overflow-hidden">
                                <div
                                    className={`h-full transition-all duration-300 ${(activeData.imbalance_binance || 0) > 0 ? "bg-emerald-500" : "bg-rose-500"}`}
                                    style={{
                                        width: `${Math.min(Math.abs((activeData.imbalance_binance || 0) * 100), 100)}%`,
                                        marginLeft: (activeData.imbalance_binance || 0) < 0 ? 'auto' : '0'
                                    }}
                                />
                            </div>
                        </div>
                        <div>
                            <div className="flex justify-between items-center mb-1">
                                <span className="text-xs uppercase text-muted-foreground">Hyperliquid</span>
                                <span className={`text-xs font-mono ${(activeData.imbalance_hyperliquid || 0) > 0 ? "text-emerald-400" : "text-rose-400"}`}>
                                    {(activeData.imbalance_hyperliquid || 0).toFixed(4)}
                                </span>
                            </div>
                            <div className="h-1.5 w-full bg-black/20 rounded-full overflow-hidden">
                                <div
                                    className={`h-full transition-all duration-300 ${(activeData.imbalance_hyperliquid || 0) > 0 ? "bg-emerald-500" : "bg-rose-500"}`}
                                    style={{
                                        width: `${Math.min(Math.abs((activeData.imbalance_hyperliquid || 0) * 100), 100)}%`
                                    }}
                                />
                            </div>
                        </div>
                    </div>
                </div>

                {/* Middle Pane: Butterfly Chart */}
                <div className="grid grid-cols-1 gap-6">
                    <div className="bg-card/40 border border-border/40 rounded-2xl p-1 backdrop-blur-sm overflow-hidden flex flex-col relative min-h-[300px]">
                        <div className="absolute top-4 left-4 z-10 bg-black/50 backdrop-blur-md px-3 py-1 rounded-md border border-white/10">
                            <span className="text-xs font-medium text-white/80">Liquidity Landscape (Butterfly View)</span>
                        </div>

                        <div className="flex-1 w-full h-full flex items-center justify-center bg-black/40 rounded-xl">
                            <LiquidityHeatmap
                                hlBids={separateBids(activeData.heatmap_hyperliquid || [], activeData.price_hyperliquid)}
                                hlAsks={separateAsks(activeData.heatmap_hyperliquid || [], activeData.price_hyperliquid)}
                                bnBids={separateBids(activeData.heatmap_binance || [], activeData.price_binance)}
                                bnAsks={separateAsks(activeData.heatmap_binance || [], activeData.price_binance)}
                                width={1000}
                                height={300}
                            />
                        </div>
                    </div>
                </div>

                {/* Bottom Pane: Gradual Trend Graphs (History) */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    {/* Funding Rate Trend */}
                    <div className="bg-card/40 border border-border/40 rounded-2xl p-4 backdrop-blur-sm h-[250px] flex flex-col">
                        <h3 className="text-xs font-semibold text-muted-foreground uppercase tracking-widest mb-4">Funding Rate History</h3>
                        <div className="flex-1 w-full min-h-0">
                            <ResponsiveContainer width="100%" height="100%">
                                <LineChart data={activeHistory}>
                                    <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                                    <YAxis domain={['auto', 'auto']} stroke="#666" fontSize={10} tickFormatter={(val) => val.toFixed(6)} />
                                    <Tooltip
                                        contentStyle={{ backgroundColor: '#000', border: '1px solid #333' }}
                                        labelStyle={{ color: '#aaa' }}
                                        isAnimationActive={false}
                                    />
                                    <Line type="monotone" dataKey="funding_binance" stroke="#F6C035" dot={false} strokeWidth={2} name="Binance" isAnimationActive={false} />
                                    <Line type="monotone" dataKey="funding_hyperliquid" stroke="#3ABFF8" dot={false} strokeWidth={2} name="Hyperliquid" isAnimationActive={false} />
                                </LineChart>
                            </ResponsiveContainer>
                        </div>
                    </div>

                    {/* Spread Trend */}
                    <div className="bg-card/40 border border-border/40 rounded-2xl p-4 backdrop-blur-sm h-[250px] flex flex-col">
                        <h3 className="text-xs font-semibold text-muted-foreground uppercase tracking-widest mb-4">Funding Spread Trend</h3>
                        <div className="flex-1 w-full min-h-0">
                            <ResponsiveContainer width="100%" height="100%">
                                <LineChart data={activeHistory}>
                                    <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                                    <YAxis stroke="#666" fontSize={10} tickFormatter={(val) => val.toFixed(6)} />
                                    <Tooltip
                                        contentStyle={{ backgroundColor: '#000', border: '1px solid #333' }}
                                        isAnimationActive={false}
                                    />
                                    <Line type="monotone" dataKey="funding_spread" stroke="#ec4899" dot={false} strokeWidth={2} isAnimationActive={false} />
                                </LineChart>
                            </ResponsiveContainer>
                        </div>
                    </div>
                </div>

            </main>
        </div>
    );
}

export default App;
