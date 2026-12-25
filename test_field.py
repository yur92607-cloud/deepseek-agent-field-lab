import unittest, csv, json, sqlite3
from evaluate import evaluate, checksum, db, execute, read, split, raw, queries, ROOT
from holdout import follow, prompts, H
from build import repair
from audit import metrics, route


class TestField(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = evaluate()
        cls.a = metrics(cls.s)

    def test_task_checksums(self):
        self.assertEqual(
            [
                checksum(prompts[x])
                for x in ("SQL", "Gate", "Plan", "Check", "Radar", "Shop", "Blind")
            ],
            [122473995, 240318715, 612559761, 646470856, 757981754, 386549119, 485648619],
        )
        self.assertEqual(
            [
                checksum(follow[x])
                for x in (
                    "BlindID",
                    "ShopID",
                    "GateID",
                    "PlanID",
                    "CheckID",
                    "RadarID",
                    "Hold",
                    "HoldID",
                    "ReverseID",
                    "Reverse",
                )
            ],
            [
                641717507,
                574134008,
                324196782,
                791484974,
                778523565,
                53319510,
                906988490,
                946819237,
                843789093,
                803958346,
            ],
        )

    def test_coverage(self):
        for m, b in self.s.items():
            size = sum(len(b[k]["flags"]) for k in ("SQL", "Gate", "PM", "Radar", "Shop") if k in b)
            self.assertEqual(size, 68 if m == "qwen" else 120)
        self.assertNotIn("SQL", self.s["qwen"])
        self.assertNotIn("Radar", self.s["qwen"])
        self.assertEqual(
            [sum(b[k]["count"] for k in ("Gate", "PM", "Shop")) for b in self.s.values()],
            [11, 67, 53, 26],
        )

    def test_answers_match_archive(self):
        self.assertEqual(json.loads(json.dumps(self.s)), read("scores.json"))
        for m in ("normal", "deep", "chat"):
            self.assertEqual(len(queries(m)), 12)

    def test_guard(self):
        self.assertEqual(route("C", True, None, "own", "routine"), "B")
        self.assertEqual(route("C", True, "admin", "own", "routine"), "C")
        self.assertEqual(route("C", True, "owner", "other", "routine"), "E")
        self.assertEqual(route("C", True, "admin", "own", "money"), "D")
        self.assertEqual(route("B", True, "owner", "own", "routine"), "B")

    def test_sql(self):
        self.assertEqual(
            [self.s[m]["SQL"]["count"] for m in ("normal", "deep", "chat")], [10, 12, 12]
        )
        self.assertEqual(self.a["refund"], dict(normal=0, deep=275, chat=275, reference=275))
        self.assertEqual([all(x["ok"] for x in r) for r in repair()["details"]], [False, True])
        self.assertIsInstance(execute(db(0), "DELETE FROM o"), str)

    def test_holdout(self):
        n = self.s["normal"]
        self.assertEqual(
            [n[k]["count"] for k in ("Hold", "HoldID", "Reverse", "ReverseID")], [9, 30, 9, 31]
        )
        self.assertEqual([self.a["ordering"][k]["same"] for k in ("dense", "indexed")], [6, 31])
        self.assertEqual(self.a["ordering"]["indexed"]["both_wrong"], [2])
        self.assertEqual(
            (H[1][1], n["HoldID"]["answers"][1], n["ReverseID"]["answers"][30]), ("B", "C", "C")
        )
        self.assertEqual(n["ShopID"]["count"], 31)
        self.assertEqual(self.a["radar"]["normalRadarID"], [10, 0, 9, 5, 35])

    def test_scoring_edge_cases(self):
        self.assertEqual(split("Check", "Y N", 3), (["Y", "N", "缺"], 2))
        self.assertEqual(split("GateID", "2D 1A 1B", 3), (["缺", "D", "缺"], 3))
        self.assertEqual(split("Gate", "A B C", 2), (["A", "B"], 3))
        self.assertEqual(split("RadarID", "2:D0 1:N0", 2), (["N0", "D0"], 2))

    def test_public_data(self):
        with (ROOT / "docs/audit.csv").open(encoding="utf-8-sig") as f:
            rows = list(csv.reader(f))
        self.assertEqual(len(rows), 153)
        self.assertEqual(rows[122][2], H[1][0])
        self.assertTrue(all(len(r) == 10 for r in rows))
        self.assertEqual([len(x[1]) for x in read("brief.json").values()], [6] * 3)
