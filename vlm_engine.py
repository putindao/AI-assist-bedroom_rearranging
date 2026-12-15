import io
import os
import re
import json
import base64
from PIL import Image, ImageDraw
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(override=True)


def _clean_str(val: str) -> str:
    if not val or not isinstance(val, str):
        return ""
    return val.strip().strip('"').strip("'").strip()


def _get_config_value(keys: tuple, default: str = "") -> str:
    for k in keys:
        val = _clean_str(os.getenv(k, ""))
        if val:
            return val
    try:
        import config
        for k in keys:
            val = _clean_str(getattr(config, k, ""))
            if val:
                return val
    except ImportError:
        pass
    return default


def get_qwen_api_key(manual_api_key: str = "") -> str:
    api_key = _clean_str(manual_api_key) or _get_config_value(
        ("QWEN_API_KEY", "DASHSCOPE_API_KEY", "OPENAI_API_KEY", "API_KEY", "api_key")
    )
    if not api_key:
        raise ValueError("Chưa điền QWEN_API_KEY trong file .env hoặc ô nhập trên web!")
    return api_key


def get_gemini_client(manual_api_key: str = "") -> str:
    return get_qwen_api_key(manual_api_key)


def _get_base_url() -> str:
    url = _get_config_value(
        ("QWEN_BASE_URL", "BASE_URL", "OPENAI_BASE_URL", "API_BASE"),
        default="https://api-fit.hcmus.edu.vn/v1",
    )
    return url.rstrip("/")


def _get_model_name() -> str:
    return _get_config_value(
        ("QWEN_MODEL_NAME", "VLM_MODEL", "QWEN_MODEL", "MODEL_NAME", "MODEL"),
        default="Qwen-27B",
    )


def _image_to_base64_url(img: Image.Image) -> str:
    buffered = io.BytesIO()
    rgb_img = img.convert("RGB")
    rgb_img.thumbnail((640, 640))
    rgb_img.save(buffered, format="JPEG", quality=80)
    b64 = base64.b64encode(buffered.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{b64}"


def _call_qwen_chat(api_key: str, messages: list) -> str:
    api_key = _clean_str(api_key)
    base_url = _get_base_url()
    model = _get_model_name()

    try:
        client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            default_headers={
                "User-Agent": "OpenAI/Python 1.0 (SmartBedroomAssistant)",
            },
            timeout=120.0,
        )
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.1,
            max_tokens=4096,
        )
        return resp.choices[0].message.content
    except Exception as e:
        masked = f"{api_key[:6]}...{api_key[-4:]}" if len(api_key) > 10 else "***"
        raise RuntimeError(
            f"Lỗi gọi Qwen API (URL: {base_url} | Model: {model} | Key: {masked}).\nChi tiết: {str(e)}"
        )


def _repair_json_string(text: str) -> str:
    """Sửa các lỗi cú pháp JSON phổ biến do LLM sinh ra (dấu phẩy thừa, thiếu ngoặc đóng)."""
    # Xóa dấu phẩy thừa trước } hoặc ]
    text = re.sub(r",\s*([\}\]])", r"\1", text)
    # Nếu chuỗi bị cắt ngang do thiếu ngoặc đóng, tự động đóng cho cân bằng
    open_braces = text.count("{") - text.count("}")
    open_brackets = text.count("[") - text.count("]")
    if open_brackets > 0:
        text += "]" * open_brackets
    if open_braces > 0:
        text += "}" * open_braces
    return text


def _extract_json(raw_text: str):
    text = raw_text.strip()
    if "```" in text:
        match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
        if match:
            text = match.group(1).strip()

    obj_match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", text)
    candidate = obj_match.group(1) if obj_match else text

    for attempt in (candidate, _repair_json_string(candidate)):
        try:
            return json.loads(attempt)
        except json.JSONDecodeError:
            continue

    raise ValueError(f"Không thể phân tích JSON từ AI. Nội dung thô:\n{raw_text[:600]}")


def extract_layout_from_images(
    client: str,
    uploaded_views: list,
    room_w: float,
    room_d: float,
) -> list:
    """
    Bước 1: Qwen-27B phân tích ảnh phòng và trích xuất đầy đủ kích thước 3D (w, d, h) và độ cao đặt (elevation).
    """
    api_key = client or get_qwen_api_key()
    content_blocks = []
    angle_descriptions = []

    for idx, view in enumerate(uploaded_views, start=1):
        content_blocks.append({
            "type": "image_url",
            "image_url": {"url": _image_to_base64_url(view["image"])},
        })
        angle_descriptions.append(f"- Image {idx}: {view['angle']}")

    prompt = f"""
    You are a 3D spatial layout analyzer. Analyze the uploaded bedroom photos taken from these angles:
    {chr(10).join(angle_descriptions)}

    Room dimensions: Width X = {room_w}m, Length Y = {room_d}m, Ceiling Height Z = 2.8m.
    Coordinate system: Origin (0, 0) is bottom-left corner (front wall / main door side).
    X goes from 0 to {room_w} (left to right). Y goes from 0 to {room_d} (front wall to back wall).

    Detect all visible furniture items, doors, and windows.
    For EACH item, estimate:
    - x, y: bottom-left floor coordinates (in meters)
    - w, d: width and depth on the floor (in meters)
    - h: realistic 3D height of the object (in meters, e.g. bed=0.55, desk=0.75, chair=0.85, wardrobe=2.0, nightstand=0.5, air_purifier=0.55, rug=0.02, window=1.3, door=2.1)
    - elevation: height from the floor to the bottom of the object (0.0 for floor items, ~0.9 for windows or wall-mounted items)

    Respond with ONLY valid minified JSON (no markdown, no comments):
    {{"objects":[{{"name":"Tên tiếng Việt","category":"bed","x":1.2,"y":2.0,"w":1.6,"d":2.0,"h":0.55,"elevation":0.0}}]}}
    """
    content_blocks.append({"type": "text", "text": prompt})

    raw = _call_qwen_chat(
        api_key=api_key,
        messages=[{"role": "user", "content": content_blocks}],
    )
    parsed = _extract_json(raw)
    objs = parsed["objects"] if isinstance(parsed, dict) and "objects" in parsed else parsed
    for o in objs:
        o.setdefault("h", 0.6)
        o.setdefault("elevation", 0.9 if o.get("category") == "window" else 0.0)
    return objs


def generate_three_options(
    client: str,
    current_objects: list,
    room_w: float,
    room_d: float,
) -> dict:
    """
    Sinh 3 phương án sắp xếp tối ưu. Chỉ yêu cầu AI trả về tọa độ rút gọn (name, x, y, w, d)
    rồi ghép lại category, h, elevation từ hiện trạng để tránh tràn token và lỗi JSON.
    """
    api_key = client or get_qwen_api_key()
    compact_input = [
        {"name": o["name"], "category": o.get("category", "other"), "x": o["x"], "y": o["y"], "w": o["w"], "d": o["d"]}
        for o in current_objects
    ]

    prompt = f"""
    Current bedroom layout ({room_w}m x {room_d}m):
    {json.dumps(compact_input, ensure_ascii=False)}

    Create 3 collision-free rearranged options inside [0, {room_w}] x [0, {room_d}]:
    - Keep windows and doors at their exact original (x, y, w, d).
    - Keep all furniture items with exact same "name" (you may swap w and d to rotate 90 degrees).
    - option_1: Maximize open floor space
    - option_2: Study desk near window light
    - option_3: Cozy balanced resting layout

    Respond with ONLY valid compact JSON (no markdown, no explanation):
    {{
      "option_1": [{{"name":"...","x":0.0,"y":0.0,"w":1.0,"d":1.0}}],
      "option_2": [{{"name":"...","x":0.0,"y":0.0,"w":1.0,"d":1.0}}],
      "option_3": [{{"name":"...","x":0.0,"y":0.0,"w":1.0,"d":1.0}}]
    }}
    """
    raw = _call_qwen_chat(
        api_key=api_key,
        messages=[{"role": "user", "content": prompt}],
    )
    options_raw = _extract_json(raw)

    # Map thông tin gốc (category, h, elevation) theo tên vật thể
    meta_map = {o["name"]: o for o in current_objects}
    labels = {
        "option_1": "✨ Option 1: Tối đa sàn trống",
        "option_2": "☀️ Option 2: Ưu tiên đón sáng học tập",
        "option_3": "🌿 Option 3: Không gian nghỉ ngơi yên tĩnh",
    }

    result = {
        "current": {"label": "📍 Hiện trạng gốc", "objects": current_objects}
    }

    for key, label in labels.items():
        raw_list = options_raw.get(key, [])
        if isinstance(raw_list, dict) and "objects" in raw_list:
            raw_list = raw_list["objects"]

        merged_objs = []
        for item in raw_list:
            base = meta_map.get(item.get("name"), {})
            merged_objs.append({
                "name": item.get("name", base.get("name", "Đồ vật")),
                "category": item.get("category", base.get("category", "other")),
                "x": round(float(item.get("x", base.get("x", 0.0))), 2),
                "y": round(float(item.get("y", base.get("y", 0.0))), 2),
                "w": round(float(item.get("w", base.get("w", 0.5))), 2),
                "d": round(float(item.get("d", base.get("d", 0.5))), 2),
                "h": base.get("h", 0.6),
                "elevation": base.get("elevation", 0.0),
            })
        # Fallback về hiện trạng nếu AI trả danh sách rỗng
        result[key] = {
            "label": label,
            "objects": merged_objs if merged_objs else [dict(o) for o in current_objects],
        }

    return result


def estimate_3d_heights(client: str, layout_objects: list) -> list:
    """
    Bước 3: Gọi Qwen-27B tự động suy luận chiều cao 3D (h) và độ cao treo (elevation)
    cho toàn bộ danh sách đồ vật dựa trên tên (name), phân loại (category) và kích thước mặt sàn (w, d).
    """
    api_key = client or get_qwen_api_key()
    simplified = [
        {
            "idx": i,
            "name": o.get("name", "Đồ vật"),
            "category": o.get("category", "other"),
            "w": o.get("w", 0.5),
            "d": o.get("d", 0.5),
        }
        for i, o in enumerate(layout_objects)
    ]

    prompt = f"""
    Estimate realistic 3D height `h` (meters, 0.02 to 2.5) and floor clearance `elevation` (meters, 0.0 for floor items, >0 for wall-mounted items like windows/shelves/TV) for each item:
    {json.dumps(simplified, ensure_ascii=False)}

    Respond with ONLY valid compact JSON:
    {{"heights":[{{"idx":0,"h":0.55,"elevation":0.0}}]}}
    """
    raw = _call_qwen_chat(
        api_key=api_key,
        messages=[{"role": "user", "content": prompt}],
    )
    parsed = _extract_json(raw)

    # Xử lý linh hoạt cả trường hợp AI trả về list trực tiếp hoặc dict {"heights": [...]}
    if isinstance(parsed, list):
        heights_list = parsed
    elif isinstance(parsed, dict):
        heights_list = parsed.get("heights", [])
    else:
        heights_list = []

    height_map = {}
    for fallback_idx, item in enumerate(heights_list):
        if isinstance(item, dict):
            idx_key = item.get("idx", fallback_idx)
            height_map[idx_key] = item

    enriched = []
    for i, obj in enumerate(layout_objects):
        new_obj = dict(obj)
        if i in height_map:
            new_obj["h"] = round(float(height_map[i].get("h", 0.6)), 2)
            new_obj["elevation"] = round(float(height_map[i].get("elevation", 0.0)), 2)
        else:
            new_obj.setdefault("h", 0.6)
            new_obj.setdefault("elevation", 0.9 if new_obj.get("category") == "window" else 0.0)
        enriched.append(new_obj)
    return enriched


def generate_final_2d_render(
    client: str,
    room_w: float,
    room_d: float,
    layout_objects: list,
) -> Image.Image:
    """
    Bước 3.1: Dựng ảnh mặt bằng kiến trúc 2D sắc nét trực tiếp từ tọa độ đã chốt ở Bước 2.
    """
    scale = 150
    w_px, h_px = int(room_w * scale) + 100, int(room_d * scale) + 100
    img = Image.new("RGB", (w_px, h_px), "#f8fafc")
    draw = ImageDraw.Draw(img)
    ox, oy = 50, 50

    for gx in range(int(room_w * 2) + 1):
        px = ox + gx * 0.5 * scale
        draw.line([(px, oy), (px, oy + room_d * scale)], fill="#e2e8f0", width=1)
    for gy in range(int(room_d * 2) + 1):
        py = oy + gy * 0.5 * scale
        draw.line([(ox, py), (ox + room_w * scale, py)], fill="#e2e8f0", width=1)

    draw.rectangle([ox, oy, ox + room_w * scale, oy + room_d * scale], outline="#1e293b", width=5)

    colors = {
        "bed": "#c7d2fe", "desk": "#bbf7d0", "chair": "#ddd6fe", "wardrobe": "#fde68a",
        "nightstand": "#fed7aa", "shoerack": "#e2e8f0", "window": "#bae6fd", "door": "#fecdd3", "other": "#f1f5f9"
    }
    for obj in layout_objects:
        x1 = ox + obj["x"] * scale
        y2 = oy + (room_d - obj["y"]) * scale
        x2 = x1 + obj["w"] * scale
        y1 = y2 - obj["d"] * scale
        fill = colors.get(obj.get("category", "other"), "#f1f5f9")
        draw.rectangle([x1, y1, x2, y2], fill=fill, outline="#334155", width=2)
        h_val = obj.get("h", 0.6)
        draw.text((x1 + 6, (y1 + y2) / 2 - 10), f"{obj['name']}", fill="#0f172a")
        draw.text((x1 + 6, (y1 + y2) / 2 + 4), f"({obj['w']}x{obj['d']}x{h_val}m)", fill="#475569")
    return img