# Event-Driven Backtest Framework

A pure functional programming event-driven backtesting framework for quantitative trading strategies.

## Overview

This framework implements a complete event-driven backtesting system using functional programming principles:

- **Immutable Data Structures**: All state is immutable using frozen dataclasses
- **Pure Functions**: Handlers are pure functions with signature `(event, context) -> (context, events)`
- **Event-Driven Architecture**: DAG-constrained event system ensures deterministic execution
- **Type-Safe**: Full type hints with mypy validation
- **Testable**: Pure functions make testing trivial

## Features

- Event-driven backtesting with priority-based event processing
- Immutable state management through Context pattern
- Lazy data loading with caching via DataRegistry
- Pluggable handler system for easy extension
- Performance analytics (Sharpe ratio, drawdown, etc.)
- Synthetic data generation for testing

## Installation

```bash
# Clone the repository
git clone https://github.com/hchen3368/event-driven-backtest.git
cd event-driven-backtest

# Install in development mode
pip install -e ".[dev]"
```

## Quick Start

```python
from event_driven_backtest import run_backtest, Context
from event_driven_backtest.handlers import (
    make_market_data_handler,
    make_signal_handler,
    make_portfolio_handler,
    make_execution_handler,
    make_end_of_day_handler,
)
from event_driven_backtest.backtest import SelectionConfig, SizingConfig

# Configure strategy
selection_config = SelectionConfig(
    method="top_fractile",
    column="momentum_12m_1m",
    value=0.1,
    ascending=False,
)

sizing_config = SizingConfig(method="equal_weight")

# Create handlers
handlers = [
    make_market_data_handler(predict_policy),
    make_signal_handler(selection_config),
    make_portfolio_handler(sizing_config),
    make_execution_handler(),
    make_end_of_day_handler(),
]

# Run backtest
final_context = run_backtest(initial_context, handlers, trading_dates)

# Analyze results
from event_driven_backtest.analytics import calculate_performance_metrics
metrics = calculate_performance_metrics(final_context)
print(metrics)
```

## Architecture

The framework follows a strict event-driven architecture:

1. **Events**: Immutable messages that trigger handlers (MarketDataEvent, SignalGenerationEvent, etc.)
2. **Context**: Immutable state container passed through all handlers
3. **Handlers**: Pure functions that process events and return new context + new events
4. **Dispatch**: Routes events to appropriate handlers based on event type
5. **Backtest Loop**: Outer loop over days, inner loop processes events via priority queue

See [event_driven_from_scratch.md](event_driven_from_scratch.md) for complete design documentation.

## Project Structure

```
event-driven-backtest/
├── src/event_driven_backtest/
│   ├── core/              # Core framework (events, context, handlers)
│   ├── data/              # Data registry and loading
│   ├── handlers/          # Handler implementations
│   ├── backtest/          # Backtest engine and config
│   ├── analytics/         # Performance metrics
│   └── utils/             # Utilities
├── tests/                 # Comprehensive test suite
├── examples/              # Usage examples
└── scripts/               # Development scripts
```

## Development

```bash
# Run tests
pytest

# Run tests with coverage
pytest --cov

# Type checking
mypy src/

# Format code
black src/ tests/

# Lint
ruff check src/ tests/
```

## Requirements

- Python >= 3.13
- polars >= 0.19.0
- python-dateutil >= 2.8
- numpy >= 1.24.0

## License

MIT License - see LICENSE file for details

## Contributing

Contributions welcome! Please read the design document first to understand the architecture.

## Documentation

- [Design Document](event_driven_from_scratch.md) - Complete architectural overview
- [API Documentation](docs/) - Auto-generated API docs (coming soon)
- [Examples](examples/) - Working examples and tutorials
