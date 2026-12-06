import { isAxiosError } from 'axios';

export function errorMessage(error: unknown): string {
  if (isAxiosError<{ detail?: string }>(error)) return error.response?.data.detail ?? error.message;
  return error instanceof Error ? error.message : 'The operation failed.';
}
