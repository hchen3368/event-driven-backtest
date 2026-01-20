"""Event types for the event-driven backtest system.
from __future__ import annotations

All events are immutable (frozen=True) and ordered by (timestamp, priority) for
use in a priority queue.
"""

from dataclasses import dataclass, field
from datetime import date
from enum import IntEnum


class EventPriority(IntEnum):
    """Event priority levels. Lower number = processed earlier in the day."""

    CORPORATE_ACTION = 10
    DIVIDEND_EX_DATE = 20
    CLIENT_FLOW = 30
    MARKET_DATA = 40
    SIGNAL_GENERATION = 60
    PORTFOLIO_CONSTRUCTION = 80
    TRADE_EXECUTION = 90
    END_OF_DAY = 100


@dataclass(frozen=True, order=True)
class Event:
    """Base event class. Ordered by (timestamp, priority) for priority queue.

    All concrete event types should inherit from this class.
    """

    timestamp: date = field(compare=True)
    priority: EventPriority = field(compare=True)


@dataclass(frozen=True, order=True)
class MarketDataEvent(Event):
    """Start of day - prices available, begin processing."""

    timestamp: date = field(compare=True)
    priority: EventPriority = field(default=EventPriority.MARKET_DATA, compare=True)


@dataclass(frozen=True, order=True)
class SignalGenerationEvent(Event):
    """Time to generate trading signals (model prediction, selection)."""

    timestamp: date = field(compare=True)
    priority: EventPriority = field(default=EventPriority.SIGNAL_GENERATION, compare=True)


@dataclass(frozen=True, order=True)
class PortfolioConstructionEvent(Event):
    """Time to construct target portfolio (sizing)."""

    timestamp: date = field(compare=True)
    priority: EventPriority = field(default=EventPriority.PORTFOLIO_CONSTRUCTION, compare=True)


@dataclass(frozen=True, order=True)
class TradeExecutionEvent(Event):
    """Time to execute trades to reach target portfolio."""

    timestamp: date = field(compare=True)
    priority: EventPriority = field(default=EventPriority.TRADE_EXECUTION, compare=True)


@dataclass(frozen=True, order=True)
class EndOfDayEvent(Event):
    """End of day - finalization, return calculation."""

    timestamp: date = field(compare=True)
    priority: EventPriority = field(default=EventPriority.END_OF_DAY, compare=True)


# Future event types for Phase 2+ extensions
@dataclass(frozen=True, order=True)
class DividendEvent(Event):
    """Dividend payment or ex-date."""

    timestamp: date
    trading_item_id: int = field(default=0, compare=False)
    amount: float = field(default=0.0, compare=False)
    priority: EventPriority = field(default=EventPriority.DIVIDEND_EX_DATE, compare=True)


@dataclass(frozen=True, order=True)
class ClientFlowEvent(Event):
    """Cash contribution or withdrawal."""

    timestamp: date
    amount: float = field(default=0.0, compare=False)  # Positive = contribution, negative = withdrawal
    priority: EventPriority = field(default=EventPriority.CLIENT_FLOW, compare=True)
