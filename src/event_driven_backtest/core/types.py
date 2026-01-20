"""Type aliases for the event-driven backtest system."""
from __future__ import annotations

from typing import Callable

from .context import Context
from .events import Event

# Core handler type: pure function from (event, context) to (context, new_events)
HandlerFn = Callable[[Event, Context], tuple[Context, list[Event]]]
