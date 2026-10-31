from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Dict, Any

@dataclass
class FixedElement:
    id: str
    type: str  # "door", "window", "socket"
    wall: str  # "north", "south", "east", "west"
    x: float
    y: float
    width: float = 0.9
    length: float = 0.1
    clearance_needed: float = 0.8  # Khoảng trống không được chắn

@dataclass
class FurnitureItem:
    id: str
    name: str
    category: str  # "bed", "desk", "wardrobe", "chair", "bookshelf", "trashbin"
    width: float   # mét (theo trục x khi orientation = 0)
    length: float  # mét (theo trục y khi orientation = 0)
    current_x: float
    current_y: float
    target_x: Optional[float] = None
    target_y: Optional[float] = None
    orientation: int = 0  # 0: ngang, 90: dọc
    is_movable: bool = True
    requires_wall: bool = True    # Cần tựa lưng vào tường (tủ áo, đầu giường)
    prefers_window: bool = False  # Ưu tiên gần cửa sổ (bàn học)

    @property
    def current_box(self) -> Tuple[float, float, float, float]:
        """Trả về (x_min, y_min, x_max, y_max) hiện tại"""
        w = self.width if self.orientation % 180 == 0 else self.length
        l = self.length if self.orientation % 180 == 0 else self.width
        return (self.current_x, self.current_y, self.current_x + w, self.current_y + l)

    @property
    def target_box(self) -> Optional[Tuple[float, float, float, float]]:
        """Trả về (x_min, y_min, x_max, y_max) mục tiêu sau khi xếp"""
        if self.target_x is None or self.target_y is None:
            return None
        w = self.width if self.orientation % 180 == 0 else self.length
        l = self.length if self.orientation % 180 == 0 else self.width
        return (self.target_x, self.target_y, self.target_x + w, self.target_y + l)

@dataclass
class MoveStep:
    step_number: int
    item_id: str
    item_name: str
    action_type: str  # "MOVE", "TEMP_MOVE", "ROTATE"
    from_pos: Tuple[float, float]
    to_pos: Tuple[float, float]
    instruction: str

@dataclass
class Room:
    width: float   # Chiều rộng (X: 0 -> width)
    length: float  # Chiều dài (Y: 0 -> length)
    fixed_elements: List[FixedElement] = field(default_factory=list)
    items: List[FurnitureItem] = field(default_factory=list)

@dataclass
class LayoutResult:
    room: Room
    move_steps: List[MoveStep]
    free_space_before_m2: float
    free_space_after_m2: float
    walkway_clearance_valid: bool
    ai_reasoning: str = ""
    missing_essentials: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "room_dimensions": {"width": self.room.width, "length": self.room.length},
            "free_space_before_m2": round(self.free_space_before_m2, 2),
            "free_space_after_m2": round(self.free_space_after_m2, 2),
            "walkway_valid": self.walkway_clearance_valid,
            "items": [
                {
                    "id": item.id,
                    "name": item.name,
                    "category": item.category,
                    "before": [item.current_x, item.current_y],
                    "after": [item.target_x, item.target_y],
                    "size": [item.width, item.length]
                }
                for item in self.room.items
            ],
            "move_steps": [
                {
                    "step": s.step_number,
                    "item": s.item_name,
                    "action": s.action_type,
                    "instruction": s.instruction
                }
                for s in self.move_steps
            ],
            "ai_reasoning": self.ai_reasoning,
            "missing_essentials": self.missing_essentials
        }
