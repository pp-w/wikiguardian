"""
Wiki-Guardian 配置管理
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


class Config:
    # LLM API
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "default-model")

    # Paths
    ROOT_DIR: Path = Path(__file__).parent.parent
    KB_PATH: str = os.getenv("KB_PATH", str(ROOT_DIR / "data" / "knowledge_base" / "wiki_guardian.db"))
    DOCUMENTS_PATH: str = os.getenv("DOCUMENTS_PATH", str(ROOT_DIR / "data" / "documents"))
    REPORTS_PATH: str = str(ROOT_DIR / "data" / "reports")
    LOGS_PATH: str = str(ROOT_DIR / "data" / "logs")

    # Collector
    COLLECTOR_SCAN_INTERVAL_MINUTES: int = int(os.getenv("COLLECTOR_SCAN_INTERVAL_MINUTES", "60"))
    COLLECTOR_MAX_DOC_SIZE_KB: int = int(os.getenv("COLLECTOR_MAX_DOC_SIZE_KB", "1024"))

    # Verifier
    VERIFIER_SAMPLE_SIZE: int = int(os.getenv("VERIFIER_SAMPLE_SIZE", "50"))
    VERIFIER_ACCURACY_THRESHOLD: float = float(os.getenv("VERIFIER_ACCURACY_THRESHOLD", "0.90"))

    # Dashboard
    DASHBOARD_HOST: str = os.getenv("DASHBOARD_HOST", "0.0.0.0")
    DASHBOARD_PORT: int = int(os.getenv("DASHBOARD_PORT", "8080"))

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")


config = Config()
