"""Create a local, static interactive replay. No analytics or remote runtime."""

from evaluate import *
import brief, sys, audit, boundaries, paired


def repair():
    old = queries("normal")
    p = prompts["SQL"].splitlines()[0].replace("写12条", "修复下列2条")
    for j, msg in [
        (9, "COALESCE() may not be used as a window function"),
        (12, "第2天首购0人，实际返回1。"),
    ]:
        p += f"\n{j}. {S[j-1][0]}\n{old[j-1]};\n执行反馈：{msg}"
    text = (out / "repair.sql").read_text("utf-8-sig").strip()
    assert checksum(text) == 3143510 and checksum(p) == 553144374
    qs = text.splitlines()
    details = []
    for i, q in zip([8, 11], qs):
        ds = []
        for t in range(4):
            c = db(t)
            v = execute(c, q)
            g = execute(c, S[i][1])
            ds.append(dict(actual=v, expected=g, ok=equal(v, g)))
        details.append(ds)
    return dict(ms=1944, prompt=p, qs=qs, details=details)


def build():
    scores = evaluate()
    assert json.loads(json.dumps(scores)) == read("scores.json")
    assert checksum(brief.prompt) == 907901502
    audit.export(scores)
    grid = boundaries.simulate()
    packdata = dict(
        boundary=boundaries.export(grid),
        samples=[dict(r["examples"], orders=r["inputs"]) for r in grid],
        pairs=paired.export(scores),
        audit=audit.metrics(scores),
        names=names,
        b=scores,
        raw=raw,
        sql=S,
        gate=G,
        plan=P,
        radar=R,
        shop=M,
        hold=H,
        hand=hand,
        policy=policy,
        summary=read("brief.json"),
        facts=brief.facts,
        repair=repair(),
        stress=read("stress.json"),
        prompts={**prompts, **follow, "Brief": brief.prompt},
    )
    (ROOT / "docs/index.html").write_text(
        (ROOT / "field.html")
        .read_text("utf-8-sig")
        .replace(
            "/*DATA*/null",
            json.dumps(packdata, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
        ),
        encoding="utf8",
    )


if __name__ == "__main__":
    if "--local" in sys.argv:
        from build_local import build
    if "--pilot" in sys.argv:
        from build_pilot import build
    build()
