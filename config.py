import os
from pathlib import Path

env_path = Path(__file__).parent / ".env"
if env_path.exists():
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

class Config:
    QWEN_BASE_URL = os.getenv("QWEN_BASE_URL", "https://api-fit.hcmus.edu.vn/v1")
    QWEN_API_KEY = os.getenv("QWEN_API_KEY", "EMPTY")
    QWEN_MODEL_NAME = os.getenv("QWEN_MODEL_NAME", "Qwen-27B")