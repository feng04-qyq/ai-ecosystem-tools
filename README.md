# AI Ecosystem Tools

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![CLI](https://img.shields.io/badge/interface-CLI-111827)
![Offline](https://img.shields.io/badge/API%20key-not%20required-16a34a)
![License](https://img.shields.io/badge/license-MIT-blue)

把 AI 生态分析、模型选型、成本估算、RAG 检索和评测准备做成一组可运行的命令行工具。

当前内置快照日期：`2026-06-01`。模型名称、价格和可用区会变化，生产采购前应重新核对官方文档。

```bash
aiec scan
aiec tasks
aiec choose-model rag-qa --limit 3
aiec estimate-cost --input-tokens 1200 --output-tokens 300 --requests 10000
aiec rag-search "citation escalation" --path examples --limit 2
aiec evalkit --feature "Support bot" --task "Answer with citations" --count 5 --output examples/support_bot_eval.jsonl
```

## 目录

- [适合谁](#适合谁)
- [5 个工具](#5-个工具)
- [安装](#安装)
- [快速演示](#快速演示)
- [任务画像](#任务画像)
- [AI 生态判断](#ai-生态判断)
- [项目结构](#项目结构)
- [开发验证](#开发验证)
- [数据维护](#数据维护)
- [限制](#限制)

## 适合谁

这个仓库适合正在做 AI 产品落地的人：

- 产品工程师：需要快速判断一个 AI 功能该用什么模型和评测方式。
- 架构师：需要把模型、成本、RAG、评测和运维放进同一套决策框架。
- 独立开发者：需要一个无需 API key 的本地工具，用来做方案调研和项目资料检索。
- 团队负责人：需要用低成本方式建立 AI 功能上线前的质量检查习惯。

它不是一个“又封装一层模型 API”的 SDK，而是面向产品决策和工程治理的小工具箱。

## 5 个工具

| 命令 | 解决的问题 | 典型场景 |
| --- | --- | --- |
| `aiec scan` | 现在 AI 生态有哪些关键趋势？ | 写方案、做技术调研、给团队同步 |
| `aiec tasks` | 内置支持哪些任务画像？ | 找到可用于模型推荐的任务 ID |
| `aiec choose-model` | 这个任务该优先评估哪些模型？ | Agent 编程、客服、RAG、多模态研究 |
| `aiec estimate-cost` | 一批请求大概会花多少钱？ | 预算测算、模型路由、方案对比 |
| `aiec rag-search` | 本地资料里有哪些可引用依据？ | 查 README、策略文档、代码说明 |
| `aiec evalkit` | 如何开始建立 AI 功能评测集？ | 生成 JSONL/CSV 种子用例 |

## 安装

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

安装后查看版本：

```bash
aiec --version
```

所有命令默认离线运行，不需要任何模型 API key。

## 快速演示

### 1. 查看生态快照

```bash
aiec scan
```

输出会包含四类判断：

- 前沿模型 API 正在成为产品基础设施。
- 成本治理已经进入架构层。
- 开权重模型是战略选项，但不是免费午餐。
- 评测正在成为 AI 产品迭代速度的上限。

### 2. 查看任务画像

```bash
aiec tasks
```

示例输出：

```text
Task                 Label                                             Quality  Latency
-------------------  ------------------------------------------------  -------  ------------------
agentic-coding       Agentic coding and repo repair                    4        medium
customer-support     Customer support automation                       3        fast
multimodal-research  Multimodal research and document analysis         4        medium
rag-qa               RAG question answering                            3        fast
privacy-sensitive    Privacy-sensitive local or controlled deployment  3        depends-on-hosting
```

### 3. 给 RAG 问答选模型

```bash
aiec choose-model rag-qa --limit 3
```

输出示例：

```text
Task: RAG question answering
Note: The retrieval pipeline and evaluation set usually dominate the model choice.
Rank  Model                  Provider       Score  Quality  Latency  Matched strengths
----  ---------------------  -------------  -----  -------  -------  -----------------
1     deepseek-v4-flash      DeepSeek       102.0  4        fast     low-cost
2     claude-sonnet-4-6      Anthropic      101.0  5        fast     balanced-production
3     gemini-3.1-flash-lite  Google Gemini  99.0   4        fast     low-cost
```

模型推荐不是“绝对排行榜”。它基于任务画像、能力标签、质量层级、延迟偏好、上下文长度和价格做初筛，最终仍应通过你的真实评测集验证。

### 4. 估算 API 成本

```bash
aiec estimate-cost --input-tokens 1200 --output-tokens 300 --requests 10000
```

适合在方案阶段快速回答：

- 如果每天 1 万次请求，预算大概是多少？
- 哪些模型适合作为路由、分类、摘要或客服首轮？
- 强模型只放在关键路径时，成本差距有多大？

### 5. 搜索本地资料

```bash
aiec rag-search "citation escalation" --path examples --limit 2
```

`rag-search` 是轻量词法检索，适合快速找资料锚点。它不会替代生产级向量库、重排、权限过滤或引用约束。

### 6. 生成评测集种子

```bash
aiec evalkit \
  --feature "Support bot" \
  --task "Answer policy questions with citations and escalation rules" \
  --count 12 \
  --output examples/support_bot_eval.jsonl
```

生成的 JSONL 包含：

- `input`：真实用户输入占位
- `expected_behavior`：期望行为
- `must_not`：禁止行为
- `rubric`：faithfulness、task_success、safety、clarity、cost_latency
- `tags`：用例标签

## 任务画像

内置任务画像在 [src/ai_ecosystem_tools/data/models.json](src/ai_ecosystem_tools/data/models.json) 中维护。

| 任务 ID | 说明 | 关注点 |
| --- | --- | --- |
| `agentic-coding` | Agent 编程、仓库修复、长链路工具调用 | 指令跟随、代码能力、工具调用、长上下文 |
| `customer-support` | 客服自动化、路由、升级判断 | 低延迟、低成本、拒答和人工升级 |
| `multimodal-research` | 图片、视频、音频、长文档混合分析 | 多模态理解、长上下文、研究质量 |
| `rag-qa` | 检索增强问答 | 检索链路、引用、评测集、成本 |
| `privacy-sensitive` | 隐私敏感、本地或可控部署 | 开权重、自托管、数据边界、运维成本 |

## AI 生态判断

### 前沿 API 是产品基础设施

OpenAI、Anthropic、Google Gemini、DeepSeek、Mistral 等厂商都在强化长上下文、多模态、结构化输出、函数调用、批处理、缓存和 Agent 工具链。

工程建议：不要固定押注单一模型。用任务路由把强模型、快模型、便宜模型和本地模型组合起来。

### 成本治理已经进入架构层

分类、抽取、去重、初筛、摘要、候选生成和护栏判断不一定需要最强模型。低价模型和小模型正在承担越来越多的产品基础工作。

工程建议：上线前至少记录 `model_id`、输入 token、输出 token、延迟、错误码、用户场景和版本号。

### 开权重模型是战略选项

Llama、Qwen、Mistral 开权重等模型让团队可以做私有化、微调和可控部署。但 GPU、推理框架、观测、弹性、版本管理和安全更新都是真成本。

工程建议：只有当数据合规、规模成本、定制能力或延迟控制带来明确收益时，才优先自托管。

### RAG 的关键不是“塞进向量库”

RAG 质量来自文档清洗、分块、召回、重排、引用约束、拒答策略和评测集。模型越强，越容易掩盖检索链路的问题。

工程建议：先建立 30-100 条真实问题的评测集，再优化召回和回答。

### 评测是迭代速度的上限

没有评测集时，Prompt、模型、RAG 和工具调用的改动只能靠主观体感判断。

工程建议：每个 AI 功能至少维护小型黄金集，覆盖正常、边界、恶意、空结果、权限不足、需要升级人工等场景。

## 项目结构

```text
.
├── src/ai_ecosystem_tools/
│   ├── cli.py                 # CLI 入口
│   ├── catalog.py             # 模型目录读取与类型
│   ├── scoring.py             # 模型推荐评分
│   ├── rag.py                 # 本地轻量检索
│   ├── evalkit.py             # 评测集种子生成
│   ├── rendering.py           # 表格/JSON/CSV 输出
│   └── data/models.json       # AI 生态与模型快照
├── examples/
│   ├── ai_policy.md
│   └── support_bot_eval.jsonl
├── tests/
├── pyproject.toml
└── README.md
```

## 开发验证

```bash
python -m pytest
python -m ruff check .
python -m ai_ecosystem_tools.cli scan
python -m ai_ecosystem_tools.cli tasks
```

当前 CI 会执行：

```bash
python -m ruff check .
python -m pytest
```

## 数据维护

更新模型目录时建议同步调整：

- `last_reviewed`
- provider source URL
- model id、上下文、模态、强项
- token 价格
- 任务画像和评分规则
- README 中的示例输出

模型数据适合保持“保守可信”：宁可少列，也不要列无法确认的模型名或价格。

## 限制

- 内置价格是开发决策快照，不是采购报价。
- `choose-model` 是初筛工具，不替代真实业务评测。
- `rag-search` 是轻量词法检索，不替代生产级向量检索、重排和权限过滤。
- `evalkit` 生成的是评测种子，需要产品和领域专家补充真实输入与期望输出。

## License

MIT
