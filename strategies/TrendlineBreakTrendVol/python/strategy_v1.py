"""Canonical bundle entry point for the shared trendline live adapter."""

from core.strategies.trendline.implementation import TrendlineStrategy

Strategy = TrendlineStrategy

__all__ = ["Strategy", "TrendlineStrategy"]
