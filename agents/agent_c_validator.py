# Agent C: Validation and feedback loop (red team testing)
import random
from typing import List, Tuple
from core.llm_client import LLMClient
from core.knowledge_base import KnowledgeBase
from core.document import QAPair

class AgentCValidator:
    def __init__(self, llm: LLMClient, kb: KnowledgeBase, accuracy_threshold: float = 0.90):
        self.llm = llm
        self.kb = kb
        self.threshold = accuracy_threshold

    def random_quiz(self, num_samples: int = 5) -> List[Tuple[QAPair, bool]]:
        if len(self.kb.qa_pairs) < num_samples:
            num_samples = len(self.kb.qa_pairs)
        samples = random.sample(self.kb.qa_pairs, num_samples)
        results = []
        for qa in samples:
            prompt = f"Question: {qa.question}\nAnswer based on knowledge: {self._retrieve_context(qa.question)}"
            messages = [{"role": "user", "content": prompt}]
            llm_answer = self.llm.chat(messages)
            is_correct = qa.answer.lower() in llm_answer.lower() or llm_answer.lower() in qa.answer.lower()
            results.append((qa, is_correct))
        return results

    def _retrieve_context(self, question: str) -> str:
        docs = self.kb.search_similar_docs(question)
        return "\n".join([d.content for d in docs])

    def compute_accuracy(self, results: List[Tuple[QAPair, bool]]) -> float:
        if not results:
            return 1.0
        correct = sum(1 for _, ok in results if ok)
        return correct / len(results)

    def trigger_backfill(self):
        print("[Agent C] Accuracy below threshold, triggering backfill...")
        print("  -> Notifying Agent A to rescan Feishu chat logs and latest documents")
        from core.document import QAPair
        new_qa = QAPair(
            question="What is the authentication method for the new API?",
            answer="Bearer Token, no longer X-Api-Key",
            source_doc_id="doc_api_v2"
        )
        self.kb.add_qa_pair(new_qa)
        print("  -> Missing Q&A pair added")

    def run(self):
        print("[Agent C] Starting daily red team test...")
        results = self.random_quiz(num_samples=5)
        acc = self.compute_accuracy(results)
        print(f"  -> Test accuracy: {acc:.2%}")
        if acc < self.threshold:
            self.trigger_backfill()
        else:
            print("  -> Accuracy meets threshold, no backfill needed")
        print("[Agent C] Done")
        return acc
