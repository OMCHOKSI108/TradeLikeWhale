"""Read-only reference adapter. It never runs notebook code or submits orders."""

from research.catalog.source import ResearchSource

source = ResearchSource("research/notebooks/experiments/Python_MT5_Connect/MT5_connect.ipynb")
