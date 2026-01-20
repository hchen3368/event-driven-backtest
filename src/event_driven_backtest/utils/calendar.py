"""Trading calendar utilities."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Iterator


class Calendar:
    """Simple trading calendar implementation.

    For now, assumes all weekdays are trading days. Can be extended
    with actual holiday calendars.
    """

    def __init__(self, trading_dates: Optional[list[date]] = None):
        """Initialize calendar.

        Args:
            trading_dates: Optional list of trading dates. If None, uses weekdays.
        """
        self._trading_dates = set(trading_dates) if trading_dates else None

    def is_trading_day(self, dt: date) -> bool:
        """Check if a date is a trading day.

        Args:
            dt: Date to check

        Returns:
            True if trading day
        """
        if self._trading_dates is not None:
            return dt in self._trading_dates
        # Default: weekdays only
        return dt.weekday() < 5

    def trading_dates(self, start: date, end: date) -> Iterator[date]:
        """Generate trading dates between start and end (inclusive).

        Args:
            start: Start date
            end: End date

        Yields:
            Trading dates
        """
        if self._trading_dates is not None:
            # Use provided trading dates
            for dt in sorted(self._trading_dates):
                if start <= dt <= end:
                    yield dt
        else:
            # Generate weekdays
            current = start
            while current <= end:
                if self.is_trading_day(current):
                    yield current
                current += timedelta(days=1)

    def month_end_dates(self, start: Optional[date] = None, end: Optional[date] = None) -> list[date]:
        """Get month-end trading dates.

        Args:
            start: Optional start date
            end: Optional end date

        Returns:
            List of month-end trading dates
        """
        if self._trading_dates is None:
            raise NotImplementedError("month_end_dates requires explicit trading dates")

        sorted_dates = sorted(self._trading_dates)
        if start:
            sorted_dates = [d for d in sorted_dates if d >= start]
        if end:
            sorted_dates = [d for d in sorted_dates if d <= end]

        month_ends = []
        current_month = None

        for dt in sorted_dates:
            if current_month is None:
                current_month = (dt.year, dt.month)
                month_end = dt
            elif (dt.year, dt.month) != current_month:
                # New month - previous date was month end
                month_ends.append(month_end)
                current_month = (dt.year, dt.month)
                month_end = dt
            else:
                month_end = dt

        # Add last month end
        if current_month is not None:
            month_ends.append(month_end)

        return month_ends

    def week_end_dates(self, start: Optional[date] = None, end: Optional[date] = None) -> list[date]:
        """Get week-end trading dates (Fridays or last trading day of week).

        Args:
            start: Optional start date
            end: Optional end date

        Returns:
            List of week-end trading dates
        """
        if self._trading_dates is None:
            raise NotImplementedError("week_end_dates requires explicit trading dates")

        sorted_dates = sorted(self._trading_dates)
        if start:
            sorted_dates = [d for d in sorted_dates if d >= start]
        if end:
            sorted_dates = [d for d in sorted_dates if d <= end]

        week_ends = []
        current_week = None

        for dt in sorted_dates:
            week = dt.isocalendar()[1]
            year = dt.isocalendar()[0]

            if current_week is None:
                current_week = (year, week)
                week_end = dt
            elif (year, week) != current_week:
                # New week - previous date was week end
                week_ends.append(week_end)
                current_week = (year, week)
                week_end = dt
            else:
                week_end = dt

        # Add last week end
        if current_week is not None:
            week_ends.append(week_end)

        return week_ends


def create_calendar(trading_dates: Optional[list[date]] = None) -> Calendar:
    """Create a calendar instance.

    Args:
        trading_dates: Optional list of trading dates

    Returns:
        Calendar instance
    """
    return Calendar(trading_dates=trading_dates)
