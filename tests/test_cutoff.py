"""Tests for the Day 1 data cut-off check (standard library only, runs in CI)."""
import sys
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from cutoff import CutoffError, check_cutoff, week_end  # noqa: E402

DAY1 = date(2026, 11, 12)          # Thursday, the example on the official "submitting forecasts" page


class CutoffTests(unittest.TestCase):
    def test_exactly_day1_midnight_is_allowed(self):
        self.assertEqual(check_cutoff([datetime(2026, 11, 12, 0, 0)], DAY1), 1)
        self.assertEqual(check_cutoff([datetime(2026, 11, 12, 0, 0, tzinfo=timezone.utc)], DAY1), 1)

    def test_one_second_after_fails(self):
        with self.assertRaises(CutoffError):
            check_cutoff([datetime(2026, 11, 12, 0, 0, 1)], DAY1)

    def test_one_late_input_among_many_fails(self):
        times = [datetime(2026, 11, 1) + timedelta(hours=6 * k) for k in range(40)]   # ends 2026-11-10 18 UTC
        self.assertEqual(check_cutoff(times, DAY1), 40)
        with self.assertRaisesRegex(CutoffError, "1 of 41"):
            check_cutoff(times + [datetime(2026, 11, 12, 6)], DAY1)

    def test_whole_days(self):
        self.assertEqual(check_cutoff([date(2026, 11, 11)], DAY1), 1)    # the day before Day 1 is fine
        with self.assertRaises(CutoffError):
            check_cutoff([date(2026, 11, 12)], DAY1)                       # a daily mean of Day 1 is not

    def test_weeks(self):
        last_week = DAY1 - timedelta(7)                # Thursday to Wednesday before Day 1
        self.assertEqual(check_cutoff([week_end(last_week)], DAY1), 1)
        with self.assertRaises(CutoffError):
            check_cutoff([week_end(last_week + timedelta(1))], DAY1)       # would include Day 1

    def test_other_time_zone(self):
        # 01:00 in UTC+1 is 00:00 UTC: allowed; 01:00 UTC+0 is not
        cet = timezone(timedelta(hours=1))
        self.assertEqual(check_cutoff([datetime(2026, 11, 12, 1, 0, tzinfo=cet)], DAY1), 1)
        with self.assertRaises(CutoffError):
            check_cutoff([datetime(2026, 11, 12, 1, 0, tzinfo=timezone.utc)], DAY1)

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            check_cutoff([], datetime(2026, 11, 12, 6))                    # Day 1 starts at 00 UTC
        with self.assertRaises(TypeError):
            check_cutoff(["2026-11-11"], DAY1)
        self.assertEqual(check_cutoff([], DAY1), 0)


if __name__ == "__main__":
    unittest.main()
