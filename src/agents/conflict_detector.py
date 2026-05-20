"""
Agent B: 冲突检测与推理专家
- 比对新旧文档内容
- 使用长链推理识别语义冲突
- 生成变更差异报告
"""

import logging
from src.agents.base_agent import BaseAgent
from src.models import ConflictReport, ConflictLevel, now_str

logger = logging.getLogger(__name__)

# COT 冲突检测提示词
CONFLICT_SYSTEM_PROMPT = """你是一个知识库版本冲突检测专家。你的任务是比对"旧知识库条目"和"新文档内容"，检测是否存在语义冲突。

冲突是指：新旧内容在同一个知识点上说法不一致、互相矛盾，或者新内容明确废弃/替代了旧内容。

请使用以下推理步骤进行分析：
1. 理解旧知识库条目的核心主张
2. 理解新文档内容的核心主张
3. 比较两者在相同知识点上是否一致
4. 如果不一致：判断冲突的性质和信息级别

输出 JSON 格式：
{
  "conflicts": [
    {
      "question": "相关的问题",
      "old_answer": "旧知识库中的答案",
      "new_answer": "新文档中的说法",
      "level": "critical/warning/info",
      "reason": "冲突原因说明"
    }
  ]
}

如果没有冲突，返回 {"conflicts": []}。"""


class ConflictDetector(BaseAgent):
    """冲突检测 Agent"""

    def __init__(self, llm, kb):
        super().__init__(llm, kb, name="ConflictDetector")

    def run(self, **kwargs) -> dict:
        """检测知识库中的版本冲突"""
        new_qa_pairs = kwargs.get("qa_pairs", [])
        self.log(f"开始冲突检测: {len(new_qa_pairs)} 个新条目")

        conflicts_found = 0
        tokens_used = 0

        for qa in new_qa_pairs:
            # 在知识库中搜索相关条目
            existing = self.kb.search_qa(qa.question, limit=3)
            relevant = [e for e in existing if e.id != qa.id]

            if not relevant:
                continue

            # 对每个相关条目进行冲突检测
            for old_qa in relevant:
                try:
                    conflicts = self._detect_conflict(old_qa, qa)
                    for conf in conflicts:
                        conf.qa_pair_id = old_qa.id
                        self.kb.save_conflict(conf)
                        conflicts_found += 1
                    tokens_used += self.llm.total_tokens
                except Exception as e:
                    self.log(f"  冲突检测异常 (qa={old_qa.id}): {e}", "error")

        self._metrics["calls"] = len(new_qa_pairs)
        self._metrics["tokens"] = tokens_used

        return {
            "conflicts_detected": conflicts_found,
        }

    def _detect_conflict(self, old_qa, new_qa) -> list[ConflictReport]:
        """对单个 Q&A 对执行冲突检测推理"""
        user_prompt = f"""请比对以下新旧知识条目，检测是否存在冲突。

【旧知识库条目】
问题: {old_qa.question}
答案: {old_qa.answer}

【新文档条目】
问题: {new_qa.question}
答案: {new_qa.answer}

请按照推理步骤分析，输出冲突检测结果。"""

        self._metrics["calls"] += 1
        result = self.llm.chat_structured(CONFLICT_SYSTEM_PROMPT, user_prompt)

        reports = []
        for item in result.get("conflicts", []):
            reports.append(ConflictReport(
                question=item.get("question", old_qa.question),
                old_answer=item.get("old_answer", old_qa.answer),
                new_answer=item.get("new_answer", new_qa.answer),
                level=ConflictLevel(item.get("level", "info")),
                reason=item.get("reason", ""),
                detected_at=now_str(),
            ))
        return reports
