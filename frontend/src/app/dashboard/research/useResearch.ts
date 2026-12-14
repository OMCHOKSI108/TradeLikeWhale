'use client';

import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import api from '@/lib/api';

export interface ResearchInput {
  kind: string;
  symbol: string;
  timeframe: string;
  candles: number;
  trials: number;
  seed: number;
  initial_balance?: number;
  parameters: Record<string, unknown>;
}
interface Job { id: string; status: string; result: { report?: string; error?: string }; }
interface Report { name: string; bytes: number; }

export function useResearch() {
  const [jobId, setJobId] = useState<string | null>(null);
  const [preview, setPreview] = useState<string>('');
  const queryClient = useQueryClient();
  const reports = useQuery({ queryKey: ['research-reports'], queryFn: async () =>
    (await api.get<{ reports: Report[] }>('/api/reports')).data.reports });
  const job = useQuery({ queryKey: ['research-job', jobId], enabled: Boolean(jobId),
    queryFn: async () => (await api.get<Job>(`/api/commands/${jobId}`)).data,
    refetchInterval: query => ['pending', 'processing'].includes(query.state.data?.status ?? '') ? 1500 : false });
  const submit = useMutation({ mutationFn: async (input: ResearchInput) =>
    (await api.post<{ command_id: string }>('/api/research/jobs', input)).data,
    onSuccess: data => { setJobId(data.command_id); queryClient.invalidateQueries({ queryKey: ['research-reports'] }); } });
  const openReport = async (name: string) => {
    const response = await api.get(`/api/reports/${encodeURIComponent(name)}`, { responseType: 'text' });
    setPreview(String(response.data));
  };
  const download = async (name: string) => {
    const response = await api.get(`/api/reports/${encodeURIComponent(name)}`, { responseType: 'blob' });
    const url = URL.createObjectURL(response.data);
    const link = document.createElement('a'); link.href = url; link.download = name; link.click();
    URL.revokeObjectURL(url);
  };
  return { reports, job, submit, openReport, download, preview };
}
