"""
文档处理模块
"""

import json
import logging
from pathlib import Path
from typing import Optional
from src.models import RawDocument, DocumentSource, now_str

logger = logging.getLogger(__name__)


def load_document(file_path: str) -> Optional[RawDocument]:
    """从文件加载文档"""
    path = Path(file_path)
    if not path.exists():
        logger.warning(f"文件不存在: {file_path}")
        return None

    content = path.read_text(encoding="utf-8", errors="ignore")
    return RawDocument(
        title=path.stem,
        content=content,
        file_path=str(path),
        file_type=path.suffix[1:] if path.suffix else "txt",
        size_bytes=len(content.encode("utf-8")),
        imported_at=now_str(),
    )


def export_qa_report(qa_pairs: list, output_path: str):
    """导出 Q&A 报告为 JSON"""
    data = [qa.to_dict() for qa in qa_pairs]
    Path(output_path).write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    logger.info(f"导出 Q&A 报告: {output_path} ({len(data)} 条)")


def export_conflict_report(conflicts: list, output_path: str):
    """导出冲突报告为 JSON"""
    data = [
        {
            "id": c.id,
            "question": c.question,
            "old_answer": c.old_answer[:200],
            "new_answer": c.new_answer[:200],
            "level": c.level.value,
            "reason": c.reason,
            "detected_at": c.detected_at,
            "resolved": c.resolved,
        }
        for c in conflicts
    ]
    Path(output_path).write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    logger.info(f"导出冲突报告: {output_path} ({len(data)} 条)")
