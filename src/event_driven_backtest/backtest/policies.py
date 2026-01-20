"""Prediction policy functions for controlling when to generate signals."""
from __future__ import annotations

from datetime import date
from typing import Callable

from ..utils.calendar import Calendar


def make_monthly_predict_policy(calendar: Calendar) -> Callable[[date], bool]:
    """Create policy: predict on month-end dates only.

    Args:
        calendar: Trading calendar

    Returns:
        Policy function that returns True for month-end dates
    """
    month_ends = set(calendar.month_end_dates())

    def should_predict(as_of_date: date) -> bool:
        return as_of_date in month_ends

    return should_predict


def make_weekly_predict_policy(calendar: Calendar) -> Callable[[date], bool]:
    """Create policy: predict on week-end dates only.

    Args:
        calendar: Trading calendar

    Returns:
        Policy function that returns True for week-end dates
    """
    week_ends = set(calendar.week_end_dates())

    def should_predict(as_of_date: date) -> bool:
        return as_of_date in week_ends

    return should_predict


def make_daily_predict_policy() -> Callable[[date], bool]:
    """Create policy: predict every day.

    Returns:
        Policy function that always returns True
    """

    def should_predict(as_of_date: date) -> bool:
        return True

    return should_predict
