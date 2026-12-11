"""Rolling drawdown circuit breaker (O(1) amortised).

The rule: if equity falls ``drawdown_pause_pct`` below its highest value in the
last ``drawdown_window_days``, stop new entries until the next Monday UTC.
Existing positions keep their stops and targets.

A monotonic deque keeps the window maximum without scanning the window on every
bar, which matters because the portfolio grid runs this over ~10^5 bars per
configuration.
"""

from collections import deque

import pandas as pd

from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams


def next_monday(ts: pd.Timestamp) -> pd.Timestamp:
    """First Monday 00:00 UTC strictly after ``ts``."""
    day = ts.tz_convert("UTC").normalize() if ts.tzinfo else ts.normalize()
    ahead = (7 - day.weekday()) % 7 or 7
    return day + pd.Timedelta(days=ahead)


class DrawdownBreaker:
    def __init__(self, params: TrendlineParams) -> None:
        self.enabled = params.drawdown_pause_pct > 0
        self.threshold = 1.0 - params.drawdown_pause_pct
        self.window_ns = int(params.drawdown_window_days * 86_400 * 10**9)
        # (timestamp_ns, equity), monotonically decreasing equity.
        self._window: deque[tuple[int, float]] = deque()
        self.pause_until_ns: int | None = None

    @property
    def paused(self) -> bool:
        return self.pause_until_ns is not None

    def clear_if_expired(self, stamp_ns: int) -> None:
        if self.pause_until_ns is not None and stamp_ns >= self.pause_until_ns:
            self.pause_until_ns = None

    def update(self, stamp, stamp_ns: int, equity: float) -> None:
        """Call once per closed bar, after the equity mark is known."""
        if not self.enabled:
            return
        cutoff = stamp_ns - self.window_ns
        while self._window and self._window[0][0] < cutoff:
            self._window.popleft()
        peak = self._window[0][1] if self._window else equity
        if equity <= peak * self.threshold and self.pause_until_ns is None:
            self.pause_until_ns = int(next_monday(stamp).value)
        while self._window and self._window[-1][1] <= equity:
            self._window.pop()
        self._window.append((stamp_ns, equity))


__all__ = ["DrawdownBreaker", "next_monday"]
