"""Results formatting and display for backtest analytics."""
from __future__ import annotations

from .performance import PerformanceMetrics


def generate_performance_report(metrics: PerformanceMetrics) -> str:
    """Generate a formatted performance report.

    Args:
        metrics: Performance metrics to format

    Returns:
        Formatted string report
    """
    report = []
    report.append("=" * 60)
    report.append("BACKTEST PERFORMANCE REPORT")
    report.append("=" * 60)
    report.append("")

    # Period information
    report.append("Period:")
    report.append(f"  Start Date:        {metrics.start_date}")
    report.append(f"  End Date:          {metrics.end_date}")
    report.append(f"  Trading Days:      {metrics.num_days}")
    report.append("")

    # Portfolio values
    report.append("Portfolio Values:")
    report.append(f"  Starting Value:    ${metrics.start_value:,.2f}")
    report.append(f"  Ending Value:      ${metrics.end_value:,.2f}")
    report.append("")

    # Returns
    report.append("Returns:")
    report.append(f"  Total Return:      {metrics.total_return * 100:>7.2f}%")
    report.append(f"  Annualized Return: {metrics.annualized_return * 100:>7.2f}%")
    report.append("")

    # Risk metrics
    report.append("Risk Metrics:")
    report.append(f"  Volatility (Ann.): {metrics.volatility * 100:>7.2f}%")
    report.append(f"  Maximum Drawdown:  {metrics.max_drawdown * 100:>7.2f}%")
    report.append("")

    # Risk-adjusted returns
    report.append("Risk-Adjusted Returns:")
    report.append(f"  Sharpe Ratio:      {metrics.sharpe_ratio:>7.2f}")
    report.append(f"  Calmar Ratio:      {metrics.calmar_ratio:>7.2f}")
    report.append("")

    report.append("=" * 60)

    return "\n".join(report)


def print_performance_report(metrics: PerformanceMetrics) -> None:
    """Print a formatted performance report to console.

    Args:
        metrics: Performance metrics to display
    """
    print(generate_performance_report(metrics))
