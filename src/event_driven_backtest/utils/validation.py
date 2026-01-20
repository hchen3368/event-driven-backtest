"""Validation functions for event system and DAG constraints."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..core import Event


def validate_event_emission(source: "Event", emitted: list["Event"]) -> None:
    """Validate that emitted events respect DAG constraint.

    Rule: A handler at priority P can only emit events with priority > P
    for the same day. This prevents infinite loops and guarantees termination.

    Args:
        source: The event that triggered the handler
        emitted: List of events emitted by the handler

    Raises:
        ValueError: If any emitted event violates DAG constraint
    """
    for event in emitted:
        if event.timestamp == source.timestamp:
            if event.priority <= source.priority:
                raise ValueError(
                    f"DAG violation: {type(source).__name__} (priority {source.priority}) "
                    f"cannot emit {type(event).__name__} (priority {event.priority}) "
                    f"on same day. Emitted events must have higher priority."
                )
