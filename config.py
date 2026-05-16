# Configuration module
import os

# Use real OpenAI API or mock (False for demo without API key)
USE_REAL_LLM = False

# OpenAI config (only when USE_REAL_LLM=True)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "your-api-key-here")
OPENAI_MODEL = "gpt-4o-mini"

# Knowledge base path
KB_PATH = "./knowledge_base.json"
DAILY_TOKEN_BUDGET = 2_000_000  # 2M tokens per day

# Validation threshold
ACCURACY_THRESHOLD = 0.90
