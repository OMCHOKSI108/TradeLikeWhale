'use client';

import { useState } from 'react';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '@/lib/api';

export function useStrategiesPageState() {
const queryClient = useQueryClient();
const [selectedStrategy, setSelectedStrategy] = useState<string | null>(null);
const { data: strategiesData, isLoading } = useQuery({
    queryKey: ['strategies'],
    queryFn: () => api.get('/api/strategies').then(res => res.data),
  });
const { data: bestStrategyData } = useQuery({
    queryKey: ['best-strategy'],
    queryFn: () => api.get('/api/strategies/best').then(res => res.data),
  });
const activateStrategyMutation = useMutation({
    mutationFn: (strategyName: string) =>
      api.post(`/api/strategies/${strategyName}/activate`).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['config'] });
      alert('Strategy activated successfully!');
    },
  });
const strategies = strategiesData?.strategies || [];
const handleActivateStrategy = (strategyName: string) => {
    if (confirm(`Activate strategy "${strategyName}"? This will apply its configuration.`)) {
      activateStrategyMutation.mutate(strategyName);
    }
  };
return { queryClient, selectedStrategy, setSelectedStrategy, strategiesData, isLoading, bestStrategyData, activateStrategyMutation, strategies, handleActivateStrategy };
}
