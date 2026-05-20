"""
LLM API 客户端（兼容 OpenAI API 格式）
"""

import json
import logging
from typing import Optional
from openai import OpenAI

from src.config import config

logger = logging.getLogger(__name__)


class LLMClient:
    """封装 LLM API 调用"""

    def __init__(self):
        self.client = OpenAI(
            api_key=config.LLM_API_KEY,
            base_url=config.LLM_BASE_URL,
        )
        self.model = config.LLM_MODEL
        self._token_count = 0

    @property
    def total_tokens(self) -> int:
        return self._token_count

    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> str:
        """发送 chat 请求"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            usage = getattr(response, "usage", None)
            if usage:
                self._token_count += usage.total_tokens if hasattr(usage, "total_tokens") else 0

            return response.choices[0].message.content or ""
        except Exception as e:
            logger.error(f"LLM API call failed: {e}")
            raise

    def chat_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_format: type = None,
        temperature: float = 0.3,
    ) -> dict:
        """发送结构化输出请求 (JSON mode)"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=temperature,
            )
            usage = getattr(response, "usage", None)
            if usage:
                self._token_count += usage.total_tokens if hasattr(usage, "total_tokens") else 0

            content = response.choices[0].message.content or "{}"
            return json.loads(content)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            return {}
        except Exception as e:
            logger.error(f"LLM API call failed: {e}")
            raise

    def chat_with_history(
        self,
        messages: list[dict],
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> str:
        """多轮对话"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            usage = getattr(response, "usage", None)
            if usage:
                self._token_count += usage.total_tokens if hasattr(usage, "total_tokens") else 0
            return response.choices[0].message.content or ""
        except Exception as e:
            logger.error(f"LLM API call failed: {e}")
            raise

    def reset_token_count(self):
        self._token_count = 0
