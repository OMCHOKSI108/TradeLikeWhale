"""Read-only reference adapter. It never runs notebook code or submits orders."""

from research.catalog.source import ResearchSource

source = ResearchSource("research/notebooks/experiments/Genetics_Trading_Part_1/strategy_01.ipynb")
