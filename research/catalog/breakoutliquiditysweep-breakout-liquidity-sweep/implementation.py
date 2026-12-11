"""Read-only reference adapter. It never runs notebook code or submits orders."""

from research.catalog.source import ResearchSource

source = ResearchSource(
    "research/notebooks/experiments/BreakOutLiquiditySweep/BreakOut_Liquidity_Sweep.ipynb"
)
