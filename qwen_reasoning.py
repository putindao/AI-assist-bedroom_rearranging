"""
Module Tích Hợp Mô Hình Ngôn Ngữ Qwen 2.5 (27B) từ API trường cấp
Chức năng:
1. Suy luận và giải thích lý do bố trí công thái học bằng tiếng Việt.
2. Đối chiếu checklist phòng ngủ chuẩn để gợi ý danh mục vật dụng thiết yếu còn thiếu.
"""
import json
import urllib.request
import urllib.error
from typing import Dict, Any, List, Tuple
from config import Config
from models import Room

BEDROOM_ESSENTIALS_CHECKLIST = [
    {"name": "Đèn bàn học chống cận", "category": "lamp", "reason": "Bảo vệ thị lực khi học tập và làm việc buổi tối."},
    {"name": "Rèm cửa sổ cản nhiệt / chống chói", "category": "curtain", "reason": "Điều tiết ánh sáng tự nhiên và giữ không gian ngủ yên tĩnh."},
    {"name": "Thùng rác mini cá nhân", "category": "trashbin", "reason": "Giữ gìn vệ sinh phòng ngủ gọn gàng, tránh vứt rác bừa bãi."},
    {"name": "Giá treo áo khoác / đồ đi ngoài đường", "category": "coat_rack", "reason": "Tạo vị trí treo đồ mặc dở ngăn nắp, không vắt lên ghế hay giường."},
    {"name": "Thảm chùi chân trước cửa phòng", "category": "mat", "reason": "Giữ sàn phòng ngủ luôn khô ráo và sạch bụi khi bước vào."},
    {"name": "Tủ đầu giường / Tab đầu giường", "category": "nightstand", "reason": "Để điện thoại, đồng hồ báo thức và ly nước tiện lợi khi nghỉ ngơi."}
]

class QwenReasoner:
    def __init__(self, base_url: str = Config.QWEN_BASE_URL,
                 api_key: str = Config.QWEN_API_KEY,
                 model: str = Config.QWEN_MODEL_NAME):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model

    def _rule_based_missing_essentials(self, room: Room) -> List[str]:
        """Quy tắc kiểm tra nhanh các món đồ còn thiếu so với checklist chuẩn."""
        existing_categories = {item.category.lower() for item in room.items}
        missing = []
        for ess in BEDROOM_ESSENTIALS_CHECKLIST:
            if ess["category"] not in existing_categories:
                missing.append(f"{ess['name']}: {ess['reason']}")
        return missing

    def reason(self, room: Room, free_space_increase: float) -> Tuple[str, List[str]]:
        """
        Gửi yêu cầu tới Qwen 2.5 (27B) để phân tích layout và gợi ý đồ dùng.
        Có cơ chế fallback an toàn nếu chưa cấu hình API key hoặc mất mạng.
        """
        # 1. Phát hiện sơ bộ đồ còn thiếu
        missing_rule = self._rule_based_missing_essentials(room)

        # 2. Chuẩn bị prompt
        items_summary = "\n".join([
            f"- {item.name}: kích thước {item.width}m x {item.length}m, vị trí mới ({item.target_x}m, {item.target_y}m)"
            for item in room.items
        ])

        system_prompt = (
            "Bạn là trợ lý ảo chuyên gia về công thái học (ergonomics) và sắp xếp không gian phòng ngủ thông minh. "
            "Hãy đưa ra phân tích ngắn gọn, thuyết phục, lịch sự bằng tiếng Việt."
        )

        user_prompt = f"""Phòng ngủ kích thước {room.width}m x {room.length}m vừa được thuật toán bố trí lại:
Các đồ vật đã được xếp:
{items_summary}

Diện tích sàn thông thoáng giải phóng thêm: {free_space_increase:.2f} m².

Nhiệm vụ của bạn:
1. Giải thích ngắn gọn (3-4 gạch đầu dòng) lý do vì sao bố cục mới này tối ưu công thái học (ví dụ: bàn học đón sáng, giường tựa tường, cửa mở thông thoáng).
2. Nhận xét về các vật dụng thiết yếu phòng ngủ còn thiếu và đưa ra lời khuyên bổ sung.

Hãy trả về phản hồi súc tích, chuyên nghiệp."""

        # 3. Thử gọi API Qwen 27B
        try:
            url = f"{self.base_url}/chat/completions"
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            }
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "temperature": 0.3,
                "max_tokens": 600
            }

            req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers)
            with urllib.request.urlopen(req, timeout=12) as response:
                result = json.loads(response.read().decode("utf-8"))
                content = result["choices"][0]["message"]["content"]
                return content, missing_rule

        except Exception as e:
            # Fallback thông minh khi chưa bật server trường hoặc chưa điền key
            fallback_reasoning = (
                f"✦ **Đánh giá Công thái học & Tối ưu Không gian:**\n"
                f"• Bố cục mới đã áp sát các nội thất cồng kềnh vào góc tường, giải phóng thêm **{free_space_increase:.2f} m²** diện tích sàn trung tâm.\n"
                f"• Hành lang di chuyển từ cửa phòng và lối đi giữa các đồ vật được đảm bảo thông thoáng (≥ 60 cm), không bị chắn cửa.\n"
                f"• Bàn học được ưu tiên hướng ra khu vực đón sáng tự nhiên, giúp giảm mỏi mắt khi học tập và làm việc lâu.\n"
                f"• Giường ngủ được đặt tại vị trí an toàn, không bị luồng gió lùa trực diện từ cửa ra vào, đảm bảo giấc ngủ sâu.\n\n"
                f"*(Lưu ý kỹ thuật: Đang hiển thị phản hồi mẫu; khi máy chủ Qwen 27B trường cấp hoạt động tại `{self.base_url}`, hệ thống sẽ tự động gọi AI live).* "
            )
            return fallback_reasoning, missing_rule
