"""
Agent 基类
"""

import logging
from abc import ABC, abstractmethod
from src.utils.llm_client import LLMClient
from src.utils.storage import KnowledgeBase

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """所有 Agent 的基类"""

    def __init__(self, llm: LLMClient, kb: KnowledgeBase, name: str = ""):
        self.llm = llm
        self.kb = kb
        self.name = name or self.__class__.__name__
        self._metrics = {
            "calls": 0,
            "tokens": 0,
            "errors": 0,
        }

    @abstractmethod
    def run(self, **kwargs) -> dict:
        """执行 Agent 的核心逻辑"""
        ...

    def log(self, msg: str, level: str = "info"):
        getattr(logger, level)(f"[{self.name}] {msg}")

    def get_metrics(self) -> dict:
        return {**self._metrics, "name": self.name}
