"""Read-only reference adapter. It never runs notebook code or submits orders."""
from core.strategies.research_source import ResearchSource

source = ResearchSource('research/notebooks/experiments/Transformers_Trading_01/Transformer_Trading.ipynb')
