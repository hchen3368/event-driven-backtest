"""Core components of the event-driven backtest framework."""
from __future__ import annotations

from .context import Context, IterationState, PersistentState, Positions
from .events import (
    ClientFlowEvent,
    DividendEvent,
    EndOfDayEvent,
    Event,
    EventPriority,
    MarketDataEvent,
    PortfolioConstructionEvent,
    SignalGenerationEvent,
    TradeExecutionEvent,
)
from .handlers import HandlerSpec, create_dispatch
from .types import HandlerFn

__all__ = [
    # Context
    "Context",
    "IterationState",
    "PersistentState",
    "Positions",
    # Events
    "Event",
    "EventPriority",
    "MarketDataEvent",
    "SignalGenerationEvent",
    "PortfolioConstructionEvent",
    "TradeExecutionEvent",
    "EndOfDayEvent",
    "DividendEvent",
    "ClientFlowEvent",
    # Handlers
    "HandlerFn",
    "HandlerSpec",
    "create_dispatch",
]
