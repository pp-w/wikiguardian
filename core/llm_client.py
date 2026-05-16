# LLM client with mock support
import json
from typing import List, Dict, Any
import config

class LLMClient:
    def __init__(self):
        self.use_real = config.USE_REAL_LLM
        if self.use_real:
            from openai import OpenAI
            self.client = OpenAI(api_key=config.OPENAI_API_KEY)
            self.model = config.OPENAI_MODEL
        self.token_usage = 0

    def _mock_completion(self, prompt: str) -> str:
        self.token_usage += len(prompt) // 4
        if "conflict" in prompt.lower():
            return "Conflict detected: API endpoint changed from /v1/items to /v2/products, field differences significant. Suggest updating all references."
        elif "question and answer" in prompt.lower() or "Q&A" in prompt:
            return '{"question": "How to use the new API?", "answer": "Please refer to chapter 3 of the new documentation."}'
        elif "validate" in prompt.lower() or "answer" in prompt.lower():
            return "Answer correct" if "correct" in prompt else "Answer incorrect. Correct answer: The new API uses Bearer Token."
        else:
            return "Mock response: no specific operation."

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.7) -> str:
        if self.use_real:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature
            )
            self.token_usage += response.usage.total_tokens
            return response.choices[0].message.content
        else:
            prompt = messages[-1]["content"] if messages else ""
            return self._mock_completion(prompt)

    def get_token_usage(self):
        return self.token_usage

    def reset_token_usage(self):
        self.token_usage = 0
