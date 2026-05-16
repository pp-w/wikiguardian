# Agent A: Collector and Cleaner
import json
from datetime import datetime
from typing import List, Dict, Any
from core.llm_client import LLMClient
from core.document import Document, QAPair
from core.knowledge_base import KnowledgeBase

class AgentACollector:
    def __init__(self, llm: LLMClient, kb: KnowledgeBase):
        self.llm = llm
        self.kb = kb

    def scan_mock_data_sources(self) -> List[Document]:
        """Simulate scanning Notion, GitHub, Feishu"""
        docs = [
            Document(
                id="doc_api_v1",
                title="API v1 User Guide",
                content="""# API v1
- Endpoint: GET /v1/items
- Authentication: API Key in header X-Api-Key
- Response: {items: [...]}
Deprecation date: 2025-12-31""",
                source="github",
                version="1.0",
                timestamp=datetime(2025, 1, 1)
            ),
            Document(
                id="doc_api_v2",
                title="API v2 Official",
                content="""# API v2 (latest)
- Endpoint: GET /v2/products
- Authentication: Bearer Token
- Response: {data: {products: [...]}}
Note: v1 will be deprecated on 2026-06-01""",
                source="github",
                version="2.0",
                timestamp=datetime(2026, 5, 1)
            )
        ]
        return docs

    def generate_qa_from_doc(self, doc: Document) -> List[QAPair]:
        prompt = f"Generate one Q&A pair from the following document. Output JSON: {{'question': ..., 'answer': ...}}. Document: {doc.content}"
        messages = [{"role": "user", "content": prompt}]
        response = self.llm.chat(messages)
        try:
            data = json.loads(response)
            qa = QAPair(question=data["question"], answer=data["answer"], source_doc_id=doc.id)
            return [qa]
        except:
            return [QAPair(question=f"Core content of {doc.title}", answer=doc.content[:100], source_doc_id=doc.id)]

    def run(self):
        print("[Agent A] Scanning data sources...")
        new_docs = self.scan_mock_data_sources()
        for doc in new_docs:
            if doc.id not in self.kb.documents:
                print(f"  -> New document: {doc.title}")
                self.kb.add_document(doc)
                qa_list = self.generate_qa_from_doc(doc)
                for qa in qa_list:
                    self.kb.add_qa_pair(qa)
                print(f"     - Generated {len(qa_list)} Q&A pairs")
        print("[Agent A] Done")
        return new_docs
