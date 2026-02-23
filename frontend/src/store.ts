import { create } from 'zustand';
import { produce } from 'immer';
import type { LiquiditySentimentSnapshot } from './types/definitions';

interface AppState {
    sockets: Record<string, LiquiditySentimentSnapshot>;
    updateSocket: (data: LiquiditySentimentSnapshot) => void;
}

export const useStore = create<AppState>((set) => ({
    sockets: {},
    updateSocket: (data) => set(produce((state: AppState) => {
        state.sockets[data.symbol] = data;
    })),
}));
