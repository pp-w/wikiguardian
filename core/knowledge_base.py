# Knowledge base management (simulated vector search)
import json
import numpy as np
from typing import List, Dict, Optional, Tuple
from core.document import Document, QAPair, ConflictReport
import config

class KnowledgeBase:
    def __init__(self, path: str = config.KB_PATH):
        self.path = path
        self.documents: Dict[str, Document] = {}
        self.qa_pairs: List[QAPair] = []
        self.conflict_reports: List[ConflictReport] = []
        self._load()

    def _load(self):
        try:
            with open(self.path, 'r') as f:
                data = json.load(f)
                self.documents = {k: Document(**v) for k, v in data.get("documents", {}).items()}
                self.qa_pairs = [QAPair(**qp) for qp in data.get("qa_pairs", [])]
        except FileNotFoundError:
            pass

    def save(self):
        with open(self.path, 'w') as f:
            json.dump({
                "documents": {k: v.__dict__ for k, v in self.documents.items()},
                "qa_pairs": [qp.__dict__ for qp in self.qa_pairs]
            }, f, indent=2, default=str)

    def add_document(self, doc: Document):
        self.documents[doc.id] = doc

    def add_qa_pair(self, qa: QAPair):
        self.qa_pairs.append(qa)

    def add_conflict_report(self, report: ConflictReport):
        self.conflict_reports.append(report)

    def search_similar_docs(self, query: str, top_k: int = 3) -> List[Document]:
        """Simple keyword-based retrieval for demo"""
        query_lower = query.lower()
        scored = []
        for doc in self.documents.values():
            score = sum(1 for word in query_lower.split() if word in doc.content.lower())
            scored.append((score, doc))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [doc for _, doc in scored[:top_k]]

    def get_all_documents(self) -> List[Document]:
        return list(self.documents.values())
