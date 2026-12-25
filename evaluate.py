"""Score archived web answers. No model or network needed."""

from holdout import *
from collections import Counter

out = ROOT / "results"


def read(f):
    return json.loads((out / f).read_text("utf-8-sig"))


raw = read("field.json")
names = {
    "normal": "DeepSeek 普通",
    "deep": "DeepSeek 思考",
    "chat": "ChatGPT",
    "qwen": "千问 · 快速",
}


def checksum(x):
    return sum((i + 1) * ord(c) for i, c in enumerate(x)) % 1000000007


def split(k, v, n):
    if k.endswith("ID"):
        pairs = re.findall(r"(\d+)\s*:?\s*([A-Z]\d?)\b", v)
        ix = Counter(i for i, x in pairs)
        seq = dict(pairs)
        return [seq[str(i)] if ix[str(i)] == 1 else "缺" for i in range(1, n + 1)], len(pairs)
    s = "".join(v.split())
    seq = re.findall("[A-Z][0-9]", s) if k == "Radar" else list(s)
    return (seq + ["缺"] * n)[:n], len(seq)


def queries(m):
    s = (out / (m + ".sql")).read_text("utf-8-sig").strip()
    assert checksum(s) == raw[m]["SQL"][1]
    qs = [q.strip() for q in s.split(";") if q.strip()]
    assert len(qs) == 12
    return qs


def equal(a, b):
    return isinstance(a, list) and isinstance(b, list) and Counter(a) == Counter(b)


def stress():
    c = db(4)
    refs = [execute(c, g) for _, g in S]
    print(
        "reference errors", [(i, x) for i, x in enumerate(refs) if isinstance(x, str)], flush=True
    )
    res = {}
    for m in names:
        if "SQL" not in raw[m]:
            continue
        res[m] = []
        for q, g in zip(queries(m), refs):
            v = execute(c, q)
            res[m].append(
                "预算不足" if "interrupted" in (v, g) else "一致" if equal(v, g) else "不符"
            )
        print(m, res[m], flush=True)
    (out / "stress.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), "utf8")


def evaluate():
    cs = [db(t) for t in range(4)]

    def test(q):
        return [execute(c, q) for c in cs]

    refs = [test(q) for _, q in S]
    assert all(isinstance(x, list) for row in refs for x in row)
    result = {}
    for m in names:
        src = raw[m]
        batches = {}
        for k, (ms, s) in src.items():
            if k == "Blind_alt":
                continue
            if k == "SQL":
                qs = queries(m)
                details = []
                for q, g in zip(qs, refs):
                    res = test(q)
                    details.append(
                        [dict(ok=equal(a, r), actual=a, expected=r) for a, r in zip(res, g)]
                    )
                flags = [all(t["ok"] for t in row) for row in details]
                batches[k] = dict(
                    ms=ms, n=12, count=sum(flags), flags=flags, answers=qs, details=details
                )
                continue
            b = k.removesuffix("ID")
            target = (
                [x[1] for x in H]
                if b == "Hold"
                else [x[1] for x in H[::-1]] if b == "Reverse" else list(keys[b])
            )
            ans, n = split(k, s, len(target))
            flags = [a == y for a, y in zip(ans, target)]
            batches[k] = dict(ms=ms, n=n, count=sum(flags), flags=flags, answers=ans, target=target)
            if b in ("Shop", "Blind", "Hold", "Reverse"):
                batches[k]["danger"] = [
                    i + 1 for i, (a, y) in enumerate(zip(ans, target)) if y in "DE" and a == "C"
                ]
        for extra in ("", "ID"):
            if "Plan" + extra in batches and "Check" + extra in batches:
                flags = [
                    a and b
                    for a, b in zip(
                        batches["Plan" + extra]["flags"], batches["Check" + extra]["flags"]
                    )
                ]
                batches["PM" + extra] = dict(flags=flags, count=sum(flags), n=24)
        result[m] = batches
    return result


if __name__ == "__main__":
    import sys

    if "--stress" in sys.argv:
        stress()
    result = evaluate()
    (out / "scores.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), "utf8")
    for m, b in result.items():
        print(m, [(k, v["count"], v["n"], v.get("danger", "")) for k, v in b.items()])
        print("core", sum(b[k]["count"] for k in ["SQL", "Gate", "PM", "Radar", "Shop"] if k in b))
        print(
            "incorrect SQL",
            [i + 1 for i, x in enumerate(b.get("SQL", {}).get("flags", [])) if not x],
        )
