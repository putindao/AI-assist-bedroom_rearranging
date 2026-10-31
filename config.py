import os
from pathlib import Path

# Đọc file .env nếu có (không bắt buộc cài python-dotenv)
env_path = Path(__file__).parent / ".env"
if env_path.exists():
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

class Config:
    # Qwen 27B API do trường cấp
    QWEN_BASE_URL = os.getenv("QWEN_BASE_URL", "http://localhost:8000/v1")
    QWEN_API_KEY = os.getenv("QWEN_API_KEY", "EMPTY")
    QWEN_MODEL_NAME = os.getenv("QWEN_MODEL_NAME", "Qwen/Qwen2.5-27B-Instruct")

    # Quy chuẩn kích thước phòng & khoảng hở công thái học (mét)
    DEFAULT_ROOM_WIDTH = float(os.getenv("DEFAULT_ROOM_WIDTH", "3.5"))
    DEFAULT_ROOM_LENGTH = float(os.getenv("DEFAULT_ROOM_LENGTH", "4.0"))
    MIN_WALKWAY_CLEARANCE = float(os.getenv("MIN_WALKWAY_CLEARANCE", "0.60")) # 60cm
    MIN_DOOR_CLEARANCE = 0.80  # 80cm trước cửa
    GRID_RESOLUTION = 0.10     # Độ phân giải lưới: 10cm / ô
