# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-01-19

### Added
- Initial release of event-driven backtest framework
- Core data structures (Context, Events, Positions)
- Event system with DAG constraints
- Handler pattern with pure functions
- Data registry with lazy loading and caching
- Five core handlers:
  - Market data handler (mark-to-market, corporate actions)
  - Signal handler (security selection)
  - Portfolio handler (sizing)
  - Execution handler (trade execution)
  - End-of-day handler (returns calculation)
- Backtest engine with two-level loop
- Trading calendar utilities
- Prediction policies (monthly, weekly, daily)
- Performance analytics module:
  - Total return
  - Annualized return
  - Volatility
  - Sharpe ratio
  - Maximum drawdown
  - Calmar ratio
- Synthetic data generation script
- Complete momentum backtest example
- Modern Python packaging (PEP 517/518/621)
- Full type hints with py.typed marker
- Comprehensive documentation

### Features
- Immutable data structures throughout
- Pure functional handler pattern
- Event-driven architecture with priority queue
- DAG-constrained event emission
- Lazy data loading with caching
- Equal-weight portfolio sizing
- Top fractile and threshold selection methods

[0.1.0]: https://github.com/hchen3368/event-driven-backtest/releases/tag/v0.1.0
