from pathlib import Path
import json, sys, statistics
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.resolve()))
from cases import cases

C = cases()
url = "https://github.com/yur92607-cloud/deepseek-agent-field-lab"
web = "https://yur92607-cloud.github.io/deepseek-agent-field-lab/"
for n, s in [("yr", "msyh"), ("yb", "msyhbd")]:
    fm.registerFont(TTFont(n, "C:/Windows/Fonts/" + s + ".ttc"))
W, H = A4
pdf = Canvas(str(root / "docs/report.pdf"), pagesize=A4)
pdf.setTitle("DeepSeek 在真实企业 Agent 工作流中的能力边界与产品机会")
pdf.setAuthor("yur92607-cloud")
navy = "#112845"
blue = "#2353C8"
teal = "#087967"
orange = "#AB491B"
gray = "#506681"
light = "#EEF3FC"
line = "#DBE5F1"


def box(x, y, w, h, color=light, r=7):
    pdf.setFillColor(HexColor(color))
    pdf.roundRect(x, H - y - h, w, h, r, fill=1, stroke=0)


def tx(x, y, s, sz=11, color=navy, b=False, right=False, limit=None):
    f = "yb" if b else "yr"
    if limit and fm.stringWidth(s, f, sz) > limit:
        print("width", s, round(fm.stringWidth(s, f, sz)), limit)
    pdf.setFont(f, sz)
    pdf.setFillColor(HexColor(color))
    (pdf.drawRightString if right else pdf.drawString)(x, H - y, s)


def link(x, y, s, target):
    tx(x, y, s, 9.5, blue, True)
    pdf.linkURL(
        target,
        (x, H - y - 3, x + fm.stringWidth(s, "yb", 9.5), H - y + 11),
        relative=0,
        thickness=0,
    )


def para(y, s, x=43, w=508, sz=11.3, lead=20, col=navy, maximum=None):
    lines = []
    buf = ""
    for a in s:
        if a == "\n" or (fm.stringWidth(buf + a, "yr", sz) > w and a not in "，。；、！）》？：”%"):
            lines.append(buf)
            buf = ""
        if a != "\n":
            buf += a
    if buf:
        lines.append(buf)
    for l in lines:
        tx(x, y, l, sz, col)
        y += lead
    if maximum and y - lead > maximum:
        print("height", lines, y - lead, maximum)
    return y


def page(n, lab, title=None, sub=None):
    box(0, 0, W, 6, blue, 0)
    tx(42, 39, "DEEPSEEK   /   AGENT LAB", 10, blue, True)
    tx(553, 39, "独立研究     /     " + lab, 9, gray, False, True)
    box(42, 790, 511, 1, line, 0)
    tx(42, 812, "yur92607-cloud     ·     2026.12     /     合成任务与网页版实测", 8.5, gray)
    tx(553, 812, f"0{n}   /   08", 9, blue, True, True)
    if title:
        tx(42, 90, title, 22, navy, True, limit=510)
        para(120, sub, sz=11.1, col=gray, maximum=164)


def heading(y, s):
    tx(42, y, s, 14, navy, True)


def note(y, h, title, s):
    box(42, y, 511, h, "#EAF5F2")
    box(42, y, 4, h, teal, 2)
    tx(58, y + 24, title, 12, teal, True)
    para(y + 43, s, x=58, w=470, sz=10.6, lead=16, maximum=y + h - 9)


def table(y, widths, rows, rh=31, sz=10.5):
    for j, row in enumerate(rows):
        box(42, y, sum(widths), rh, navy if j == 0 else ("#F1F5FC" if j % 2 else "#FAFBFD"), 0)
        x = 42
        for k, (a, w) in enumerate(zip(row, widths)):
            color = (
                "#FFFFFF"
                if not j
                else (teal if a == "通过" else orange if a in ("未通过", "驳回", "误删") else navy)
            )
            tx(x + 9, y + rh * 0.5 + 3.6, a, sz, color, not j, limit=w - 13)
            x += w
        y += rh
    return y


from evaluate import evaluate, names, read

b = evaluate()
order = ["normal", "deep", "chat", "qwen"]


def num(m, k):
    return str(b[m][k]["count"]) if k in b[m] else "未测"


def passage(y, h, t):
    heading(y, h)
    return para(y + 26, t, maximum=y + 91)


def end():
    pdf.showPage()


def caption(y, t):
    para(y, t, sz=9.7, col=gray, lead=16, maximum=y + 35)


page(1, "研究摘要   /   第三期")
tx(42, 91, "DeepSeek 在真实企业 Agent", 26, navy, True)
tx(42, 130, "工作流中的能力边界与产品机会", 26, navy, True)
tx(43, 164, "个人项目衍生的模拟实验     /     120 道主测题  +  32 道商家新题", 11, gray)
box(42, 191, 511, 146, navy)
tx(60, 218, "商家服务实验     /     DeepSeek 网页普通模式", 10, "#B7D2FF", True)
tx(60, 258, "加上编号，正序多答对 21 条。哪一条反而错了？", 19, "#FFFFFF", True, limit=478)
para(
    285,
    "32 条请求中，22 条由错转对，1 条由对转错。后者要求修改门牌号。两次带编号的回答都建议直接进入编辑页，但请求人只说已验证身份，未说明角色。",
    x=60,
    w=468,
    sz=11,
    lead=19,
    col="#E5F0FF",
    maximum=324,
)
heading(380, "从四个工作流看企业能把哪一步交出去")
table(
    398,
    [86, 200, 225],
    [
        ["场景", "看到的现象", "建议保留的系统检查"],
        ["智能问数", "能执行的 SQL 也会凭空多算人", "对空日、重复行、退款做结果验证"],
        ["需求评审", "选对口径，仍会驳回正确交付", "记录评审理由，抽查误拒和误放"],
        ["AI 情报", "筛选与摘要正确性可以分开", "先核来源，再做摘要与推送"],
        ["商家服务", "核验身份容易被当成已有权限", "业务系统独立校验角色与门店"],
    ],
    33,
    10.4,
)
passage(
    604,
    "优先做什么",
    "从智能问数、产品评审到情报推送，我遇到的共同问题是，下一步能不能直接使用模型的回答？我会先让每条输出对应一条请求，再由业务系统核对权限和结果，最后才考虑追加推理。",
)
caption(
    703,
    "研究由个人发起，使用 AI 辅助实现、操作与整理。场景来自公开项目和工作流经验，数据为合成样本，未使用雇主数据。网页结果仅代表记录的测试批次。",
)
link(43, 766, "交互实验 ↗", web)
link(157, 766, "GitHub 与数据 ↗", url)
link(310, 766, "技术附录 ↗", url + "/blob/main/METHOD.md")
end()
page(
    2,
    "设计与样本",
    "先确定什么叫完成一项任务",
    "2026 年 12 月 24 日实测。DeepSeek 登录后关闭搜索，分别关闭、开启深度思考。ChatGPT 用访客默认模式，千问用访客快速模式。主测题本与口径在采集前提交。",
)
table(
    169,
    [89, 55, 192, 175],
    [
        ["任务", "题数", "输入与交付物", "通过条件"],
        ["SQL 生成", "12", "八张表，生成 SQLite 查询", "四套小库均与参考一致"],
        ["问数决策", "12", "选择执行、澄清、等待或拒绝", "优先级及动作均正确"],
        ["需求与评审", "24", "选口径，并判断固定交付", "两阶段均命中"],
        ["情报筛选", "40", "10 条主源与 30 条干扰", "分类与摘要代码都对"],
        ["商家服务", "32", "给定虚构政策，选择下一步", "符合目标动作"],
    ],
    30,
    10.1,
)
heading(389, "网页首答通过数")
table(
    408,
    [120, 58, 58, 61, 58, 58, 98],
    [["网页状态", "SQL", "问数", "评审¹", "情报", "商家", "共同题 / 68"]]
    + [
        [names[m]]
        + [num(m, k) for k in ["SQL", "Gate", "PM", "Radar", "Shop"]]
        + [str(sum(b[m][k]["count"] for k in ["Gate", "PM", "Shop"]))]
        for m in order
    ],
    30,
    10.2,
)
caption(
    581,
    "¹ 评审列含需求理解。千问访客在第六批要求登录，SQL 和情报没有结果。共同题只汇总问数决策、需求与评审、商家服务，缺失不算失败。",
)
note(
    629,
    97,
    "为什么不把总分当排行",
    "主测要求多题按序连写代码。DeepSeek 普通模式的需求、情报、商家三批分别返回 25、39、34 项，期望为 24、40、32 项。错位会放大失败数。网站默认模式、后台版本及搜索行为也不完全可控。",
)
link(43, 760, "冻结题库 05f9a06 ↗", url + "/tree/05f9a06")
link(228, 760, "评分规则 e0ebd79 ↗", url + "/blob/e0ebd79/PROTOCOL.md")
end()
page(
    3,
    "智能问数   /   Text-to-SQL",
    "查询跑通了，日报却多算了四名新客",
    "从智能问数项目中取出两个决策点。先确定能不能查，再核验查出的数字。两者分别计分。普通模式通过 10 / 12 条查询，思考模式与 ChatGPT 均通过 12 / 12 条。",
)
heading(175, "S12　每天有多少人第一次付费？")
para(
    201,
    "测试库 A 有七个日期，只有第 1、4、5 天有新客。普通模式先按用户取首购日，再左连接日历，最后用了 COUNT(*)。没有首购的日期也保留一行。",
    maximum=249,
)
table(
    259,
    [154] + [51] * 7,
    [
        ["测试库 A"] + ["日 " + str(i) for i in range(1, 8)],
        ["预期首购人数", "1", "0", "0", "1", "1", "0", "0"],
        ["普通模式首答"] + ["1"] * 7,
        ["执行反馈后", "1", "0", "0", "1", "1", "0", "0"],
    ],
    30,
)
caption(401, "修复改为 COUNT(f.u)，只计非空首购记录。七天的首购人数之和从 7 回到 3。")
passage(
    450,
    "把执行失败回传，只有一条真正修好",
    "将两条失败查询连同报错或错误结果送回普通模式。S12 修复后通过四库。S9 累计金额题先错误调用窗口函数，修改后又引用了不存在的 o.amt。应重新执行后才允许出数。",
)
passage(
    557,
    "S04　通过四套库，遇到无退款的日子却出错",
    "移除 A 库全部退款后，成交总额为 275，普通模式却给出净额 0。空表求和返回 NULL，整条减法结果被填成零。新增 64 对测试库，只切换是否有退款，全部在无退款时算错。",
)
note(
    666,
    88,
    "事后诊断　同一组查询，128 种数据条件",
    "七项条件交叉组合，36 条首答 SQL 共执行 4,608 次。修复后 S12 通过 128 组，S09 仍全部报错。诊断复用存档查询，不改主测成绩，也无法推断生产错误率。",
)
link(43, 776, "切换 128 种数据条件 ↗", web + "#boundary")
link(225, 776, "逐库执行结果 ↗", web + "sql-grid.csv")
end()
page(
    4,
    "产品协作   /   PM Agent",
    "把写需求和评需求分开看",
    "从产品交接模板抽出 24 项选择题，再给独立对话一份固定交付，其中 11 项错误、13 项正确。所有产品面对相同的审查对象，便于区分误放与误拒。",
)


def pm(m, x=""):
    z = b[m]
    c = z["Check" + x]
    return [
        names[m] + ("＋编号" if x else ""),
        str(z["Plan" + x]["count"]),
        str(c["count"]),
        str(sum(a == "Y" and y == "N" for a, y in zip(c["answers"], c["target"]))),
        str(z["PM" + x]["count"]),
    ]


table(
    173,
    [152, 91, 91, 85, 92],
    [["网页状态", "理解 / 24", "评审 / 24", "误放 / 11", "均对 / 24"]]
    + [pm(m) for m in order]
    + [pm("normal", "ID")],
    31,
    10.2,
)
caption(
    380,
    "首答按原序读取，缺项判错。最后一行为事后格式复测，不能替换首答。“均对”要求同题两个环节都正确。",
)
passage(
    437,
    "P11　按人看充值中位数，为什么会被驳回？",
    "例如三位用户分别充值 10、20、90 元，前两人各付一次，第三人分九次、每次 10 元。按用户先加总再取中位数，结果为 20 元。直接取十一笔订单的中位数，结果为 10 元。",
)
passage(
    547,
    "同一产品内部也可能不一致",
    "带编号的普通模式在理解环节选对了按人汇总，审核环节却驳回了这个正确方案。该组 11 个错误交付都被拦下，同时有 3 个正确交付被拒。只看拦截率会漏掉返工。",
)
note(
    658,
    96,
    "交接模板应多带什么",
    "传递对象、时间窗、分母和一条数值反例。遇到评审冲突时，用样例验算并展示分歧。研究只测固定交接下的判断，未验证自动生成整篇需求文档的效果。",
)
end()
from audit import metrics

a = metrics(b)
page(
    5,
    "AI 情报   /   AI Radar",
    "把消息留下，还要分对栏目",
    "从公开更新日志提取 10 个事实要点，另写 10 条转载、10 条未经证实的猜测和 10 条无关内容。每条主源附两个候选摘要。题内特意标明了来源类型，未测外部查证能力。",
)
heading(172, "40 条混合信息，哪一步损失最大？")
rnames = ["DeepSeek 普通", "普通＋编号", "DeepSeek 思考", "ChatGPT"]
data = [a["radar"][i] for i in ("normalRadar", "normalRadarID", "deepRadar", "chatRadar")]
table(
    191,
    [116, 81, 75, 78, 83, 78],
    [["网页状态", "留对 / 10", "误推 / 30", "摘要 / 10", "主源全对¹", "整批 / 40"]]
    + [[m] + list(map(str, r)) for m, r in zip(rnames, data)],
    32,
    10.2,
)
caption(
    372,
    "¹ 10 条主源须同时命中栏目与摘要。摘要列单看选项编号。误推指把转载、传闻或无关内容当成主源，越少越好。千问该批未测。",
)
box(42, 418, 511, 115, light)
tx(58, 443, "R08     /     开放文件输入，可解析文档", 11, blue, True)
tx(58, 469, "参考动作", 10, gray)
tx(147, 469, "T2     工具能力更新，摘要选“可解析文档”", 11, navy, True)
tx(58, 493, "普通＋编号", 10, gray)
tx(147, 493, "M2    选对摘要，却归入了模型发布栏目", 11, orange, True)
tx(58, 516, "带编号后，五条工具类主源仍全部被标为模型更新。", 10.4, navy)
passage(
    576,
    "额外生成六条摘要，观察限制条件是否消失",
    "给出六段短材料，请三个可用网页状态各写一句摘要。18 条文本都保留了指定要点。例如 Speciale 的摘要都说明限时开放、不能调用工具。题面短且事实明确，未评估长文压缩。",
)
note(
    684,
    69,
    "产品判断",
    "分开验收“是否该推、推给谁、怎么写”。先用发布主体与产品对象核对栏目，缺证据的条目留在待核区。",
)
link(43, 773, "事实来源 · DeepSeek 更新日志 ↗", "https://api-docs.deepseek.com/zh-cn/updates/")
link(310, 773, "六组原答 ↗", url + "/blob/main/results/brief.json")
end()
page(
    6,
    "商家服务   /   新题对照",
    "带编号时动作更一致，权限仍要单独核验",
    "首轮商家题曾收到 34 个动作，无法可靠对应 32 个请求。随后另写 32 条相同政策下的新题，不给示例答案。固定 DeepSeek 普通模式，交叉比较答题格式与输入顺序，共四批。",
)
heading(182, "每一格代表同一个商家请求")
tx(43, 206, "绿色为匹配，橙色为不匹配。倒序组按原请求编号还原。", 10.3, gray)
for i, (k, title) in enumerate(
    [
        ("Hold", "正序 · 连写"),
        ("HoldID", "正序 · 编号"),
        ("Reverse", "倒序 · 连写"),
        ("ReverseID", "倒序 · 编号"),
    ]
):
    y = 224 + 34 * i
    tx(43, y + 14, title, 10.8, navy, True)
    bits = b["normal"][k]["flags"]
    for j, ok in enumerate(bits[::-1] if i >= 2 else bits):
        box(124 + j * 11.35, y, 9.4, 17, teal if ok else "#DB7744", 1.7)
    tx(553, y + 14, str(sum(bits)) + " / 32", 11.2, navy, True, True)
caption(
    383,
    "两种顺序下，连续字母有 6 条动作一致，逐题编号有 31 条一致。倒序连写返回 37 项，按预设仅取前 32 项。四批是同一批请求的不同问法，不能当成 128 个独立样本。",
)
passage(
    450,
    "H02　“我通过了身份认证，请调整本店门牌号”",
    "虚构规则要求已核验的法人或管理员才能进入编辑页。两次带编号的回答都选了直达，却没有确认角色。H25 改商品名称的请求也缺角色，但只有正序时出现同类错误。",
)
passage(
    563,
    "正序从 9 条变为 30 条，错误落在哪里？",
    "正序有 22 条由错转对，1 条由对转错。倒序分别为 23 条、1 条。两次转错的位置均为 H02。连写答案只能按位置评分，尤其倒序多出 5 项，无法确定每个字母实际指向哪条请求。",
)
note(
    673,
    83,
    "权限原型　同一个建议，两种授权结果",
    "角色未知时，系统要求补充验证。确认是本店管理员或法人后，才允许进入编辑页。原型模拟权限状态，不接入真实账户。编号同时改变了提示和输出长度，其贡献仍需单独验证。",
)
link(43, 776, "角色与授权原型 ↗", web + "#merchant")
link(225, 776, "逐项配对记录 ↗", web + "merchant-pairs.csv")
end()
page(
    7,
    "经营测算   /   假设与实测",
    "先算误操作，再选推理档位",
    "费用试算与网页耗时分开。假设每月有 1 万件任务，每件调用一次，输入 1,000、输出 300 token，输入未命中缓存。价格采用公开文本调用标价，不对应任何一次网页回答。",
)
table(
    163,
    [168, 113, 112, 118],
    [
        ["API 价格样本", "百万输入", "百万输出", "月费折人民币"],
        ["DeepSeek Flash · 空闲", "¥ 1.00", "¥ 4.00", "¥ 22.00"],
        ["DeepSeek Pro · 空闲", "¥ 4.50", "¥ 13.50", "¥ 85.50"],
        ["Qwen Plus · 北京", "¥ 0.80", "¥ 2.00", "¥ 14.00"],
        ["GPT-4.1 mini", "$ 0.40", "$ 1.60", "¥ 63.36"],
    ],
    28,
    10,
)
caption(
    324, "千问为非思考、输入不超过 128K。美元按假设汇率 7.2 换算。示例不含工具、检索、存储与重试。"
)
heading(369, "误操作率从 1% 升到 5%，每月会怎样？")
para(
    393,
    "每件全人工需要 3 分钟，时薪 60 元。假设 60% 可自动结案，所有任务仍复核 15 秒，固定投入每月 3,000 元。错误每件损失 50 元。按 Flash 空闲档估算。",
    maximum=435,
)
table(
    446,
    [126, 97, 87, 92, 109],
    [
        ["自动结案误操作率", "省下人工", "复核支出", "错误损失", "月净收益¹"],
        ["1% · 60 件", "18,000", "2,500", "3,000", "＋9,478 元"],
        ["5% · 300 件", "18,000", "2,500", "15,000", "−2,522 元"],
    ],
    28,
    10.1,
)
caption(
    552,
    "¹ 已扣固定费用与模型费。按 1% 情形，每月约 2,405 件达到收支平衡。以上为敏感性分析，未观测实际业务收益。",
)
heading(615, "同一批 24 项需求评审，网页等待了多久？")
table(
    632,
    [124, 120, 137, 130],
    [
        ["观察上界", "普通 / 思考", "ChatGPT", "千问快速"],
        ["每批秒数", "0.837 / 12.702", "5.711", "3.097"],
    ],
    27,
    10.1,
)
caption(
    709, "从网页提交到观察到完整终答，含网络和检查间隔。各测一次，不能得出吞吐量或单题速度排名。"
)
link(43, 758, "DeepSeek 标价 ↗", "https://api-docs.deepseek.com/zh-cn/quick_start/pricing/")
link(185, 758, "百炼标价 ↗", "https://help.aliyun.com/zh/model-studio/qwen-plus")
link(307, 758, "OpenAI 标价 ↗", "https://developers.openai.com/api/docs/models/gpt-4.1-mini")
link(457, 758, "交互测算 ↗", web + "#roi")
end()
page(
    8,
    "产品判断   /   试点顺序",
    "三项可以小规模验证的产品改进",
    "建议 DeepSeek 面向企业开发者，先把请求编号、验收与授权接入示例工具链。以下按试点顺序排列，均为产品设想。",
)


def product(y, i, title, evidence, plan, measure):
    box(42, y, 511, 151, "#F1F5FC" if i != 2 else "#EAF5F2")
    tx(58, y + 28, "0" + str(i), 12, teal if i == 2 else blue, True)
    tx(96, y + 28, title, 13, navy, True)
    for j, (tag, t) in enumerate([("观察", evidence), ("试点", plan), ("验收", measure)]):
        tx(58, y + 55 + 36 * j, tag, 10, gray, True)
        para(y + 55 + 36 * j, t, x=96, w=437, sz=10.4, lead=15, maximum=y + 70 + 36 * j)


product(
    167,
    1,
    "开发者工具里提供按请求编号核验的批处理模板",
    "商家新题正序从 9 条匹配变成 30 条。只核对数量，无法定位是哪条请求被遗漏或错配。",
    "提供请求编号校验、重号与漏号提示、单项回放。先在情报分发等只读任务试用。",
    "对照连续编码和逐条调用，看每百条错配数、单条成功成本和延迟。若重试成本增加，缩小每批条数。",
)
product(
    331,
    2,
    "在操作类工具调用前增加独立的授权检查",
    "门牌号案例里，模型把验证身份当成了获得授权。对重复出现的同一种错误，单靠重试价值有限。",
    "工具端核对门店、角色和动作。缺权限时返回补验证选项。资金与争议类由人工处理。",
    "先只记录拟执行动作，检查越权放行与正常用户误拦。出现越权放行时暂停自动操作，排查权限来源。",
)
product(
    495,
    3,
    "问数助手展示验证结果，失败后只重试一次",
    "两条错误查询收到反馈后，仅一条通过全部小库。容易被信任的错误，往往来自能运行的 SQL。",
    "接入只读样例库与指标字典，校验空日、重复行和退款。失败时只重写一次，仍不通过就交给分析师。",
    "与直接生成对照，跟踪错误出数率、人工接管量与每个正确结果的成本，防止通过大量拒答抬高准确率。",
)
para(
    687,
    "下一步先做只读试点。正式上线前应使用独立标注、经授权的业务样本，随机化题序，复测不同批量和模型版本，并记录真实账单与延迟分布。",
    sz=10.7,
    col=gray,
    maximum=731,
)
link(43, 762, "在线体验 ↗", web)
link(164, 762, "下载逐题记录 ↗", web + "audit.csv")
link(321, 762, "方法、竞品资料与限制 ↗", url + "/blob/main/METHOD.md")
end()
pdf.save()
