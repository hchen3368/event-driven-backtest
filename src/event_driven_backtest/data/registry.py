"""Data registry for lazy, cached access to datasets."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Callable

import polars as pl


@dataclass
class DatasetDefinition:
    """How to load and process a dataset.

    Attributes:
        name: Unique name for the dataset
        loader: Function that loads the data and returns a LazyFrame
        date_column: Column name for date filtering
        cache_policy: Caching strategy ("full", "window", "none")
    """

    name: str
    loader: Callable[[], pl.LazyFrame]
    date_column: str = "pricing_date"
    cache_policy: str = "full"


@dataclass
class DataRegistry:
    """Lazy, cached access to datasets.

    Provides lazy loading and caching of datasets with convenient
    filtering by date range and securities.
    """

    _definitions: dict[str, DatasetDefinition] = field(default_factory=dict)
    _cache: dict[str, pl.DataFrame] = field(default_factory=dict)
    _base_path: Optional[Path] = None

    def register(self, definition: DatasetDefinition) -> None:
        """Register a dataset definition.

        Args:
            definition: Dataset definition to register
        """
        self._definitions[definition.name] = definition

    def get(
        self,
        name: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        trading_item_ids: Optional[list[int]] = None,
    ) -> pl.DataFrame:
        """Get dataset, optionally filtered by date range and securities.

        Args:
            name: Name of the dataset
            start_date: Optional start date for filtering
            end_date: Optional end date for filtering
            trading_item_ids: Optional list of security IDs to filter

        Returns:
            Filtered DataFrame

        Raises:
            KeyError: If dataset name not registered
        """
        # Load and cache if needed
        if name not in self._cache:
            if name not in self._definitions:
                raise KeyError(f"Dataset '{name}' not registered")

            defn = self._definitions[name]
            self._cache[name] = defn.loader().collect()

        df = self._cache[name]

        # Apply filters
        if start_date is not None:
            date_col = self._definitions[name].date_column
            df = df.filter(pl.col(date_col) >= start_date)

        if end_date is not None:
            date_col = self._definitions[name].date_column
            df = df.filter(pl.col(date_col) <= end_date)

        if trading_item_ids is not None:
            df = df.filter(pl.col("trading_item_id").is_in(trading_item_ids))

        return df

    def get_prices(
        self, as_of_date: date, trading_item_ids: Optional[list[int]] = None
    ) -> pl.DataFrame:
        """Get prices for a specific date.

        Args:
            as_of_date: Date to get prices for
            trading_item_ids: Optional list of security IDs

        Returns:
            DataFrame with prices for the date
        """
        return self.get(
            "prices", start_date=as_of_date, end_date=as_of_date, trading_item_ids=trading_item_ids
        )

    def get_features(self, as_of_date: date) -> pl.DataFrame:
        """Get features up to and including a specific date.

        Args:
            as_of_date: Date to get features for

        Returns:
            DataFrame with features
        """
        return self.get("features", end_date=as_of_date)

    def get_universe(self, as_of_date: date) -> pl.DataFrame:
        """Get universe definition for a specific date.

        Args:
            as_of_date: Date to get universe for

        Returns:
            DataFrame with universe securities
        """
        return self.get("universes", start_date=as_of_date, end_date=as_of_date)
