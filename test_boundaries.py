import csv
import sqlite3
import unittest
from contextlib import closing
from xml.etree import ElementTree

import boundaries
import paired
from evaluate import ROOT, read, evaluate


class TestBoundaryReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grid = boundaries.simulate()
        cls.stats = boundaries.summarize(cls.grid)

    def test_grid_coverage_and_reference(self):
        self.assertEqual([g["mask"] for g in self.grid], list(range(128)))
        self.assertEqual(self.stats, read("boundaries.json"))
        self.assertEqual(self.grid[0]["examples"]["4"]["expected"], [(400,)])
        self.assertEqual(self.grid[32]["examples"]["4"]["expected"], [(382,)])
        for row in self.grid:
            self.assertEqual(row["statuses"]["deep"], ["pass"] * 12)
            self.assertEqual(row["statuses"]["chat"], ["pass"] * 12)
            expected = ["pass"] * 12
            expected[8] = "error"
            if not row["mask"] & 32:
                expected[3] = "wrong"
                self.assertEqual(row["examples"]["4"]["normal"], [(0,)])
            if not row["mask"] & 64:
                expected[11] = "wrong"
            self.assertEqual(row["statuses"]["normal"], expected)
            self.assertEqual(row["repaired"], ["error", "pass"])

    def test_isolated_flips(self):
        expected = [[0] * 7 for _ in range(12)]
        expected[3][1] = expected[11][0] = 64
        self.assertEqual(self.stats["flips"]["normal"], expected)
        self.assertEqual(self.stats["repaired"], [0, 128])
        self.assertEqual(self.stats["counts"]["normal"][3], [64, 64, 0])
        self.assertEqual(self.stats["counts"]["normal"][8], [0, 0, 128])

    def test_read_only(self):
        with closing(boundaries.load_snapshot(boundaries.fixture(0))) as c:
            with self.assertRaises(sqlite3.DatabaseError):
                c.execute("DELETE FROM o")
            with self.assertRaises(sqlite3.DatabaseError):
                c.execute("PRAGMA query_only=OFF")
        for mask in (-1, 128):
            with self.assertRaises(ValueError):
                boundaries.fixture(mask)

    def test_csv_matches_queries(self):
        with (ROOT / "docs/sql-grid.csv").open(encoding="utf-8-sig", newline="") as f:
            records = list(csv.reader(f))[1:]
        self.assertEqual(len(records), 1536)
        for n, r in enumerate(records):
            mask, q = divmod(n, 12)
            self.assertEqual(r[0], f"F{mask:07b}")
            self.assertEqual("".join(r[1:8]), r[0][1:])
            self.assertEqual(r[8], f"S{q+1:02d}")
            row = self.grid[mask]
            self.assertEqual(r[9:12], [row["statuses"][m][q] for m in boundaries.MODELS])
            self.assertEqual(r[12], {8: "error", 11: "pass"}.get(q, ""))


class TestMerchantPairs(unittest.TestCase):
    def test_case_alignment(self):
        scores = evaluate()
        pairs = paired.compare(scores)
        self.assertEqual([p["counts"] for p in pairs], [[22, 1, 8, 1], [23, 1, 8, 0]])
        self.assertEqual([p["lengths"] for p in pairs], [[32, 32], [37, 32]])
        for k, row in zip(paired.ORDERS, pairs):
            self.assertEqual([c["id"] for c in row["cases"] if c["status"] == 1], ["H02"])
            for i, c in enumerate(row["cases"]):
                self.assertEqual(c["pos"], i + 1 if k == "Hold" else 32 - i)
                for key, ans in ((k, "original"), (k + "ID", "indexed")):
                    self.assertEqual(c[ans] == c["target"], scores["normal"][key]["flags"][c["pos"] - 1])
        svg = (ROOT / "docs/changes.svg").read_text("utf-8-sig")
        self.assertEqual(svg, paired.chart(pairs))
        self.assertEqual(len(ElementTree.fromstring(svg).findall(".//{*}rect")), 65)
        with (ROOT / "docs/merchant-pairs.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))[1:]
        self.assertEqual(len(rows), 64)
        self.assertEqual([r[0] for r in rows if r[-1] == "对转错"], ["H02", "H02"])


if __name__ == "__main__":
    unittest.main()
