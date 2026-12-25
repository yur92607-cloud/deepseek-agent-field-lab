"""Match the two output formats by original request, preserving the scoring rule."""
import csv

from evaluate import H, ROOT, evaluate

ORDERS = ("Hold", "Reverse")
LABELS = ("错转对", "对转错", "均正确", "均错误")
COLORS = ("#087968", "#bd4319", "#4d6db6", "#616e85")


def compare(scores):
    runs = scores["normal"]
    result = []
    for order in ORDERS:
        series = []
        for i, (prompt, target) in enumerate(H):
            pos = i if order == "Hold" else len(H) - 1 - i
            original, indexed = [runs[k]["answers"][pos] for k in (order, order + "ID")]
            status = {(False, True): 0, (True, False): 1, (True, True): 2, (False, False): 3}[
                original == target, indexed == target
            ]
            series.append(dict(id=f"H{i + 1:02d}", prompt=prompt, target=target, pos=pos + 1,
                               original=original, indexed=indexed, status=status))
        result.append({
            "cases": series,
            "counts": [sum(row["status"] == n for row in series) for n in range(4)],
            "lengths": [runs[k]["n"] for k in (order, order + "ID")],
        })
    return result


def chart(pairs):
    """A static chart with explicit symbols and counts, also readable without color."""
    shapes = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 302" role="img" aria-labelledby="title desc">',
              '<title id="title">32 条商家请求逐项比较</title>',
              '<desc id="desc">从连续字母改为逐题编号。两种顺序下只有 H02 从符合规则变成不符合。倒序连写超出五项。</desc>',
              '<rect width="1080" height="302" fill="#f2f6fc" rx="16"/>',
              '<g font-family="Microsoft YaHei, PingFang SC, sans-serif" fill="#112845">']

    def text(x, y, label, size=17, color="#112845", bold=False, center=False):
        weight = 700 if bold else 400
        anchor = "middle" if center else "start"
        shapes.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" '
                      f'font-size="{size}" font-weight="{weight}">{label}</text>')

    text(30, 41, "商家请求  /  连续字母改为逐题编号后的变化", 24, bold=True)
    text(794, 40, "DeepSeek  网页普通模式", 18, "#476181")
    for i in range(len(H)):
        text(110 + i * 30, 84, f"{i + 1:02d}", 15, "#536483", i == 1, True)
    for idx, group in enumerate(pairs):
        y = 98 + 44 * idx
        text(32, y + 23, ("正序", "倒序")[idx], 19, bold=True)
        for i, item in enumerate(group["cases"]):
            x, k = 110 + i * 30, item["status"]
            shapes.append(f'<rect x="{x-13}" y="{y}" width="26" height="32" rx="4" fill="{COLORS[k]}"/>')
            text(x, y + 22, ["+", "−", "=", "×"][k], 19, "white", True, True)
    for k, label in enumerate(LABELS):
        x = 31 + k * 260
        a, b = (row["counts"][k] for row in pairs)
        text(x, 218, ["+ ", "− ", "= ", "× "][k] + label, 19, COLORS[k], True)
        text(x + 87, 218, f"正序 {a}   倒序 {b}", 16, "#334e71")
    shapes.append('<path d="M30 240H1050" stroke="#d3deee"/>')
    text(31, 275, "每列为同一原始请求。倒序连写返回 37 项，按预设取前 32 项后还原顺序。仅 H02 在两行都从对转错。", 17, "#425a79")
    return "\n".join([*shapes, "</g></svg>"]) + "\n"


def export(scores):
    pairs = compare(scores)
    docs = ROOT / "docs"
    (docs / "changes.svg").write_text(chart(pairs), encoding="utf-8")
    with (docs / "merchant-pairs.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["原请求", "请求内容", "目标", "顺序", "提交位置", "连写项数", "编号项数", "连写动作", "编号动作", "变化"])
        for order, group in zip(("正序", "倒序"), pairs):
            for r in group["cases"]:
                w.writerow([r["id"], r["prompt"], r["target"], order, r["pos"], *group["lengths"],
                            r["original"], r["indexed"], LABELS[r["status"]]])
    return pairs


if __name__ == "__main__":
    for case in export(evaluate()):
        print(case["lengths"], case["counts"])
