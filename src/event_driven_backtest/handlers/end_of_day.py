"""End-of-day handler for finalization and return calculation."""
from __future__ import annotations

from ..core import Context, EndOfDayEvent, HandlerSpec


def make_end_of_day_handler() -> HandlerSpec:
    """Create handler for end-of-day processing.

    Responsibilities:
    1. Calculate daily return
    2. Store portfolio value in history
    3. Clear iteration state for next day (implicit - handled by engine)
    4. No events emitted (terminal handler)

    Returns:
        HandlerSpec for end-of-day processing
    """

    def handle(event: EndOfDayEvent, context: Context) -> tuple[Context, list]:
        as_of_date = event.timestamp

        # Calculate daily return
        current_value = context.persistent.positions.total_value()
        previous_positions = context.persistent.previous_positions

        if previous_positions is not None:
            previous_value = previous_positions.total_value()
            if previous_value > 0:
                daily_return = (current_value - previous_value) / previous_value
            else:
                daily_return = 0.0
        else:
            daily_return = 0.0

        # Store in history
        context = context.with_persistent(
            daily_values=(*context.persistent.daily_values, (as_of_date, current_value))
        )

        # Terminal: no events emitted
        return context, []

    return HandlerSpec(
        name="end_of_day",
        consumes=EndOfDayEvent,
        produces=(),
        handler=handle,
    )
