"""Paired replay of archived SQL. The predefined 2**7 grid is in BOUNDARIES.md."""
from collections import Counter
from contextlib import closing
from itertools import accumulate
import csv
import json
import sqlite3

from evaluate import S, ROOT, queries, execute, equal, checksum

FACTORS = ["首购日覆盖", "同单两次退款", "大额失败订单", "重复红色商品行", "次日复购", "最大订单并列", "商家成交并列"]
MODELS = ("normal", "deep", "chat")
STATES = ("pass", "wrong", "error")


def fixture(mask):
    """A deterministic, referentially consistent snapshot. No external connections."""
    if not 0 <= mask < 128:
        raise ValueError(mask)
    dense, refund, failed, repeated, revisit, order_tie, shop_tie = [
        mask & (1 << shift) for shift in range(6, -1, -1)
    ]
    # Keep a non-purchaser in channel 3. The two stores in the northern region
    # differ only by 5 units when the store tie is disabled.
    second = 100 if order_tie else 60
    store2 = 100 + second + (0 if shop_tie else 5)
    orders = [
        (1, 1, 1, 1, 100, 1),
        (2, 1, 1, 1, second, 1),
        (3, 4, 2, 4, store2, 1),
        (4, 5, 3, 5, 75, 1),
    ]
    if dense:
        orders.extend((10 + d, d, 3, d, 30, 1) for d in (2, 3, 6, 7))
    if revisit:
        orders.extend([(21, 1, 4, 2, 12, 1), (22, 1, 4, 2, 15, 1)])
    if failed:
        orders.append((25, 8, 1, 1, 9000, 0))
    items = [(i, "red" if i in (1, 3, 25) else "blue") for i, *_ in orders]
    if repeated:
        items.append((1, "red"))
    return {
        "users": [(u, 1 + u % 2) for u in range(1, 8)] + [(8, 3)],
        "shop": [(1, "北"), (2, "北"), (3, "南"), (4, "南")],
        "cal": [(d,) for d in range(1, 8)],
        "ch": [(1,), (2,), (3,)],
        "o": orders,
        "r": [(1, 7), (1, 11)] if refund else [],
        "item": items,
        "viewlog": [(1, 1), (1, 1), (4, 1), (4, 3), (5, 5), (7, 4), (8, 1)],
    }


def oracle(t):
    """Pure Python references independent of the SQL implementation."""
    paid = [row[:5] for row in t["o"] if row[5] == 1]
    calendar = [d for d, in t["cal"]]
    channels, regions = dict(t["users"]), dict(t["shop"])
    people, days = {}, {d: set() for d in calendar}
    best, revenue, by_day, by_channel = {}, Counter(), Counter(), Counter()
    red = {i for i, c in t["item"] if c == "red"}
    for i, u, m, d, amt in paid:
        days[d].add(u)
        people.setdefault(u, set()).add(d)
        best[m] = max(best.get(m, (-1, 0)), (amt, -i))
        revenue[m] += amt
        by_day[d] += amt
        by_channel[channels[u]] += amt
    gross = sum(by_day.values())
    firsts = Counter(min(ds) for ds in people.values())
    zone_max = {}
    for m, total in revenue.items():
        zone_max[regions[m]] = max(zone_max.get(regions[m], 0), total)
    converted = {u for u, d in t["viewlog"] if u in people and max(people[u]) > d}
    return [
        [(len(paid), gross)],
        [(d, len(days[d])) for d in calendar],
        [(u,) for u in channels if u not in people],
        [(gross - sum(v for i, v in t["r"]),)],
        [(c, by_channel[c]) for c, in t["ch"]],
        [(m, -row[1]) for m, row in best.items()],
        [(sum(min(ds) + 1 in ds for ds in people.values()),)],
        [(sum(amt for i, u, m, d, amt in paid if i in red),)],
        list(zip(calendar, accumulate(by_day[d] for d in calendar))),
        [(regions[m], m) for m, v in revenue.items() if v == zone_max[regions[m]]],
        [(u,) for u in converted],
        [(d, firsts[d]) for d in calendar],
    ]


def load_snapshot(t):
    c = sqlite3.connect(":memory:")
    c.executescript("""
        CREATE TABLE o(i INTEGER PRIMARY KEY,u,m,d,amt,ok);
        CREATE TABLE users(u INTEGER PRIMARY KEY,c);
        CREATE TABLE shop(m INTEGER PRIMARY KEY,z);
        CREATE TABLE r(i,v);
        CREATE TABLE item(i,color);
        CREATE TABLE cal(d);
        CREATE TABLE ch(c);
        CREATE TABLE viewlog(u,d);
    """)
    for name, rows in t.items():
        if rows:
            fields = ",".join("?" for _ in rows[0])
            c.executemany(f"INSERT INTO {name} VALUES ({fields})", rows)
    c.commit()
    c.execute("PRAGMA query_only=ON")
    allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}
    c.set_authorizer(lambda op, *_: sqlite3.SQLITE_OK if op in allowed else sqlite3.SQLITE_DENY)
    return c


def state(actual, expected):
    if isinstance(actual, str):
        return "error"
    return "pass" if equal(actual, expected) else "wrong"


def simulate():
    source = {key: queries(key) for key in MODELS}
    fixes = (ROOT / "results/repair.sql").read_text("utf-8-sig").strip()
    assert checksum(fixes) == 3143510
    repair = dict(zip((8, 11), fixes.splitlines(), strict=True))
    grid = []
    for mask in range(128):
        sample = fixture(mask)
        reference = oracle(sample)
        with closing(load_snapshot(sample)) as c:
            for i, (_, q) in enumerate(S):
                if not equal(execute(c, q), reference[i]):
                    raise ValueError(f"Conflicting references at {mask:07b}, S{i+1:02d}")
            results = {m: [execute(c, q) for q in qs] for m, qs in source.items()}
            fixed = {i: execute(c, q) for i, q in repair.items()}
            statuses = {m: [state(x, y) for x, y in zip(xs, reference)] for m, xs in results.items()}
            grid.append(dict(
                mask=mask, statuses=statuses,
                inputs=[(*order, sum(i == order[0] and color == "red" for i, color in sample["item"]),
                         sum(v for i, v in sample["r"] if i == order[0])) for order in sample["o"]],
                repaired=[state(val, reference[i]) for i, val in fixed.items()],
                examples={str(i + 1): {
                    "expected": reference[i], **{m: results[m][i] for m in MODELS},
                    **({"fixed": fixed[i]} if i in fixed else {})
                } for i in (3, 8, 11)},
            ))
    return grid


def summarize(grid):
    counts, shifts = {}, {}
    for m in MODELS:
        counts[m], shifts[m] = [], []
        for i in range(12):
            values = [x["statuses"][m][i] for x in grid]
            counts[m].append([values.count(state) for state in STATES])
            shifts[m].append([
                sum((values[n] == "pass") != (values[n + bit] == "pass")
                    for n in range(128) if not n & bit)
                for bit in (64, 32, 16, 8, 4, 2, 1)
            ])
    return {
        "conditions": len(grid), "factors": FACTORS,
        "counts": counts, "flips": shifts,
        "repaired": [sum(x["repaired"][i] == "pass" for x in grid) for i in (0, 1)]
    }


def export(grid):
    result = summarize(grid)
    file = ROOT / "results/boundaries.json"
    file.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    with (ROOT / "docs/sql-grid.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["条件", *FACTORS, "题号", *MODELS, "普通模式收到执行反馈后"])
        for row in grid:
            bits = format(row["mask"], "07b")
            for i in range(12):
                fix = row["repaired"][(8, 11).index(i)] if i in (8, 11) else ""
                w.writerow(["F" + bits, *bits, f"S{i+1:02d}", *[row["statuses"][m][i] for m in MODELS], fix])
    return result


if __name__ == "__main__":
    summary = export(simulate())
    for m in MODELS:
        print(m, summary["counts"][m])
    print("Repair pass counts on S09 and S12", summary["repaired"])
