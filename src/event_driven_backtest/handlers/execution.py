"""Trade execution handler."""
from __future__ import annotations

import polars as pl

from ..core import Context, EndOfDayEvent, HandlerSpec, Positions, TradeExecutionEvent


def make_execution_handler() -> HandlerSpec:
    """Create handler for trade execution.

    Responsibilities:
    1. Get target weights from context
    2. Convert weights to target positions
    3. Calculate trades needed
    4. Execute trades (update positions)
    5. Always emit EndOfDayEvent

    Returns:
        HandlerSpec for trade execution
    """

    def handle(event: TradeExecutionEvent, context: Context) -> tuple[Context, list]:
        as_of_date = event.timestamp
        target_weights = context.iteration.desired_weights

        # If no target weights, nothing to do
        if target_weights is None or len(target_weights) == 0:
            return context, [EndOfDayEvent(timestamp=as_of_date)]

        # Get current state
        positions = context.persistent.positions
        total_value = positions.total_value()
        prices = context.registry.get_prices(as_of_date)

        # Convert weights to target positions
        target_positions = _weights_to_positions(
            weights=target_weights,
            total_value=total_value,
            prices=prices,
        )

        # Calculate and record trades
        trades = _calculate_trades(positions, target_positions)
        context = context.with_iteration(trades_executed=trades)

        # Update positions
        context = context.with_positions(target_positions)

        return context, [EndOfDayEvent(timestamp=as_of_date)]

    return HandlerSpec(
        name="execution",
        consumes=TradeExecutionEvent,
        produces=(EndOfDayEvent,),
        handler=handle,
    )


def _weights_to_positions(
    weights: pl.DataFrame,
    total_value: float,
    prices: pl.DataFrame,
) -> Positions:
    """Convert target weights to positions.

    Args:
        weights: DataFrame with columns [trading_item_id, weight]
        total_value: Total portfolio value
        prices: DataFrame with columns [trading_item_id, price_close]

    Returns:
        Positions with target quantities
    """
    # Join weights with prices
    positions_df = (
        weights.join(
            prices.select(["trading_item_id", "price_close"]),
            on="trading_item_id",
            how="inner",  # Only securities with prices
        )
        .with_columns(
            [
                (pl.col("weight") * total_value).alias("target_value"),
                pl.col("price_close").alias("price"),
            ]
        )
        .with_columns([(pl.col("target_value") / pl.col("price")).floor().cast(pl.Float64).alias("quantity")])
        .with_columns([(pl.col("quantity") * pl.col("price")).alias("market_value")])
        .select(["trading_item_id", "quantity", "price", "market_value"])
    )

    # Add cash for remainder
    invested = float(positions_df["market_value"].sum())
    cash = total_value - invested

    cash_row = pl.DataFrame(
        {
            "trading_item_id": [1],  # Cash ID
            "quantity": [cash],
            "price": [1.0],
            "market_value": [cash],
        }
    )

    final = pl.concat([positions_df, cash_row])

    return Positions(data=final)


def _calculate_trades(current: Positions, target: Positions) -> pl.DataFrame:
    """Calculate trades needed to move from current to target.

    Args:
        current: Current positions
        target: Target positions

    Returns:
        DataFrame with columns [trading_item_id, trade_qty, price]
    """
    current_df = current.data.select(["trading_item_id", "quantity"]).rename(
        {"quantity": "current_qty"}
    )
    target_df = target.data.select(["trading_item_id", "quantity", "price"]).rename(
        {"quantity": "target_qty"}
    )

    trades = (
        current_df.join(target_df, on="trading_item_id", how="outer")
        .with_columns(
            [
                pl.col("current_qty").fill_null(0),
                pl.col("target_qty").fill_null(0),
            ]
        )
        .with_columns([(pl.col("target_qty") - pl.col("current_qty")).alias("trade_qty")])
        .filter(pl.col("trade_qty") != 0)
        .select(["trading_item_id", "trade_qty", "price"])
    )

    return trades
