"""Signal generation handler for security selection."""
from __future__ import annotations

import polars as pl

from ..backtest import SelectionConfig
from ..core import (
    Context,
    EndOfDayEvent,
    HandlerSpec,
    PortfolioConstructionEvent,
    SignalGenerationEvent,
)


def make_signal_handler(config: SelectionConfig) -> HandlerSpec:
    """Create handler for signal generation.

    Responsibilities:
    1. Get features for current universe
    2. Apply model prediction (optional - Phase 2)
    3. Select securities based on config
    4. Decide: emit PortfolioConstructionEvent or EndOfDayEvent

    Args:
        config: Selection configuration (method, column, threshold)

    Returns:
        HandlerSpec for signal generation
    """

    def handle(event: SignalGenerationEvent, context: Context) -> tuple[Context, list]:
        as_of_date = event.timestamp

        # 1. Get universe and features
        universe = context.registry.get_universe(as_of_date)
        if len(universe) == 0:
            # No universe → skip selection
            return context, [EndOfDayEvent(timestamp=as_of_date)]

        universe_ids = universe["trading_item_id"].to_list()

        features = context.registry.get_features(as_of_date)
        features = features.filter(pl.col("trading_item_id").is_in(universe_ids))

        if len(features) == 0:
            # No features → skip selection
            return context, [EndOfDayEvent(timestamp=as_of_date)]

        # 2. Apply model prediction (optional - skip for now)
        # if model is not None:
        #     predictions = model.predict(features)
        #     features = features.with_columns(predictions.alias("prediction"))

        # 3. Select securities
        selected = _apply_selection(features, config)

        # 4. Dynamic decision based on selection result
        if selected is None or len(selected) == 0:
            # No selection → skip sizing/execution
            return context, [EndOfDayEvent(timestamp=as_of_date)]

        context = context.with_selection(selected)
        return context, [PortfolioConstructionEvent(timestamp=as_of_date)]

    return HandlerSpec(
        name="signal",
        consumes=SignalGenerationEvent,
        produces=(PortfolioConstructionEvent, EndOfDayEvent),
        handler=handle,
    )


def _apply_selection(features: pl.DataFrame, config: SelectionConfig) -> Optional[pl.DataFrame]:
    """Apply selection method to features.

    Args:
        features: DataFrame with features
        config: Selection configuration

    Returns:
        DataFrame with selected securities, or None if no selection

    Raises:
        ValueError: If selection method unknown
    """
    if config.method == "top_fractile":
        n = int(len(features) * config.value)
        if n == 0:
            return None
        return features.sort(config.column, descending=not config.ascending).head(n)

    elif config.method == "threshold":
        if config.ascending:
            result = features.filter(pl.col(config.column) <= config.value)
        else:
            result = features.filter(pl.col(config.column) >= config.value)

        return result if len(result) > 0 else None

    else:
        raise ValueError(f"Unknown selection method: {config.method}")
