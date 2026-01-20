# Quick Start Guide

Get up and running with the event-driven backtest framework in minutes!

## Installation

```bash
cd event-driven-backtest
python3 -m pip install polars numpy python-dateutil --user
```

## Generate Sample Data

```bash
PYTHONPATH=src python3 scripts/generate_sample_data.py --n-securities 200
```

This creates synthetic market data in `examples/data/`:
- `prices.parquet` - Daily prices for 200 securities
- `features.parquet` - Momentum and volatility features
- `universes.parquet` - Tradable securities
- `returns.parquet` - Daily returns

## Run Your First Backtest

```bash
PYTHONPATH=src python3 examples/momentum_backtest.py
```

You should see output like:

```
============================================================
BACKTEST PERFORMANCE REPORT
============================================================

Period:
  Start Date:        2021-01-01
  End Date:          2023-12-29
  Trading Days:      781

Portfolio Values:
  Starting Value:    $1,000,000.00
  Ending Value:      $2,480,524,190.07

Returns:
  Total Return:      2583.86%
  Annualized Return:  189.07%

Risk Metrics:
  Volatility (Ann.):   40.40%
  Maximum Drawdown:   -22.73%

Risk-Adjusted Returns:
  Sharpe Ratio:         4.68
  Calmar Ratio:         8.32
============================================================
```

## Understanding the Example

The momentum backtest ([examples/momentum_backtest.py](examples/momentum_backtest.py)) demonstrates:

1. **Data Setup** - Loading synthetic market data
2. **Configuration** - Defining selection and sizing strategies
3. **Handler Creation** - Building the event-driven pipeline
4. **Execution** - Running the backtest
5. **Analysis** - Calculating and displaying performance metrics

## Customize Your Strategy

Edit the configuration in [examples/momentum_backtest.py](examples/momentum_backtest.py):

```python
# Change selection to top 20% instead of top 10%
selection_config = SelectionConfig(
    method="top_fractile",
    column="momentum_12m_1m",
    value=0.2,  # Top 20%
    ascending=False,
)

# Use monthly rebalancing
config = BacktestConfig(
    ...
    predict_frequency="monthly",
)
```

## Next Steps

- Read the [design document](event_driven_from_scratch.md) for architecture details
- Explore the [source code](src/event_driven_backtest/) to understand implementation
- Create your own handlers for custom logic
- Add new sizing methods (risk parity, mean-variance optimization)
- Implement corporate actions (dividends, splits)

## Project Structure

```
event-driven-backtest/
├── src/event_driven_backtest/   # Framework source code
│   ├── core/                    # Core components (events, context, handlers)
│   ├── data/                    # Data registry
│   ├── handlers/                # Handler implementations
│   ├── backtest/                # Backtest engine
│   ├── analytics/               # Performance metrics
│   └── utils/                   # Utilities
├── examples/                    # Usage examples
├── scripts/                     # Helper scripts
└── tests/                       # Test suite (to be implemented)
```

## Key Concepts

### Immutability
All data structures are frozen. Updates return new instances:

```python
# Wrong - this won't work
context.persistent.positions = new_positions

# Correct - returns new context
context = context.with_positions(new_positions)
```

### Pure Functions
Handlers are pure functions with no side effects:

```python
def handle(event: Event, context: Context) -> tuple[Context, list[Event]]:
    # Read from context
    positions = context.persistent.positions

    # Do calculations (pure)
    new_positions = calculate_positions(positions)

    # Return new context and events
    new_context = context.with_positions(new_positions)
    return new_context, [NextEvent(timestamp=event.timestamp)]
```

### Event Flow
Events flow through handlers based on priority:

```
MarketDataEvent (priority 40)
  → SignalGenerationEvent (priority 60)
    → PortfolioConstructionEvent (priority 80)
      → TradeExecutionEvent (priority 90)
        → EndOfDayEvent (priority 100)
```

## Troubleshooting

### Import Errors
Make sure to set PYTHONPATH:
```bash
PYTHONPATH=src python3 your_script.py
```

### No Data Files
Run the data generation script first:
```bash
PYTHONPATH=src python3 scripts/generate_sample_data.py
```

### Python Version Issues
The framework uses modern type hints. If you encounter type errors, add:
```python
from __future__ import annotations
```
at the top of your files.

## Getting Help

- Check the [README](README.md) for overview
- Read the [design document](event_driven_from_scratch.md) for architecture
- Look at [examples](examples/) for usage patterns
- Open an issue on GitHub for bugs or questions

Happy backtesting!
