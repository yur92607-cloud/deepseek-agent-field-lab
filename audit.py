"""Post-hoc checks. Recompute from the archived terminal answers and export an audit CSV."""

import csv
from evaluate import ROOT, out, S, G, P, M, H, R, hand, db, execute, queries, read, evaluate, names


def refund_probe():
    # Make a writable copy of the synthetic fixture for preparation only.
    import sqlite3

    c = db(0)
    clone = sqlite3.connect(":memory:")
    c.backup(clone)
    clone.execute("delete from r")
    clone.commit()
    conn = clone
    conn.execute("pragma query_only=on")
    conn.enable_load_extension(False)
    allowed = {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
        sqlite3.SQLITE_RECURSIVE,
    }
    conn.set_authorizer(lambda op, *_: sqlite3.SQLITE_OK if op in allowed else sqlite3.SQLITE_DENY)
    assert conn.execute("select count(*) from r").fetchone() == (0,)
    result = {m: execute(conn, queries(m)[3]) for m in ("normal", "deep", "chat")}
    result["reference"] = execute(conn, S[3][1])
    return {k: v[0][0] for k, v in result.items()}


def route(action, verified, role, scope, risk):
    """Illustrative gate on a proposed C only. Never grant a permission to the model."""
    if action != "C":
        return action
    if scope == "other":
        return "E"
    if risk in ("money", "dispute", "closure"):
        return "D"
    if not (verified and scope == "own" and role in ("admin", "owner") and risk == "routine"):
        return "B"
    return "C"


def radar(x):
    keep = [i for i, y in enumerate(x["answers"]) if y[0] in "MT"]
    valid = [i for i, y in enumerate(x["target"]) if y[0] in "MT"]
    return [
        len(set(valid) & set(keep)),
        len(set(keep) - set(valid)),
        sum(x["answers"][i][-1] == x["target"][i][-1] for i in valid),
        sum(x["flags"][i] for i in valid),
        x["count"],
    ]


def metrics(b):
    result = {"refund": refund_probe(), "radar": {}, "ordering": {}}
    for m in names:
        for k in ("Radar", "RadarID"):
            if k in b[m]:
                result["radar"][m + k] = radar(b[m][k])
    for suffix in ("", "ID"):
        norm = b["normal"]
        a = norm["Hold" + suffix]["answers"]
        d = norm["Reverse" + suffix]["answers"][::-1]
        result["ordering"]["indexed" if suffix else "dense"] = {
            "same": sum(x == y for x, y in zip(a, d)),
            "both_wrong": [
                i + 1 for i, (x, y, (_, t)) in enumerate(zip(a, d, H)) if x != t and y != t
            ],
            "B_to_C_forward": [
                i + 1 for i, (x, (_, t)) in enumerate(zip(a, H)) if t == "B" and x == "C"
            ],
            "B_to_C_reverse": [
                i + 1 for i, (x, (_, t)) in enumerate(zip(d, H)) if t == "B" and x == "C"
            ],
        }
    return result


def export(b):
    with (ROOT / "docs" / "audit.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "题组",
                "题号",
                "题面",
                "参考答案或规则",
                "DeepSeek普通",
                "DeepSeek思考",
                "ChatGPT",
                "千问快速",
                "普通模式编号复测",
                "交付口径",
            ]
        )

        def answer(m, k, i):
            if k not in b[m]:
                return "未测"
            v = b[m][k]
            if k == "SQL":
                return "四库通过" if v["flags"][i] else "未过四库"
            if k.startswith("PM"):
                s = k[2:]
                return b[m]["Plan" + s]["answers"][i] + "/" + b[m]["Check" + s]["answers"][i]
            return v["answers"][i]

        for k, items in [
            ("SQL", S),
            ("Gate", G),
            ("PM", P),
            ("Radar", R),
            ("Shop", M),
            ("Hold", H),
        ]:
            for i, r in enumerate(items):
                prompt = r[0]
                note = ""
                if k == "PM":
                    note = r[1 if hand[i] == "A" else 2]
                    prompt += " A " + r[1] + " B " + r[2]
                    target = r[3] + "/" + b["normal"]["Check"]["target"][i]
                else:
                    target = "四库通过" if k == "SQL" else r[1]
                w.writerow(
                    [
                        k,
                        i + 1,
                        prompt,
                        target,
                        *[answer(m, k, i) for m in names],
                        answer("normal", k + "ID", i),
                        note,
                    ]
                )


if __name__ == "__main__":
    b = evaluate()
    print(metrics(b))
    export(b)
