"""
Agent A: 采集与清洗专家
- 扫描文档目录，处理原始文档
- 利用 LLM 长上下文提取结构化 Q&A
- 存储到知识库
"""

import hashlib
import logging
from pathlib import Path

from src.config import config
from src.agents.base_agent import BaseAgent
from src.models import QAPair, RawDocument, DocumentSource, now_str

logger = logging.getLogger(__name__)

# 系统提示词: 文档 → Q&A 提取
EXTRACT_SYSTEM_PROMPT = """你是一个企业知识库文档分析师。你的任务是从技术文档中提取关键知识并生成结构化的 Q&A 对。

要求：
1. 每个 Q&A 对必须基于文档的真实内容，不要编造
2. 问题应该覆盖文档中的关键概念、API 用法、配置方法、最佳实践等
3. 答案应该准确、简洁、完整
4. 为每个 Q&A 对打上相关标签（如：API、配置、部署、架构等）
5. 如果文档内容不足，只生成你能确认的 Q&A 对

以 JSON 格式输出：
{
  "qa_pairs": [
    {
      "question": "问题文本",
      "answer": "答案文本",
      "tags": ["标签1", "标签2"]
    }
  ]
}"""


class CollectorAgent(BaseAgent):
    """采集与清洗 Agent"""

    def __init__(self, llm, kb):
        super().__init__(llm, kb, name="CollectorAgent")
        self.supported_exts = {".md", ".txt", ".rst", ".json", ".yaml", ".yml"}

    def run(self, **kwargs) -> dict:
        """扫描并处理文档"""
        doc_path = kwargs.get("doc_path", config.DOCUMENTS_PATH)
        self.log(f"开始扫描文档: {doc_path}")

        documents = self._scan_documents(doc_path)
        self.log(f"发现 {len(documents)} 个文档")

        qa_pairs_created = 0
        tokens_used = 0
        errors = 0

        for doc in documents:
            try:
                pairs = self._extract_qa(doc)
                for pair in pairs:
                    pair.source_file = doc.file_path
                    pair.source_type = doc.source
                    self.kb.save_qa(pair)
                    qa_pairs_created += 1
                tokens_used += self.llm.total_tokens
                self.log(f"  处理 {Path(doc.file_path).name}: 生成 {len(pairs)} 个 Q&A")
            except Exception as e:
                errors += 1
                self.log(f"  处理 {Path(doc.file_path).name} 失败: {e}", "error")

        self._metrics["calls"] = len(documents)
        self._metrics["tokens"] = tokens_used
        self._metrics["errors"] = errors

        return {
            "documents_scanned": len(documents),
            "qa_pairs_created": qa_pairs_created,
            "errors": errors,
        }

    def _scan_documents(self, doc_path: str) -> list[RawDocument]:
        """扫描目录获取文档列表"""
        path = Path(doc_path)
        if not path.exists():
            self.log(f"文档目录不存在: {doc_path}，将创建示例文档", "warning")
            generate_sample_docs(path)
            path = Path(doc_path)

        docs = []
        for f in sorted(path.rglob("*")):
            if f.suffix.lower() in self.supported_exts and f.is_file():
                content = f.read_text(encoding="utf-8", errors="ignore")
                if len(content) > config.COLLECTOR_MAX_DOC_SIZE_KB * 1024:
                    self.log(f"跳过超大文件: {f.name}", "warning")
                    continue
                docs.append(RawDocument(
                    title=f.stem,
                    content=content,
                    file_path=str(f),
                    file_type=f.suffix[1:],
                    size_bytes=len(content.encode("utf-8")),
                    checksum=hashlib.md5(content.encode()).hexdigest(),
                    imported_at=now_str(),
                ))
        return docs

    def _extract_qa(self, doc: RawDocument) -> list[QAPair]:
        """调用 LLM 从文档提取 Q&A"""
        user_prompt = f"""请从以下文档中提取知识，生成 Q&A 对。

文档标题: {doc.title}
文档内容:
---
{doc.content[:8000]}
---

请输出 JSON 格式的 Q&A 对列表。"""

        self._metrics["calls"] += 1
        result = self.llm.chat_structured(EXTRACT_SYSTEM_PROMPT, user_prompt)

        pairs = []
        for item in result.get("qa_pairs", []):
            pairs.append(QAPair(
                question=item.get("question", ""),
                answer=item.get("answer", ""),
                tags=item.get("tags", []),
                created_at=now_str(),
            ))
        return pairs

    def _generate_sample_docs(self, path: Path):
        generate_sample_docs(path)
        self.log(f"已生成示例文档到 {path}")


def generate_sample_docs(path: Path):
    """生成示例文档以便演示"""
    path.mkdir(parents=True, exist_ok=True)

    samples = {
        "api_quickstart.md": """# API 快速入门

## 概述
API 提供 RESTful 接口访问大模型能力。

## 认证
使用 API Key 进行认证，在请求头中传入：
```
Authorization: Bearer YOUR_API_KEY
```

## 基础用法

### Chat Completion
```python
from openai import OpenAI
client = OpenAI(
    api_key="your-api-key",
    base_url="https://api.example.com/v1"
)
response = client.chat.completions.create(
    model="default-model",
    messages=[{"role": "user", "content": "Hello"}]
)
print(response.choices[0].message.content)
```

### 流式输出
设置 stream=True 参数即可：
```python
stream = client.chat.completions.create(
    model="default-model",
    messages=[{"role": "user", "content": "写一首诗"}],
    stream=True
)
for chunk in stream:
    print(chunk.choices[0].delta.content or "", end="")
```

## 模型列表
- default-model: 旗舰推理模型
- default-model-vision: 多模态模型
- default-model-tts: 语音合成模型

## 注意事项
1. API Key 请妥善保管，不要泄露
2. 免费额度用完后需要充值
3. 单次请求最大上下文为 128K tokens
""",
        "deployment_guide.md": """# 部署指南

## 环境要求
- Python 3.10+
- 8GB+ RAM
- 50GB+ 磁盘空间

## 安装步骤

### 1. 克隆仓库
```bash
git clone https://github.com/example/wiki-guardian.git
cd wiki-guardian
```

### 2. 安装依赖
```bash
pip install -r requirements.txt
```

### 3. 配置环境变量
```bash
cp .env.example .env
# 编辑 .env 填入配置
```

### 4. 初始化知识库
```bash
python src/main.py --init
```

### 5. 启动服务
```bash
python src/main.py --dashboard
```

## 生产部署建议
- 使用 systemd 或 supervisor 管理进程
- 配置日志轮转
- 定期备份 SQLite 数据库
- 建议使用反向代理（如 Nginx）暴露 Web 服务

## 常见问题
Q: 端口被占用怎么办？
A: 修改 .env 中的 DASHBOARD_PORT 配置。
""",
        "architecture_overview.md": """# 系统架构概览

## 整体架构
Wiki-Guardian 采用多 Agent 协作架构，三个 Agent 通过知识库共享数据。

## Agent A: 采集与清洗
- 定时扫描文档源（本地文件目录）
- 使用 128K 长上下文处理完整文档
- 提取并生成结构化 Q&A 对
- 支持多种文档格式（Markdown、TXT、RST）

## Agent B: 冲突检测
- 新文档入库时检索知识库关联条目
- 使用 Chain-of-Thought 进行多步语义比对
- 检测冲突后生成变更差异报告
- 冲突级别: info / warning / critical

## Agent C: 验证与闭环
- 每日随机抽样进行红队测试
- 对抗性提问验证回答准确性
- 准确率低于 90% 触发回溯重新采集
- 生成日质量报表

## 数据流
Documents -> Agent A -> Q&A Pairs -> Agent B -> Conflict Reports -> Agent C -> Accuracy Metrics

## 存储
- SQLite 存储 Q&A 对、冲突报告、验证记录和流水线报告
- JSON 文件存储变更差异报告
""",
        "best_practices.md": """# 最佳实践

## Q&A 编写规范
1. 问题应该明确具体，避免模糊提问
2. 答案应该包含代码示例（如果适用）
3. 每个 Q&A 应该覆盖一个独立的知识点
4. 打标签时使用一致的分类体系

## 冲突处理流程
1. Agent B 检测到冲突后自动标记
2. 系统生成变更差异报告
3. 通知相关负责人进行确认
4. 确认后自动更新知识库

## 准确率优化
- 确保源文档质量
- 定期运行验证流水线
- 分析错误模式
- 针对低分 Q&A 重新采集

## 知识库维护
- 定期检查过时内容
- 关注版本变更
- 及时清理废弃条目
- 保持标签一致性

## Token 优化
- 控制文档大小，避免超长文档
- 合理设置采样数量
- 缓存高频查询结果
- 批量处理减少 API 调用
""",
    }

    for filename, content in samples.items():
        (path / filename).write_text(content, encoding="utf-8")
