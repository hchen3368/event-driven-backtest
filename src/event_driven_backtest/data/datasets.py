"""Helper functions for dataset setup and registration."""
from __future__ import annotations

import polars as pl

from ..backtest.config import DataConfig
from .registry import DataRegistry, DatasetDefinition


def create_registry(config: DataConfig) -> DataRegistry:
    """Create and configure a data registry from configuration.

    Args:
        config: Data configuration with file paths

    Returns:
        Configured DataRegistry with registered datasets
    """
    registry = DataRegistry()

    # Register core datasets
    registry.register(
        DatasetDefinition(
            name="prices",
            loader=lambda: pl.scan_parquet(config.prices_path),
            date_column="pricing_date",
        )
    )

    registry.register(
        DatasetDefinition(
            name="features",
            loader=lambda: pl.scan_parquet(config.features_path),
            date_column="pricing_date",
        )
    )

    registry.register(
        DatasetDefinition(
            name="universes",
            loader=lambda: pl.scan_parquet(config.universes_path),
            date_column="as_of_date",
        )
    )

    registry.register(
        DatasetDefinition(
            name="returns",
            loader=lambda: pl.scan_parquet(config.returns_path),
            date_column="pricing_date",
        )
    )

    return registry
