import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jarvis import metrics


class MetricsTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.path = Path(self.temporary.name) / ".jarvis-metrics.json"
        self.patcher = patch.object(metrics, "METRICS_FILE", self.path)
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()
        self.temporary.cleanup()

    def test_starts_empty(self):
        summary = metrics.summary()
        self.assertEqual(summary["total_actions"], 0)
        self.assertEqual(summary["estimate"]["minutes"], 0)
        for kind in metrics.COUNTERS:
            self.assertEqual(summary["counters"][kind], 0)

    def test_record_and_summary(self):
        metrics.record("consultas", 2)
        metrics.record("documentos")
        summary = metrics.summary()
        self.assertEqual(summary["counters"]["consultas"], 2)
        self.assertEqual(summary["counters"]["documentos"], 1)
        self.assertEqual(summary["total_actions"], 3)
        self.assertEqual(summary["estimate"]["minutes"], 2 * 3 + 20)
        self.assertEqual(summary["estimate"]["hours"], 0.4)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    def test_reset(self):
        metrics.record("analisis", 3)
        metrics.reset_metrics()
        self.assertEqual(metrics.summary()["total_actions"], 0)
        self.assertTrue(self.path.exists())

    def test_rejects_unknown_kind_and_bad_amount(self):
        with self.assertRaises(metrics.MetricsError):
            metrics.record("hack")
        with self.assertRaises(metrics.MetricsError):
            metrics.record("consultas", 0)
        with self.assertRaises(metrics.MetricsError):
            metrics.record("consultas", True)

    def test_corrupt_file_is_ignored(self):
        self.path.write_text("no es json", encoding="utf-8")
        self.assertEqual(metrics.summary()["total_actions"], 0)

    def test_negative_and_invalid_counters_are_cleaned(self):
        self.path.write_text(json.dumps({
            "created": 1,
            "updated": 2,
            "counters": {"consultas": -5, "documentos": True, "analisis": 2},
        }), encoding="utf-8")
        summary = metrics.summary()
        self.assertEqual(summary["counters"]["consultas"], 0)
        self.assertEqual(summary["counters"]["documentos"], 0)
        self.assertEqual(summary["counters"]["analisis"], 2)


if __name__ == "__main__":
    unittest.main()
