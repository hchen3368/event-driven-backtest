"""Market data handler for start-of-day processing."""
from __future__ import annotations

from datetime import date
from typing import Callable

import polars as pl

from ..core import (
    Context,
    HandlerSpec,
    MarketDataEvent,
    Positions,
    SignalGenerationEvent,
    TradeExecutionEvent,
)


def make_market_data_handler(
    predict_policy: Callable[[date], bool],
) -> HandlerSpec:
    """Create handler for market data processing.

    Responsibilities:
    1. Save previous_positions (for return calculation)
    2. Mark positions to market with current prices
    3. Handle corporate actions (delistings)
    4. Decide: emit SignalGenerationEvent or TradeExecutionEvent

    Args:
        predict_policy: Function that returns True if signals should be generated today

    Returns:
        HandlerSpec for market data processing
    """

    def handle(event: MarketDataEvent, context: Context) -> tuple[Context, list]:
        as_of_date = event.timestamp
        positions = context.persistent.positions

        # 1. Save previous positions (before any updates)
        context = context.with_persistent(previous_positions=positions)

        # 2. Mark to market
        prices = context.registry.get_prices(as_of_date)
        updated_positions = _mark_to_market(positions, prices)

        # 3. Handle corporate actions (delistings = securities with no price)
        updated_positions, delisting_cash = _handle_delistings(updated_positions, prices)
        if delisting_cash > 0:
            updated_positions = _add_cash(updated_positions, delisting_cash)

        context = context.with_positions(updated_positions)

        # 4. Decide next event based on policy
        if predict_policy(as_of_date):
            return context, [SignalGenerationEvent(timestamp=as_of_date)]
        else:
            # No prediction today - skip to execution (which will do nothing)
            return context, [TradeExecutionEvent(timestamp=as_of_date)]

    return HandlerSpec(
        name="market_data",
        consumes=MarketDataEvent,
        produces=(SignalGenerationEvent, TradeExecutionEvent),
        handler=handle,
    )


def _mark_to_market(positions: Positions, prices: pl.DataFrame) -> Positions:
    """Update position values with current prices.

    Args:
        positions: Current positions
        prices: DataFrame with columns [trading_item_id, price_close]

    Returns:
        Positions with updated prices and market values
    """
    if len(positions.data) == 0:
        return positions

    updated = (
        positions.data.join(
            prices.select(["trading_item_id", "price_close"]),
            on="trading_item_id",
            how="left",
        )
        .with_columns(
            [
                pl.col("price_close").alias("price"),
                (pl.col("quantity") * pl.col("price_close")).alias("market_value"),
            ]
        )
        .drop("price_close")
    )

    return Positions(data=updated)


def _handle_delistings(positions: Positions, prices: pl.DataFrame) -> tuple[Positions, float]:
    """Remove delisted securities (no price), return cash value.

    Args:
        positions: Current positions
        prices: DataFrame with available prices

    Returns:
        Tuple of (positions without delisted securities, cash from delistings)
    """
    if len(positions.data) == 0:
        return positions, 0.0

    # Securities with no price are considered delisted
    with_prices = positions.data.join(
        prices.select(["trading_item_id", "price_close"]),
        on="trading_item_id",
        how="left",
    )

    delisted = with_prices.filter(pl.col("price_close").is_null())
    delisting_cash = float(delisted["market_value"].sum()) if len(delisted) > 0 else 0.0

    remaining = with_prices.filter(pl.col("price_close").is_not_null()).drop("price_close")

    return Positions(data=remaining), delisting_cash


def _add_cash(positions: Positions, cash: float) -> Positions:
    """Add cash to positions.

    Args:
        positions: Current positions
        cash: Amount of cash to add

    Returns:
        Positions with cash added
    """
    # Assuming trading_item_id = 1 is cash
    cash_row = pl.DataFrame(
        {
            "trading_item_id": [1],
            "quantity": [cash],
            "price": [1.0],
            "market_value": [cash],
        }
    )

    # Check if cash position already exists
    if len(positions.data.filter(pl.col("trading_item_id") == 1)) > 0:
        # Update existing cash position
        updated = positions.data.with_columns(
            pl.when(pl.col("trading_item_id") == 1)
            .then(pl.col("quantity") + cash)
            .otherwise(pl.col("quantity"))
            .alias("quantity")
        ).with_columns(
            pl.when(pl.col("trading_item_id") == 1)
            .then(pl.col("market_value") + cash)
            .otherwise(pl.col("market_value"))
            .alias("market_value")
        )
        return Positions(data=updated)
    else:
        # Add new cash position
        return Positions(data=pl.concat([positions.data, cash_row]))
