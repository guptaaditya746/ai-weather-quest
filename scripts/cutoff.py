"""The Day 1 data cut-off rule of the AI Weather Quest, as a check that raises (standard library only).

Rule (official sources, read 30 December 2026):
  * Terms: "Day 1 marks the official forecast start date of each forecast workflow.
    Participants commit to using only data available up to this point in the forecasts."
    https://aiweatherquest.ecmwf.int/terms-of-ai-weather-quest/
  * Submitting forecasts: "Day 1: Forecast initialisation date (Thursday ... 00:00 UTC)" and
    "Participants may use any data with a timestamp strictly prior or equal to Thursday 00 UTC
    to initialise their models", regardless of when the data becomes available.
    https://aiweatherquest.ecmwf.int/submitting-forecasts/

So the cut-off is Day 1 at 00:00 UTC, and an input is allowed if its LAST timestamp is at or
before that instant. Callers pass the end time of each input:
  * a datetime is compared directly (naive datetimes are taken as UTC);
  * a plain date means "a value for that whole day" (for example a daily mean of
    00/06/12/18 UTC), so it is allowed only if the day is before Day 1.
"""
from datetime import date, datetime, time, timedelta, timezone


class CutoffError(ValueError):
    """An input has a timestamp after Day 1 00:00 UTC of the forecast."""


def cutoff_instant(init_date):
    """Day 1 00:00 UTC as an aware datetime. init_date: a date (or a datetime at 00:00)."""
    if isinstance(init_date, datetime):
        if init_date.tzinfo is not None:
            init_date = init_date.astimezone(timezone.utc).replace(tzinfo=None)
        if init_date.time() != time(0):
            raise ValueError("Day 1 starts at 00:00 UTC; pass the initialisation date")
        init_date = init_date.date()
    return datetime.combine(init_date, time(0), tzinfo=timezone.utc)


def _as_end_instant(t):
    if isinstance(t, datetime):
        return t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t.astimezone(timezone.utc)
    if isinstance(t, date):
        # whole-day value: its data run until the end of that day
        return datetime.combine(t + timedelta(1), time(0), tzinfo=timezone.utc) - timedelta(microseconds=1)
    raise TypeError(f"expected date or datetime, got {type(t).__name__}")


def check_cutoff(data_times, init_date):
    """Raise CutoffError if any input time is after Day 1 (init_date) 00:00 UTC.

    Returns the number of inputs checked, so callers can assert the check saw something."""
    limit = cutoff_instant(init_date)
    n, late = 0, []
    for t in data_times:
        n += 1
        end = _as_end_instant(t)
        if end > limit:
            late.append(end)
    if late:
        raise CutoffError(f"{len(late)} of {n} inputs end after Day 1 ({limit:%Y-%m-%d %H:%M} UTC); "
                          f"latest {max(late):%Y-%m-%d %H:%M} UTC")
    return n


def week_end(start):
    """Last timestamp of a 7-day input that starts on `start` (a date).

    Weekly means of 00/06/12/18 UTC end at day 7, 18 UTC; weekly rainfall sums end at the
    accumulation time day 8, 00 UTC. We use the later one for every variable (strict)."""
    return datetime.combine(start + timedelta(7), time(0), tzinfo=timezone.utc)
