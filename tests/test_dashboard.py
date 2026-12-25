import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location(
    "dashboard", Path(__file__).resolve().parents[1] / "dashboard.py"
)
dashboard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dashboard)


class DashboardTests(unittest.TestCase):
    def test_bar_limits(self):
        self.assertEqual(dashboard.bar(-10), "[" + "-" * 20 + "]")
        self.assertEqual(dashboard.bar(120), "[" + "#" * 20 + "]")

    def test_bar_half(self):
        self.assertEqual(dashboard.bar(50), "[" + "#" * 10 + "-" * 10 + "]")

    def test_themes_available(self):
        self.assertGreaterEqual(len(dashboard.THEMES), 2)


if __name__ == "__main__":
    unittest.main()
