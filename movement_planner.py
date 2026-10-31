"""
Module Lập Kế Hoạch Di Dời Tuần Tự (Movement Sequence Planner)
Sử dụng Đồ thị Phụ thuộc Không gian (Spatial Dependency Graph) và Sắp xếp Tô-pô (Topological Sort)
để tạo ra lộ trình dọn phòng từng bước, giải quyết tình trạng kẹt đường/kẹt vị trí.
"""
from typing import List, Tuple, Dict, Set
from models import Room, FurnitureItem, MoveStep
from spatial_optimizer import check_box_overlap

class MovementPlanner:
    def __init__(self, room: Room):
        self.room = room

    def generate_plan(self) -> List[MoveStep]:
        """Sinh danh sách các bước di dời từ vị trí hiện tại đến vị trí mục tiêu."""
        steps: List[MoveStep] = []
        
        # Danh sách các đồ cần di chuyển (vị trí hiện tại khác vị trí đích)
        items_to_move: Dict[str, FurnitureItem] = {}
        for item in self.room.items:
            dist = ((item.current_x - item.target_x)**2 + (item.current_y - item.target_y)**2)**0.5
            if dist > 0.05:  # Di chuyển hơn 5cm
                items_to_move[item.id] = item

        if not items_to_move:
            return steps

        # Trạng thái vị trí thực tế đang có trên sàn lúc này: item_id -> current_box
        current_occupied: Dict[str, Tuple[float, float, float, float]] = {
            item.id: item.current_box for item in self.room.items
        }

        step_counter = 1
        max_iterations = 50  # Tránh lặp vô tận

        while items_to_move and max_iterations > 0:
            max_iterations -= 1
            moved_in_this_round = False

            # Tìm xem có món đồ nào có đích đến (target_box) ĐANG TRỐNG không
            for item_id, item in list(items_to_move.items()):
                t_box = item.target_box
                if not t_box:
                    continue

                # Kiểm tra xem có món nào khác đang chiếm vị trí t_box không
                conflict_item_id = None
                for other_id, occ_box in current_occupied.items():
                    if other_id != item_id and check_box_overlap(t_box, occ_box, margin=0.01):
                        conflict_item_id = other_id
                        break

                # Nếu đích đến hoàn toàn trống, ta có thể di chuyển trực tiếp món này!
                if conflict_item_id is None:
                    instr = (f"Bước {step_counter}: Di chuyển [{item.name}] từ ({item.current_x:.1f}m, {item.current_y:.1f}m) "
                             f"vào vị trí mới ({item.target_x:.1f}m, {item.target_y:.1f}m).")
                    step = MoveStep(
                        step_number=step_counter,
                        item_id=item.id,
                        item_name=item.name,
                        action_type="MOVE",
                        from_pos=(item.current_x, item.current_y),
                        to_pos=(item.target_x, item.target_y),
                        instruction=instr
                    )
                    steps.append(step)
                    step_counter += 1

                    # Cập nhật vị trí thực tế của món này sang target
                    current_occupied[item.id] = t_box
                    del items_to_move[item.id]
                    moved_in_this_round = True
                    break

            # Nếu trong vòng lặp không có món nào đi thẳng được -> Xảy ra Deadlock / Chu trình phụ thuộc
            # Giải pháp: Chọn 1 món nhỏ nhất dời tạm ra khoảng sàn trống tạm thời
            if not moved_in_this_round and items_to_move:
                # Chọn món có diện tích nhỏ nhất
                deadlock_item_id = min(
                    items_to_move.keys(),
                    key=lambda k: items_to_move[k].width * items_to_move[k].length
                )
                dl_item = items_to_move[deadlock_item_id]

                # Tìm vị trí trống tạm thời giữa phòng
                temp_x = round(self.room.width / 2.0 - dl_item.width / 2.0, 2)
                temp_y = round(self.room.length / 2.0 - dl_item.length / 2.0, 2)
                temp_box = (temp_x, temp_y, temp_x + dl_item.width, temp_y + dl_item.length)

                instr = (f"Bước {step_counter} (Tạm thời): Tạm dời [{dl_item.name}] ra khoảng sàn trống giữa phòng "
                         f"để giải phóng vị trí cho các đồ vật khác.")
                step = MoveStep(
                    step_number=step_counter,
                    item_id=dl_item.id,
                    item_name=dl_item.name,
                    action_type="TEMP_MOVE",
                    from_pos=(dl_item.current_x, dl_item.current_y),
                    to_pos=(temp_x, temp_y),
                    instruction=instr
                )
                steps.append(step)
                step_counter += 1

                # Cập nhật tạm thời
                current_occupied[dl_item.id] = temp_box

        return steps
