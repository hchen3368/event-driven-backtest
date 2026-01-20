"""Context and state management for the backtest system.
from __future__ import annotations

All state is immutable - updates return new instances using dataclass replace().
"""

from dataclasses import dataclass, replace
from datetime import date
from typing import TYPE_CHECKING, Optional

import polars as pl

if TYPE_CHECKING:
    from ..backtest.config import BacktestConfig
    from ..data.registry import DataRegistry


@dataclass(frozen=True)
class Positions:
    """Portfolio positions with quantities and values.

    Data schema: [trading_item_id, quantity, price, market_value]
    """

    data: pl.DataFrame

    def total_value(self) -> float:
        """Calculate total portfolio value."""
        if len(self.data) == 0:
            return 0.0
        return float(self.data["market_value"].sum())

    def to_weights(self) -> pl.DataFrame:
        """Convert positions to weights DataFrame.

        Returns:
            DataFrame with columns [trading_item_id, weight]
        """
        total = self.total_value()
        if total == 0.0:
            return pl.DataFrame({"trading_item_id": [], "weight": []})

        return (
            self.data.with_columns((pl.col("market_value") / total).alias("weight"))
            .select(["trading_item_id", "weight"])
        )


@dataclass(frozen=True)
class IterationState:
    """State for the current trading day. Reset at start of each day."""

    as_of_date: date
    selection: Optional[pl.DataFrame] = None  # Selected securities
    desired_weights: Optional[pl.DataFrame] = None  # Target portfolio weights
    trades_executed: Optional[pl.DataFrame] = None  # Trades made today


@dataclass(frozen=True)
class PersistentState:
    """State that persists across trading days."""

    positions: Positions
    previous_positions: Optional[Positions] = None  # For return calculation
    daily_values: tuple[tuple[date, float], ...] = ()  # Historical portfolio values

    def append_value(self, dt: date, value: float) -> "PersistentState":
        """Append a new daily value to history.

        Args:
            dt: Date of the value
            value: Portfolio value

        Returns:
            New PersistentState with value appended
        """
        return replace(self, daily_values=(*self.daily_values, (dt, value)))


@dataclass(frozen=True)
class Context:
    """Complete backtest state - immutable, passed through all handlers.

    This is the single source of truth for all backtest state.
    Handlers receive a Context and return a new Context.
    """

    config: "BacktestConfig"
    registry: "DataRegistry"
    iteration: IterationState
    persistent: PersistentState

    # Fluent update methods - always return new Context
    def with_iteration(self, **updates: object) -> "Context":
        """Create new Context with updated iteration state.

        Args:
            **updates: Fields to update in IterationState

        Returns:
            New Context with updated iteration state
        """
        return replace(self, iteration=replace(self.iteration, **updates))

    def with_persistent(self, **updates: object) -> "Context":
        """Create new Context with updated persistent state.

        Args:
            **updates: Fields to update in PersistentState

        Returns:
            New Context with updated persistent state
        """
        return replace(self, persistent=replace(self.persistent, **updates))

    def with_selection(self, selection: pl.DataFrame) -> "Context":
        """Create new Context with updated selection.

        Args:
            selection: Selected securities DataFrame

        Returns:
            New Context with selection set
        """
        return self.with_iteration(selection=selection)

    def with_weights(self, weights: pl.DataFrame) -> "Context":
        """Create new Context with updated desired weights.

        Args:
            weights: Target portfolio weights DataFrame

        Returns:
            New Context with desired_weights set
        """
        return self.with_iteration(desired_weights=weights)

    def with_positions(self, positions: Positions) -> "Context":
        """Create new Context with updated positions.

        Args:
            positions: New positions

        Returns:
            New Context with positions updated
        """
        return self.with_persistent(positions=positions)
