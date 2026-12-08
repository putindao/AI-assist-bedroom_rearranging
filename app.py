"""
Module: app.py (Phụ trách: Thành viên D)
Chức năng: Giao diện Streamlit hoàn chỉnh với:
- Tải 1-4 ảnh đa góc chụp + gắn nhãn góc nhìn.
- Chỉnh sửa trực tiếp trên bản đồ 2D (Thêm hộp chữ nhật mới, Sửa/Xóa bằng st.data_editor).
- Sinh và hiển thị 3 Options bố cục bằng st.tabs + Bảng Metrics định lượng.
"""

import base64
import pandas as pd
import streamlit as st
from validator import clean_and_snap_items, evaluate_layout_rules
from visualizer import draw_2d_room, FURNITURE_COLORS
from vlm_engine import extract_room_from_images, optimize_option_with_loop

st.set_page_config(page_title="Smart Bedroom Assistant Final", page_icon="🏠", layout="wide")
st.title("🏠 Smart Bedroom Assistant – Bản Final")
st.caption("CSC10014 – Tư duy Tính toán | Multi-view VLM + Rule-based Loop + Interactive 2D")

def interactive_layout_editor(items_list, room_w, room_l, key_prefix):
    """
    Hàm dùng chung: Render bộ điều hướng (⬅️➡️⬆️⬇️ + 🔄 Xoay), bảng st.data_editor và form thêm đồ.
    Trả về: (danh_sach_moi, co_thay_doi_khong)
    """
    if not items_list:
        return items_list, False

    # 1. Cụm điều hướng trực quan
    st.markdown("**🕹️ Di chuyển nhanh & Xoay đồ vật trên bản đồ 2D:**")
    sel_idx = st.selectbox(
        "Chọn đồ vật muốn chỉnh:",
        range(len(items_list)),
        format_func=lambda i: f"{items_list[i]['name']} (x={items_list[i]['x']}m, y={items_list[i]['y']}m, {items_list[i]['w']}x{items_list[i]['h']}m)",
        key=f"{key_prefix}_sel"
    )
    step = 0.2
    b1, b2, b3, b4, b5 = st.columns(5)
    target = dict(items_list[sel_idx])
    moved = False

    if b1.button("⬅️ Trái", key=f"{key_prefix}_left", use_container_width=True):
        target["x"] = round(max(0.0, target["x"] - step), 2)
        target["placement"] = "floating"
        moved = True
    if b2.button("➡️ Phải", key=f"{key_prefix}_right", use_container_width=True):
        target["x"] = round(min(room_w - target["w"], target["x"] + step), 2)
        target["placement"] = "floating"
        moved = True
    if b3.button("⬆️ Lên", key=f"{key_prefix}_up", use_container_width=True):
        target["y"] = round(min(room_l - target["h"], target["y"] + step), 2)
        target["placement"] = "floating"
        moved = True
    if b4.button("⬇️ Xuống", key=f"{key_prefix}_down", use_container_width=True):
        target["y"] = round(max(0.0, target["y"] - step), 2)
        target["placement"] = "floating"
        moved = True
    if b5.button("🔄 Xoay", key=f"{key_prefix}_rot", use_container_width=True):
        target["w"], target["h"] = target["h"], target["w"]
        target["x"] = round(min(target["x"], max(0.0, room_w - target["w"])), 2)
        target["y"] = round(min(target["y"], max(0.0, room_l - target["h"])), 2)
        target["placement"] = "floating"
        moved = True

    if moved:
        new_list = list(items_list)
        new_list[sel_idx] = target
        return new_list, True

    # 2. Bảng st.data_editor sửa/xóa trực tiếp
    st.markdown("**Chỉnh sửa chi tiết bảng tọa độ** *(Sửa số hoặc xóa dòng)*:")
    df_items = pd.DataFrame(items_list)
    edited_df = st.data_editor(
        df_items,
        num_rows="dynamic",
        use_container_width=True,
        key=f"{key_prefix}_editor",
        column_config={
            "category": st.column_config.SelectboxColumn("Loại", options=list(FURNITURE_COLORS.keys())),
            "placement": st.column_config.SelectboxColumn("Vị trí", options=["left", "right", "back", "front", "floating"]),
            "x": st.column_config.NumberColumn("X (m)", min_value=0.0, max_value=room_w, step=0.1),
            "y": st.column_config.NumberColumn("Y (m)", min_value=0.0, max_value=room_l, step=0.1),
            "w": st.column_config.NumberColumn("Rộng w (m)", min_value=0.2, max_value=room_w, step=0.1),
            "h": st.column_config.NumberColumn("Dài h (m)", min_value=0.2, max_value=room_l, step=0.1),
        }
    )
    if st.button("🔄 Cập Nhật Bảng Lên Bản Đồ 2D", key=f"{key_prefix}_apply"):
        updated_list = edited_df.dropna(subset=["name"]).to_dict("records")
        return clean_and_snap_items(updated_list, room_w, room_l), True

    # 3. Form thêm nhanh hộp chữ nhật mới
    with st.expander("➕ Thêm nhanh đồ vật mới (Hình hộp chữ nhật)"):
        f_c1, f_c2 = st.columns(2)
        new_name = f_c1.text_input("Tên đồ vật", "Tab đầu giường", key=f"{key_prefix}_n_name")
        new_cat = f_c2.selectbox("Loại đồ", list(FURNITURE_COLORS.keys()), index=4, key=f"{key_prefix}_n_cat")
        new_w = f_c1.number_input("Chiều rộng w (m)", 0.2, 3.0, 0.5, 0.1, key=f"{key_prefix}_n_w")
        new_h = f_c2.number_input("Chiều dài h (m)", 0.2, 3.0, 0.5, 0.1, key=f"{key_prefix}_n_h")
        new_x = f_c1.number_input("Tọa độ X (m)", 0.0, room_w, 0.0, 0.1, key=f"{key_prefix}_n_x")
        new_y = f_c2.number_input("Tọa độ Y (m)", 0.0, room_l, 1.0, 0.1, key=f"{key_prefix}_n_y")
        new_place = st.selectbox("Neo tường?", ["floating", "left", "right", "back", "front"], key=f"{key_prefix}_n_place")

        if st.button("Thêm vào phòng", key=f"{key_prefix}_add_btn"):
            new_obj = {"name": new_name, "category": new_cat, "placement": new_place,
                       "x": new_x, "y": new_y, "w": new_w, "h": new_h}
            new_list = list(items_list) + [new_obj]
            return clean_and_snap_items(new_list, room_w, room_l), True

    return items_list, False

# Khởi tạo session_state để giữ dữ liệu khi người dùng chỉnh sửa trên 2D
if "current_items" not in st.session_state:
    st.session_state["current_items"] = []
if "missing_essentials" not in st.session_state:
    st.session_state["missing_essentials"] = []
if "options_results" not in st.session_state:
    st.session_state["options_results"] = []

# --- SIDEBAR: NHẬP ĐẦU VÀO ĐA GÓC ẢNH & KÍCH THƯỚC ---
with st.sidebar:
    st.header("📷 1. Đầu Vào Đa Góc Chụp")
    uploaded_files = st.file_uploader(
        "Tải lên 1–4 ảnh các góc khác nhau của phòng",
        type=["jpg", "jpeg", "png"],
        accept_multiple_files=True
    )

    angle_labels = []
    if uploaded_files:
        angle_choices = ["Góc cửa chính nhìn vào", "Góc đối diện nhìn ra cửa", "Góc cửa sổ", "Góc khác"]
        for idx, f in enumerate(uploaded_files):
            st.image(f, width=220)
            lbl = st.selectbox(f"Góc chụp Ảnh {idx+1}", angle_choices, key=f"angle_{idx}")
            angle_labels.append(lbl)

    st.markdown("---")
    st.header("📐 2. Kích Thước Phòng (m)")
    room_w = st.number_input("Chiều rộng (X)", 2.0, 10.0, 3.5, 0.5)
    room_l = st.number_input("Chiều dài (Y)", 2.0, 10.0, 5.0, 0.5)

    if uploaded_files and st.button("🔍 Bước 1: Quét Ảnh & Dựng Hiện Trạng 2D", type="primary", use_container_width=True):
        with st.spinner("VLM đang hợp nhất không gian từ các góc ảnh..."):
            try:
                imgs_payload = [
                    {"b64": base64.b64encode(f.getvalue()).decode("utf-8"), "label": lbl}
                    for f, lbl in zip(uploaded_files, angle_labels)
                ]
                res = extract_room_from_images(imgs_payload, room_w, room_l)
                st.session_state["current_items"] = res["current_items"]
                st.session_state["missing_essentials"] = res["missing_essentials"]
                st.session_state["options_results"] = []  # Reset kết quả cũ
                st.success(f"Đã nhận diện {len(res['current_items'])} đối tượng trong phòng!")
            except Exception as e:
                st.error(f"Lỗi trích xuất: {e}")

# --- MÀN HÌNH CHÍNH ---
if not st.session_state["current_items"]:
    st.info("👈 Hãy tải 1–4 ảnh chụp các góc phòng ở thanh bên trái và bấm **Quét Ảnh & Dựng Hiện Trạng 2D**.")
else:
    st.subheader("🛠️ Bước 2: Kiểm Tra & Chỉnh Sửa Bản Đồ Hiện Trạng 2D")
    col_map_now, col_edit = st.columns([1, 1.2])

    with col_edit:
        new_cur, cur_changed = interactive_layout_editor(st.session_state["current_items"], room_w, room_l, "before")
        if cur_changed:
            st.session_state["current_items"] = new_cur
            st.rerun()


    with col_map_now:
        _, err_now, met_now = evaluate_layout_rules(st.session_state["current_items"], room_w, room_l)
        fig_now = draw_2d_room(room_w, room_l, st.session_state["current_items"], "MẶT BẰNG HIỆN TẠI",
                               f"Overlap: {met_now['overlap_ratio_percent']}% | Lối đi: {met_now['walkway_ratio_percent']}%")
        st.pyplot(fig_now)

    # --- BƯỚC 3: SINH 3 OPTIONS VỚI VÒNG LẶP SELF-CORRECTION ---
    st.markdown("---")
    if st.button("✨ Bước 3: Tối Ưu Bố Cục (Sinh 3 Options & Chạy Loop Kiểm Duyệt)", type="primary", use_container_width=True):
        goals = [
            ("Option 1: Tối đa sàn trống", "Đưa toàn bộ đồ lớn áp sát góc tường để giải phóng không gian sinh hoạt giữa phòng."),
            ("Option 2: Ưu tiên học tập đón sáng", "Đặt bàn làm việc và ghế cạnh hoặc gần cửa sổ nhất để lấy sáng tự nhiên."),
            ("Option 3: Không gian nghỉ ngơi yên tĩnh", "Đặt giường ở góc khuất xa cửa chính nhất, tránh gió lùa trực diện.")
        ]
        results = []
        with st.spinner("Đang chạy vòng lặp AI Self-Correction cho cả 3 Options..."):
            for g_name, g_desc in goals:
                res = optimize_option_with_loop(st.session_state["current_items"], room_w, room_l, g_name, g_desc)
                results.append(res)
        st.session_state["options_results"] = results

    # --- HIỂN THỊ KẾT QUẢ 3 OPTIONS ---
    if st.session_state["options_results"]:
        st.subheader("📊 Kết Quả Đề Xuất (Chọn 1 trong 3 Options)")
        tabs = st.tabs([r["goal"] for r in st.session_state["options_results"]])

        for opt_idx, (tab, opt) in enumerate(zip(tabs, st.session_state["options_results"])):
            with tab:
                m = opt["metrics"]
                # Trạng thái kiểm duyệt Loop
                if opt["is_valid"]:
                    st.success(f"✅ Đạt 100% Luật Không Gian (Sau {opt['attempts']} vòng lặp kiểm duyệt)")
                else:
                    st.warning(f"⚠️ Phòng khá chật, đã tối ưu qua {opt['attempts']} vòng lặp. Lưu ý còn lại: {'; '.join(opt['errors'])}")

                # Bảng chỉ số Metrics phi thị giác
                mc1, mc2, mc3, mc4 = st.columns(4)
                mc1.metric("Tỷ lệ Chồng lấn (Overlap)", f"{m['overlap_ratio_percent']}%", delta="Mục tiêu: 0%")
                mc2.metric("Vi phạm Vùng cửa", f"{m['door_violation_m2']} m²", delta="Mục tiêu: 0 m²")
                mc3.metric("Tỷ lệ Lối đi", f"{m['walkway_ratio_percent']}%",
                           delta=f"{m['walkway_width_m']}m (Min {m['min_required_walkway_m']}m)")
                mc4.metric("Sàn trống / Lấp đầy", f"{m['free_floor_percent']}%", delta=f"Đồ chiếm {m['occupancy_percent']}%")

                # So sánh 2D Trước & Sau
                c_b, c_a = st.columns(2)
                with c_b:
                    st.pyplot(draw_2d_room(room_w, room_l, st.session_state["current_items"], "TRƯỚC KHI SẮP XẾP"))
                with c_a:
                    st.pyplot(draw_2d_room(room_w, room_l, opt["optimized_items"], f"SAU KHI SẮP XẾP ({opt['goal']})"))

                # Cho phép người dùng chỉnh sửa trực tiếp trên chính Option đầu ra này!
                with st.expander(f"🛠️ Tinh chỉnh thủ công {opt['goal']} trên bản đồ 2D", expanded=False):
                    new_opt_items, opt_changed = interactive_layout_editor(
                        opt["optimized_items"], room_w, room_l, f"opt_{opt_idx}"
                    )
                    if opt_changed:
                        is_valid, errors, metrics = evaluate_layout_rules(new_opt_items, room_w, room_l)
                        st.session_state["options_results"][opt_idx]["optimized_items"] = new_opt_items
                        st.session_state["options_results"][opt_idx]["is_valid"] = is_valid
                        st.session_state["options_results"][opt_idx]["errors"] = errors
                        st.session_state["options_results"][opt_idx]["metrics"] = metrics
                        st.rerun()

                # Các bước di dời & Đồ còn thiếu
                c_step, c_miss = st.columns(2)
                with c_step:
                    st.markdown("**📋 Thứ tự di dời từng bước:**")
                    for s in opt["moving_steps"]:
                        st.info(f"👉 {s}")
                    st.markdown(f"**💡 Đánh giá:** {opt['ergonomic_advice']}")
                with c_miss:
                    st.markdown("**⚠️ Vật dụng thiết yếu phòng còn thiếu:**")
                    for miss in st.session_state["missing_essentials"]:
                        st.warning(f"• {miss}")