"""
Module: vlm_engine.py (Phụ trách: Thành viên A)
Chức năng:
1. Gửi nhiều ảnh đa góc chụp (Multi-view 3D-to-2D) + Checklist vật chạm sàn cho VLM.
2. Chạy vòng lặp Tự sửa lỗi (Generate-and-Verify Loop) kết nối validator.py để sinh từng Option hợp lệ.
"""

import json
from openai import OpenAI
from config import Config
from validator import clean_and_snap_items, evaluate_layout_rules
import re


def _get_client():
    return OpenAI(
        base_url=Config.QWEN_BASE_URL,
        api_key=Config.QWEN_API_KEY,
        default_headers={"User-Agent": "HCMUS-Student-Client/1.0"}
    )


def _extract_json(raw_text):
    start_idx = raw_text.find("{")
    end_idx = raw_text.rfind("}") + 1
    if start_idx == -1 or end_idx <= 0:
        raise ValueError("AI không trả về đúng định dạng JSON.")
    json_str = raw_text[start_idx:end_idx]
    # Tự động xóa dấu phẩy thừa trước dấu } hoặc ]
    json_str = re.sub(r",\s*([}\]])", r"\1", json_str)
    return json.loads(json_str)


def extract_room_from_images(images_data, room_w, room_l):
    """
    Bước 1: Đọc nhiều ảnh đa góc nhìn để trích xuất TOÀN BỘ đồ vật chiếm diện tích trên sàn.
    images_data: [{"b64": "...", "label": "Góc cửa nhìn vào"}, ...]
    """
    client = _get_client()
    angles_desc = "\n".join([f"- Ảnh {i+1}: {img['label']}" for i, img in enumerate(images_data)])

    prompt = f"""Bạn là chuyên gia phân tích không gian nội thất 3D sang mặt bằng 2D.
Người dùng cung cấp {len(images_data)} ảnh chụp từ các góc khác nhau của CÙNG MỘT PHÒNG NGỦ kích thước rộng {room_w}m x dài {room_l}m:
{angles_desc}

NHIỆM VỤ:
1. Tổng hợp không gian từ TẤT CẢ các góc ảnh (khử trùng lặp nếu 1 món đồ xuất hiện ở nhiều ảnh, đồng thời tìm các đồ nhỏ bị khuất ở góc này nhưng thấy ở góc kia).
2. BẮT BUỘC quét đủ toàn bộ đồ vật chiếm diện tích trên sàn theo danh mục:
   - Cố định: door (cửa chính), window (cửa sổ), toilet (nếu có).
   - Đồ lớn: bed (giường), wardrobe (tủ áo), desk (bàn học/việc).
   - Đồ nhỏ chiếm sàn: chair (ghế), nightstand (tab đầu giường), bookshelf (kệ sách), shoerack (kệ giày), other (tủ lạnh mini, giỏ đồ...).
3. Quy ước trục tọa độ: Cửa vào ở tường trước (y=0), tường trái x=0, tường phải x={room_w}, tường đáy y={room_l}.
4. Gán cờ "placement": "left" / "right" / "back" / "front" nếu đồ áp tường; hoặc "floating" nếu đồ thực sự đứng lơ lửng giữa phòng.

Trả về DUY NHẤT một JSON chuẩn:
{{
  "current_items": [
    {{"name": "Giường ngủ", "category": "bed", "placement": "right", "x": 1.9, "y": 2.5, "w": 1.6, "h": 2.0}}
  ],
  "missing_essentials": [
    "Đèn bàn chống cận",
    "Rèm cửa cản nhiệt"
  ]
}}"""

    content_blocks = [{"type": "text", "text": prompt}]
    for img in images_data:
        content_blocks.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{img['b64']}"}
        })

    response = client.chat.completions.create(
        model=Config.QWEN_MODEL_NAME,
        messages=[{"role": "user", "content": content_blocks}],
        temperature=0.1,
        max_tokens=1500
    )
    data = _extract_json(response.choices[0].message.content)
    snapped = clean_and_snap_items(data.get("current_items", []), room_w, room_l)
    return {
        "current_items": snapped,
        "missing_essentials": data.get("missing_essentials", [])
    }


def optimize_option_with_loop(current_items, room_w, room_l, goal_name, goal_desc, max_retries=3):
    """
    Bước 2: Chạy vòng lặp Generate-and-Verify (Tối đa max_retries lần).
    Nếu thỏa mãn 100% Rule-based trong validator.py -> DỪNG. Nếu sai -> gửi lỗi cho LLM tự sửa.
    """
    client = _get_client()
    items_json_str = json.dumps(current_items, ensure_ascii=False)

    base_prompt = f"""Bạn là kiến trúc sư nội thất. Cho phòng ngủ kích thước rộng {room_w}m x dài {room_l}m và danh sách đồ vật hiện tại (đã có cửa cố định):
{items_json_str}

MỤC TIÊU SẮP XẾP CỦA OPTION NÀY: {goal_name}
Chi tiết ưu tiên: {goal_desc}

QUY TẮC BẮT BUỘC:
1. Giữ nguyên vị trí `door`, `window`, `toilet` (nếu có). Giữ nguyên đầy đủ số lượng đồ nội thất đang có.
2. Không để bất kỳ 2 món đồ nào đè lên nhau (Overlap = 0%).
3. Không đặt đồ chắn vùng mở cửa chính.
4. Chừa lối đi thông thoáng >= 20% chiều rộng phòng.
5. Đồ áp tường gán đúng `placement` ("left", "right", "back", "front").

Trả về DUY NHẤT JSON:
{{
  "optimized_items": [ ... ],
  "moving_steps": ["Bước 1: ...", "Bước 2: ..."],
  "ergonomic_advice": "Giải thích ngắn gọn lý do sắp xếp theo mục tiêu trên."
}}"""

    messages = [{"role": "user", "content": base_prompt}]
    best_result = None

    for attempt in range(1, max_retries + 1):
        response = client.chat.completions.create(
            model=Config.QWEN_MODEL_NAME,
            messages=messages,
            temperature=0.15,
            max_tokens=1500
        )
        raw = response.choices[0].message.content
        messages.append({"role": "assistant", "content": raw})

        data = _extract_json(raw)
        snapped_opt = clean_and_snap_items(data.get("optimized_items", []), room_w, room_l)
        is_valid, errors, metrics = evaluate_layout_rules(snapped_opt, room_w, room_l)

        best_result = {
            "goal": goal_name,
            "optimized_items": snapped_opt,
            "moving_steps": data.get("moving_steps", []),
            "ergonomic_advice": data.get("ergonomic_advice", ""),
            "is_valid": is_valid,
            "errors": errors,
            "metrics": metrics,
            "attempts": attempt
        }

        if is_valid:
            break  # Đạt chuẩn 100% tất cả rule -> Dừng loop ngay!

        if attempt < max_retries:
            err_text = "\n".join([f"- {e}" for e in errors])
            messages.append({
                "role": "user",
                "content": (
                    f"Phương án vừa rồi VI PHẠM các quy tắc sau:\n{err_text}\n\n"
                    f"Hãy tính toán lại tọa độ trong `optimized_items` và `moving_steps` để hết sạch lỗi trên. Trả về JSON."
                )
            })

    return best_result
