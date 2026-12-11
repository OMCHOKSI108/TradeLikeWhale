"""Read-only reference adapter. It never runs notebook code or submits orders."""

from research.catalog.source import ResearchSource

source = ResearchSource("research/notebooks/experiments/LowRiskPortfolioStrategy/portfolio.ipynb")
