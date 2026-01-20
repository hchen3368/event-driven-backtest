"""Event-Driven Backtest Framework.
from __future__ import annotations

A pure functional programming event-driven backtesting framework for
quantitative trading strategies.
"""

from .__version__ import __version__
from .backtest import (
    BacktestConfig,
    CalendarConfig,
    DataConfig,
    SelectionConfig,
    SizingConfig,
)
from .core import (
    Context,
    EndOfDayEvent,
    Event,
    EventPriority,
    HandlerFn,
    IterationState,
    MarketDataEvent,
    PersistentState,
    PortfolioConstructionEvent,
    Positions,
    SignalGenerationEvent,
    TradeExecutionEvent,
)

__all__ = [
    "__version__",
    # Core
    "Context",
    "IterationState",
    "PersistentState",
    "Positions",
    "Event",
    "EventPriority",
    "MarketDataEvent",
    "SignalGenerationEvent",
    "PortfolioConstructionEvent",
    "TradeExecutionEvent",
    "EndOfDayEvent",
    "HandlerFn",
    # Config
    "BacktestConfig",
    "CalendarConfig",
    "DataConfig",
    "SelectionConfig",
    "SizingConfig",
]
