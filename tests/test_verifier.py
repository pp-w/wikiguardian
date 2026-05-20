"""
测试验证 Agent
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models import QAPair
from src.utils.storage import KnowledgeBase
from src.agents.verifier_agent import VerifierAgent


class MockLLM:
    def __init__(self):
        self.total_tokens = 0

    def chat(self, system, prompt, **kwargs):
        return "使用 API Key 进行认证，在请求头中传入 Authorization: Bearer YOUR_API_KEY"

    def chat_structured(self, system, prompt, **kwargs):
        return {
            "results": [
                {
                    "is_correct": True,
                    "confidence": 0.95,
                    "notes": "回答准确"
                }
            ]
        }


def test_verifier_init():
    llm = MockLLM()
    kb = KnowledgeBase(":memory:")
    agent = VerifierAgent(llm, kb)
    assert agent.name == "VerifierAgent"
    print("[OK] test_verifier_init passed")


def test_adversarial_generation():
    llm = MockLLM()
    kb = KnowledgeBase(":memory:")
    agent = VerifierAgent(llm, kb)

    questions = [
        "API 如何认证？",
        "什么是 Token？",
        "如何部署系统？",
    ]
    for q in questions:
        adversarial = agent._generate_adversarial(q)
        assert isinstance(adversarial, str)
        assert len(adversarial) > 0
    print("[OK] test_adversarial_generation passed")


def test_verify_answer():
    llm = MockLLM()
    kb = KnowledgeBase(":memory:")
    agent = VerifierAgent(llm, kb)

    qa = QAPair(
        id="qa_test_001",
        question="API 如何认证？",
        answer="使用 API Key 在请求头中传入 Authorization: Bearer YOUR_API_KEY",
    )

    result = agent._verify_answer(qa, "使用 API Key 进行认证")
    assert result.is_correct is True
    assert result.qa_pair_id == "qa_test_001"
    print("[OK] test_verify_answer passed")


if __name__ == "__main__":
    test_verifier_init()
    test_adversarial_generation()
    test_verify_answer()
    print("\n所有测试通过！")
