"""Backtest execution engine and configuration."""
from __future__ import annotations

from .config import (
    BacktestConfig,
    CalendarConfig,
    DataConfig,
    SelectionConfig,
    SizingConfig,
)
from .engine import run_backtest
from .policies import (
    make_daily_predict_policy,
    make_monthly_predict_policy,
    make_weekly_predict_policy,
)

__all__ = [
    "BacktestConfig",
    "CalendarConfig",
    "DataConfig",
    "SelectionConfig",
    "SizingConfig",
    "run_backtest",
    "make_monthly_predict_policy",
    "make_weekly_predict_policy",
    "make_daily_predict_policy",
]
