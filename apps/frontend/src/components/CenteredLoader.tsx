'use client';

import { LoaderCircle } from 'lucide-react';

interface CenteredLoaderProps {
  label?: string;
}

export default function CenteredLoader({ label = 'Loading…' }: CenteredLoaderProps) {
  return (
    <div className="flex min-h-[360px] w-full items-center justify-center bg-[var(--terminal-gray-50)] overflow-x-hidden">
      <div
        className="flex flex-col items-center gap-3 text-[var(--terminal-gray-600)]"
        role="status"
        aria-live="polite"
      >
        <LoaderCircle
          className="h-10 w-10 animate-spin text-[var(--terminal-orange)]"
          strokeWidth={2}
          aria-hidden="true"
        />
        <span className="text-sm">{label}</span>
      </div>
    </div>
  );
}
