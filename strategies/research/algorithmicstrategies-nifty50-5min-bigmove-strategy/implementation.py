"""Read-only reference adapter. It never runs notebook code or submits orders."""
from core.strategies.research_source import ResearchSource

source = ResearchSource('research/notebooks/experiments/AlgorithmicStrategies/NIFTY50_5min_BigMove_Strategy.ipynb')
