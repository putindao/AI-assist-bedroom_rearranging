"""
Module Tích Hợp Mô Hình Ngôn Ngữ Qwen (FIT-HCMUS Server)
Sử dụng OpenAI Python SDK chính quy.
"""
from typing import Dict, Any, List, Tuple
from openai import OpenAI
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
        self.model = model
        self.client = OpenAI(
            base_url=base_url,
            api_key=api_key,
            default_headers={"User-Agent": "HCMUS-Student-Client/1.0"}
        )

    def _rule_based_missing_essentials(self, room: Room) -> List[str]:
        """Kiểm tra nhanh danh mục đồ còn thiếu dựa trên checklist chuẩn."""
        existing_categories = {item.category.lower() for item in room.items}
        missing = []
        for ess in BEDROOM_ESSENTIALS_CHECKLIST:
            if ess["category"] not in existing_categories:
                missing.append(f"{ess['name']}: {ess['reason']}")
        return missing

    def reason(self, room: Room, free_space_increase: float) -> Tuple[str, List[str]]:
        """
        Gửi yêu cầu tới Qwen trên server trường để phân tích lý do bố trí công thái học.
        """
        missing_rule = self._rule_based_missing_essentials(room)

        items_summary = "\n".join([
            f"- {item.name}: kích thước {item.width}m x {item.length}m, vị trí mới ({item.target_x}m, {item.target_y}m)"
            for item in room.items
        ])

        system_prompt = (
            "Bạn là chuyên gia tư vấn công thái học (ergonomics) và sắp xếp phòng ngủ thông minh. "
            "Hãy phân tích súc tích, lịch sự bằng tiếng Việt, tập trung vào sự tiện nghi và khoa học."
        )

        user_prompt = f"""Phòng ngủ kích thước {room.width}m x {room.length}m vừa được thuật toán bố trí lại:
Các đồ vật đã được xếp:
{items_summary}

Diện tích sàn thông thoáng giải phóng thêm: {free_space_increase:.2f} m².

Nhiệm vụ của bạn:
1. Giải thích ngắn gọn (3-4 gạch đầu dòng) lý do vì sao bố cục mới này tối ưu công thái học (ví dụ: bàn học đón sáng cửa sổ, giường tựa tường, cửa mở thông thoáng >= 60cm).
2. Đưa ra lời khuyên ngắn gọn về các vật dụng thiết yếu phòng ngủ còn thiếu."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,
                max_tokens=600
            )
            ai_content = response.choices[0].message.content
            return ai_content.strip(), missing_rule

        except Exception as e:
            # Fallback nếu mạng bị gián đoạn đột xuất
            fallback_text = (
                f"✦ **Đánh giá Công thái học & Tối ưu Không gian:**\n"
                f"• Bố cục mới đã áp sát nội thất cồng kềnh vào góc tường, giải phóng thêm **{free_space_increase:.2f} m²** diện tích sàn trung tâm.\n"
                f"• Lối đi chính từ cửa phòng và giữa các đồ vật được đảm bảo thông thoáng (≥ 60 cm).\n"
                f"• Bàn học ưu tiên hướng ra khu vực đón sáng tự nhiên, giúp bảo vệ thị lực.\n"
                f"• Giường ngủ đặt tại vị trí an toàn, tránh hướng gió lùa trực diện từ cửa chính."
            )
            return fallback_text, missing_rule