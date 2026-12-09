'use client';

import { useCallback, useMemo, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import api from '@/lib/api';

import type {
  BacktestDetail,
  BacktestManifest,
  Dataset,
  LaunchInput,
} from './definitions';

interface CommandState {
  status: string;
  result: { run_id?: string; error?: string } | null;
}

const ACTIVE = ['pending', 'processing', 'running', 'queued'];

export type LaunchStatus = 'idle' | 'queued' | 'running' | 'done' | 'failed';

export function useBacktests() {
  const queryClient = useQueryClient();
  // The dashboard card links here with ?run=<id>. Read it through the router
  // hook rather than window.location, which is stale during a client-side
  // navigation (the new route renders before the URL is committed).
  const searchParams = useSearchParams();
  const queryRunId = searchParams.get('run');
  const [pickedId, setPickedId] = useState<string | null>(null);
  const [commandId, setCommandId] = useState<string | null>(null);
  const [localError, setLocalError] = useState('');
  const [code, setCode] = useState('');
  const [busyFile, setBusyFile] = useState('');

  // Poll the queued command while it is active. Every value below is derived
  // from the query state, so there is no setState-inside-effect cascade.
  const job = useQuery({
    queryKey: ['backtest-job', commandId],
    enabled: Boolean(commandId),
    queryFn: async () =>
      (await api.get<CommandState>(`/api/commands/${commandId}`)).data,
    refetchInterval: query =>
      ACTIVE.includes(query.state.data?.status ?? '') ? 1500 : false,
    refetchOnWindowFocus: false,
  });

  const finishedRunId =
    job.data?.status === 'completed' ? (job.data.result?.run_id ?? null) : null;

  // The run key changes when a job finishes, which refetches the list without
  // an effect. Prefix invalidation (['backtest-runs']) still matches it.
  const runs = useQuery({
    queryKey: ['backtest-runs', finishedRunId ?? 'live'],
    queryFn: async () =>
      (await api.get<{ runs: BacktestManifest[] }>('/api/research/backtests')).data.runs,
  });

  const datasets = useQuery({
    queryKey: ['backtest-datasets'],
    queryFn: async () =>
      (
        await api.get<{ datasets: Dataset[]; presets: string[] }>(
          '/api/research/backtests/datasets',
        )
      ).data,
  });

  // A run the user just launched wins over the id in the URL; a run picked in
  // the dropdown wins over both.
  const activeId = pickedId ?? finishedRunId ?? queryRunId;

  const detail = useQuery({
    queryKey: ['backtest-detail', activeId],
    enabled: Boolean(activeId),
    queryFn: async () =>
      (await api.get<BacktestDetail>(`/api/research/backtests/${activeId}`)).data,
  });

  const launch = useMutation({
    mutationFn: async (input: LaunchInput) =>
      (
        await api.post<{ command_id: string }>('/api/research/jobs', {
          // PDHL is its own engine; the preset values are the trendline presets.
          kind: input.preset === 'pdhl' ? 'pdhl' : 'trendline',
          preset: input.preset,
          symbol: input.symbol,
          timeframe: input.timeframe,
          start: input.start || null,
          end: input.end || null,
          initial_balance: input.initial_balance,
        })
      ).data,
    onSuccess: data => {
      setLocalError('');
      setPickedId(null);
      setCommandId(data.command_id);
      queryClient.invalidateQueries({ queryKey: ['backtest-runs'] });
    },
    onError: (cause: unknown) => {
      setLocalError(cause instanceof Error ? cause.message : 'Could not queue the backtest.');
    },
  });

  const jobStatus = job.data?.status ?? null;
  const status: LaunchStatus =
    jobStatus === 'failed'
      ? 'failed'
      : jobStatus === 'completed'
        ? 'done'
        : commandId
          ? jobStatus === 'running'
            ? 'running'
            : 'queued'
          : launch.isPending
            ? 'queued'
            : 'idle';

  const error = useMemo(() => {
    if (localError) return localError;
    if (jobStatus === 'failed') return job.data?.result?.error ?? 'The backtest worker failed.';
    return '';
  }, [localError, jobStatus, job.data?.result?.error]);

  const loadCode = useCallback(async (runId: string) => {
    setBusyFile('reproduce.sh');
    try {
      const response = await api.get(
        `/api/research/backtests/${runId}/files/reproduce.sh`,
        { responseType: 'text' },
      );
      setCode(String(response.data));
    } finally {
      setBusyFile('');
    }
  }, []);

  const download = useCallback(async (runId: string, name: string) => {
    setBusyFile(name);
    try {
      const response = await api.get(
        `/api/research/backtests/${runId}/files/${name}`,
        { responseType: 'blob' },
      );
      const url = URL.createObjectURL(response.data);
      const link = document.createElement('a');
      link.href = url;
      link.download = name;
      link.click();
      URL.revokeObjectURL(url);
    } finally {
      setBusyFile('');
    }
  }, []);

  const select = useCallback((runId: string | null) => {
    setPickedId(runId);
    setCode('');
  }, []);

  return {
    runs,
    datasets,
    detail,
    launch,
    job,
    status,
    error,
    code,
    busyFile,
    selectedId: activeId,
    select,
    loadCode,
    download,
    setError: setLocalError,
  };
}
