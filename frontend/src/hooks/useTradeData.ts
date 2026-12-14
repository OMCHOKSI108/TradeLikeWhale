import type { UserConfiguration } from '@/lib/domain';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '@/lib/api';

// Fetch Types
export interface Trade {
    ticket: number;
    symbol: string;
    type: string;
    volume: number;
    price: number;
    sl: number;
    tp: number;
    profit: number;
    time: string;
}

export interface StatsResponse {
    mode?: "paper" | "live";
    stale?: boolean;
    running: boolean;
    daily_pnl: number;
    active_trades: number;
    balance: number;
    equity: number;
    history: Trade[];
    open_positions: Trade[];
    last_error?: string;
}

// Queries
export const useBotStats = () => {
    return useQuery<StatsResponse>({
        queryKey: ['stats'],
        queryFn: async () => {
            const res = await api.get('/stats');
            return res.data;
        },
        refetchInterval: 2000, // Poll every 2s
    });
};

export const useConfig = () => {
    return useQuery({
        queryKey: ['config'],
        queryFn: async () => {
            const res = await api.get<UserConfiguration>('/config');
            return res.data;
        }
    });
};

// Mutations
export const useControlBot = () => {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: async (action: 'start' | 'stop') => {
            const res = await api.post('/control', { action });
            return res.data;
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['stats'] });
            queryClient.invalidateQueries({ queryKey: ['config'] });
        }
    });
};

export const useCloseTrade = () => {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: async (ticket: number) => {
            const res = await api.post('/trade/close', { ticket });
            return res.data;
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['stats'] });
        }
    });
};

export const useModifyTrade = () => {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: async ({ ticket, sl, tp }: { ticket: number, sl: number, tp: number }) => {
            const res = await api.post(`/trade/modify/${ticket}`, null, {
                params: { sl, tp }
            });
            return res.data;
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['stats'] });
        }
    });
};

export const useCloseAllTrades = () => {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: async () => {
            const res = await api.post('/trade/close-all');
            return res.data;
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['stats'] });
        }
    });
};

export const useUpdateConfig = () => {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: async (newConfig: UserConfiguration) => {
            const res = await api.post('/config', newConfig);
            return res.data;
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['config'] });
        }
    });
};
