"""Read-only reference adapter. It never runs notebook code or submits orders."""
from core.strategies.research_source import ResearchSource

source = ResearchSource('research/notebooks/experiments/AlgorithmicStrategies/Simple_ETF_Strategy.ipynb')
