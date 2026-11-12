"""
Smart Bedroom Assistant - Streamlit App
Phiên bản: Hoàn chỉnh với Hệ thống Tọa độ Thông minh (Smart Placement & Wall-Snapping)
- Nếu đồ vật THỰC SỰ bị để lơ lửng giữa phòng -> Giữ nguyên ở giữa sàn để thể hiện đúng hiện trạng bừa bộn!
- Nếu đồ vật đang áp tường (trái/phải/đáy) -> Tự động kéo khít vào tường để triệt tiêu độ méo góc chụp camera.
- Trực quan hóa 2D chuẩn kiến trúc: Tường dày, cửa mở cánh cung, cửa sổ đón sáng.
"""

import streamlit as st
import json
import base64
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from openai import OpenAI
from config import Config

st.set_page_config(
    page_title="Smart Bedroom Assistant - 2D Visualizer",
    page_icon="🏠",
    layout="wide"
)

st.title("🏠 Smart Bedroom Assistant: Trợ Lý Bố Cục Phòng Ngủ")
st.caption("Môn học: CSC10014 – Tư duy Tính toán | HCMUS")

# Bảng màu đại diện cho các vật dụng nội thất cốt lõi
COLORS = {
    "bed": {"bg": "#C7D2FE", "border": "#4338CA", "name": "Giường ngủ"},
    "desk": {"bg": "#A7F3D0", "border": "#047857", "name": "Bàn làm việc"},
    "wardrobe": {"bg": "#FDE68A", "border": "#B45309", "name": "Tủ quần áo"},
    "door": {"bg": "#FCA5A5", "border": "#B91C1C", "name": "Cửa chính"},
    "window": {"bg": "#BAE6FD", "border": "#0284C7", "name": "Cửa sổ"},
    "toilet": {"bg": "#CFFAFE", "border": "#0E7490", "name": "Toilet"},
    "other": {"bg": "#E2E8F0", "border": "#475569", "name": "Khác"}
}

def clean_and_snap_items(items, room_w, room_l):
    """
    Hàm xử lý tọa độ thông minh:
    - Nếu đồ vật THỰC SỰ bị kê lơ lửng giữa phòng (placement='floating') -> Giữ nguyên vị trí giữa phòng để phản ánh đúng hiện trạng!
    - Nếu đồ vật đang áp tường (left/right/back/front) -> Tựa sát vào mép tường tương ứng để tránh bị ảo giác điểm tụ camera.
    """
    cleaned = []
    for it in items:
        cat = it.get("category", "other").lower()
        w = float(it.get("w", 1.0))
        h = float(it.get("h", 1.0))
        x = float(it.get("x", 0.0))
        y = float(it.get("y", 0.0))
        name = it.get("name", cat)
        placement = it.get("placement", "auto").lower()

        # Giới hạn kích thước hợp lý so với phòng
        w = min(w, room_w * 0.85)
        h = min(h, room_l * 0.85)

        # Xử lý theo đúng ý đồ vị trí thực tế:
        if placement == "left":
            x = 0.0  # Tựa khít tường trái
        elif placement == "right":
            x = room_w - w  # Tựa khít tường phải
        elif placement == "back":
            y = room_l - h  # Tựa khít tường đáy
        elif placement == "front":
            y = 0.0  # Tựa khít tường trước (cạnh cửa)
        elif placement == "floating":
            # GIỮ NGUYÊN TỌA ĐỘ GIỮA PHÒNG (không ép vào tường)
            pass
        else:
            # Chế độ tự động: chỉ hút vào tường nếu đồ vật nằm cách tường dưới 25cm
            if x < 0.25: x = 0.0
            elif (room_w - (x + w)) < 0.25: x = room_w - w
            if y < 0.25: y = 0.0
            elif (room_l - (y + h)) < 0.25: y = room_l - h

        # Đảm bảo đồ vật luôn nằm trọn trong 4 bức tường
        x = max(0.0, min(x, room_w - w))
        y = max(0.0, min(y, room_l - h))

        cleaned.append({
            "name": name,
            "category": cat,
            "x": round(x, 2),
            "y": round(y, 2),
            "w": round(w, 2),
            "h": round(h, 2)
        })
    return cleaned

def draw_2d_room(room_w, room_l, items, title, is_optimized=False):
    """Vẽ mặt bằng 2D nhìn từ trên xuống chuẩn kiến trúc"""
    items = clean_and_snap_items(items, room_w, room_l)
    
    fig, ax = plt.subplots(figsize=(6, 6))
    
    # 1. Vẽ tường bao quanh phòng (Độ dày 15cm)
    wall_bg = patches.Rectangle((-0.15, -0.15), room_w + 0.3, room_l + 0.3, facecolor='#334155', edgecolor='none')
    floor_bg = patches.Rectangle((0, 0), room_w, room_l, facecolor='#F8FAFC', edgecolor='none')
    ax.add_patch(wall_bg)
    ax.add_patch(floor_bg)
    
    # Lưới tọa độ mét
    ax.grid(color='#CBD5E1', linestyle=':', linewidth=0.6, alpha=0.7)
    
    # 2. Vẽ từng đồ vật lên mặt bằng
    for it in items:
        cat = it["category"]
        c_info = COLORS.get(cat, COLORS["other"])
        x, y, w, h = it["x"], it["y"], it["w"], it["h"]
        
        if cat == "door":
            # Cửa chính có góc mở cánh cung 90 độ
            door_rect = patches.Rectangle((x, y), w, h, facecolor=c_info["bg"], edgecolor=c_info["border"], linewidth=2)
            ax.add_patch(door_rect)
            arc = patches.Arc((x, y), w*2, w*2, angle=0, theta1=0, theta2=90, color=c_info["border"], linestyle='--', linewidth=1.5)
            ax.add_patch(arc)
            ax.text(x + w/2, y + h/2 + 0.15, "Cửa", fontsize=8, fontweight='bold', ha='center', color='#991B1B')
            
        elif cat == "window":
            # Cửa sổ âm trên mặt tường
            win_rect = patches.Rectangle((x, y), w, h, facecolor=c_info["bg"], edgecolor=c_info["border"], linewidth=2)
            ax.add_patch(win_rect)
            ax.text(x + w/2, y + h/2, "Cửa sổ", fontsize=8, fontweight='bold', ha='center', va='center', color='#0369A1')
            
        else:
            # Đồ nội thất (Giường, Bàn, Tủ,...)
            rect = patches.Rectangle((x, y), w, h, facecolor=c_info["bg"], edgecolor=c_info["border"], linewidth=2, alpha=0.9)
            ax.add_patch(rect)
            ax.text(x + w/2, y + h/2, it["name"], fontsize=9, fontweight='bold', ha='center', va='center', wrap=True, color='#0F172A')

    ax.set_xlim(-0.5, room_w + 0.5)
    ax.set_ylim(-0.5, room_l + 0.5)
    ax.set_aspect('equal')
    ax.set_xlabel("Chiều rộng (mét)", fontsize=10)
    ax.set_ylabel("Chiều dài (mét)", fontsize=10)
    
    status_tag = "✅ ĐÃ TỐI ƯU (ÁP GÓC TƯỜNG)" if is_optimized else "⚠️ HIỆN TRẠNG PHÒNG"
    ax.set_title(f"{title}\n({status_tag})", fontsize=11, fontweight='bold', pad=10)
    
    return fig

# GIAO DIỆN CHÍNH
col_input, col_display = st.columns([1, 2])

with col_input:
    st.subheader("📷 1. Tải Ảnh & Thiết Lập Phòng")
    uploaded_file = st.file_uploader("Tải ảnh phòng ngủ (JPG/PNG)", type=["jpg", "jpeg", "png"])
    
    st.markdown("**Kích thước phòng (mét):**")
    c_w, c_l = st.columns(2)
    room_width = c_w.number_input("Chiều rộng", min_value=2.0, max_value=8.0, value=3.5, step=0.5)
    room_length = c_l.number_input("Chiều dài", min_value=2.0, max_value=8.0, value=5.0, step=0.5)
    
    priority = st.selectbox(
        "Nhu cầu ưu tiên:",
        [
            "Tối đa diện tích sàn trống giữa phòng để sinh hoạt",
            "Ưu tiên góc học tập cạnh cửa sổ đón ánh sáng tự nhiên",
            "Ưu tiên giường ngủ yên tĩnh, tránh gió lùa cửa chính"
        ]
    )
    
    if uploaded_file is not None:
        st.image(uploaded_file, caption="Ảnh phòng ngủ tải lên", use_container_width=True)
        btn_run = st.button("✨ Phân Tích & Vẽ Lại Mặt Bằng 2D", type="primary", use_container_width=True)
    else:
        btn_run = False

with col_display:
    if btn_run and uploaded_file is not None:
        with st.spinner("AI đang quan sát bức ảnh và phân tích vị trí các bức tường..."):
            try:
                bytes_data = uploaded_file.getvalue()
                b64_img = base64.b64encode(bytes_data).decode("utf-8")
                
                client = OpenAI(
                    base_url=Config.QWEN_BASE_URL,
                    api_key=Config.QWEN_API_KEY,
                    default_headers={"User-Agent": "HCMUS-Student-Client/1.0"}
                )
                
                # Prompt cấu trúc với cơ chế Placement: Phân biệt đồ áp tường vs đồ giữa phòng
                prompt_instruction = f"""Bạn là một chuyên gia bản đồ mặt bằng kiến trúc 2D (Top-down Floorplan).
Hãy nhìn thật kỹ bức ảnh phòng ngủ này và xác định vị trí thực tế của các đồ vật trong căn phòng rộng {room_width}m x dài {room_length}m:

HỆ TRỤC TỌA ĐỘ:
- Cửa chính (door) nằm ở tường trước (y = 0).
- Tường bên trái là x = 0.
- Tường bên phải là x = {room_width}.
- Tường đáy phòng (xa nhất) là y = {room_length}.

QUY TẮC NHẬN DIỆN VÀ GÁN VỊ TRÍ (placement):
1. CHỈ TẬP TRUNG VÀO: Cửa chính (door), Cửa sổ (window), Giường (bed), Tủ quần áo (wardrobe), Bàn học/làm việc (desk).
2. XÁC ĐỊNH CHÍNH XÁC VỊ TRÍ QUA TRƯỜNG "placement":
   - Nếu đồ vật đang KÊ SÁT TƯỜNG TRÁI (như tủ áo hoặc bàn học áp tường trái) -> gán placement: "left".
   - Nếu đồ vật đang KÊ SÁT TƯỜNG PHẢI -> gán placement: "right".
   - Nếu đồ vật đang KÊ SÁT TƯỜNG ĐÁY (như đầu giường áp tường xa) -> gán placement: "back".
   - Nếu đồ vật THỰC SỰ BỊ ĐỂ LƠ LỬNG GIỮA SÀN PHÒNG (không chạm tường nào, chắn lối đi) -> gán placement: "floating" và cho tọa độ x, y ở giữa phòng!

3. BỐ CỤC ĐỀ XUẤT TỐI ƯU (optimized_items):
   - Đồ to cồng kềnh (giường, tủ áo) phải đưa vào góc tường (placement: "left", "right" hoặc "back") để giải phóng sàn giữa phòng.
   - Bàn học ưu tiên đặt cạnh cửa sổ đón sáng.
   - Hành lang từ cửa phòng phải thông thoáng >= 0.8m.

Trả về DUY NHẤT một chuỗi JSON chuẩn có dạng:
{{
  "current_items": [
    {{"name": "Tên đồ", "category": "bed/wardrobe/desk/door/window", "placement": "left/right/back/front/floating", "x": 0.0, "y": 0.0, "w": 1.6, "h": 2.0}}
  ],
  "optimized_items": [
    {{"name": "Tên đồ tối ưu", "category": "bed/wardrobe/desk/door/window", "placement": "left/right/back", "x": 0.0, "y": 0.0, "w": 1.6, "h": 2.0}}
  ],
  "moving_steps": [
    "Bước 1: ...",
    "Bước 2: ..."
  ],
  "missing_essentials": [
    "Vật dụng thiếu 1",
    "Vật dụng thiếu 2"
  ],
  "ergonomic_advice": "Lời khuyên công thái học ngắn gọn..."
}}"""

                response = client.chat.completions.create(
                    model=Config.QWEN_MODEL_NAME,
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": f"Nhu cầu ưu tiên: {priority}\n{prompt_instruction}"},
                                {
                                    "type": "image_url",
                                    "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}
                                }
                            ]
                        }
                    ],
                    temperature=0.1,  # Nhiệt độ thấp để AI bám sát ảnh thật
                    max_tokens=1500
                )
                
                raw_text = response.choices[0].message.content
                start_idx = raw_text.find("{")
                end_idx = raw_text.rfind("}") + 1
                data = json.loads(raw_text[start_idx:end_idx])
                
                st.subheader("📊 2. Bản Đồ 2D Trước & Sau Sắp Xếp (Chuẩn Kiến Trúc)")
                
                v_col1, v_col2 = st.columns(2)
                
                with v_col1:
                    fig_before = draw_2d_room(room_width, room_length, data.get("current_items", []), "MẶT BẰNG HIỆN TẠI", is_optimized=False)
                    st.pyplot(fig_before)
                    
                with v_col2:
                    fig_after = draw_2d_room(room_width, room_length, data.get("optimized_items", []), "MẶT BẰNG ĐỀ XUẤT TỐI ƯU", is_optimized=True)
                    st.pyplot(fig_after)
                
                st.markdown("---")
                out_col1, out_col2 = st.columns(2)
                
                with out_col1:
                    st.subheader("📋 Thứ Tự Di Dời Từng Bước")
                    for s in data.get("moving_steps", []):
                        st.info(f"👉 {s}")
                        
                    st.subheader("💡 Đánh Giá Công Thái Học")
                    st.write(data.get("ergonomic_advice", ""))
                    
                with out_col2:
                    st.subheader("⚠️ Vật Dụng Thiết Yếu Phòng Còn Thiếu")
                    for miss in data.get("missing_essentials", []):
                        st.warning(f"• {miss}")
                        
            except Exception as e:
                st.error(f"Lỗi: {e}")
                st.info("Hãy thử bấm phân tích lại lần nữa.")
    else:
        st.info("👈 Hãy tải ảnh phòng ngủ ở cột bên trái và bấm nút để xem kết quả!")