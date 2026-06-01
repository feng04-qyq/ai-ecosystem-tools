# AI Ecosystem Tools

一组离线可运行的 AI 生态分析 CLI 工具，用来把“现在该选什么模型、怎么控成本、怎么做 RAG 和评测”变成可执行命令。

当前快照日期：2026-06-01。模型名称、价格和可用区会变化，生产采购前应重新核对官方文档。

## 为什么做这个工具包

2026 年的 AI 生态已经从“谁的单模型最强”转向“怎么把模型能力放进可靠产品系统”：

- 前沿 API 厂商都在强化长上下文、多模态、结构化输出、工具调用和 Agent 能力。
- 低价小模型正在承担分类、路由、客服首轮、抽取、摘要和护栏检查。
- 开权重模型适合隐私敏感、可控部署、定制推理和固定负载场景，但要计算运维成本。
- 真正的工程瓶颈通常不是能不能调 API，而是评测集、成本、延迟、回归验证和上线治理。

所以这个仓库提供 5 个可用工具：

| 命令 | 用途 |
| --- | --- |
| `aiec scan` | 输出当前 AI 生态信号、主流模型目录和适配方向 |
| `aiec choose-model` | 按任务类型给模型排序，输出推荐理由和风险 |
| `aiec estimate-cost` | 按输入/输出 token 和请求量估算 API 成本 |
| `aiec rag-search` | 对本地文档做轻量 RAG 检索，适合快速找资料锚点 |
| `aiec evalkit` | 生成 AI 功能评测用例种子文件，推动上线前验证 |

## 安装

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

不需要 API key。所有命令默认离线运行。

## 快速使用

查看 AI 生态快照：

```bash
aiec scan
```

给 Agent 编程任务选模型：

```bash
aiec choose-model agentic-coding --limit 5
```

估算 1 万次客服请求的模型成本，每次 1200 输入 token、300 输出 token：

```bash
aiec estimate-cost --input-tokens 1200 --output-tokens 300 --requests 10000
```

在本地项目里搜索 RAG 相关内容：

```bash
aiec rag-search "retrieval evaluation" --path . --ext .md,.py,.ts --limit 5
```

生成 12 条客服机器人评测样例：

```bash
aiec evalkit \
  --feature "Support bot" \
  --task "Answer policy questions with citations and escalation rules" \
  --count 12 \
  --output examples/support_bot_eval.jsonl
```

## 任务类型

内置任务画像：

- `agentic-coding`：Agent 编程、仓库修复、长链路工具调用。
- `customer-support`：客服自动化、路由、升级判断。
- `multimodal-research`：图片、视频、音频、长文档混合分析。
- `rag-qa`：检索增强问答。
- `privacy-sensitive`：隐私敏感、本地或可控部署。

## 生态分析结论

### 1. 前沿模型 API 是产品基础设施

OpenAI、Anthropic、Google Gemini、DeepSeek、Mistral 等厂商都在把模型做成“可被工程系统调度的能力”：长上下文、多模态、结构化输出、函数调用、批处理、缓存、Agent 工具链正在成为标配。

工程建议：不要固定押注单一模型。用任务路由把强模型、快模型、便宜模型和本地模型组合起来。

### 2. 成本治理已经进入架构层

很多场景不需要每步都调用最强模型。分类、抽取、去重、初筛、摘要、候选生成、护栏判断可以用更便宜的模型，关键路径再交给强模型。

工程建议：上线前至少记录 `model_id`、输入 token、输出 token、延迟、错误码、用户场景和版本号。

### 3. 开权重模型是战略选项，不是免费午餐

Llama、Qwen、Mistral 开权重等模型让团队可以做私有化、微调和可控部署。但 GPU、推理框架、观测、弹性、版本管理和安全更新都是真成本。

工程建议：只有当数据合规、规模成本、定制能力或延迟控制带来明确收益时，才优先自托管。

### 4. RAG 的关键不是“塞进向量库”

RAG 质量来自文档清洗、分块、召回、重排、引用约束、拒答策略和评测集。模型越强，越容易掩盖检索链路的问题。

工程建议：先建立 30-100 条真实问题的评测集，再优化召回和回答。

### 5. 评测是 AI 产品迭代速度的上限

没有评测集时，Prompt、模型、RAG 和工具调用的改动只能靠主观体感判断。

工程建议：每个 AI 功能至少维护小型黄金集，覆盖正常、边界、恶意、空结果、权限不足、需要升级人工等场景。

## 数据维护

模型目录在 [src/ai_ecosystem_tools/data/models.json](/Users/wxf/Desktop/github项目/src/ai_ecosystem_tools/data/models.json)。更新时建议同步调整：

- `last_reviewed`
- provider source URL
- model id、上下文、模态、强项
- token 价格
- 任务画像和评分规则

## 开发与验证

```bash
python -m pytest
python -m ruff check .
python -m ai_ecosystem_tools.cli scan
```

## 限制

- 内置价格是开发决策快照，不是采购报价。
- `rag-search` 是轻量词法检索，不替代生产级向量检索、重排和权限过滤。
- `evalkit` 生成的是评测种子，需要产品和领域专家补充真实输入与期望输出。
