import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ai_weather_quest.baseline import ranked_score


class BaselineTests(unittest.TestCase):
    def test_known_result(self):
        self.assertAlmostEqual(ranked_score([0, 1, 0], 1), 0)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            ranked_score([0, 1, 1], 1)
