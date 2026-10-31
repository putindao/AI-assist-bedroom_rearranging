"""
Script Chạy Thử Toàn Diện (Demo Test Runner)
Kiểm tra hoạt động của toàn bộ hệ thống: Thuật toán xếp 2D + Lập thứ tự di dời + Qwen AI Reasoning
"""
import sys
import json
from pipeline import run_bedroom_pipeline
from spatial_optimizer import check_box_overlap

# Đảm bảo in tiếng Việt không lỗi font trên Windows console
if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

def main():
    print("=" * 70)
    print("  HỆ THỐNG TRỢ LÝ THÔNG MINH TỐI ƯU PHÒNG NGỦ - SMART BEDROOM ASSISTANT")
    print("  (Phân hệ Trưởng nhóm: Kiến trúc Hệ thống, AI & Thuật toán Lõi)")
    print("=" * 70)

    # Chạy pipeline tổng hợp
    print("\n[1/4] Đang khởi tạo căn phòng và nạp dữ liệu hiện trạng...")
    result = run_bedroom_pipeline()

    print(f"-> Kích thước phòng: {result.room.width}m x {result.room.length}m")
    print(f"-> Số lượng vật thể nội thất: {len(result.room.items)}")

    # 1. Hiển thị so sánh vị trí Cũ vs Mới
    print("\n[2/4] KẾT QUẢ TỐI ƯU BỐ CỤC KHÔNG GIAN (2D SPATIAL OPTIMIZATION):")
    print("-" * 70)
    print(f"{'Tên đồ vật':<20} | {'Vị trí Cũ (x, y)':<18} | {'Vị trí Mới (x, y)':<18} | {'Kích thước'}")
    print("-" * 70)
    for item in result.room.items:
        old_str = f"({item.current_x:.1f}m, {item.current_y:.1f}m)"
        new_str = f"({item.target_x:.1f}m, {item.target_y:.1f}m)"
        size_str = f"{item.width:.1f}m x {item.length:.1f}m"
        print(f"{item.name:<20} | {old_str:<18} | {new_str:<18} | {size_str}")

    # 2. Kiểm chứng va chạm 0% (Verifiable target)
    print("\n-> Đang kiểm chứng an toàn không gian (Collision Check)...")
    overlap_detected = False
    items = result.room.items
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if check_box_overlap(items[i].target_box, items[j].target_box, margin=0.01):
                print(f"❌ CẢNH BÁO: Phát hiện va chạm giữa {items[i].name} và {items[j].name}!")
                overlap_detected = True
    if not overlap_detected:
        print("✅ KIỂM CHỨNG THÀNH CÔNG: 100% Không có va chạm/chồng lấn vật lý giữa các đồ vật (0% Collision)!")

    # 3. Hiển thị thứ tự di chuyển từng bước
    print("\n[3/4] KẾ HOẠCH DI DỜI TUẦN TỰ (STEP-BY-STEP MOVEMENT PLAN):")
    print("-" * 70)
    if not result.move_steps:
        print("Tất cả đồ vật đã ở vị trí tối ưu, không cần di chuyển.")
    else:
        for step in result.move_steps:
            tag = "[Di chuyển]" if step.action_type == "MOVE" else "[Tạm thời]"
            print(f"• {tag:<12} {step.instruction}")

    # 4. Hiển thị đánh giá AI & đồ còn thiếu
    print("\n[4/4] SUY LUẬN AI & GỢI Ý ĐỒ DÙNG THIẾT YẾU CÒN THIẾU:")
    print("-" * 70)
    print(result.ai_reasoning)

    print("\n✦ Danh mục vật dụng thiết yếu phòng ngủ đề xuất bổ sung:")
    for idx, missing in enumerate(result.missing_essentials, 1):
        print(f"  {idx}. {missing}")

    print("\n" + "=" * 70)
    print("✨ CHẠY PIPELINE THÀNH CÔNG! Sẵn sàng xuất dữ liệu cho TV2 dựng UI Streamlit.")
    print("=" * 70)

if __name__ == "__main__":
    main()
