"""Read-only reference adapter. It never runs notebook code or submits orders."""
from core.strategies.research_source import ResearchSource

source = ResearchSource('research/notebooks/experiments/BreakOutLiquiditySweep/BreakOut_Liquidity_Sweep.ipynb')
