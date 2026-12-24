# DeepSeek 在真实企业 Agent 工作流中的能力边界与产品机会

[交互 Demo](https://yur92607-cloud.github.io/deepseek-agent-field-lab/local.html) · [六页研究报告](docs/local.pdf) · [原始输出与耗时](results/) · [打分代码](cases.py)

一家 AI 公司招聘产品经理，和一家创业公司发布 AI 招聘助手，能用同一条关键词规则过滤吗？原项目对这两条消息都回答了“过滤”。我从这个例子出发，检查智能问数、需求交接、情报筛选中具体哪一步会出错。

这是一个小样本、单轮、可复核的本地实验。18 道题从三个公开项目中的业务流程改写，用户记录、订单、产品规则和新闻全部是合成数据。没有企业原始数据或在线推理。网页回放实测记录，成本页使用独立的云端计价假设。

## 结果速览

| 模型 | SQL 双库一致 | 理解和评审都对 | 情报三项都对 | 全部 | 单任务中位耗时 |
|---|---:|---:|---:|---:|---:|
| DeepSeek-R1-Distill-Qwen-1.5B | 0/6 | 3/6 | 1/6 | 4/18 | 1.83 秒 |
| Qwen2.5-1.5B-Instruct | 1/6 | 5/6 | 0/6 | 6/18 | 1.40 秒 |

样本按已知易错点选择，每个场景只有六题。总数取决于各任务权重，不能代表企业线上准确率，不能用于推断当前云端 DeepSeek Flash 或 Pro 的表现。

## 三个起点

1. [Text-to-SQL](https://github.com/yur92607-cloud/Text-To-SQL/tree/82c58525974191ba3f4804fa89a23ce842905de9) 提供订单和会话口径。模型据表结构独立生成 SQL。在两套临时 SQLite 库中比较列的数量、顺序、数值与行多重集合，忽略行顺序和列别名。额外用原模板生成 S1–S3，传入已解析意图，把相对日期固定到同一天。预期单列，三次都返回了额外列。这是组件检查，和从自然语言开始的任务分开计分。
2. [PM Agent System](https://github.com/yur92607-cloud/pm-agent-system-public/tree/9a20cfa01a5dcfed486121b73add94e5d24953cf) 提供交接流程、对局粒度与数据归因案例。口径分析员做二选一，评审员接收前一步答案、原始规则和固定方案。两个角色分开调用同一模型，两个判断都正确才通过。没有评估整篇 PRD 生成，也没有对角色数量做因果推断。
3. [AI Radar](https://github.com/yur92607-cloud/ai-radar-agent/tree/5c8e5747db45cadf3e0cacbfa0d846cd0f1a48ff) 提供类别与噪音规则。用原版静态过滤组件、空学习记忆做对照，另让各模型独立看到全部六条。模型须同时判断分类、去留、两句中哪句最能概括事件。这里的摘要只评估抽取，不测试自由生成。

## 快速验证

使用 Python 3.11 或 3.12。无需模型、网络或密钥就能重新打分和生成网页。题库及标准答案已在推理前的 [e2dc7fa](https://github.com/yur92607-cloud/deepseek-agent-field-lab/commit/e2dc7fa) 提交中固定。

```sh
python -m unittest -v
python run.py
python build.py --local
```

打开 `docs/local.html` 即可离线体验。文件中的问题和模型输出内嵌在页面里。每个模型记录保留 18 条任务、24 次正式调用的输出、token 数、耗时和结束原因。

## 重新执行本地推理

在独立 Python 环境安装 [llama-cpp-python](https://github.com/abetlen/llama-cpp-python)，选适合自己平台的 CPU 构建。以下命令会从 Ollama Registry 下载约 2.1 GB 模型，使用固定 SHA-256 校验。也可直接传入相同摘要的 GGUF。

```sh
python -m pip install -r requirements.txt --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
python weights.py weights
python run.py --model deepseek-r1 --gguf weights/deepseek-r1.gguf
python run.py --model qwen2.5 --gguf weights/qwen2.5.gguf
```

新结果默认存到 `rerun/`，不会覆盖原始实验。原始运行环境为 Windows、Python 3.12、AMD Ryzen 7 H 260、CPU 4 线程、llama-cpp-python 0.3.38 搭配 [llama.cpp b13683](https://github.com/ggml-org/llama.cpp/releases/tag/b13683) CPU 后端。针对该外部后端，按 b13683 的 llama.h 在本地 Python 绑定的 llama_context_params 中为 moe_cache_cpu_share 之后增加 kv_offload_dir 指针，使结构对齐。使用自带匹配后端的 Python 包无需这一步。硬件和构建版本可能影响输出和耗时。模型来自 [DeepSeek R1 1.5B](https://ollama.com/library/deepseek-r1:1.5b) 和 [Qwen2.5 1.5B](https://ollama.com/library/qwen2.5:1.5b)，均为 Q4_K_M。两个模型都与 Qwen 系列有关。

每个模型先做一次热身，随后按 S、P、R 顺序运行，调用前重置上下文。输入用各自的用户与助手标记。temperature=0，repeat_penalty=1，seed=42，最大输出 160 token，上下文 1024。使用 GBNF 限制 SQL 单行格式与离散选项，无单独思考预算。该设置可能特别影响推理型模型。计时只覆盖模型调用，包括生成期间的采样，排除加载、输入分词、判分。未做多轮稳定性测试。

## 原组件复核

准备 Git、Node.js 和 Python，按上文链接将三个公开项目分别检出至指定版本，保持目录名 Text-To-SQL、pm-agent-system-public 和 ai-radar-agent，放在同一个目录下。执行 `python baseline.py 该目录路径` 可输出原组件记录。PM 部分核对公开协议，实际评测用改写后的两步提示。问数权限检查另列，未混入六道 SQL 成绩。

## 成本口径

实测只发生在本机。网页使用 [DeepSeek 官方价目表](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/) 的 2026-12-24 快照，按未知缓存全部未命中、每请求一次调用估算。假设的通过率可调，具体模型的真实完成率、人工复核与错误损失均需独立测量。平台价格和别名可能变化。

研究和代码整理使用了 AI 辅助。项目独立于模型提供商，未获其背书。
 
## 一个反例与一个待验证方案

S2 中，R1 使用未定义的 MEMBERS.GMV。Qwen 多做了用户分组，仅用第一套数据库会误判成功。P1 中，Qwen 看懂了全场都能领奖，却放行了只给本人发奖的实现。R1 在六次需求理解中都选 A，下一步应当交换 A/B 位置再测。

执行 `python diagnose.py` 检查 SQL 截断、单库误判和评审错误。执行 `python replay.py` 复核情报去留。静态规则和两个模型单独做去留判断均为 4/6，错误方向相反。看完结果后设计的混合方案只复核含“发布”或“开源”的被拦截消息，在原题上用两条已有模型输出得到 6/6。直接放行这两条消息也会得到相同成绩，不能据此宣称模型带来增益。该回放不计入正式成绩。

