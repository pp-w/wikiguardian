"""
Agent C: 验证与反馈闭环
- 每日红队测试
- 对抗性提问验证
- 准确率低于阈值时触发回溯
"""

import logging
import random

from src.config import config
from src.agents.base_agent import BaseAgent
from src.models import VerificationResult, now_str

logger = logging.getLogger(__name__)

VERIFIER_SYSTEM_PROMPT = """你是一个知识库质量验证专家。你的任务是基于给定的"标准答案"来评估 AI 生成的回答是否正确。

评估标准：
1. 核心信息是否准确（关键数字、名称、步骤不能错）
2. 是否有遗漏重要细节
3. 是否有添加不存在的信息（幻觉）

对于每个验证项，判断是否完全正确（is_correct: true/false），
置信度（0.0-1.0），以及简要说明。

输出 JSON 格式：
{
  "results": [
    {
      "is_correct": true,
      "confidence": 0.95,
      "notes": "回答准确，覆盖了所有关键信息"
    }
  ]
}"""


class VerifierAgent(BaseAgent):
    """验证 Agent"""

    def __init__(self, llm, kb):
        super().__init__(llm, kb, name="VerifierAgent")

    def run(self, **kwargs) -> dict:
        """执行红队验证"""
        sample_size = kwargs.get("sample_size", config.VERIFIER_SAMPLE_SIZE)
        threshold = kwargs.get("threshold", config.VERIFIER_ACCURACY_THRESHOLD)
        self.log(f"开始红队验证: 采样 {sample_size} 条, 阈值 {threshold:.0%}")

        # 从知识库采样活跃 Q&A
        all_qa = self.kb.get_all_qa(active_only=True)
        if len(all_qa) < sample_size:
            sample = all_qa
        else:
            sample = random.sample(all_qa, sample_size)

        self.log(f"从 {len(all_qa)} 条中采样 {len(sample)} 条")

        correct = 0
        total = 0
        tokens_used = 0

        for qa in sample:
            try:
                # 构造对抗性问题（轻微改写）
                adversarial_question = self._generate_adversarial(qa.question)

                # 用 LLM 回答（模拟用户提问）
                answer = self.llm.chat(
                    "你是一个知识库问答助手，请基于你的知识回答用户问题。",
                    adversarial_question,
                    temperature=0.3,
                )
                tokens_used += self.llm.total_tokens

                # 验证回答
                result = self._verify_answer(qa, answer)

                # 保存验证结果
                self.kb.save_verification(result)

                if result.is_correct:
                    correct += 1
                total += 1

            except Exception as e:
                self.log(f"  验证异常 (qa={qa.id}): {e}", "error")

        accuracy = correct / total if total > 0 else 0.0
        self.log(f"验证完成: {correct}/{total} = {accuracy:.1%}")

        self._metrics["calls"] = total
        self._metrics["tokens"] = tokens_used

        # 更新知识库中每条 Q&A 的准确率
        self._update_qa_accuracy(sample)

        result = {
            "verification_samples": total,
            "correct": correct,
            "accuracy": accuracy,
            "trigger_backtrack": accuracy < threshold,
        }

        # 如果准确率低于阈值，记录回溯事件
        if accuracy < threshold:
            self.log(f"准确率 {accuracy:.1%} 低于阈值 {threshold:.0%}，触发回溯", "warning")
            result["backtrack_triggered"] = True

        return result

    def _generate_adversarial(self, question: str) -> str:
        """轻微改写问题以模拟真实用户的不同问法"""
        # 简单改写：去掉语气词、改变句式
        question = question.strip().rstrip("？?")
        templates = [
            f"请问{question}",
            f"我想知道{question}",
            f"能解释一下{question}吗",
            f"{question}是什么意思",
            f"如何理解{question}",
            question,
        ]
        return random.choice(templates)

    def _verify_answer(self, qa, generated_answer: str) -> VerificationResult:
        """验证生成的回答是否准确"""
        user_prompt = f"""请验证以下回答是否准确。

标准答案: {qa.answer}

生成的回答: {generated_answer}

请评估回答的准确性并输出 JSON。"""

        result = self.llm.chat_structured(VERIFIER_SYSTEM_PROMPT, user_prompt)
        item = result.get("results", [{}])[0]

        return VerificationResult(
            qa_pair_id=qa.id,
            question=qa.question,
            expected_answer=qa.answer,
            generated_answer=generated_answer,
            is_correct=item.get("is_correct", False),
            confidence=item.get("confidence", 0.0),
            notes=item.get("notes", ""),
            verified_at=now_str(),
        )

    def _update_qa_accuracy(self, sample):
        """批量更新 Q&A 准确率分数"""
        for qa in sample:
            score = self.kb.get_recent_accuracy(100)
            self.kb.update_accuracy(qa.id, score)
