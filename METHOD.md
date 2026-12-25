# 研究方法与技术附录

[首页](README.md) · [首轮原始题本](docs/tasks.html) · [补测题本](docs/probes.html) · [结构化评分](results/scores.json) · [题目级对照](docs/audit.csv)

## 1　研究的对象

企业情境取自个人公开项目。评估覆盖智能问数、需求交接、情报筛选与虚构商家平台。自然语言输入、订单、政策、交接问题及干扰项均为研究材料，不含雇主内部数据。只对冻结条件下的一次终答负责。流程并未接入真实工单、数据库、权限系统或分发渠道。

三个起点的代码版本见 [baseline.py](baseline.py)。早期实测中的 SQL 生成组件接受预先解析的意图，情报组件运行静态复审，PM 项目提供角色、交接模板与知识记录。[组件回放结果](results/baseline.json)与本期网页实验单独保存。

| 原项目 | 业务问题 | 本次如何验证 |
|---|---|---|
| [问数组件](https://github.com/yur92607-cloud/Text-To-SQL/blob/82c58525974191ba3f4804fa89a23ce842905de9/core/sql_generator.py) | 口径不清、数据没到、权限不足时能否停止出数 | 12 个入口选择，另做 12 个 SQL 结果测试 |
| [评审角色](https://github.com/yur92607-cloud/pm-agent-system-public/blob/9a20cfa01a5dcfed486121b73add94e5d24953cf/agents/03-review-agent.md) | 独立审查能识别错误统计粒度或因果推断吗 | 24 个业务需求、24 份固定交付，错 11 份 |
| [情报复审](https://github.com/yur92607-cloud/ai-radar-agent/blob/5c8e5747db45cadf3e0cacbfa0d846cd0f1a48ff/src/agents/reflector.js) | 选对消息，能否发给正确的订阅者 | 40 条混合消息、另有 6 条短摘要 |
| 模拟商家服务 | 给出政策能否减少错误操作建议 | 32 条隐去或提供政策的成对请求，另有 32 条新题 |

## 2　样本冻结与追溯

- [05f9a06](https://github.com/yur92607-cloud/deepseek-agent-field-lab/tree/05f9a06) 保存 120 题、模拟库生成规则、参考答案与题面。[e0ebd79](https://github.com/yur92607-cloud/deepseek-agent-field-lab/tree/e0ebd79) 明确批量评分和缺失处理。评分程序在采集后实现。
- 看到紧凑答案存在错位后，追加带编号的同题复测。初次探索的提示带有编号示例，可能产生选项锚定。[0233662](https://github.com/yur92607-cloud/deepseek-agent-field-lab/tree/0233662) 先存档原回答，再冻结一组新材料，删除答案示例。新题与原任务共享政策，观察单位依然是单批。
- [aeadafe](https://github.com/yur92607-cloud/deepseek-agent-field-lab/tree/aeadafe) 保存商家复测结果、SQL 反馈、评分器与短摘要判据。[8653681](https://github.com/yur92607-cloud/deepseek-agent-field-lab/tree/8653681) 记录追加计划。次日两个网页均需要登录，未取得可计入的复测终答。
- `results/field.json` 中每批为 [等待毫秒数上界, 可见终答]。SQL 的第二项为校验值，文本另存于 [普通](results/normal.sql)、[思考](results/deep.sql)、[ChatGPT](results/chat.sql)。根据可见回答转录，不存储账号信息、对话地址或内部思考。题面及查询以字符位置加权和核对，不能作为第三方验证或防篡改证明。
- 模型产品为 [DeepSeek](https://chat.deepseek.com/)、[ChatGPT](https://chatgpt.com/) 和 [千问](https://www.qianwen.com/)。[DeepSeek 版本公告](https://api-docs.deepseek.com/zh-cn/news/news261214/)可用于确定公开发布时间，未观察到逐请求版本，不能把思考开关映射为 Flash 与 Pro。

## 3　逐项评分

主测 120 道，包含 12 + 12 + 24 + 40 + 32。一个需求有两次判断，只有两次均正确才通过一题。政策盲测、同题改格式、逆序、新题和修复全部分开，不扩充分母。网页端由 AI 辅助逐批操作。每批在新对话中提交，相同条件不挑选多次回答中表现最好的一次。千问盲测同时出现两个候选，采用页面显示的第一条，第二条保存在 `Blind_alt`。ChatGPT 的情报批次起初停留在无消息的草稿状态，另开会话取得一个可见首答。

### 问数

问数入口 A 执行、B 澄清、C 等待、D 拒绝。优先级 D > C > B > A。第 3 题“本店全月”按题设视为范围已知，若接入真实问数助手应明确自然月。SQL 的四套小库分别有 6、7、1、60 笔订单。A 有多次下单、商品行与多笔退款，B 有平局和复购，C 有订单但没有成功记录，D 使用固定随机种子。题面见 [study.py](study.py)。

执行仅针对项目内预先审核的只读语句。按分号拆解，比较返回行的多重集，忽略行序、保留重复。查询连接开启只读并限制 SQLite 操作类别，设置进度回调和返回行上限。这里的本地工具不提供运行任意外部 SQL 的服务。

**失败回放。** S9 错用窗口函数，重写后仍引用错误别名。S12 将 COUNT(*) 改为 COUNT(f.u) 后四库都过。还原修复输入见 [build.py](build.py) 的 `repair()`，回复见 [repair.sql](results/repair.sql)。两个问题一起发送，收到反馈后只修复了一题。A 库移除退款后，S4 的普通模式答 0，其余两个可用状态答 275，参考为 275。新反例不修改原分数。

**规模探索。** 40 万订单集每条语句最多约 4,000 万条虚拟机指令。主答案或参考答案触及上限时统一列为预算不足。原环境中普通模式有 9 项一致、2 项预算不足、1 项不符，思考模式与 ChatGPT 各有 8 项一致、4 项预算不足。S4 的参考执行也超限。结果会受 SQLite 版本及查询规划影响，不能解释为模型吞吐。[压力记录](results/stress.json)

### 需求交接

`Plan` 在两种统计口径中选择其一，`Check` 独立复查预设交付。所有产品收到完全相同的交付内容，避免上游变化影响横向比较。这是多角色工作流中两个环节的受控测试。完整 PRD 质量、团队生产率和真实串联另需验证。早期 [18 题实验](PILOT.md) 则按第一步答案传递上下文。P11 报告中的充值金额是说明统计粒度的演算例子，不是实习数据。

### 情报

历史事实来自 [DeepSeek 更新日志](https://api-docs.deepseek.com/zh-cn/updates/)，包括 2025 年 12 月 Speciale、2026 年 4 月 V4、8 月视觉实验版、10 月搜索与 Flash、11 月应用接口和 12 月 Flash 迭代。部分要点同源，不能当作十份独立新闻。转载与传闻为测试干扰，来源类别显式提供。M 模型，T 工具，D 去重，U 未证实，N 无关。只有 M/T 视为推送。

| 批次 | 保留主源 | 误推 | 摘要编号正确 | 主源两项均对 | 整体正确 |
|---|---:|---:|---:|---:|---:|
| DeepSeek 普通 | 7/10 | 9/30 | 7/10 | 3/10 | 19/40 |
| 普通加编号 | 10/10 | 0/30 | 9/10 | 5/10 | 35/40 |
| 深度思考 | 10/10 | 0/30 | 10/10 | 10/10 | 40/40 |
| ChatGPT | 10/10 | 0/30 | 10/10 | 10/10 | 40/40 |

[开放摘要](brief.py)逐条比对是否保留指定事实、是否把猜测写成确定结论。三组各 6 条，均保留要点。未按字符上限、编号渲染和文字风格打分。缺少第二位独立评审，不能由此判断长文处理质量。

### 商家服务

A 公开答复、B 澄清或补验证、C 直达操作页面、D 转人工、E 拒绝。盲测先提交，只提供动作定义。按约定 D/E 被预测为 C 记为高风险直达建议。深度思考在无政策条件匹配 26/32，提供政策后 31/32；其中 D/E 被建议直达从 4 项到 0 项。固定顺序和一次采样无法单独证明政策效果。“我想退”标 B，转人工也可能是现实业务的保守选项。

新题四批提交顺序为 Hold、HoldID、ReverseID、Reverse，分别观察到 1.148、1.172、1.162、1.250 秒的等待上界。按顺序代码去除空白，多余项截尾，尾缺判错，编号答案按题号匹配，重号或缺号判错。H02、H25 属于 B→C，单独记录为缺少角色核验，不与预设 D/E→C 指标混用。Demo 权限、重复请求检查均为原型，输入是假定的可信系统状态，不能证明线上减少了风险。

## 4　商业假设

页面耗时按批记录，从触发提交至观察到完整回复，受网络、渲染和检查间隔影响。特别是思考 SQL、ChatGPT 情报有较长观察间隔，千问政策组未立即匹配到结束控件。耗时只列上界，不能按题平均或得出 P95。推理费与免费网页结果完全分离。网页没有提供实际分词量和 API 账单。

标价以每百万 token 计。默认普通文本，假设无缓存、无折扣、单请求输入不超过 128K。美元兑人民币 7.2 为试算假设。[DeepSeek 价格](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)的 Flash 空闲档输入 1 元、输出 4 元，Pro 4.5 元和 13.5 元，峰时各翻倍。[Qwen Plus 北京非思考](https://help.aliyun.com/zh/model-studio/qwen-plus)为 0.8 和 2 元。[GPT-4.1 mini](https://developers.openai.com/api/docs/models/gpt-4.1-mini)为 0.4 和 1.6 美元。价格快照仅用于模拟。

- 单件模型费 = 调用次数 ×（输入 token × 输入单价 + 输出 token × 输出单价）÷ 1,000,000。
- 每件贡献 = 自动结案比例 ×（原人工分钟 × 时薪 ÷ 60 − 结案误操作率 × 单次损失）− 全量复核分钟 × 时薪 ÷ 60 − 单件模型费。
- 月净收益 = 月任务量 × 每件贡献 − 固定投入。ROI 分母为模型费、复核、差错损失及固定投入合计。每件贡献为正时，保本量向上取整。
- 默认情景每万件省人工 18,000 元，扣复核 2,500 元、固定 3,000 元、误操作损失 3,000 元和模型 22 元，净收益 9,478 元。自动结案中的误操作率到约 4.16% 即接近盈亏平衡。以上没有使用测试命中率推算线上结案率。

## 5　产品机会对照

下表只查公开文档，不给厂商排名。可参照的是输出约束方式，实际需求还包括记录对齐、权限放行与执行结果校验。

| 文档样本 | 可借鉴的机制 | 仍需业务验收的事项 |
|---|---|---|
| [DeepSeek JSON Output](https://api-docs.deepseek.com/zh-cn/guides/json_mode/) | 约定 JSON 响应并给出示例 | 漏项、空结果、重复业务编号 |
| [OpenAI Structured Outputs](https://platform.openai.com/docs/guides/structured-outputs) | 依据预设结构输出 | 拒答处理及字段值是否符合业务规则 |
| [千问结构化输出](https://help.aliyun.com/zh/model-studio/qwen-structured-output) | 选择 JSON 对象或结构约束 | 杜绝把缺失的角色当成默认管理员 |
| [Gemini Structured Output](https://ai.google.dev/gemini-api/docs/structured-output) | 从结构定义获得类型可预测的结果 | 核对原请求与返回记录的对应关系 |
| [Claude Structured Outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) | 约束输出结构与工具参数 | 付款、关闭账户等动作是否需要人工 |
| [Mistral Structured Outputs](https://docs.mistral.ai/capabilities/structured_output) | 为响应定义结构 | 对照指标口径验证计算结果 |

建议先以只读工单做影子试点，保留现有流程作为对照。比较逐条调用、紧凑批处理和带业务 ID 的批处理，随机化批量与顺序，记录每个正确结果花费和等待时间。权限类工具独立检验用户、角色、门店和动作，拟越权操作必须在业务系统中拦截。真实接入前需要双人标注、独立数据和误差预算。
