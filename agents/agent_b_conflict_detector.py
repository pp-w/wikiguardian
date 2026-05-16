# Agent B: Conflict detection with long-chain reasoning
from typing import List, Optional
from core.llm_client import LLMClient
from core.knowledge_base import KnowledgeBase
from core.document import Document, ConflictReport

class AgentBConflictDetector:
    def __init__(self, llm: LLMClient, kb: KnowledgeBase):
        self.llm = llm
        self.kb = kb

    def detect_conflicts(self, new_docs: List[Document]) -> List[ConflictReport]:
        reports = []
        for new_doc in new_docs:
            old_docs = [d for d in self.kb.get_all_documents() if d.id != new_doc.id]
            for old_doc in old_docs:
                conflict = self._compare_documents(old_doc, new_doc)
                if conflict:
                    reports.append(conflict)
                    self.kb.add_conflict_report(conflict)
        return reports

    def _compare_documents(self, old_doc: Document, new_doc: Document) -> Optional[ConflictReport]:
        prompt = f"""
You are a strict technical documentation reviewer. Compare the following two documents (old vs new) and determine if there is any substantive conflict (e.g., API changes, process contradictions, parameter deprecation). If conflict exists, summarize it in one paragraph and suggest an action. If no conflict, reply "NO_CONFLICT".

<old document>
Title: {old_doc.title}
Content: {old_doc.content}
</old document>

<new document>
Title: {new_doc.title}
Content: {new_doc.content}
</new document>
"""
        messages = [{"role": "user", "content": prompt}]
        response = self.llm.chat(messages).strip()
        if "NO_CONFLICT" in response:
            return None
        return ConflictReport(
            old_doc_id=old_doc.id,
            new_doc_id=new_doc.id,
            conflict_summary=response,
            suggested_action="Please review manually or automatically update references in knowledge base"
        )

    def run(self, new_docs: List[Document]):
        print("[Agent B] Starting conflict detection (long-chain reasoning)...")
        reports = self.detect_conflicts(new_docs)
        if reports:
            print(f"  -> Found {len(reports)} conflict reports:")
            for r in reports:
                print(f"     - Document {r.old_doc_id} vs {r.new_doc_id}")
                print(f"       Conflict: {r.conflict_summary[:80]}...")
        else:
            print("  -> No new conflicts")
        print("[Agent B] Done")
        return reports
