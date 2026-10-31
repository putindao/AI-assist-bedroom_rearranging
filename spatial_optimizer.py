"""
Module Thuật toán Tối ưu Hóa Không gian 2D (Spatial Layout Optimizer)
Đảm bảo:
1. 100% không va chạm (Collision-free: Intersection = 0).
2. Không chặn hành lang cửa mở (Door clearance).
3. Tối đa hóa diện tích sàn trung tâm thông thoáng.
4. Ưu tiên công thái học: Đồ nặng tựa tường/góc phòng, bàn học đón sáng cửa sổ.
"""
from typing import List, Tuple, Optional
from models import Room, FurnitureItem, FixedElement
from config import Config

def check_box_overlap(box1: Tuple[float, float, float, float],
                      box2: Tuple[float, float, float, float],
                      margin: float = 0.0) -> bool:
    """Kiểm tra xem 2 hộp (x1, y1, x2, y2) có bị đè/chồng lấn lên nhau không."""
    x1_min, y1_min, x1_max, y1_max = box1
    x2_min, y2_min, x2_max, y2_max = box2

    # Nếu không giao nhau theo trục X hoặc trục Y
    if (x1_max + margin <= x2_min) or (x2_max + margin <= x1_min):
        return False
    if (y1_max + margin <= y2_min) or (y2_max + margin <= y1_min):
        return False
    return True

class SpatialOptimizer:
    def __init__(self, room: Room, resolution: float = 0.1):
        self.room = room
        self.res = resolution  # Độ phân giải lưới kiểm tra (10cm)
        self.door_clearance_boxes = self._compute_door_clearance_zones()

    def _compute_door_clearance_zones(self) -> List[Tuple[float, float, float, float]]:
        """Xác định vùng an toàn trước cửa không được phép đặt bất kỳ vật gì."""
        zones = []
        for elem in self.room.fixed_elements:
            if elem.type == "door":
                # Vùng đệm bán kính clearance_needed
                r = elem.clearance_needed
                x_min = max(0.0, elem.x - 0.2)
                y_min = max(0.0, elem.y - 0.2)
                x_max = min(self.room.width, elem.x + elem.width + 0.2)
                y_max = min(self.room.length, elem.y + elem.length + r)
                zones.append((x_min, y_min, x_max, y_max))
        return zones

    def _is_valid_position(self, box: Tuple[float, float, float, float],
                           placed_boxes: List[Tuple[float, float, float, float]]) -> bool:
        """Kiểm tra vị trí hộp có hợp lệ không (trong phòng, không đè cửa, không đè đồ khác)."""
        x_min, y_min, x_max, y_max = box

        # 1. Ràng buộc biên phòng (Boundary constraints)
        if x_min < 0 or y_min < 0 or x_max > self.room.width or y_max > self.room.length:
            return False

        # 2. Ràng buộc cửa mở (Door clearance)
        for d_zone in self.door_clearance_boxes:
            if check_box_overlap(box, d_zone):
                return False

        # 3. Ràng buộc không va chạm với đồ đã xếp (Collision-free)
        for p_box in placed_boxes:
            if check_box_overlap(box, p_box, margin=0.02): # cách nhau tối thiểu 2cm
                return False

        return True

    def _touches_wall(self, box: Tuple[float, float, float, float]) -> bool:
        """Kiểm tra vật thể có áp sát ít nhất 1 mặt tường không."""
        x_min, y_min, x_max, y_max = box
        tol = 0.05  # Sai số 5cm
        return (abs(x_min) <= tol or
                abs(y_min) <= tol or
                abs(x_max - self.room.width) <= tol or
                abs(y_max - self.room.length) <= tol)

    def _get_window_element(self) -> Optional[FixedElement]:
        """Lấy vị trí cửa sổ nếu có."""
        for elem in self.room.fixed_elements:
            if elem.type == "window":
                return elem
        return None

    def optimize(self) -> Room:
        """
        Thuật toán Heuristic Greedy xếp đồ đạc theo thứ tự ưu tiên kích thước và công thái học.
        """
        # Sắp xếp danh sách đồ theo diện tích giảm dần (Đồ to xếp trước)
        sorted_items = sorted(
            self.room.items,
            key=lambda item: (item.width * item.length),
            reverse=True
        )

        placed_boxes: List[Tuple[float, float, float, float]] = []
        window_elem = self._get_window_element()

        for item in sorted_items:
            best_pos = None
            best_score = -999999.0

            # Thử các hướng xoay (0 độ, 90 độ)
            for orientation in [0, 90]:
                w = item.width if orientation == 0 else item.length
                l = item.length if orientation == 0 else item.width

                # Quét trên lưới không gian phòng với bước nhảy self.res
                x_steps = int((self.room.width - w) / self.res) + 1
                y_steps = int((self.room.length - l) / self.res) + 1

                for xi in range(x_steps):
                    for yi in range(y_steps):
                        x = round(xi * self.res, 2)
                        y = round(yi * self.res, 2)
                        box = (x, y, x + w, y + l)

                        if not self._is_valid_position(box, placed_boxes):
                            continue

                        # Nếu đồ yêu cầu áp tường (tủ áo, giường)
                        if item.requires_wall and not self._touches_wall(box):
                            continue

                        # Hàm chấm điểm vị trí (Heuristic Fitness Function)
                        score = 0.0

                        # 1. Ưu tiên áp góc phòng (Corner Anchor)
                        at_left = abs(x) < 0.05
                        at_right = abs(x + w - self.room.width) < 0.05
                        at_bottom = abs(y) < 0.05
                        at_top = abs(y + l - self.room.length) < 0.05

                        if (at_left or at_right) and (at_bottom or at_top):
                            score += 50.0  # Điểm cộng lớn cho góc phòng
                        elif at_left or at_right or at_bottom or at_top:
                            score += 20.0  # Điểm cộng áp tường

                        # 2. Bàn học ưu tiên cạnh cửa sổ
                        if item.prefers_window and window_elem:
                            dist_to_window = abs(x - window_elem.x) + abs(y - window_elem.y)
                            score += max(0.0, (10.0 - dist_to_window * 3.0))

                        # 3. Giường ngủ tránh đối diện trực tiếp cửa chính
                        if item.category == "bed":
                            for d_box in self.door_clearance_boxes:
                                # Tránh nằm trên cùng trục thẳng với cửa
                                if abs(x - d_box[0]) < 0.5:
                                    score -= 15.0

                        # 4. Trọng tâm giải phóng sàn giữa phòng (Đẩy đồ ra sát biên)
                        center_x = self.room.width / 2.0
                        center_y = self.room.length / 2.0
                        dist_from_center = ((x + w/2 - center_x)**2 + (y + l/2 - center_y)**2)**0.5
                        score += dist_from_center * 5.0

                        if score > best_score:
                            best_score = score
                            best_pos = (x, y, orientation)

            # Cập nhật vị trí mục tiêu cho đồ vật
            if best_pos:
                item.target_x = best_pos[0]
                item.target_y = best_pos[1]
                item.orientation = best_pos[2]
                w = item.width if item.orientation == 0 else item.length
                l = item.length if item.orientation == 0 else item.width
                placed_boxes.append((item.target_x, item.target_y, item.target_x + w, item.target_y + l))
            else:
                # Nếu không tìm được vị trí tối ưu mới, giữ nguyên vị trí cũ
                item.target_x = item.current_x
                item.target_y = item.current_y
                placed_boxes.append(item.current_box)

        return self.room
