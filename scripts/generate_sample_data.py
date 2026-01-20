"""Generate synthetic market data for testing and examples.

This script creates:
- Prices: Daily close prices for securities
- Features: Momentum and other factors
- Universes: Tradable securities
- Returns: Daily returns calculated from prices
"""

import argparse
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl


def generate_trading_dates(start: date, end: date) -> list[date]:
    """Generate list of trading dates (weekdays only).

    Args:
        start: Start date
        end: End date

    Returns:
        List of trading dates
    """
    dates = []
    current = start
    while current <= end:
        if current.weekday() < 5:  # Monday = 0, Friday = 4
            dates.append(current)
        current += timedelta(days=1)
    return dates


def generate_prices(n_securities: int, dates: list[date], seed: int = 42) -> pl.DataFrame:
    """Generate synthetic price data with realistic patterns.

    Args:
        n_securities: Number of securities to generate
        dates: List of trading dates
        seed: Random seed for reproducibility

    Returns:
        DataFrame with columns [pricing_date, trading_item_id, price_close]
    """
    np.random.seed(seed)

    data = []
    for security_id in range(1, n_securities + 1):
        # Starting price
        price = 100.0 + np.random.uniform(-20, 20)

        # Generate price path with drift and volatility
        drift = np.random.uniform(-0.0002, 0.0005)  # Daily drift
        volatility = np.random.uniform(0.01, 0.03)  # Daily volatility

        for dt in dates:
            # Geometric Brownian motion
            return_t = drift + volatility * np.random.randn()
            price = price * (1 + return_t)

            # Keep prices positive
            price = max(price, 1.0)

            data.append(
                {
                    "pricing_date": dt,
                    "trading_item_id": security_id,
                    "price_close": price,
                }
            )

    return pl.DataFrame(data)


def generate_features(prices: pl.DataFrame) -> pl.DataFrame:
    """Generate features from prices (momentum, volatility, etc.).

    Args:
        prices: Price DataFrame

    Returns:
        DataFrame with columns [pricing_date, trading_item_id, momentum_12m_1m, volatility_60d, ...]
    """
    # Calculate returns first
    returns = (
        prices.sort(["trading_item_id", "pricing_date"])
        .with_columns(
            [
                pl.col("price_close")
                .pct_change()
                .over("trading_item_id")
                .alias("return_1d"),
            ]
        )
        .filter(pl.col("return_1d").is_not_null())
    )

    # Calculate momentum (12-month return excluding last month)
    # Simplified: just use trailing 252-day return excluding last 21 days
    features = (
        returns.sort(["trading_item_id", "pricing_date"])
        .with_columns(
            [
                # Momentum: 12m-1m return
                pl.col("return_1d")
                .shift(21)
                .rolling_sum(window_size=231, min_periods=126)
                .over("trading_item_id")
                .alias("momentum_12m_1m"),
                # Volatility: 60-day rolling std
                pl.col("return_1d")
                .rolling_std(window_size=60, min_periods=30)
                .over("trading_item_id")
                .alias("volatility_60d"),
            ]
        )
        .select(["pricing_date", "trading_item_id", "momentum_12m_1m", "volatility_60d"])
        .filter(
            pl.col("momentum_12m_1m").is_not_null() & pl.col("volatility_60d").is_not_null()
        )
    )

    return features


def generate_universes(prices: pl.DataFrame) -> pl.DataFrame:
    """Generate universe definitions (all securities tradable).

    Args:
        prices: Price DataFrame

    Returns:
        DataFrame with columns [as_of_date, trading_item_id]
    """
    # Simple universe: all securities with prices are tradable
    universes = (
        prices.select(["pricing_date", "trading_item_id"])
        .rename({"pricing_date": "as_of_date"})
        .unique()
    )

    return universes


def generate_returns(prices: pl.DataFrame) -> pl.DataFrame:
    """Generate returns from prices.

    Args:
        prices: Price DataFrame

    Returns:
        DataFrame with columns [pricing_date, trading_item_id, return_1d]
    """
    returns = (
        prices.sort(["trading_item_id", "pricing_date"])
        .with_columns(
            [
                pl.col("price_close")
                .pct_change()
                .over("trading_item_id")
                .alias("return_1d"),
            ]
        )
        .select(["pricing_date", "trading_item_id", "return_1d"])
        .filter(pl.col("return_1d").is_not_null())
    )

    return returns


def main() -> None:
    """Generate and save synthetic market data."""
    parser = argparse.ArgumentParser(description="Generate synthetic market data")
    parser.add_argument(
        "--n-securities", type=int, default=200, help="Number of securities to generate"
    )
    parser.add_argument("--start-date", type=str, default="2020-01-01", help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end-date", type=str, default="2023-12-31", help="End date (YYYY-MM-DD)")
    parser.add_argument(
        "--output-dir", type=str, default="examples/data", help="Output directory for data files"
    )
    parser.add_argument("--seed", type=int, default=42, help="Random seed")

    args = parser.parse_args()

    # Parse dates
    start = date.fromisoformat(args.start_date)
    end = date.fromisoformat(args.end_date)

    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Generating synthetic data for {args.n_securities} securities...")
    print(f"Date range: {start} to {end}")

    # Generate trading dates
    print("Generating trading dates...")
    dates = generate_trading_dates(start, end)
    print(f"  {len(dates)} trading days")

    # Generate prices
    print("Generating prices...")
    prices = generate_prices(args.n_securities, dates, seed=args.seed)
    print(f"  {len(prices)} price observations")

    # Generate features
    print("Generating features...")
    features = generate_features(prices)
    print(f"  {len(features)} feature observations")

    # Generate universes
    print("Generating universes...")
    universes = generate_universes(prices)
    print(f"  {len(universes)} universe entries")

    # Generate returns
    print("Generating returns...")
    returns = generate_returns(prices)
    print(f"  {len(returns)} return observations")

    # Save to parquet
    print(f"\nSaving data to {output_dir}...")
    prices.write_parquet(output_dir / "prices.parquet")
    print(f"  Saved prices.parquet")

    features.write_parquet(output_dir / "features.parquet")
    print(f"  Saved features.parquet")

    universes.write_parquet(output_dir / "universes.parquet")
    print(f"  Saved universes.parquet")

    returns.write_parquet(output_dir / "returns.parquet")
    print(f"  Saved returns.parquet")

    print("\nDone!")
    print(f"\nData summary:")
    print(f"  Securities: {args.n_securities}")
    print(f"  Trading days: {len(dates)}")
    print(f"  Date range: {dates[0]} to {dates[-1]}")
    print(f"  Files: {output_dir}/{{prices,features,universes,returns}}.parquet")


if __name__ == "__main__":
    main()
