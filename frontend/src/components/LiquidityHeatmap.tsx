import React, { useRef, useEffect } from 'react';
import type { OrderBookLevel } from '../types/definitions';

interface QuadChartProps {
    hlBids: OrderBookLevel[];
    hlAsks: OrderBookLevel[];
    bnBids: OrderBookLevel[];
    bnAsks: OrderBookLevel[];
    width: number;
    height: number;
}

export const LiquidityHeatmap: React.FC<QuadChartProps> = ({ hlBids, hlAsks, bnBids, bnAsks, width, height }) => {
    const canvasRef = useRef<HTMLCanvasElement>(null);

    useEffect(() => {
        const canvas = canvasRef.current;
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        // Clear canvas
        ctx.clearRect(0, 0, width, height);

        // Helper to process data into cumulative points
        const processData = (levels: OrderBookLevel[], isBids: boolean) => {
            const sorted = [...levels].sort((a, b) => isBids ? b.price - a.price : a.price - b.price);
            if (sorted.length === 0) return { points: [], maxVol: 0, mid: 0, maxPct: 0.1 };

            const bestPrice = sorted[0].price;
            let cumVol = 0;
            const points = sorted.map(l => {
                cumVol += l.volume;
                // Calculate % distance from best price
                const pctDiff = Math.abs((l.price - bestPrice) / bestPrice) * 100;
                return {
                    price: l.price,
                    vol: cumVol,
                    pct: pctDiff
                };
            });
            return { points, maxVol: cumVol, mid: bestPrice, maxPct: points[points.length - 1].pct };
        };

        const hlB = processData(hlBids, true);
        const hlA = processData(hlAsks, false);
        const bnB = processData(bnBids, true);
        const bnA = processData(bnAsks, false);

        // Normalize Scales
        // Y-Axis: Find max volume across all 4 quadrants
        const maxVolGlobal = Math.max(hlB.maxVol, hlA.maxVol, bnB.maxVol, bnA.maxVol) || 1;

        // X-Axis: Define a fixed range or max of data. 
        // Using max found ensures all data fits.
        const maxPctGlobal = Math.max(hlB.maxPct, hlA.maxPct, bnB.maxPct, bnA.maxPct) || 0.1;

        const centerY = height / 2;
        const centerX = width / 2;

        // Drawing Helper
        // quadrant: 1=TopRight(HL Ask), 2=TopLeft(HL Bid), 3=BottomLeft(BN Bid), 4=BottomRight(BN Ask)
        const drawQuadrant = (points: { pct: number, vol: number }[], quadrant: 1 | 2 | 3 | 4, color: string) => {
            if (points.length === 0) return;

            ctx.beginPath();
            ctx.moveTo(centerX, centerY); // Start at center

            points.forEach(p => {
                // X calc
                const xOffset = (p.pct / maxPctGlobal) * (width / 2);
                const x = (quadrant === 2 || quadrant === 3)
                    ? centerX - xOffset
                    : centerX + xOffset;

                // Y calc
                const volRatio = p.vol / maxVolGlobal;
                const yOffset = volRatio * (height / 2) * 0.9; // 90% fill
                const y = (quadrant === 1 || quadrant === 2)
                    ? centerY - yOffset // Up
                    : centerY + yOffset; // Down

                ctx.lineTo(x, y);
            });

            // Close shape to axis
            const lastP = points[points.length - 1];
            const endXOffset = (lastP.pct / maxPctGlobal) * (width / 2);
            const endX = (quadrant === 2 || quadrant === 3) ? centerX - endXOffset : centerX + endXOffset;
            ctx.lineTo(endX, centerY);
            ctx.closePath();

            ctx.fillStyle = color.replace('1)', '0.3)').replace('0.8)', '0.3)');
            ctx.fill();
            ctx.strokeStyle = color;
            ctx.lineWidth = 2;
            ctx.stroke();
        };

        // Draw Axes
        ctx.strokeStyle = '#444';
        ctx.lineWidth = 1;
        ctx.setLineDash([2, 4]); // Dashed grid
        ctx.beginPath();
        ctx.moveTo(0, centerY);
        ctx.lineTo(width, centerY); // Horizontal Axis
        ctx.moveTo(centerX, 0);
        ctx.lineTo(centerX, height); // Vertical Axis
        ctx.stroke();
        ctx.setLineDash([]); // Reset

        // Draw Quadrants
        // Top Left: HL Bids (Green)
        drawQuadrant(hlB.points, 2, 'rgba(16, 185, 129, 1)'); // Emerald

        // Top Right: HL Asks (Red)
        drawQuadrant(hlA.points, 1, 'rgba(244, 63, 94, 1)'); // Rose

        // Bottom Left: BN Bids (Green)
        drawQuadrant(bnB.points, 3, 'rgba(16, 185, 129, 1)');

        // Bottom Right: BN Asks (Red)
        drawQuadrant(bnA.points, 4, 'rgba(244, 63, 94, 1)');

        // Labels
        ctx.fillStyle = '#aaa';
        ctx.font = '10px monospace';

        // Quadrant Labels
        ctx.textAlign = 'left';
        ctx.fillText("HYPERLIQUID", 10, 20);
        ctx.textAlign = 'left';
        ctx.fillText("BINANCE", 10, height - 10);

        ctx.textAlign = 'center';
        ctx.fillText("BIDS ←", width * 0.25, centerY + 3);
        ctx.fillText("→ ASKS", width * 0.75, centerY + 3);

        // Center Price Label
        ctx.fillStyle = '#fff';
        ctx.fillText("MID PRICE (0%)", centerX, centerY - 6);

    }, [hlBids, hlAsks, bnBids, bnAsks, width, height]);

    return (
        <canvas
            ref={canvasRef}
            width={width}
            height={height}
            className="w-full h-full"
        />
    );
};
