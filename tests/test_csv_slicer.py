import csv
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from csv_slicer import slice_csv, safe_component


def write_csv(path, rows, fieldnames=("name", "state", "year")):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


class TestSlicer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.src = os.path.join(self.tmp.name, "in.csv")
        self.out = os.path.join(self.tmp.name, "out")

    def test_multi_column_split(self):
        write_csv(self.src, [
            {"name": "A", "state": "LA", "year": "2025"},
            {"name": "B", "state": "LA", "year": "2026"},
            {"name": "C", "state": "TX", "year": "2026"},
            {"name": "D", "state": "LA", "year": "2026"},
        ])
        result = slice_csv(self.src, self.out, ["state", "year"])
        self.assertEqual(result["rows"], 4)
        rows = read_csv(os.path.join(self.out, "LA", "2026", "part-00000.csv"))
        self.assertEqual([r["name"] for r in rows], ["B", "D"])
        rows = read_csv(os.path.join(self.out, "TX", "2026", "part-00000.csv"))
        self.assertEqual([r["name"] for r in rows], ["C"])

    def test_missing_values_go_to_unknown(self):
        write_csv(self.src, [
            {"name": "A", "state": "", "year": "2026"},
            {"name": "B", "state": "LA", "year": ""},
        ])
        slice_csv(self.src, self.out, ["state", "year"])
        self.assertTrue(os.path.exists(os.path.join(self.out, "UNKNOWN", "2026", "part-00000.csv")))
        self.assertTrue(os.path.exists(os.path.join(self.out, "LA", "UNKNOWN", "part-00000.csv")))

    def test_header_written_and_preserved(self):
        write_csv(self.src, [{"name": "A", "state": "LA", "year": "2026"}])
        slice_csv(self.src, self.out, ["state"])
        with open(os.path.join(self.out, "LA", "part-00000.csv"), encoding="utf-8") as fh:
            self.assertEqual(fh.readline().strip(), "name,state,year")

    def test_missing_column_raises(self):
        write_csv(self.src, [{"name": "A", "state": "LA", "year": "2026"}])
        with self.assertRaises(ValueError):
            slice_csv(self.src, self.out, ["county"])

    def test_rows_per_file_rolls_over(self):
        write_csv(self.src, [{"name": str(i), "state": "LA", "year": "2026"} for i in range(5)])
        result = slice_csv(self.src, self.out, ["state"], rows_per_file=2)
        self.assertEqual(result["files"], 3)

    def test_safe_component(self):
        self.assertEqual(safe_component("New York"), "New_York")
        self.assertEqual(safe_component(""), "UNKNOWN")
        self.assertEqual(safe_component(None), "UNKNOWN")
        self.assertEqual(safe_component("a/b"), "a_b")


if __name__ == "__main__":
    unittest.main()
