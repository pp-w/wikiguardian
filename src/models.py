"""
Wiki-Guardian 数据模型
"""

from __future__ import annotations
from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class DocumentSource(str, Enum):
    NOTION = "notion"
    GITHUB = "github"
    FEISHU = "feishu"
    LOCAL_FILE = "local_file"
    MANUAL = "manual"


class ConflictLevel(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class QAPair(BaseModel):
    """Q&A 对数据模型"""
    id: str = ""
    question: str
    answer: str
    source_file: str = ""
    source_type: DocumentSource = DocumentSource.LOCAL_FILE
    tags: list[str] = Field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""
    version: int = 1
    accuracy_score: float = 0.0
    is_active: bool = True

    def to_dict(self) -> dict:
        return self.model_dump()

    @classmethod
    def from_dict(cls, data: dict) -> "QAPair":
        return cls(**data)


class RawDocument(BaseModel):
    """原始文档模型"""
    id: str = ""
    title: str
    content: str
    file_path: str
    file_type: str = "md"
    source: DocumentSource = DocumentSource.LOCAL_FILE
    size_bytes: int = 0
    checksum: str = ""
    imported_at: str = ""


class ConflictReport(BaseModel):
    """冲突检测报告"""
    id: str = ""
    qa_pair_id: str = ""
    question: str = ""
    old_answer: str = ""
    new_answer: str = ""
    level: ConflictLevel = ConflictLevel.INFO
    reason: str = ""
    detected_at: str = ""
    resolved: bool = False
    resolution: str = ""


class VerificationResult(BaseModel):
    """验证结果"""
    qa_pair_id: str
    question: str
    expected_answer: str
    generated_answer: str
    is_correct: bool
    confidence: float = 0.0
    verified_at: str = ""
    notes: str = ""


class PipelineReport(BaseModel):
    """流水线运行报告"""
    id: str = ""
    timestamp: str = ""
    duration_seconds: float = 0.0
    documents_scanned: int = 0
    qa_pairs_created: int = 0
    conflicts_detected: int = 0
    conflicts_resolved: int = 0
    verification_samples: int = 0
    accuracy: float = 0.0
    tokens_consumed: int = 0
    status: str = "completed"  # completed, failed, partial

    def summary(self) -> str:
        return (
            f"Pipeline Report [{self.timestamp}]\n"
            f"  Status: {self.status}\n"
            f"  Duration: {self.duration_seconds:.1f}s\n"
            f"  Documents: {self.documents_scanned}\n"
            f"  Q&A Created: {self.qa_pairs_created}\n"
            f"  Conflicts: {self.conflicts_detected}\n"
            f"  Accuracy: {self.accuracy:.1%}\n"
            f"  Tokens: {self.tokens_consumed}"
        )


def now_str() -> str:
    return datetime.now().isoformat(timespec="seconds")


def generate_id(prefix: str = "") -> str:
    import uuid
    return f"{prefix}{uuid.uuid4().hex[:12]}"
