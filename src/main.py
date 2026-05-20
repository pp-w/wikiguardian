#!/usr/bin/env python3
"""
Wiki-Guardian — 基于多 Agent 协作的企业级动态知识库构建与自愈系统

Usage:
    python src/main.py --pipeline full      # 运行完整流水线
    python src/main.py --pipeline collect   # 仅采集
    python src/main.py --pipeline verify    # 仅验证
    python src/main.py --dashboard          # 启动 Web 仪表盘
    python src/main.py --summary            # 显示系统摘要
    python src/main.py --init               # 初始化知识库 + 示例文档
"""

import sys
import logging
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import config
from src.utils.storage import KnowledgeBase, ensure_dirs
from src.pipeline.orchestrator import PipelineOrchestrator
from src.web.dashboard import start_dashboard


def setup_logging():
    log_dir = Path(config.LOGS_PATH)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "wiki-guardian.log"

    logging.basicConfig(
        level=getattr(logging, config.LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(str(log_file), encoding="utf-8"),
        ],
    )


def cmd_init():
    """初始化：创建数据库和示例文档"""
    print("正在初始化 Wiki-Guardian...")
    ensure_dirs()
    kb = KnowledgeBase()
    print(f"  [OK] 知识库: {config.KB_PATH}")

    # 直接生成示例文档，无需 LLM
    from src.agents.collector_agent import generate_sample_docs
    doc_path = Path(config.DOCUMENTS_PATH)
    if not doc_path.exists():
        generate_sample_docs(doc_path)
    print(f"  [OK] 示例文档: {config.DOCUMENTS_PATH}")
    print("初始化完成！")


def main():
    parser = argparse.ArgumentParser(
        description="Wiki-Guardian — 多 Agent 企业级知识库自愈系统"
    )
    parser.add_argument(
        "--pipeline", choices=["full", "collect", "verify"],
        help="运行流水线模式"
    )
    parser.add_argument("--dashboard", action="store_true", help="启动 Web 仪表盘")
    parser.add_argument("--summary", action="store_true", help="显示系统摘要")
    parser.add_argument("--init", action="store_true", help="初始化知识库和示例文档")

    args = parser.parse_args()

    setup_logging()
    logger = logging.getLogger(__name__)

    if args.init:
        cmd_init()
        return

    if args.dashboard:
        start_dashboard()
        return

    orchestrator = PipelineOrchestrator()

    if args.pipeline == "full":
        report = orchestrator.run_full_pipeline()
        print("\n" + report.summary())

    elif args.pipeline == "collect":
        result = orchestrator.run_collect_only()
        print(f"采集完成: {result}")

    elif args.pipeline == "verify":
        result = orchestrator.run_verify_only()
        print(f"验证完成: {result}")

    if args.summary:
        print(orchestrator.get_summary_report())

    if not any([args.pipeline, args.dashboard, args.summary, args.init]):
        parser.print_help()


if __name__ == "__main__":
    main()
