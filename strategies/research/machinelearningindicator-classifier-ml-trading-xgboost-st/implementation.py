"""Read-only reference adapter. It never runs notebook code or submits orders."""
from core.strategies.research_source import ResearchSource

source = ResearchSource('research/notebooks/experiments/MachineLearningIndicator_Classifier/ml_trading_xgboost_St.ipynb')
