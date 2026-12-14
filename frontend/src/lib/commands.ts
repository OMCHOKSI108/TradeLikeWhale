import type { AxiosInstance } from 'axios';

export async function awaitCommand(api: AxiosInstance, identifier: string) {
  for (let attempt = 0; attempt < 30; attempt++) {
    const response = await api.get<{ status: string; result: { error?: string } }>(`/api/commands/${identifier}`);
    if (response.data.status === 'completed') return response.data.result;
    if (['failed', 'unknown'].includes(response.data.status)) {
      throw new Error(response.data.result.error ?? 'Worker command failed.');
    }
    await new Promise(resolve => setTimeout(resolve, 300));
  }
  throw new Error('Command is still queued. Check worker status before submitting again.');
}
