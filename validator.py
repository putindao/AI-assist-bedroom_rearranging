"""
Module: validator.py (Phụ trách: Thành viên B)
Chức năng:
1. Chuẩn hóa tọa độ đồ vật (Wall-Snapping cho đồ áp tường, giữ nguyên đồ floating).
2. Kiểm tra 4 Luật cứng theo TỶ LỆ KÍCH THƯỚC PHÒNG (không dùng số cứng nhắc).
3. Tính toán bộ chỉ số định lượng (Non-visual Metrics).
"""

def clean_and_snap_items(items, room_w, room_l):
    """Chuẩn hóa tọa độ: hút sát tường nếu có nhãn áp tường, giữ nguyên nếu floating."""
    cleaned = []
    for it in items:
        cat = str(it.get("category", "other")).lower().strip()
        w = max(0.2, min(float(it.get("w", 0.8)), room_w * 0.9))
        h = max(0.2, min(float(it.get("h", 0.8)), room_l * 0.9))
        x = float(it.get("x", 0.0))
        y = float(it.get("y", 0.0))
        name = str(it.get("name", cat))
        placement = str(it.get("placement", "auto")).lower().strip()

        if placement == "left":
            x = 0.0
        elif placement == "right":
            x = room_w - w
        elif placement == "back":
            y = room_l - h
        elif placement == "front":
            y = 0.0
        elif placement == "floating":
            pass  # Giữ nguyên giữa phòng
        else:
            if x < 0.25: x = 0.0
            elif (room_w - (x + w)) < 0.25: x = room_w - w
            if y < 0.25: y = 0.0
            elif (room_l - (y + h)) < 0.25: y = room_l - h

        x = max(0.0, min(x, room_w - w))
        y = max(0.0, min(y, room_l - h))

        cleaned.append({
            "name": name,
            "category": cat,
            "placement": placement,
            "x": round(x, 2),
            "y": round(y, 2),
            "w": round(w, 2),
            "h": round(h, 2),
        })
    return cleaned


def get_intersection_area(box1, box2):
    """Tính diện tích giao nhau (m²) giữa 2 hộp chữ nhật."""
    x_overlap = max(0.0, min(box1["x"] + box1["w"], box2["x"] + box2["w"]) - max(box1["x"], box2["x"]))
    y_overlap = max(0.0, min(box1["y"] + box1["h"], box2["y"] + box2["h"]) - max(box1["y"], box2["y"]))
    return round(x_overlap * y_overlap, 3)


def evaluate_layout_rules(items, room_w, room_l):
    """
    Kiểm duyệt bố cục theo TỶ LỆ PHÒNG.
    Trả về: (is_valid: bool, errors: list[str], metrics: dict)
    """
    errors = []
    room_area = room_w * room_l
    furniture = [it for it in items if it.get("category") not in ["door", "window"]]
    doors = [it for it in items if it.get("category") == "door"]

    # LUẬT 1: Nằm trọn trong 4 bức tường
    for it in furniture:
        if (it["x"] < -0.02 or it["y"] < -0.02 or
                (it["x"] + it["w"]) > room_w + 0.02 or
                (it["y"] + it["h"]) > room_l + 0.02):
            errors.append(f"'{it['name']}' bị tràn ra ngoài phạm vi phòng ({room_w}m x {room_l}m).")

    # LUẬT 2: Chồng lấn giữa các đồ vật (Overlap == 0%)
    total_overlap_area = 0.0
    total_furniture_area = sum(it["w"] * it["h"] for it in furniture)
    denom_area = total_furniture_area if total_furniture_area > 0 else 1.0

    for i in range(len(furniture)):
        for j in range(i + 1, len(furniture)):
            area = get_intersection_area(furniture[i], furniture[j])
            if area > 0.02:
                total_overlap_area += area
                errors.append(
                    f"'{furniture[i]['name']}' đang đè lên '{furniture[j]['name']}' ({area:.2f} m²)."
                )
    overlap_ratio = round((total_overlap_area / denom_area) * 100, 1)

    # LUẬT 3: Vùng đệm mở cửa theo tỷ lệ cánh cửa & chiều dài phòng
    door_violation_area = 0.0
    for d in doors:
        swing_depth = min(d["w"], round(0.25 * room_l, 2))
        door_zone = {
            "x": max(0.0, d["x"] - 0.05),
            "y": max(0.0, d["y"]),
            "w": d["w"] + 0.1,
            "h": d["h"] + swing_depth
        }
        for it in furniture:
            v_area = get_intersection_area(door_zone, it)
            if v_area > 0.02:
                door_violation_area += v_area
                errors.append(f"'{it['name']}' đang chắn vùng mở cửa chính ({v_area:.2f} m²).")

    # LUẬT 4: Tỷ lệ độ rộng lối đi tối thiểu >= max(0.45m, 20% chiều rộng phòng)
    min_dim = min(room_w, room_l)
    min_required_walkway = max(0.45, round(0.20 * min_dim, 2))

    max_free_corridor_w = 0.0
    steps_y = max(2, int(room_l / 0.2))
    for sy in range(1, steps_y):
        y_line = sy * 0.2
        occupied_x = [
            (it["x"], it["x"] + it["w"])
            for it in furniture
            if it["y"] <= y_line <= (it["y"] + it["h"])
        ]
        occupied_x.sort()
        curr_x, row_gap = 0.0, 0.0
        for ox_start, ox_end in occupied_x:
            if ox_start > curr_x:
                row_gap = max(row_gap, ox_start - curr_x)
            curr_x = max(curr_x, ox_end)
        row_gap = max(row_gap, room_w - curr_x)
        max_free_corridor_w = max(max_free_corridor_w, row_gap)

    walkway_ratio = round((max_free_corridor_w / room_w) * 100, 1)
    if max_free_corridor_w < min_required_walkway:
        errors.append(
            f"Lối đi chỉ đạt {max_free_corridor_w:.2f}m ({walkway_ratio}% chiều rộng phòng), "
            f"yêu cầu tối thiểu {min_required_walkway:.2f}m (>= 20% chiều rộng)."
        )

    # Tỷ lệ lấp đầy & Sàn trống
    net_occupied = max(0.0, total_furniture_area - total_overlap_area)
    occupancy_percent = round((net_occupied / room_area) * 100, 1)
    free_floor_percent = round(max(0.0, 100.0 - occupancy_percent), 1)

    metrics = {
        "overlap_ratio_percent": overlap_ratio,
        "door_violation_m2": round(door_violation_area, 2),
        "walkway_width_m": round(max_free_corridor_w, 2),
        "walkway_ratio_percent": walkway_ratio,
        "min_required_walkway_m": min_required_walkway,
        "occupancy_percent": occupancy_percent,
        "free_floor_percent": free_floor_percent
    }
    return (len(errors) == 0), errors, metrics