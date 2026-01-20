"""Handler implementations for the backtest framework."""
from __future__ import annotations

from .end_of_day import make_end_of_day_handler
from .execution import make_execution_handler
from .market_data import make_market_data_handler
from .portfolio import make_portfolio_handler
from .signal import make_signal_handler

__all__ = [
    "make_market_data_handler",
    "make_signal_handler",
    "make_portfolio_handler",
    "make_execution_handler",
    "make_end_of_day_handler",
]
