
import { create } from 'zustand';
import api from '@/lib/api';

interface BotStats {
    running: boolean;
    daily_pnl: number;
    active_trades: number;
    last_error: string | null;
    balance: number;
    equity: number;
    history: any[];
    open_positions: any[];
}

interface UserConfig {
    daily_loss_limit: number;
    symbols_enabled: string[];
    strategy_params: Record<string, any>;
    is_running: boolean;
}

interface DashboardState {
    stats: BotStats | null;
    config: UserConfig | null;
    availableSymbols: string[]; // List of all tradable symbols
    loading: boolean;
    error: string | null;
    fetchData: () => Promise<void>;
    toggleEngine: () => Promise<void>;
    closeTrade: (ticket: number) => Promise<void>;
    updateConfig: (newConf: UserConfig) => Promise<void>;
}

export const useDashboardStore = create<DashboardState>((set, get) => ({
    stats: null,
    config: null,
    availableSymbols: ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#"],
    loading: false,
    error: null,

    fetchData: async () => {
        try {
            // Keep loading true only on first load if needed, or silent refresh
            // set({ loading: true }); 
            const [sRes, cRes] = await Promise.all([
                api.get('/stats'),
                api.get('/config')
            ]);
            set({ stats: sRes.data, config: cRes.data, error: null });
        } catch (err: any) {
            console.error("Fetch Data Error:", err);
            // Don't clutter UI with connection errors on every poll
        }
    },

    toggleEngine: async () => {
        const { stats } = get();
        try {
            await api.post('/control', { action: stats?.running ? 'stop' : 'start' });
            await get().fetchData();
        } catch (err: any) {
            console.error(err);
        }
    },

    closeTrade: async (ticket: number) => {
        try {
            await api.post('/trade/close', { ticket });
            await get().fetchData();
        } catch (err: any) {
            alert(`Failed to close trade: ${err.response?.data?.detail || err.message}`);
        }
    },

    updateConfig: async (newConf) => {
        try {
            await api.post('/config', newConf);
            set({ config: newConf });
        } catch (err) {
            console.error(err);
        }
    }
}));
