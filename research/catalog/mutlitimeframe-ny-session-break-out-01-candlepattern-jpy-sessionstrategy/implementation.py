"""Read-only reference adapter. It never runs notebook code or submits orders."""

from research.catalog.source import ResearchSource

source = ResearchSource(
    "research/notebooks/experiments/MutliTimeframe_NY_Session_Break_Out/01_CandlePattern_JPY_SessionStrategy.ipynb"
)
