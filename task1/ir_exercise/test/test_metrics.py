import json
import unittest
from pathlib import Path


class MetricsFillTest(unittest.TestCase):
    # TODO:
    #  Fill in your macro-averaged metrics (numbers between 0 and 1).
    #  The test will check they are valid and then write them to student_metrics.json for further evaluation
    def test_metrics_filled_and_exported(self):
        ndcg_at_5 = 0.6927882685031833
        recall_at_10 = 0.825
        precision_at_1 = 0.5
        MAP = 0.6291666666666667
        MRR = 0.6833333333333333

        metrics = {
            "ndcg@5": ndcg_at_5,
            "r@10": recall_at_10,
            "p@1": precision_at_1,
            "MAP": MAP,
            "MRR": MRR,
        }

        # All metrics must be provided
        for name, val in metrics.items():
            self.assertIsNotNone(val, f"Please fill {name} (got None).")
            self.assertIsInstance(val, (int, float), f"{name} must be a number.")
            self.assertGreaterEqual(val, 0.0, f"{name} must be ≥ 0.0.")
            self.assertLessEqual(val, 1.0, f"{name} must be ≤ 1.0.")

        out_path = Path("student_metrics.json")
        with out_path.open("w", encoding="utf-8") as f:
            json.dump(metrics, f, indent=2, ensure_ascii=False)

        self.assertTrue(out_path.exists(), "student_metrics.json was not created.")
        loaded = json.loads(out_path.read_text(encoding="utf-8"))
        for key in metrics.keys():
            self.assertIn(key, loaded, f"Key {key} missing in student_metrics.json")
