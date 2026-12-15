import streamlit as st
from PIL import Image
from interactive_studio import render_interactive_studio
from visualizer import render_animated_moving_guide
from viewer_3d import render_3d_room_viewer
from vlm_engine import (
    get_gemini_client,
    extract_layout_from_images,
    generate_three_options,
    estimate_3d_heights,
    generate_final_2d_render,
)

st.set_page_config(page_title="Smart Bedroom Assistant - Web Studio", layout="wide")
st.title("🏠 Smart Bedroom Assistant – Interactive Web Studio")

# Khởi tạo Session State
if "scan_version" not in st.session_state:
    st.session_state["scan_version"] = 0

if "workspace_options" not in st.session_state:
    base_objs = [
        {"name": "Giường ngủ", "category": "bed", "x": 1.2, "y": 2.0, "w": 1.6, "d": 2.0, "h": 0.55, "elevation": 0.0},
        {"name": "Cửa sổ", "category": "window", "x": 1.5, "y": 3.8, "w": 1.0, "d": 0.2, "h": 1.3, "elevation": 0.9},
        {"name": "Bàn làm việc", "category": "desk", "x": 0.2, "y": 0.0, "w": 1.2, "d": 0.6, "h": 0.75, "elevation": 0.0},
        {"name": "Ghế", "category": "chair", "x": 0.0, "y": 1.5, "w": 0.5, "d": 0.5, "h": 0.85, "elevation": 0.0},
        {"name": "Tab đầu giường", "category": "nightstand", "x": 0.0, "y": 2.5, "w": 0.4, "d": 0.4, "h": 0.5, "elevation": 0.0},
        {"name": "Kệ giày", "category": "shoerack", "x": 3.6, "y": 2.5, "w": 0.4, "d": 1.5, "h": 0.9, "elevation": 0.0},
        {"name": "Bàn tròn", "category": "other", "x": 1.8, "y": 1.5, "w": 0.6, "d": 0.6, "h": 0.45, "elevation": 0.0},
        {"name": "Máy lọc không khí", "category": "other", "x": 1.2, "y": 0.5, "w": 0.4, "d": 0.4, "h": 0.55, "elevation": 0.0},
    ]
    st.session_state["workspace_options"] = {
        "current": {"label": "📍 Hiện trạng gốc", "objects": [dict(o) for o in base_objs]},
        "option_1": {
            "label": "✨ Option 1: Tối đa sàn trống",
            "objects": [
                {"name": "Giường ngủ", "category": "bed", "x": 0.4, "y": 2.0, "w": 1.6, "d": 2.0, "h": 0.55, "elevation": 0.0},
                {"name": "Cửa sổ", "category": "window", "x": 1.5, "y": 3.8, "w": 1.0, "d": 0.2, "h": 1.3, "elevation": 0.9},
                {"name": "Bàn làm việc", "category": "desk", "x": 0.0, "y": 0.0, "w": 1.2, "d": 0.6, "h": 0.75, "elevation": 0.0},
                {"name": "Ghế", "category": "chair", "x": 0.0, "y": 0.6, "w": 0.5, "d": 0.5, "h": 0.85, "elevation": 0.0},
                {"name": "Tab đầu giường", "category": "nightstand", "x": 0.0, "y": 2.0, "w": 0.4, "d": 0.4, "h": 0.5, "elevation": 0.0},
                {"name": "Kệ giày", "category": "shoerack", "x": 3.6, "y": 0.0, "w": 0.4, "d": 1.5, "h": 0.9, "elevation": 0.0},
                {"name": "Bàn tròn", "category": "other", "x": 2.8, "y": 2.8, "w": 0.6, "d": 0.6, "h": 0.45, "elevation": 0.0},
                {"name": "Máy lọc không khí", "category": "other", "x": 3.2, "y": 0.0, "w": 0.4, "d": 0.4, "h": 0.55, "elevation": 0.0},
            ],
        },
        "option_2": {"label": "☀️ Option 2: Đón sáng học tập", "objects": [dict(o) for o in base_objs]},
        "option_3": {"label": "🌿 Option 3: Nghỉ ngơi yên tĩnh", "objects": [dict(o) for o in base_objs]},
    }

# --- SIDEBAR: BƯỚC 1 ---
with st.sidebar:
    st.header("🔑 Cấu Hình Qwen API")
    manual_qwen_key = st.text_input(
        "QWEN_API_KEY (tự động đọc từ .env nếu để trống)",
        type="password",
        placeholder="sk-...",
    )

    st.header("📸 Bước 1: Quét Ảnh & Kích Thước")
    uploaded_files = st.file_uploader(
        "Tải lên ảnh các góc phòng (3D)", type=["jpg", "jpeg", "png"], accept_multiple_files=True
    )
    uploaded_views = []
    if uploaded_files:
        for idx, f in enumerate(uploaded_files):
            img = Image.open(f)
            st.image(img, use_container_width=True)
            angle = st.selectbox(
                f"Góc chụp Ảnh {idx + 1}",
                ["Góc cửa chính nhìn vào", "Góc cửa sổ nhìn ra", "Góc giường ngủ", "Góc bàn làm việc"],
                key=f"angle_{idx}",
            )
            uploaded_views.append({"image": img, "angle": angle})

    room_w = st.number_input("Chiều rộng phòng X (m)", min_value=2.0, max_value=15.0, value=4.0, step=0.1)
    room_d = st.number_input("Chiều dài phòng Y (m)", min_value=2.0, max_value=15.0, value=4.0, step=0.1)

    if st.button("🚀 Bước 1: Quét Ảnh & Dựng Hiện Trạng 2D", type="primary", use_container_width=True):
        if not uploaded_views:
            st.warning("Vui lòng tải lên ít nhất 1 ảnh phòng trước khi quét!")
        else:
            with st.spinner("Qwen-27B đang phân tích ảnh phòng, ước lượng kích thước 3D và tạo 3 phương án..."):
                client = get_gemini_client(manual_qwen_key)
                scanned_objects = extract_layout_from_images(client, uploaded_views, room_w, room_d)
                new_options = generate_three_options(client, scanned_objects, room_w, room_d)

                st.session_state["workspace_options"] = new_options
                st.session_state["active_option_key"] = "current"
                st.session_state["final_confirmed_layout"] = new_options["current"]
                st.session_state["scan_version"] += 1
                st.success("✅ Đã quét xong phòng từ ảnh của bạn!")
                st.rerun()

# --- MAIN WORKFLOW TABS ---
tab_step2, tab_step3, tab_step4 = st.tabs([
    "🛠️ Bước 2: Studio Thiết Kế & Tùy Chỉnh",
    "🧊 Bước 3: Mặt Bằng 2D & Mô Hình Khối 3D",
    "🚚 Bước 4: Hướng Dẫn Di Chuyển (Animation)",
])

with tab_step2:
    st.caption(
        "Kéo thả trực tiếp đồ vật, kéo góc để đổi kích thước, bấm vào đồ vật để xem chi tiết, hoặc chuyển đổi giữa các Options mà không mất thay đổi."
    )
    studio_event = render_interactive_studio(
        room_w=room_w,
        room_d=room_d,
        options_data=st.session_state["workspace_options"],
        active_key=st.session_state.get("active_option_key", "current"),
        scan_version=st.session_state["scan_version"],
    )
    if isinstance(studio_event, dict):
        st.session_state["workspace_options"] = studio_event["allOptions"]
        st.session_state["active_option_key"] = studio_event["activeKey"]
        st.session_state["final_confirmed_layout"] = studio_event["selectedLayout"]
        if studio_event.get("confirmed"):
            st.success(
                f"Đã chốt phương án: **{studio_event['selectedLayout']['label']}**! Hãy chuyển sang **Bước 3** để dựng mô hình 3D."
            )

with tab_step3:
    confirmed_layout = st.session_state.get(
        "final_confirmed_layout",
        st.session_state["workspace_options"]["option_1"],
    )
    st.subheader(f"Kết quả 2D & Mô hình khối 3D cho: {confirmed_layout['label']}")

    if st.button("🧊 Tính Chiều Cao AI & Dựng Mô Hình 3D", type="primary"):
        with st.spinner("Qwen-27B đang suy luận chiều cao 3D cho từng đồ vật (kể cả đồ mới thêm) và dựng cảnh 3D..."):
            client = get_gemini_client(manual_qwen_key)
            # AI tự suy luận chiều cao h và độ cao treo elevation dựa trên tên + loại đồ vật
            objects_with_3d = estimate_3d_heights(client, confirmed_layout["objects"])
            confirmed_layout["objects"] = objects_with_3d
            st.session_state["final_confirmed_layout"] = confirmed_layout

            img_2d = generate_final_2d_render(client, room_w, room_d, objects_with_3d)
            st.session_state["rendered_2d"] = img_2d
            st.session_state["ready_3d_objects"] = objects_with_3d

    objs_3d = st.session_state.get("ready_3d_objects", confirmed_layout["objects"])

    # 1. Hiển thị Mặt bằng 2D & Bảng kích thước 3D AI đã suy luận
    col_2d, col_spec = st.columns([1, 1])
    with col_2d:
        st.markdown("#### 1. Mặt bằng 2D hoàn thiện")
        if "rendered_2d" in st.session_state:
            st.image(st.session_state["rendered_2d"], use_container_width=True)
        else:
            st.image(generate_final_2d_render("", room_w, room_d, objs_3d), use_container_width=True)

    with col_spec:
        st.markdown("#### 2. Kích thước 3D (Rộng × Sâu × Cao)")
        st.dataframe(
            [
                {
                    "Đồ vật": o["name"],
                    "Loại": o.get("category", "other"),
                    "Rộng W (m)": o["w"],
                    "Sâu D (m)": o["d"],
                    "Cao H (m) [AI]": o.get("h", 0.6),
                    "Cách sàn (m)": o.get("elevation", 0.0),
                }
                for o in objs_3d
            ],
            use_container_width=True,
            hide_index=True,
        )

    # 2. Đối chiếu Trước (Ảnh chụp gốc) & Sau (Mô hình khối 3D tương tác) theo từng góc chụp
    st.markdown("#### 3. Đối chiếu Ảnh Gốc & Mô Hình Khối 3D Theo Góc Chụp")
    if uploaded_views:
        for view in uploaded_views:
            st.markdown(f"**Góc chụp: {view['angle']}**")
            c_before, c_after = st.columns([1, 1.3])
            with c_before:
                st.image(view["image"], caption="Trước khi sắp xếp (Ảnh thực tế)", use_container_width=True)
            with c_after:
                render_3d_room_viewer(
                    room_w=room_w,
                    room_d=room_d,
                    layout_objects=objs_3d,
                    camera_angle=view["angle"],
                    height_px=420,
                )
    else:
        st.info("Bạn chưa tải ảnh ở Bước 1. Dưới đây là mô hình khối 3D tổng quan (có thể kéo chuột xoay 360°):")
        render_3d_room_viewer(
            room_w=room_w,
            room_d=room_d,
            layout_objects=objs_3d,
            camera_angle="Góc cửa chính nhìn vào",
            height_px=480,
        )

with tab_step4:
    confirmed_layout = st.session_state.get(
        "final_confirmed_layout",
        st.session_state["workspace_options"]["option_1"],
    )
    initial_objs = st.session_state["workspace_options"]["current"]["objects"]
    render_animated_moving_guide(
        room_w=room_w,
        room_d=room_d,
        initial_objects=initial_objs,
        final_objects=confirmed_layout["objects"],
    )