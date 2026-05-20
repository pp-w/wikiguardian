"""
存储工具模块
"""

import json
import sqlite3
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.config import config
from src.models import QAPair, ConflictReport, VerificationResult, PipelineReport

logger = logging.getLogger(__name__)


def ensure_dirs():
    """确保所有数据目录存在"""
    for p in [config.KB_PATH, config.DOCUMENTS_PATH, config.REPORTS_PATH, config.LOGS_PATH]:
        path = Path(p)
        if not path.suffix:  # 目录
            path.mkdir(parents=True, exist_ok=True)
        else:  # 文件
            path.parent.mkdir(parents=True, exist_ok=True)


class KnowledgeBase:
    """SQLite 知识库存储"""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or config.KB_PATH
        self._conn_cache = None
        self._init_db()

    def _conn(self):
        # :memory: 模式必须复用连接，否则表不可见
        if self.db_path == ":memory:" or not Path(self.db_path).exists():
            if self._conn_cache is None:
                self._conn_cache = sqlite3.connect(self.db_path)
            return self._conn_cache
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        ensure_dirs()
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS qa_pairs (
                    id TEXT PRIMARY KEY,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    source_file TEXT DEFAULT '',
                    source_type TEXT DEFAULT 'local_file',
                    tags TEXT DEFAULT '[]',
                    created_at TEXT DEFAULT '',
                    updated_at TEXT DEFAULT '',
                    version INTEGER DEFAULT 1,
                    accuracy_score REAL DEFAULT 0.0,
                    is_active INTEGER DEFAULT 1
                );

                CREATE TABLE IF NOT EXISTS conflict_reports (
                    id TEXT PRIMARY KEY,
                    qa_pair_id TEXT NOT NULL,
                    question TEXT DEFAULT '',
                    old_answer TEXT DEFAULT '',
                    new_answer TEXT DEFAULT '',
                    level TEXT DEFAULT 'info',
                    reason TEXT DEFAULT '',
                    detected_at TEXT DEFAULT '',
                    resolved INTEGER DEFAULT 0,
                    resolution TEXT DEFAULT '',
                    FOREIGN KEY (qa_pair_id) REFERENCES qa_pairs(id)
                );

                CREATE TABLE IF NOT EXISTS verification_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    qa_pair_id TEXT NOT NULL,
                    question TEXT DEFAULT '',
                    expected_answer TEXT DEFAULT '',
                    generated_answer TEXT DEFAULT '',
                    is_correct INTEGER DEFAULT 0,
                    confidence REAL DEFAULT 0.0,
                    verified_at TEXT DEFAULT '',
                    notes TEXT DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS pipeline_reports (
                    id TEXT PRIMARY KEY,
                    timestamp TEXT DEFAULT '',
                    duration_seconds REAL DEFAULT 0.0,
                    documents_scanned INTEGER DEFAULT 0,
                    qa_pairs_created INTEGER DEFAULT 0,
                    conflicts_detected INTEGER DEFAULT 0,
                    conflicts_resolved INTEGER DEFAULT 0,
                    verification_samples INTEGER DEFAULT 0,
                    accuracy REAL DEFAULT 0.0,
                    tokens_consumed INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'completed'
                );
            """)
        logger.info(f"Knowledge base initialized at {self.db_path}")

    # ---- Q&A Pairs ----

    def save_qa(self, qa: QAPair) -> str:
        if not qa.id:
            from src.models import generate_id
            qa.id = generate_id("qa_")
        if not qa.created_at:
            from src.models import now_str
            qa.created_at = now_str()
        qa.updated_at = datetime.now().isoformat(timespec="seconds")

        with self._conn() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO qa_pairs
                (id, question, answer, source_file, source_type, tags,
                 created_at, updated_at, version, accuracy_score, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                qa.id, qa.question, qa.answer, qa.source_file, qa.source_type.value,
                json.dumps(qa.tags), qa.created_at, qa.updated_at,
                qa.version, qa.accuracy_score, int(qa.is_active)
            ))
        return qa.id

    def get_qa(self, qa_id: str) -> Optional[QAPair]:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM qa_pairs WHERE id = ?", (qa_id,)
            ).fetchone()
            if not row:
                return None
            return self._row_to_qa(row)

    def search_qa(self, query: str, limit: int = 10) -> list[QAPair]:
        """模糊搜索 Q&A"""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM qa_pairs WHERE is_active = 1 AND (question LIKE ? OR answer LIKE ?) LIMIT ?",
                (f"%{query}%", f"%{query}%", limit)
            ).fetchall()
            return [self._row_to_qa(r) for r in rows]

    def get_all_qa(self, active_only: bool = True) -> list[QAPair]:
        with self._conn() as conn:
            if active_only:
                rows = conn.execute(
                    "SELECT * FROM qa_pairs WHERE is_active = 1 ORDER BY created_at DESC"
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM qa_pairs ORDER BY created_at DESC"
                ).fetchall()
            return [self._row_to_qa(r) for r in rows]

    def count_qa(self) -> int:
        with self._conn() as conn:
            return conn.execute("SELECT COUNT(*) FROM qa_pairs WHERE is_active = 1").fetchone()[0]

    def deactivate_qa(self, qa_id: str):
        with self._conn() as conn:
            conn.execute("UPDATE qa_pairs SET is_active = 0 WHERE id = ?", (qa_id,))

    def update_accuracy(self, qa_id: str, score: float):
        with self._conn() as conn:
            conn.execute("UPDATE qa_pairs SET accuracy_score = ? WHERE id = ?", (score, qa_id))

    @staticmethod
    def _row_to_qa(row) -> QAPair:
        from src.models import DocumentSource
        return QAPair(
            id=row[0], question=row[1], answer=row[2],
            source_file=row[3], source_type=DocumentSource(row[4]) if row[4] else DocumentSource.LOCAL_FILE,
            tags=json.loads(row[5]) if row[5] else [],
            created_at=row[6] or "", updated_at=row[7] or "",
            version=row[8] or 1, accuracy_score=row[9] or 0.0,
            is_active=bool(row[10]),
        )

    # ---- Conflict Reports ----

    def save_conflict(self, report: ConflictReport) -> str:
        if not report.id:
            from src.models import generate_id
            report.id = generate_id("conf_")
        if not report.detected_at:
            from src.models import now_str
            report.detected_at = now_str()
        with self._conn() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO conflict_reports
                (id, qa_pair_id, question, old_answer, new_answer, level, reason, detected_at, resolved, resolution)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                report.id, report.qa_pair_id, report.question,
                report.old_answer, report.new_answer, report.level.value,
                report.reason, report.detected_at, int(report.resolved),
                report.resolution
            ))
        return report.id

    def get_conflicts(self, unresolved_only: bool = False) -> list[ConflictReport]:
        with self._conn() as conn:
            if unresolved_only:
                rows = conn.execute(
                    "SELECT * FROM conflict_reports WHERE resolved = 0 ORDER BY detected_at DESC"
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM conflict_reports ORDER BY detected_at DESC"
                ).fetchall()
            return [self._row_to_conflict(r) for r in rows]

    def resolve_conflict(self, conflict_id: str, resolution: str = ""):
        with self._conn() as conn:
            conn.execute(
                "UPDATE conflict_reports SET resolved = 1, resolution = ? WHERE id = ?",
                (resolution, conflict_id)
            )

    @staticmethod
    def _row_to_conflict(row) -> ConflictReport:
        from src.models import ConflictLevel
        return ConflictReport(
            id=row[0], qa_pair_id=row[1], question=row[2] or "",
            old_answer=row[3] or "", new_answer=row[4] or "",
            level=ConflictLevel(row[5]) if row[5] else ConflictLevel.INFO,
            reason=row[6] or "", detected_at=row[7] or "",
            resolved=bool(row[8]), resolution=row[9] or "",
        )

    # ---- Verification Results ----

    def save_verification(self, result: VerificationResult):
        if not result.verified_at:
            from src.models import now_str
            result.verified_at = now_str()
        with self._conn() as conn:
            conn.execute("""
                INSERT INTO verification_results
                (qa_pair_id, question, expected_answer, generated_answer, is_correct, confidence, verified_at, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                result.qa_pair_id, result.question, result.expected_answer,
                result.generated_answer, int(result.is_correct),
                result.confidence, result.verified_at, result.notes
            ))

    def get_recent_accuracy(self, n: int = 200) -> float:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT is_correct FROM verification_results ORDER BY verified_at DESC LIMIT ?",
                (n,)
            ).fetchall()
            if not rows:
                return 0.0
            return sum(r[0] for r in rows) / len(rows)

    # ---- Pipeline Reports ----

    def save_pipeline_report(self, report: PipelineReport) -> str:
        if not report.id:
            from src.models import generate_id
            report.id = generate_id("pipe_")
        if not report.timestamp:
            from src.models import now_str
            report.timestamp = now_str()
        with self._conn() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO pipeline_reports
                (id, timestamp, duration_seconds, documents_scanned, qa_pairs_created,
                 conflicts_detected, conflicts_resolved, verification_samples,
                 accuracy, tokens_consumed, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                report.id, report.timestamp, report.duration_seconds,
                report.documents_scanned, report.qa_pairs_created,
                report.conflicts_detected, report.conflicts_resolved,
                report.verification_samples, report.accuracy,
                report.tokens_consumed, report.status
            ))
        return report.id

    def get_recent_reports(self, n: int = 10) -> list[PipelineReport]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM pipeline_reports ORDER BY timestamp DESC LIMIT ?", (n,)
            ).fetchall()
            return [self._row_to_report(r) for r in rows]

    @staticmethod
    def _row_to_report(row) -> PipelineReport:
        return PipelineReport(
            id=row[0], timestamp=row[1] or "", duration_seconds=row[2] or 0.0,
            documents_scanned=row[3] or 0, qa_pairs_created=row[4] or 0,
            conflicts_detected=row[5] or 0, conflicts_resolved=row[6] or 0,
            verification_samples=row[7] or 0, accuracy=row[8] or 0.0,
            tokens_consumed=row[9] or 0, status=row[10] or "completed",
        )

    # ---- Stats ----

    def get_stats(self) -> dict:
        with self._conn() as conn:
            total_qa = conn.execute("SELECT COUNT(*) FROM qa_pairs WHERE is_active = 1").fetchone()[0]
            total_conflicts = conn.execute("SELECT COUNT(*) FROM conflict_reports").fetchone()[0]
            unresolved = conn.execute("SELECT COUNT(*) FROM conflict_reports WHERE resolved = 0").fetchone()[0]
            total_verifications = conn.execute("SELECT COUNT(*) FROM verification_results").fetchone()[0]
            accuracy = self.get_recent_accuracy()
            report_count = conn.execute("SELECT COUNT(*) FROM pipeline_reports").fetchone()[0]
            total_tokens = conn.execute(
                "SELECT COALESCE(SUM(tokens_consumed), 0) FROM pipeline_reports"
            ).fetchone()[0]

            return {
                "total_qa": total_qa,
                "total_conflicts": total_conflicts,
                "unresolved_conflicts": unresolved,
                "total_verifications": total_verifications,
                "accuracy": accuracy,
                "pipeline_runs": report_count,
                "total_tokens": total_tokens,
            }
