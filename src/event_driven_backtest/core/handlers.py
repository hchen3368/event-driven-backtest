"""Handler pattern and dispatch system for event processing."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Callable

from ..utils.validation import validate_event_emission
from .context import Context
from .events import EndOfDayEvent, Event
from .types import HandlerFn


@dataclass(frozen=True)
class HandlerSpec:
    """Metadata about a handler for dispatch and validation.

    Attributes:
        name: Human-readable name for the handler
        consumes: Event type this handler processes
        produces: Tuple of event types this handler may emit
        handler: The actual handler function (event, context) -> (context, events)
    """

    name: str
    consumes: type[Event]
    produces: tuple[type[Event], ...]
    handler: HandlerFn


def create_dispatch(handlers: list[HandlerSpec]) -> Callable[[Event, Context], tuple[Context, list[Event]]]:
    """Create a dispatch function from handler specifications.

    Validates DAG constraints at creation time.
    Returns a pure function for event routing.

    Args:
        handlers: List of handler specifications

    Returns:
        Dispatch function that routes events to appropriate handlers

    Raises:
        ValueError: If handlers violate DAG constraints
    """
    # Build lookup: event_type → list of handlers
    handler_map: dict[type[Event], list[HandlerFn]] = defaultdict(list)
    for spec in handlers:
        handler_map[spec.consumes].append(spec.handler)

    # Validate DAG at build time
    _validate_dag(handlers)

    def dispatch(event: Event, context: Context) -> tuple[Context, list[Event]]:
        """Route event to handlers, collect emitted events.

        Args:
            event: Event to process
            context: Current context

        Returns:
            Tuple of (new_context, emitted_events)

        Raises:
            ValueError: If emitted events violate DAG constraints
        """
        all_emitted: list[Event] = []

        for handler in handler_map.get(type(event), []):
            context, emitted = handler(event, context)
            validate_event_emission(event, emitted)  # Runtime DAG check
            all_emitted.extend(emitted)

        return context, all_emitted

    return dispatch


def _validate_dag(handlers: list[HandlerSpec]) -> None:
    """Validate that handler specifications respect DAG constraint.

    Checks that handlers at priority P only produce events with priority > P
    (with exception for terminal EndOfDayEvent).

    Args:
        handlers: List of handler specifications

    Raises:
        ValueError: If any handler violates DAG constraint
    """
    for spec in handlers:
        # Get default priority from event class
        consumes_priority = spec.consumes.__dataclass_fields__["priority"].default

        for produces_type in spec.produces:
            # EndOfDayEvent is always valid (terminal event)
            if produces_type == EndOfDayEvent:
                continue

            produces_priority = produces_type.__dataclass_fields__["priority"].default

            if produces_priority <= consumes_priority:
                raise ValueError(
                    f"Handler '{spec.name}' violates DAG: "
                    f"consumes {spec.consumes.__name__} (priority {consumes_priority}) "
                    f"but produces {produces_type.__name__} (priority {produces_priority})"
                )
