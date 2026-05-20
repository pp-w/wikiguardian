"""
测试采集 Agent
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import config
from src.models import RawDocument, DocumentSource
from src.utils.storage import KnowledgeBase
from src.agents.collector_agent import CollectorAgent, generate_sample_docs


class MockLLM:
    def __init__(self):
        self.total_tokens = 0

    def chat_structured(self, system, user, **kwargs):
        return {
            "qa_pairs": [
                {
                    "question": "API 如何认证？",
                    "answer": "使用 API Key 在请求头中传入 Authorization: Bearer YOUR_API_KEY",
                    "tags": ["API", "认证"]
                },
                {
                    "question": "支持哪些模型？",
                    "answer": "default-model 推理模型、default-model-vision 多模态模型",
                    "tags": ["模型"]
                }
            ]
        }


def test_collector_init():
    llm = MockLLM()
    kb = KnowledgeBase(":memory:")
    agent = CollectorAgent(llm, kb)
    assert agent.name == "CollectorAgent"
    assert agent.kb is kb
    print("[OK] test_collector_init passed")


def test_scan_documents():
    llm = MockLLM()
    kb = KnowledgeBase(":memory:")
    agent = CollectorAgent(llm, kb)

    # 先生成示例文档
    generate_sample_docs(Path(config.DOCUMENTS_PATH))
    docs = agent._scan_documents(config.DOCUMENTS_PATH)
    assert len(docs) > 0
    for doc in docs:
        assert isinstance(doc, RawDocument)
        assert doc.content
        assert doc.title
    print(f"[OK] test_scan_documents: {len(docs)} docs found")


def test_extract_qa():
    llm = MockLLM()
    kb = KnowledgeBase(":memory:")
    agent = CollectorAgent(llm, kb)

    doc = RawDocument(
        title="test",
        content="Test content",
        file_path="test.md",
    )
    pairs = agent._extract_qa(doc)
    assert len(pairs) == 2
    assert pairs[0].question == "API 如何认证？"
    print("[OK] test_extract_qa passed")


def test_run():
    llm = MockLLM()
    kb = KnowledgeBase(":memory:")
    agent = CollectorAgent(llm, kb)

    # 确保示例文档存在
    generate_sample_docs(Path(config.DOCUMENTS_PATH))

    result = agent.run()
    assert result["documents_scanned"] > 0
    assert result["qa_pairs_created"] >= 0
    print(f"[OK] test_run: {result}")


if __name__ == "__main__":
    test_collector_init()
    test_scan_documents()
    test_extract_qa()
    test_run()
    print("\n所有测试通过！")
