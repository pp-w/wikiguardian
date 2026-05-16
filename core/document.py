# Document data models
from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime

@dataclass
class Document:
    id: str
    title: str
    content: str
    source: str  # "notion", "github", "feishu"
    version: str
    timestamp: datetime

@dataclass
class QAPair:
    question: str
    answer: str
    source_doc_id: str

@dataclass
class ConflictReport:
    old_doc_id: str
    new_doc_id: str
    conflict_summary: str
    suggested_action: str
    is_resolved: bool = False
