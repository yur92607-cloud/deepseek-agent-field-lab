# DeepSeek 在真实企业 Agent 工作流中的能力边界与产品机会

**[交互实验 ↗](https://yur92607-cloud.github.io/deepseek-agent-field-lab/)**　·　[8 页研究报告](https://yur92607-cloud.github.io/deepseek-agent-field-lab/report.pdf)　·　[研究方法](METHOD.md)　·　[网页原答](results/field.json)　·　[逐题评分](docs/audit.csv)

一个企业系统收到模型的回答后，能直接执行哪一步？这项独立研究从 [Text-to-SQL](https://github.com/yur92607-cloud/Text-To-SQL)、[PM Agent System](https://github.com/yur92607-cloud/pm-agent-system-public) 和 [AI Radar](https://github.com/yur92607-cloud/ai-radar-agent) 的开发经历出发，用合成任务复现业务决策，再用商家服务检验授权边界。

## 加上编号，正序多答对 21 条。哪一条反而错了？

> H02　我通过了身份认证，请调整本店门牌号。

按虚构平台政策，身份验证通过后，还需确认操作者是本店法人或管理员。DeepSeek 网页普通模式在两次带编号的回答中，都建议直接进入编辑页。

在 120 道主测题之外，另写 32 条商家请求。保持平台规则一致，分别按连续字母和逐题编号交付，并反转一次输入顺序。正序下，匹配数从 **9/32 变为 30/32**。净增 21 条背后，有 22 条由错转对，1 条由对转错。后者就是 H02。

[![32 条请求的逐项变化。正序 22 条由错转对，1 条由对转错，8 条均对，1 条均错。倒序分别为 23、1、8、0。](docs/changes.svg)](https://yur92607-cloud.github.io/deepseek-agent-field-lab/#merchant)

倒序下匹配数从 9/32 变为 31/32。两次提交顺序之间，连续字母有 6 条动作一致，逐题编号有 31 条一致。倒序连写多出 5 项，按预设截取前 32 项，无法还原模型对每条请求的真实意图。格式、提示和输出长度同时变化，四批结果只支持进一步验证这一设计。

**产品判断**　先把每个动作绑定到请求，再由业务系统根据门店和角色授权。模型建议直达时，系统仍可要求补充验证。

[角色与授权原型](https://yur92607-cloud.github.io/deepseek-agent-field-lab/#merchant)　·　[32 条请求逐项配对](docs/merchant-pairs.csv)　·　[四批输入](holdout.py)　·　[配对逻辑](paired.py)

## 通过了四套测试库，为什么净额还是零？

同一句 S04 查询在原四库全部通过。当订单有成交、退款表为空时，退款求和得到 `NULL`。普通模式生成的 SQL 先相减、再把空结果填成零，导致整笔成交被抹去。默认示例中，净额应为 **400**，实际返回 **0**。

将三组已生成的 36 条查询放进 128 套合成数据，每次只切换七个条件中的一个进行配对。参考结果用 Python 和参考 SQL 双重核对。

| 普通模式首答 | 通过 | 结果错误 | 执行报错 | 错误触发条件 | 收到反馈之后 |
|---|---:|---:|---:|---|---|
| S04 成交净额 | 64 | 64 | 0 | 退款表为空 | 未测 |
| S09 累计成交金额 | 0 | 0 | 128 | 所有组合均报错 | 0/128 通过 |
| S12 每日首购人数 | 64 | 64 | 0 | 日历中存在无首购日 | 128/128 通过 |

其余 9 条普通模式查询、12 条深度思考查询和 12 条 ChatGPT 查询均通过这 128 组。以上为**事后诊断**，4,608 次首答执行复用了已有 SQL，没有新增模型回答。构造数据的频数不能代表生产错误率，原四库成绩保持不变。

[切换 7 个数据条件](https://yur92607-cloud.github.io/deepseek-agent-field-lab/#boundary)　·　[实验设计](BOUNDARIES.md)　·　[逐库结果](docs/sql-grid.csv)　·　[执行代码](boundaries.py)

## 首轮结果与适用范围

| 网页与设置 | SQL 生成 | 问数决策 | 需求与评审 | 情报 | 模拟商家 | 三家共同题 |
|---|---:|---:|---:|---:|---:|---:|
| DeepSeek 普通 | 10/12 | 3/12 | 3/24 | 19/40 | 5/32 | 11/68 |
| DeepSeek 深度思考 | 12/12 | 12/12 | 24/24 | 40/40 | 31/32 | 67/68 |
| ChatGPT 访客 | 12/12 | 7/12 | 21/24 | 40/40 | 25/32 | 53/68 |
| 千问快速访客 | 未测 | 6/12 | 7/24 | 未测 | 13/32 | 26/68 |

**如何解读低分**　主测非 SQL 题按位置读取连续代码，遗漏或多出一项可能影响整段评分。普通模式在需求与评审中交付了 25 项，预期为 24 项。同题带编号复测通过 21/24，首轮通过 3/24。两轮分开报告，分数衡量给定格式下的任务交付，不能据此对模型综合能力排名。

- [需求与评审](https://yur92607-cloud.github.io/deepseek-agent-field-lab/#cases)使用固定交付，分别记录误放和误拒。[情报摘要](https://yur92607-cloud.github.io/deepseek-agent-field-lab/#brief)另有 6 条开放题，保留终答与判据。
- [投入回报](https://yur92607-cloud.github.io/deepseek-agent-field-lab/#roi)将模型费、人工复核和误操作损失分开试算。网页批次耗时为观察上界。实际 API 账单、生产结案率和线上收益均未测量。
- [三项产品建议](https://yur92607-cloud.github.io/deepseek-agent-field-lab/#product)分别处理批量结果对齐、业务授权和查询验收。在线版提供静态回放与交互模拟，不调用模型或执行真实业务操作。

2026 年 12 月 24 日通过免费网页采集终答。DeepSeek 已登录，智能搜索关闭，按深度思考开关分组，后端型号未核实。千问仅覆盖共同的 68 题。独立研究使用 AI 辅助编程、网页操作、复核与文稿整理。所有任务由公开项目与业务场景衍生，未使用雇主内部数据，未获得厂商背书。

## 复现与追溯

Python 3.11+，网页构建和回放使用标准库。无需模型权重或 API 密钥。

```sh
python evaluate.py
python build.py
python -m unittest -v
```

打开 `docs/index.html` 可离线查看。`node test_ui.cjs` 检查交互逻辑。`python evaluate.py --stress` 另跑 40 万订单压力测试。`python report.py` 使用 ReportLab 和 Windows 微软雅黑字体生成本期固定快照。`requirements.txt` 仅供第一期本地推理使用。

| 研究记录 | 内容 |
|---|---|
| [题库](study.py) · [首轮口径](PROTOCOL.md) · [原始输入](docs/tasks.html) | 题面、评分单位与缺失处理 |
| [评分器](evaluate.py) · [评分明细](results/scores.json) · [复核脚本](audit.py) | 位置对齐、权限判断、执行结果 |
| [摘要题](brief.py) · [摘要终答](results/brief.json) | 6 条开放摘要及三种界面的原文 |
| [原项目回放](baseline.py) · [第一期本地模型](LOCAL.md) · [第二期网页 18 题](PILOT.md) | 开发起点与早期实验，分期保存 |
