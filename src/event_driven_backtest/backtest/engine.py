"""Backtest execution engine with two-level loop structure."""
from __future__ import annotations

import heapq
from datetime import date
from typing import Iterator

from ..core import Context, HandlerSpec, IterationState, MarketDataEvent, create_dispatch


def run_backtest(
    context: Context,
    handlers: list[HandlerSpec],
    dates: Iterator[date],
) -> Context:
    """Run the event-driven backtest.

    Two-level structure:
    - Outer loop: Iterate over trading days
    - Inner loop: Process all events for today via priority queue

    Args:
        context: Initial context with config, registry, and initial positions
        handlers: List of handler specifications
        dates: Iterator over trading dates

    Returns:
        Final context with all results
    """
    # Create dispatch function
    dispatch = create_dispatch(handlers)

    # Outer loop: iterate over trading days
    for as_of_date in dates:
        # Reset iteration state for new day
        context = context.with_iteration(
            as_of_date=as_of_date,
            selection=None,
            desired_weights=None,
            trades_executed=None,
        )

        # Initialize event queue with MarketDataEvent
        queue: list = [MarketDataEvent(timestamp=as_of_date)]
        heapq.heapify(queue)

        # Inner loop: process all events for today
        while queue:
            event = heapq.heappop(queue)

            # Dispatch event to handlers
            context, new_events = dispatch(event, context)

            # Add new events to queue (same-day only; future events would go elsewhere)
            for new_event in new_events:
                if new_event.timestamp == as_of_date:
                    heapq.heappush(queue, new_event)
                # Future event scheduling (Phase 2+)
                # else:
                #     pass

    return context
