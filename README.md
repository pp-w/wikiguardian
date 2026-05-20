# Wiki-Guardian

**基于多 Agent 协作的企业级动态知识库构建与自愈系统**

---

## 项目介绍

Wiki-Guardian 是一个多 Agent 协作的企业知识库自动化系统。它通过三个专业化 Agent 的流水线协作，自动完成**文档采集 → 知识提取 → 冲突检测 → 质量验证**的全流程，实现知识库的自构建、自修复、自优化。

传统知识库维护依赖人工整理，成本高、更新慢、容易过期。Wiki-Guardian 将这个过程完全自动化——你只需要把原始文档放进指定目录，系统会自动扫描、提取结构化知识、检测版本冲突、并通过每日红队测试保证知识准确性。

```
┌─────────────────────────────────────────────────────────────┐
│                    Wiki-Guardian System                       │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │  Agent A     │  │  Agent B     │  │  Agent C     │       │
│  │  采集与清洗   │→│  冲突检测    │→│  验证与闭环  │       │
│  │              │  │              │  │              │       │
│  │ · 扫描源文档  │  │ · 语义比对   │  │ · 红队测试   │       │
│  │ · 提取 Q&A   │  │ · 版本差异   │  │ · 准确率评估 │       │
│  │ · 结构化存储  │  │ · 变更报告   │  │ · 回溯触发   │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
│         │                  │                  │              │
│         ▼                  ▼                  ▼              │
│  ┌──────────────────────────────────────────────────┐       │
│  │              Knowledge Base (SQLite)              │       │
│  └──────────────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

---

## 项目优点

### 1. 全流程自动化
从文档扫描到知识入库再到质量验证，全部自动完成。你只需配置好文档来源，系统便会定期扫描、提取、校验，无需人工介入。

### 2. 多 Agent 协作架构
三个 Agent 各司其职又相互协作：
- **Agent A** 负责采集和结构化——把零散文档变成 Q&A 对
- **Agent B** 负责推理和校验——通过 Chain-of-Thought 做多步语义比对
- **Agent C** 负责验证和闭环——模拟用户提问做对抗性测试

### 3. 内置质量闭环
Agent C 每日红队测试会持续监控知识准确率，低于阈值时自动触发回溯，驱动 Agent A 重新采集。形成"采集 → 检测 → 验证 → 反馈"的自我修复循环。

### 4. 通用 LLM 兼容
兼容 OpenAI API 格式，可接入任意大模型（如 DeepSeek、Qwen、GPT、Claude 等），不受单一厂商绑定。

### 5. 轻量可扩展
纯 Python 实现，SQLite 存储，Flask 仪表盘，无外部服务依赖。三 Agent 架构可以独立扩展或替换。

### 6. 开箱即用
内置示例文档和完整的测试覆盖，`--init` 一键初始化，`--dashboard` 启动 Web 可视化界面。

---

## 项目用途

### 适用场景

| 场景 | 说明 |
|------|------|
| **企业内部知识库维护** | 自动扫描技术文档、API 手册、架构决策记录，保持知识库与源文档同步 |
| **AI 客服知识库构建** | 从产品文档、FAQ、工单记录中提取 Q&A 对，为客服机器人提供高质量知识源 |
| **研发团队文档治理** | 检测 Git Wiki、Notion、飞书文档的版本冲突，避免过时信息误导开发 |
| **合规文档管理** | 自动化跟踪政策文档变更，记录版本差异，满足审计追溯要求 |
| **个人知识管理** | 将零散的笔记、书签、技术文章转化为结构化的知识库 |

### 解决的问题

- **信息滞后**：知识库内容随源文档自动更新，不再依赖人工搬运
- **AI 幻觉**：通过 Agent C 红队测试，识别并标记低质量知识条目
- **版本冲突**：Agent B 自动检测新旧文档的语义冲突，生成差异报告
- **维护成本高**：全自动化流水线替代人工清洗和整理

---

## 如何使用

### 技术栈

- **语言**: Python 3.10+
- **LLM**: 兼容 OpenAI API 格式（可接入任意 LLM）
- **存储**: SQLite + JSON
- **Web**: Flask + Chart.js 仪表盘

### 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境变量（填入你的 LLM API Key）
cp .env.example .env
# 编辑 .env 文件，修改 LLM_API_KEY、LLM_BASE_URL、LLM_MODEL

# 3. 一键初始化（创建知识库 + 示例文档）
python src/main.py --init

# 4. 运行完整流水线
python src/main.py --pipeline full

# 5. 启动 Web 仪表盘（查看系统状态和统计）
python src/main.py --dashboard
```

### 命令说明

| 命令 | 功能 |
|------|------|
| `--init` | 初始化知识库和示例文档 |
| `--pipeline full` | 运行完整流水线（采集→冲突检测→验证） |
| `--pipeline collect` | 仅运行采集 Agent |
| `--pipeline verify` | 仅运行验证 Agent |
| `--dashboard` | 启动 Web 可视化仪表盘 |
| `--summary` | 显示系统运行摘要 |

### 配置文件 (.env)

```ini
# LLM API
LLM_API_KEY=your_api_key_here
LLM_BASE_URL=https://api.example.com/v1
LLM_MODEL=default-model

# 知识库
KB_PATH=./data/knowledge_base/wiki_guardian.db
DOCUMENTS_PATH=./data/documents

# 验证阈值
VERIFIER_SAMPLE_SIZE=50
VERIFIER_ACCURACY_THRESHOLD=0.90

# 仪表盘
DASHBOARD_PORT=8080
```

### 项目结构

```
E:\ClaudeFile/
├── README.md
├── requirements.txt
├── .env.example
├── src/
│   ├── main.py                 # CLI 入口
│   ├── config.py               # 配置管理
│   ├── agents/
│   │   ├── base_agent.py       # Agent 基类
│   │   ├── collector_agent.py  # Agent A: 采集与清洗
│   │   ├── conflict_detector.py # Agent B: 冲突检测
│   │   └── verifier_agent.py   # Agent C: 验证与闭环
│   ├── core/
│   │   └── document_processor.py
│   ├── utils/
│   │   ├── llm_client.py       # LLM API 客户端
│   │   └── storage.py          # SQLite 存储
│   ├── pipeline/
│   │   └── orchestrator.py     # 流水线编排
│   └── web/
│       └── dashboard.py        # Web 仪表盘
├── tests/
│   ├── test_collector.py
│   ├── test_conflict_detector.py
│   └── test_verifier.py
└── data/
    ├── knowledge_base/
    ├── documents/
    ├── reports/
    └── logs/
```

---

## 运行示例

```bash
# 启动仪表盘
python src/main.py --dashboard
# 访问 http://localhost:8080
```

仪表盘会展示：
- 知识库规模（Q&A 数量）
- 当前知识准确率
- 冲突检测数量
- Token 消耗统计
- 准确率趋势图
- 流水线运行统计

---

## License

MIT
