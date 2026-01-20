"""Performance metrics calculation for backtest results."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np

from ..core import Context


@dataclass
class PerformanceMetrics:
    """Performance metrics for a backtest.

    Attributes:
        total_return: Total return over the period
        annualized_return: Annualized return
        volatility: Annualized volatility
        sharpe_ratio: Sharpe ratio (assuming 0% risk-free rate)
        max_drawdown: Maximum drawdown (peak to trough)
        calmar_ratio: Calmar ratio (annualized return / max drawdown)
        num_days: Number of trading days
        start_date: First trading date
        end_date: Last trading date
        start_value: Starting portfolio value
        end_value: Ending portfolio value
    """

    total_return: float
    annualized_return: float
    volatility: float
    sharpe_ratio: float
    max_drawdown: float
    calmar_ratio: float
    num_days: int
    start_date: date
    end_date: date
    start_value: float
    end_value: float


def calculate_performance_metrics(context: Context) -> PerformanceMetrics:
    """Calculate performance metrics from backtest results.

    Args:
        context: Final context from backtest

    Returns:
        PerformanceMetrics with all calculated metrics
    """
    daily_values = context.persistent.daily_values

    if len(daily_values) == 0:
        raise ValueError("No daily values to calculate metrics from")

    # Extract dates and values
    dates = [dv[0] for dv in daily_values]
    values = np.array([dv[1] for dv in daily_values])

    # Basic statistics
    start_value = values[0]
    end_value = values[-1]
    start_date = dates[0]
    end_date = dates[-1]
    num_days = len(values)

    # Total return
    total_return = (end_value - start_value) / start_value

    # Annualized return
    years = num_days / 252.0  # Assuming 252 trading days per year
    annualized_return = (1 + total_return) ** (1 / years) - 1 if years > 0 else 0.0

    # Calculate daily returns
    daily_returns = np.diff(values) / values[:-1]

    # Volatility (annualized)
    volatility = np.std(daily_returns) * np.sqrt(252) if len(daily_returns) > 0 else 0.0

    # Sharpe ratio (assuming 0% risk-free rate)
    sharpe_ratio = annualized_return / volatility if volatility > 0 else 0.0

    # Maximum drawdown
    max_drawdown = _calculate_max_drawdown(values)

    # Calmar ratio
    calmar_ratio = annualized_return / abs(max_drawdown) if max_drawdown != 0 else 0.0

    return PerformanceMetrics(
        total_return=total_return,
        annualized_return=annualized_return,
        volatility=volatility,
        sharpe_ratio=sharpe_ratio,
        max_drawdown=max_drawdown,
        calmar_ratio=calmar_ratio,
        num_days=num_days,
        start_date=start_date,
        end_date=end_date,
        start_value=start_value,
        end_value=end_value,
    )


def _calculate_max_drawdown(values: np.ndarray) -> float:
    """Calculate maximum drawdown from a series of portfolio values.

    Args:
        values: Array of portfolio values

    Returns:
        Maximum drawdown (negative value, e.g., -0.15 for 15% drawdown)
    """
    if len(values) == 0:
        return 0.0

    # Calculate running maximum
    running_max = np.maximum.accumulate(values)

    # Calculate drawdowns
    drawdowns = (values - running_max) / running_max

    # Return the maximum drawdown (most negative)
    return float(np.min(drawdowns))
