"""Unit checks for the E4 agreement calculation (no private data)."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "results/E4/human_validation"))
from score_e4 import kappa

class KappaTests(unittest.TestCase):
    def test_perfect_agreement(self):
        self.assertAlmostEqual(kappa(["0", "1", "unclear"], ["0", "1", "unclear"]), 1.0)
    def test_chance_agreement(self):
        self.assertAlmostEqual(kappa(["0", "0", "1", "1"], ["0", "1", "0", "1"]), 0.0)
    def test_complete_disagreement(self):
        self.assertAlmostEqual(kappa(["0", "1"], ["1", "0"]), -1.0)
    def test_constant_labels(self):
        self.assertIsNone(kappa(["0", "0"], ["0", "0"]))

if __name__ == "__main__":
    unittest.main()
