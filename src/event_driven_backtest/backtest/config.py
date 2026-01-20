"""Configuration dataclasses for backtest setup."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class SelectionConfig:
    """Configuration for security selection.

    Attributes:
        method: Selection method ("top_fractile", "threshold", etc.)
        column: Feature column to select on
        value: Threshold or fractile value
        ascending: If True, select lower values; if False, select higher values
    """

    method: str
    column: str
    value: float
    ascending: bool = False


@dataclass(frozen=True)
class SizingConfig:
    """Configuration for portfolio sizing.

    Attributes:
        method: Sizing method ("equal_weight", "risk_parity", etc.)
        params: Additional parameters for sizing method
    """

    method: str
    params: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class DataConfig:
    """Configuration for data paths.

    Attributes:
        prices_path: Path to prices parquet file
        features_path: Path to features parquet file
        universes_path: Path to universes parquet file
        returns_path: Path to returns parquet file
    """

    prices_path: str
    features_path: str
    universes_path: str
    returns_path: str


@dataclass(frozen=True)
class CalendarConfig:
    """Configuration for trading calendar.

    Attributes:
        calendar_type: Type of calendar ("us_equity", "custom", etc.)
        custom_dates: Optional list of custom trading dates
    """

    calendar_type: str = "us_equity"
    custom_dates: Optional[list[date]] = None


@dataclass(frozen=True)
class BacktestConfig:
    """Complete backtest configuration.

    Attributes:
        data: Data configuration
        calendar: Calendar configuration
        selection: Selection configuration
        sizing: Sizing configuration
        start_date: Backtest start date
        end_date: Backtest end date
        initial_capital: Initial portfolio value
        predict_frequency: When to generate signals ("monthly", "weekly", "daily")
        trade_frequency: When to execute trades (currently same as predict_frequency)
    """

    data: DataConfig
    calendar: CalendarConfig
    selection: SelectionConfig
    sizing: SizingConfig
    start_date: date
    end_date: date
    initial_capital: float = 1_000_000.0
    predict_frequency: str = "monthly"
    trade_frequency: str = "monthly"
