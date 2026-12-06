"use client";
import { useSyncExternalStore } from 'react';

function subscribe(notify: () => void) {
  const timer = setInterval(notify, 1000);
  return () => clearInterval(timer);
}
function snapshot() { return Math.floor(Date.now() / 1000); }
function serverSnapshot() { return 0; }

export default function TimeDisplay() {
  const seconds = useSyncExternalStore(subscribe, snapshot, serverSnapshot);
  return <time className="hidden text-xs tabular-nums text-[var(--muted-foreground)] md:block">
    {seconds ? new Date(seconds * 1000).toLocaleTimeString() : '--:--:--'}
  </time>;
}
