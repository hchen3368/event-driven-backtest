"""Portfolio construction handler for sizing."""
from __future__ import annotations

import polars as pl

from ..backtest import SizingConfig
from ..core import (
    Context,
    EndOfDayEvent,
    HandlerSpec,
    PortfolioConstructionEvent,
    TradeExecutionEvent,
)


def make_portfolio_handler(config: SizingConfig) -> HandlerSpec:
    """Create handler for portfolio construction.

    Responsibilities:
    1. Get selected securities from context
    2. Apply sizing model to compute target weights
    3. Decide: emit TradeExecutionEvent or EndOfDayEvent

    Args:
        config: Sizing configuration (method, params)

    Returns:
        HandlerSpec for portfolio construction
    """

    def handle(event: PortfolioConstructionEvent, context: Context) -> tuple[Context, list]:
        as_of_date = event.timestamp
        selected = context.iteration.selection

        # Safety check (shouldn't happen if signal handler worked correctly)
        if selected is None or len(selected) == 0:
            return context, [EndOfDayEvent(timestamp=as_of_date)]

        # Apply sizing model
        target_weights = _apply_sizing(selected, config)

        # Dynamic decision based on sizing result
        if target_weights is None or len(target_weights) == 0:
            return context, [EndOfDayEvent(timestamp=as_of_date)]

        context = context.with_weights(target_weights)
        return context, [TradeExecutionEvent(timestamp=as_of_date)]

    return HandlerSpec(
        name="portfolio",
        consumes=PortfolioConstructionEvent,
        produces=(TradeExecutionEvent, EndOfDayEvent),
        handler=handle,
    )


def _apply_sizing(selected: pl.DataFrame, config: SizingConfig) -> Optional[pl.DataFrame]:
    """Apply sizing model to compute target weights.

    Args:
        selected: DataFrame with selected securities
        config: Sizing configuration

    Returns:
        DataFrame with columns [trading_item_id, weight], or None if no weights

    Raises:
        ValueError: If sizing method unknown
    """
    trading_item_ids = selected["trading_item_id"].to_list()
    n = len(trading_item_ids)

    if n == 0:
        return None

    if config.method == "equal_weight":
        return pl.DataFrame(
            {
                "trading_item_id": trading_item_ids,
                "weight": [1.0 / n] * n,
            }
        )

    else:
        raise ValueError(f"Unknown sizing method: {config.method}")
