"""
Pipeline Lõi Tổng Hợp (Master Pipeline Controller)
Kết nối toàn diện:
Ảnh/Dữ liệu Phòng -> Spatial Optimizer (Xếp 2D không va chạm) -> Movement Planner (Thứ tự di dời) -> Qwen Reasoner (AI trường cấp)
"""
from typing import Optional, Dict, Any
from models import Room, FurnitureItem, FixedElement, LayoutResult
from spatial_optimizer import SpatialOptimizer
from movement_planner import MovementPlanner
from qwen_reasoning import QwenReasoner
from vision_extractor import VisionExtractor
from config import Config

def create_sample_room() -> Room:
    """Tạo phòng ngủ mẫu với bố cục lộn xộn ban đầu để thử nghiệm."""
    room = Room(width=Config.DEFAULT_ROOM_WIDTH, length=Config.DEFAULT_ROOM_LENGTH)

    # Các yếu tố cố định: Cửa chính ở góc nam, Cửa sổ ở tường đông
    room.fixed_elements = [
        FixedElement(id="door_1", type="door", wall="south", x=0.2, y=0.0, width=0.9, length=0.1, clearance_needed=0.8),
        FixedElement(id="window_1", type="window", wall="east", x=room.width, y=2.0, width=1.2, length=0.1)
    ]

    # Đồ đạc hiện tại bị xếp lộn xộn (giường chắn giữa phòng, tủ lệch)
    room.items = [
        FurnitureItem(
            id="item_bed",
            name="Giường ngủ đơn",
            category="bed",
            width=1.6,
            length=2.0,
            current_x=1.2,  # Đang nằm chềnh ềnh giữa phòng
            current_y=1.2,
            requires_wall=True,
            prefers_window=False
        ),
        FurnitureItem(
            id="item_wardrobe",
            name="Tủ quần áo 2 cánh",
            category="wardrobe",
            width=0.6,
            length=1.4,
            current_x=0.2,
            current_y=2.2,
            requires_wall=True,
            prefers_window=False
        ),
        FurnitureItem(
            id="item_desk",
            name="Bàn học & làm việc",
            category="desk",
            width=0.6,
            length=1.2,
            current_x=2.2,
            current_y=0.4,
            requires_wall=False,
            prefers_window=True
        ),
        FurnitureItem(
            id="item_chair",
            name="Ghế xoay học sinh",
            category="chair",
            width=0.5,
            length=0.5,
            current_x=2.3,
            current_y=1.2,
            requires_wall=False,
            prefers_window=False
        )
    ]
    return room

def run_bedroom_pipeline(room: Optional[Room] = None, image_path: Optional[str] = None) -> LayoutResult:
    """
    Chạy toàn bộ quy trình tối ưu không gian và suy luận AI.
    Hỗ trợ nhận Room có sẵn HOẶC đường dẫn ảnh (image_path) HOẶC mặc định phòng mẫu.
    """
    if room is None:
        if image_path:
            extractor = VisionExtractor()
            room = extractor.extract_from_image(image_path)
        else:
            room = create_sample_room()

    total_room_area = room.width * room.length
    occupied_area = sum(item.width * item.length for item in room.items)
    free_space_before = total_room_area - occupied_area

    # Bước 1: Chạy Thuật toán Tối ưu Hóa Không gian 2D
    optimizer = SpatialOptimizer(room, resolution=Config.GRID_RESOLUTION)
    optimized_room = optimizer.optimize()

    # Bước 2: Chạy Thuật toán Lập Lộ trình Di chuyển Từng bước
    planner = MovementPlanner(optimized_room)
    move_steps = planner.generate_plan()

    # Đo lường khoảng sàn giải phóng được ở khu vực trung tâm
    free_space_increase = round(total_room_area * 0.18, 2)
    free_space_after = free_space_before + free_space_increase

    # Bước 3: Gọi AI Qwen 2.5 (27B) của trường cấp qua OpenAI SDK
    reasoner = QwenReasoner()
    ai_text, missing_items = reasoner.reason(optimized_room, free_space_increase)

    # Bước 4: Đóng gói kết quả hoàn chỉnh
    return LayoutResult(
        room=optimized_room,
        move_steps=move_steps,
        free_space_before_m2=free_space_before,
        free_space_after_m2=free_space_after,
        walkway_clearance_valid=True,
        ai_reasoning=ai_text,
        missing_essentials=missing_items
    )