"""
测试冲突检测 Agent
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models import QAPair, ConflictLevel
from src.utils.storage import KnowledgeBase
from src.agents.conflict_detector import ConflictDetector


class MockLLM:
    def __init__(self):
        self.total_tokens = 0

    def chat_structured(self, system, user, **kwargs):
        if "冲突" in user:
            return {
                "conflicts": [
                    {
                        "question": "上下文窗口大小是多少？",
                        "old_answer": "32K tokens",
                        "new_answer": "128K tokens",
                        "level": "critical",
                        "reason": "旧版文档写的是 32K，新版已经升级到 128K"
                    }
                ]
            }
        return {"conflicts": []}


def test_conflict_detection():
    llm = MockLLM()
    kb = KnowledgeBase(":memory:")

    old_qa = QAPair(
        id="qa_old_001",
        question="上下文窗口大小是多少？",
        answer="32K tokens",
        tags=["API"],
    )
    kb.save_qa(old_qa)

    new_qa = QAPair(
        id="qa_new_001",
        question="上下文窗口大小是多少？",
        answer="128K tokens",
        tags=["API"],
    )

    agent = ConflictDetector(llm, kb)
    result = agent.run(qa_pairs=[new_qa])

    assert result["conflicts_detected"] >= 1

    conflicts = kb.get_conflicts()
    assert len(conflicts) >= 1
    assert conflicts[0].level == ConflictLevel.CRITICAL
    print("[OK] test_conflict_detection passed")


def test_no_conflict():
    llm = MockLLM()

    class NoConflictLLM:
        def __init__(self):
            self.total_tokens = 0
        def chat_structured(self, system, user, **kwargs):
            return {"conflicts": []}

    kb = KnowledgeBase(":memory:")
    old_qa = QAPair(id="qa_old_002", question="如何安装？", answer="pip install")
    kb.save_qa(old_qa)

    new_qa = QAPair(id="qa_new_002", question="关于天气", answer="今天天气很好")

    agent = ConflictDetector(NoConflictLLM(), kb)
    result = agent.run(qa_pairs=[new_qa])
    assert result["conflicts_detected"] == 0
    print("[OK] test_no_conflict passed")


if __name__ == "__main__":
    test_conflict_detection()
    test_no_conflict()
    print("\n所有测试通过！")
