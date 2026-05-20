"""
流水线编排器
协调三个 Agent 的完整执行流程
"""

import logging
import time
from datetime import datetime
from pathlib import Path

from src.config import config
from src.utils.llm_client import LLMClient
from src.utils.storage import KnowledgeBase
from src.agents.collector_agent import CollectorAgent
from src.agents.conflict_detector import ConflictDetector
from src.agents.verifier_agent import VerifierAgent
from src.models import PipelineReport, now_str

logger = logging.getLogger(__name__)


class PipelineOrchestrator:
    """编排多 Agent 流水线"""

    def __init__(self):
        self.llm = LLMClient()
        self.kb = KnowledgeBase()
        self.collector = CollectorAgent(self.llm, self.kb)
        self.detector = ConflictDetector(self.llm, self.kb)
        self.verifier = VerifierAgent(self.llm, self.kb)
        self._ensure_sample_docs()

    def _ensure_sample_docs(self):
        """确保示例文档存在"""
        doc_path = Path(config.DOCUMENTS_PATH)
        if not doc_path.exists():
            self.collector._generate_sample_docs(doc_path)

    def run_full_pipeline(self) -> PipelineReport:
        """执行完整流水线: 采集 → 冲突检测 → 验证"""
        start = time.time()
        self.llm.reset_token_count()
        self.kb._init_db()

        logger.info("=" * 50)
        logger.info("Wiki-Guardian 完整流水线开始")
        logger.info("=" * 50)

        # Step 1: 采集
        logger.info("\n[Step 1/3] 采集 Agent - 扫描文档并提取 Q&A")
        collect_result = self.collector.run()
        logger.info(f"  → 扫描 {collect_result['documents_scanned']} 个文档, "
                     f"生成 {collect_result['qa_pairs_created']} 个 Q&A")

        # Step 2: 冲突检测
        logger.info("\n[Step 2/3] 冲突检测 Agent - 比对新旧知识")
        new_qa = self.kb.get_all_qa(active_only=True)

        # 只检测最近创建的 Q&A
        recent_qa = [qa for qa in new_qa if qa.version == 1 and qa.accuracy_score == 0.0]
        if recent_qa:
            detect_result = self.detector.run(qa_pairs=recent_qa)
        else:
            detect_result = {"conflicts_detected": 0}
        logger.info(f"  → 发现 {detect_result['conflicts_detected']} 个冲突")

        # Step 3: 验证
        logger.info("\n[Step 3/3] 验证 Agent - 红队测试")
        verify_result = self.verifier.run()
        logger.info(f"  → 采样 {verify_result['verification_samples']} 条, "
                     f"准确率 {verify_result.get('accuracy', 0):.1%}")

        # 生成报告
        duration = time.time() - start
        report = PipelineReport(
            timestamp=now_str(),
            duration_seconds=round(duration, 1),
            documents_scanned=collect_result.get("documents_scanned", 0),
            qa_pairs_created=collect_result.get("qa_pairs_created", 0),
            conflicts_detected=detect_result.get("conflicts_detected", 0),
            verification_samples=verify_result.get("verification_samples", 0),
            accuracy=verify_result.get("accuracy", 0.0),
            tokens_consumed=self.llm.total_tokens,
            status="completed",
        )
        self.kb.save_pipeline_report(report)

        # 如果有回溯，记录
        if verify_result.get("trigger_backtrack", False):
            logger.warning("\n⚠ 准确率低于阈值，触发回溯流程")
            report.status = "partial"

        logger.info("\n" + "=" * 50)
        logger.info("流水线完成")
        logger.info(report.summary())
        logger.info("=" * 50)

        return report

    def run_collect_only(self) -> dict:
        """仅执行采集"""
        self.llm.reset_token_count()
        result = self.collector.run()
        logger.info(f"采集完成: {result}")
        return result

    def run_verify_only(self) -> dict:
        """仅执行验证"""
        self.llm.reset_token_count()
        result = self.verifier.run()
        logger.info(f"验证完成: {result}")
        return result

    def get_summary_report(self) -> str:
        """生成摘要报告（用于申请材料展示）"""
        stats = self.kb.get_stats()
        lines = [
            "=" * 50,
            "  Wiki-Guardian 系统运行报告",
            "=" * 50,
            f"  知识库规模:     {stats['total_qa']} 条 Q&A",
            f"  总冲突数:       {stats['total_conflicts']} 次",
            f"  未解决冲突:     {stats['unresolved_conflicts']} 次",
            f"  验证总次数:     {stats['total_verifications']} 次",
            f"  当前准确率:     {stats['accuracy']:.1%}",
            f"  流水线运行:     {stats['pipeline_runs']} 次",
            f"  累计 Token 消耗: {stats['total_tokens']:,}",
            "=" * 50,
        ]
        return "\n".join(lines)
