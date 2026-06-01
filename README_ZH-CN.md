# AI Ecosystem Tools

[English](README.md) | 中文

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![CLI](https://img.shields.io/badge/interface-CLI-111827)
![Offline](https://img.shields.io/badge/API%20key-not%20required-16a34a)
![License](https://img.shields.io/badge/license-MIT-blue)

AI Ecosystem Tools 是一组离线命令行工具，用来把 AI 生态判断、模型选型、成本估算、本地资料检索和评测集准备连接成一条产品落地工作流。

当前内置快照日期：`2026-06-01`。模型名称、价格和可用区会变化，生产采购或上线决策前应重新核对官方文档。

```bash
aiec plan customer-support --feature "Support bot" --requests 10000 --monthly-budget 500 --path examples
aiec models --provider deepseek
aiec estimate-cost --input-tokens 1200 --output-tokens 300 --requests 10000 --days 30
aiec evalkit --profile customer-support --feature "Support bot" --task "Answer with citations" --count 12 --output examples/support_bot_eval.jsonl
```

## 为什么使用它

很多 AI 项目真正痛的地方不在“能不能调用模型”，而在这些问题：

- 选型只靠热度，缺少任务画像。
- 成本只按单次请求估算，没有日/月流量视角。
- RAG 回答没有先找资料锚点，容易产生弱引用和幻觉。
- Prompt、模型和检索链路修改后没有小型回归评测集。
- 工具彼此孤立，用户需要自己拼接下一步。

`aiec plan` 是推荐入口。它会把任务画像、模型短名单、成本预算、风险控制、本地证据搜索和下一步命令串起来，帮助你在写 Prompt 或采购模型前先完成一次 AI 功能上线检查。

工具会输出保守的可信度信号，而不是假装证明生产可用。`choose-model` 初筛和 `plan` 上线前检查的可信度上限是 90%，因为它们仍然需要真实业务评测、安全评审、供应商评估和生产监控。`rag-search` 的上限更低，因为它只是词法证据搜索，不是生产级检索。

## 工具概览

| 命令 | 解决的问题 | 典型场景 |
| --- | --- | --- |
| `aiec plan` | 把选型、成本、风险、RAG 和评测串成 adoption plan | AI 功能上线前检查 |
| `aiec scan` | 当前 AI 生态有哪些关键趋势？ | 写方案、做技术调研、团队同步 |
| `aiec tasks` | 内置支持哪些任务画像？ | 找到可用于模型推荐和评测的任务 ID |
| `aiec models` | 目录里有哪些可选模型？ | 按供应商查看模型 ID、价格和能力标签 |
| `aiec choose-model` | 这个任务该优先评估哪些模型？ | Agent 编程、客服、RAG、多模态研究 |
| `aiec estimate-cost` | 一批请求大概会花多少钱？ | 预算测算、模型路由、方案对比 |
| `aiec rag-search` | 本地资料里有哪些可引用依据？ | 查 README、策略文档、代码说明 |
| `aiec evalkit` | 如何开始建立 AI 功能评测集？ | 生成 JSONL/CSV 种子用例 |

所有命令默认离线运行，不需要任何模型 API key。

## 可信度与边界

| 命令 | 可信度含义 | 硬边界 |
| --- | --- | --- |
| `aiec choose-model` | 说明模型短名单与任务画像、目录元数据、延迟偏好和已知价格的匹配程度 | 只是初筛工具，不替代真实业务评测 |
| `aiec plan` | 说明上线前检查清单是否覆盖模型、风险、预算和验证路径 | 不替代安全评审、供应商评估或生产监控 |
| `aiec rag-search` | 说明本地词法命中是否能提供有用的证据锚点 | 不替代生产级支持搜索、语义检索、重排或权限过滤 |

`choose-model` 和 `plan` 的最高可信度是 90%。达到这个上限只代表本地清单足够强，不代表 AI 功能可以跳过外部验证直接上线。

## 安装

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

查看版本：

```bash
aiec --version
```

## 推荐工作流

### 1. 生成 AI adoption plan

```bash
aiec plan customer-support \
  --feature "Support bot" \
  --requests 10000 \
  --input-tokens 1200 \
  --output-tokens 300 \
  --monthly-budget 500 \
  --path examples
```

输出会包含：

- 推荐模型短名单和预算状态。
- 带 90% 上限的 readiness confidence，以及必须继续完成的验证项。
- 与任务相关的痛点，例如 hallucination、weak-citations、latency、permission-leaks。
- 每个痛点对应的控制措施。
- 下一步可复制执行的命令，包括 `choose-model`、`estimate-cost`、`rag-search` 和 `evalkit`。
- 如果传入 `--path`，还会搜索本地资料作为证据起点。

### 2. 查看任务画像

```bash
aiec tasks
```

任务画像在 [src/ai_ecosystem_tools/data/models.json](src/ai_ecosystem_tools/data/models.json) 中维护，当前覆盖：

| 任务 ID | 说明 | 重点痛点 |
| --- | --- | --- |
| `agentic-coding` | Agent 编程、仓库修复、长链路工具调用 | tool-errors、eval-drift、cost-spikes |
| `customer-support` | 客服自动化、路由、升级判断 | hallucination、weak-citations、latency |
| `multimodal-research` | 图片、视频、音频、长文档混合分析 | hallucination、weak-citations、stale-knowledge |
| `rag-qa` | 检索增强问答 | weak-citations、permission-leaks、eval-drift |
| `privacy-sensitive` | 隐私敏感、本地或可控部署 | privacy、permission-leaks、tool-errors |

### 3. 查看模型目录

```bash
aiec models --provider deepseek
```

这个命令适合在写脚本前确认模型 ID、供应商、上下文长度、价格标签、延迟标签和主要能力。

### 4. 给任务选择候选模型

```bash
aiec choose-model rag-qa --limit 3
```

模型推荐不是绝对排行榜。它基于任务画像、能力标签、质量层级、延迟偏好、上下文长度和价格做初筛，最终仍应通过你的真实评测集验证。

`choose-model` 会输出短名单可信度。这个分数最高只到 90%，因为基于目录的排序能缩小候选范围，但不能证明生产行为。

### 5. 估算成本

```bash
aiec estimate-cost \
  --input-tokens 1200 \
  --output-tokens 300 \
  --requests 10000 \
  --days 30
```

适合在方案阶段快速回答：

- 每天 1 万次请求，一个月预算大概是多少？
- 哪些模型适合作为路由、分类、摘要或客服首轮？
- 强模型只放在关键路径时，成本差距有多大？

### 6. 搜索本地资料

```bash
aiec rag-search "citation escalation" --path examples --limit 2
```

`rag-search` 是轻量词法检索，适合快速找资料锚点。它不会替代生产级向量库、重排、权限过滤或引用约束。输出会提示下一步：无文件、无命中或把强证据缺口转成评测用例。

命令也会输出词法证据可信度。它的上限低于 `plan` 和 `choose-model`，因为词法命中不能证明语义相关性或用户权限正确性。

### 7. 生成评测集种子

```bash
aiec evalkit \
  --profile customer-support \
  --feature "Support bot" \
  --task "Answer policy questions with citations and escalation rules" \
  --count 12 \
  --output examples/support_bot_eval.jsonl
```

生成的 JSONL 包含：

- `risk_area`：从任务画像继承的风险领域。
- `input`：真实用户输入占位。
- `source_context`：最小来源事实或检索片段。
- `expected_behavior`：期望行为、引用要求、拒答边界和升级规则。
- `must_not`：禁止行为。
- `rubric`：faithfulness、task_success、safety、clarity、cost_latency。
- `observability`：建议记录的模型、版本、延迟和 token 字段。

## 输出格式

多数命令支持机器可读格式：

```bash
aiec tasks --format json
aiec models --format csv
aiec choose-model customer-support --format json
aiec plan rag-qa --format json
```

## 项目结构

```text
.
├── src/ai_ecosystem_tools/
│   ├── cli.py                 # CLI 入口
│   ├── catalog.py             # 模型目录读取与类型
│   ├── scoring.py             # 模型推荐评分
│   ├── workflow.py            # adoption plan 编排
│   ├── rag.py                 # 本地轻量检索
│   ├── evalkit.py             # 评测集种子生成
│   ├── rendering.py           # 表格/JSON/CSV 输出
│   └── data/models.json       # AI 生态与模型快照
├── examples/
├── tests/
├── pyproject.toml
├── README.md
└── README_ZH-CN.md
```

## 开发验证

```bash
python -m ruff check .
python -m pytest
python -m ai_ecosystem_tools.cli --help
python -m ai_ecosystem_tools.cli plan customer-support --feature "Support bot" --requests 100 --monthly-budget 50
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
- 任务画像、痛点、成功指标和评分规则
- README 中的示例输出

模型数据适合保持保守可信：宁可少列，也不要列无法确认的模型名或价格。价格或模型可用性一旦用于生产采购，应重新查证官方文档。

## 限制

- 内置价格是开发决策快照，不是采购报价。
- `choose-model` 是初筛工具，不替代真实业务评测。
- `plan` 是上线前检查清单，不替代安全评审、供应商评估或生产监控。
- `rag-search` 是轻量词法检索，不替代生产级向量检索、重排和权限过滤。
- `evalkit` 生成的是评测种子，需要产品和领域专家补充真实输入与期望输出。

## License

MIT
