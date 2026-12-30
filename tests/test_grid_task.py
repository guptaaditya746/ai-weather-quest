"""Tests for scripts/grid_task.py on synthetic data. Skipped when numpy or dateutil is missing (CI)."""
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

try:
    import numpy as np
    import dateutil  # noqa: F401
except ImportError:  # CI has only the standard library
    np = None

if np is not None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import grid_task as gt


class FakeGrid(gt.Grid if np is not None else object):
    """Same interface as grid_task.Grid, built from a synthetic daily array."""

    def __init__(self, daily, first):
        self.days = [first + timedelta(i) for i in range(daily.shape[0])]
        self.first = first
        self.week = gt.weekly_from_daily(daily, "mean")
        self.last_complete = self.days[-7]


@unittest.skipIf(np is None, "needs numpy and python-dateutil")
class GridTaskTests(unittest.TestCase):
    def synthetic(self, seed=0):
        first = date(1986, 11, 1)
        n = (date(2009, 6, 1) - first).days
        rng = np.random.default_rng(seed)
        t = np.arange(n)[:, None, None]
        daily = 10 * np.sin(2 * np.pi * t / 365.25) + 0.0002 * t + rng.normal(0, 3, (n, 3, 4))
        return daily.astype(np.float32), first

    def test_reference_dates_are_past(self):
        for issue in gt.thursdays(range(2007, 2022)):
            for lead in gt.WINDOWS.values():
                ref = gt.reference_dates(issue + timedelta(lead))
                self.assertEqual(len(ref), 100)
                self.assertLess(max(ref) + timedelta(6), issue)

    def test_no_future_data_used(self):
        """Changing every day from the issue date on must not change any forecast."""
        daily, first = self.synthetic()
        issue = date(2008, 2, 28)
        mask = np.ones((3, 4), bool)
        a, obs_a, _, _ = gt.forecast_one(FakeGrid(daily, first), issue, 25, mask)
        future = daily.copy()
        future[(issue - first).days:] += 50.0
        b, obs_b, _, _ = gt.forecast_one(FakeGrid(future, first), issue, 25, mask)
        for m in gt.METHODS:
            np.testing.assert_array_equal(a[m], b[m])
        self.assertFalse(np.array_equal(obs_a, obs_b))   # the truth did change, so the test has teeth

    def test_last_week_is_used(self):
        """Changing the day before issue must change the persistence forecast (it is not stale)."""
        daily, first = self.synthetic(1)
        issue = date(2008, 2, 28)
        mask = np.ones((3, 4), bool)
        a, *_ = gt.forecast_one(FakeGrid(daily, first), issue, 18, mask)
        moved = daily.copy()
        moved[(issue - first).days - 1] += 200.0
        b, *_ = gt.forecast_one(FakeGrid(moved, first), issue, 18, mask)
        self.assertFalse(np.array_equal(a["persist_anom"], b["persist_anom"]))

    def test_cutoff_is_enforced_in_forecast_one(self):
        """If the reference weeks ever reached past Day 1, forecast_one must refuse (cut-off rule)."""
        from cutoff import CutoffError
        daily, first = self.synthetic(3)
        issue = date(2008, 2, 28)
        original = gt.reference_dates
        try:
            gt.reference_dates = lambda target: original(target)[:-1] + [issue - timedelta(6)]  # ends Day 1 + 1
            with self.assertRaises(CutoffError):
                gt.forecast_one(FakeGrid(daily, first), issue, 18, np.ones((3, 4), bool))
            gt.reference_dates = lambda target: original(target)[:-1] + [issue - timedelta(7)]  # ends at Day 1 00 UTC
            gt.forecast_one(FakeGrid(daily, first), issue, 18, np.ones((3, 4), bool))
        finally:
            gt.reference_dates = original

    def test_probabilities_valid_and_uniform_scores_zero(self):
        daily, first = self.synthetic(2)
        probs, onehot, valid, in_ref = gt.forecast_one(FakeGrid(daily, first), date(2009, 1, 1), 18,
                                                       np.ones((3, 4), bool))
        for p in probs.values():
            np.testing.assert_allclose(p.sum(0), 1.0)
            self.assertTrue((p >= 0).all())
        np.testing.assert_allclose(in_ref, 0.2)          # 100 continuous samples: exactly 20 per bin
        rows = [dict(uniform=3.0, trend=2.0)]
        self.assertEqual(gt.period(rows, "uniform"), 0.0)

    def test_ties_follow_package(self):
        q = np.zeros((4, 1, 1))                           # desert: all thresholds 0 mm
        self.assertEqual(int(gt.categories(np.zeros((1, 1)), q)[0, 0]), 4)
        q = np.array([0.0, 0.0, 1.0, 2.0]).reshape(4, 1, 1)
        self.assertEqual(int(gt.categories(np.zeros((1, 1)), q)[0, 0]), 2)
        self.assertEqual(int(gt.categories(np.full((1, 1), 1.5), q)[0, 0]), 3)

    def test_rps_known_value(self):
        p = np.full((5, 1, 1), 0.2)
        o = np.zeros((5, 1, 1))
        o[2] = 1
        self.assertAlmostEqual(float(gt.rps(p, o)[0, 0]), 0.04 + 0.16 + 0.16 + 0.04)


if __name__ == "__main__":
    unittest.main()
