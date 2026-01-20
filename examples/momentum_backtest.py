"""Example momentum backtest using the event-driven framework.

This example demonstrates:
1. Generating synthetic data
2. Setting up the backtest configuration
3. Running the backtest
4. Analyzing performance metrics
"""

from datetime import date
from pathlib import Path

import polars as pl

from event_driven_backtest.analytics import calculate_performance_metrics, print_performance_report
from event_driven_backtest.backtest import (
    BacktestConfig,
    CalendarConfig,
    DataConfig,
    SelectionConfig,
    SizingConfig,
    make_monthly_predict_policy,
    run_backtest,
)
from event_driven_backtest.core import Context, IterationState, PersistentState, Positions
from event_driven_backtest.data import create_registry
from event_driven_backtest.handlers import (
    make_end_of_day_handler,
    make_execution_handler,
    make_market_data_handler,
    make_portfolio_handler,
    make_signal_handler,
)
from event_driven_backtest.utils.calendar import create_calendar


def create_initial_positions(initial_capital: float) -> Positions:
    """Create initial cash-only positions.

    Args:
        initial_capital: Starting cash amount

    Returns:
        Positions with only cash
    """
    cash_position = pl.DataFrame(
        {
            "trading_item_id": [1],  # ID 1 is cash
            "quantity": [initial_capital],
            "price": [1.0],
            "market_value": [initial_capital],
        }
    )
    return Positions(data=cash_position)


def main() -> None:
    """Run the example momentum backtest."""
    print("=" * 60)
    print("MOMENTUM BACKTEST EXAMPLE")
    print("=" * 60)
    print()

    # Configuration
    data_dir = Path("examples/data")
    start_date = date(2021, 1, 1)
    end_date = date(2023, 12, 31)
    initial_capital = 1_000_000.0

    # Check if data exists
    if not (data_dir / "prices.parquet").exists():
        print("Data files not found. Please run:")
        print("  python scripts/generate_sample_data.py")
        print()
        return

    print(f"Configuration:")
    print(f"  Data directory:    {data_dir}")
    print(f"  Start date:        {start_date}")
    print(f"  End date:          {end_date}")
    print(f"  Initial capital:   ${initial_capital:,.0f}")
    print()

    # Create data configuration
    data_config = DataConfig(
        prices_path=str(data_dir / "prices.parquet"),
        features_path=str(data_dir / "features.parquet"),
        universes_path=str(data_dir / "universes.parquet"),
        returns_path=str(data_dir / "returns.parquet"),
    )

    # Create data registry
    print("Loading data...")
    registry = create_registry(data_config)
    print("  Data loaded successfully")
    print()

    # Strategy configuration
    selection_config = SelectionConfig(
        method="top_fractile",
        column="momentum_12m_1m",
        value=0.1,  # Top 10%
        ascending=False,  # Higher momentum is better
    )

    sizing_config = SizingConfig(method="equal_weight")

    # Calendar configuration
    calendar_config = CalendarConfig(calendar_type="us_equity")

    # Complete backtest configuration
    config = BacktestConfig(
        data=data_config,
        calendar=calendar_config,
        selection=selection_config,
        sizing=sizing_config,
        start_date=start_date,
        end_date=end_date,
        initial_capital=initial_capital,
        predict_frequency="monthly",
        trade_frequency="monthly",
    )

    # Create trading calendar
    print("Setting up calendar...")
    # Get all unique dates from prices to use as trading dates
    prices = registry.get("prices")
    trading_dates = sorted(prices["pricing_date"].unique().to_list())
    trading_dates = [d for d in trading_dates if start_date <= d <= end_date]

    calendar = create_calendar(trading_dates=trading_dates)
    predict_policy = make_monthly_predict_policy(calendar)
    print(f"  {len(trading_dates)} trading days")
    print()

    # Create handlers
    print("Creating handlers...")
    handlers = [
        make_market_data_handler(predict_policy),
        make_signal_handler(selection_config),
        make_portfolio_handler(sizing_config),
        make_execution_handler(),
        make_end_of_day_handler(),
    ]
    print(f"  {len(handlers)} handlers registered")
    print()

    # Initialize context
    print("Initializing backtest...")
    initial_positions = create_initial_positions(initial_capital)
    context = Context(
        config=config,
        registry=registry,
        iteration=IterationState(as_of_date=start_date),
        persistent=PersistentState(positions=initial_positions),
    )
    print("  Context initialized")
    print()

    # Run backtest
    print("Running backtest...")
    print(f"  Processing {len(trading_dates)} days...")
    final_context = run_backtest(context, handlers, iter(trading_dates))
    print("  Backtest complete!")
    print()

    # Calculate performance metrics
    print("Calculating performance metrics...")
    metrics = calculate_performance_metrics(final_context)
    print()

    # Display results
    print_performance_report(metrics)
    print()

    # Additional statistics
    num_trades_days = sum(
        1 for dv in final_context.persistent.daily_values
    )
    print(f"Additional Statistics:")
    print(f"  Days with values recorded: {num_trades_days}")
    print()

    print("Backtest completed successfully!")


if __name__ == "__main__":
    main()
