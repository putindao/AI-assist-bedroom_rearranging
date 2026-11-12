"""
Script Demo Pipeline Tinh Gọn (VLM End-to-End)
Nhận ảnh phòng ngủ -> Gửi thẳng qua API LLM/VLM -> Xuất cách sắp xếp & thứ tự di dời
"""

import sys
import os
import base64
from openai import OpenAI
from config import Config

# Cấu hình in tiếng Việt trên console Windows
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

def encode_image_to_base64(image_path: str) -> str:
    """Chuyển đổi file ảnh sang chuỗi Base64 chuẩn."""
    with open(image_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode("utf-8")

def analyze_and_rearrange_bedroom(image_path: str):
    print("=" * 65)
    print("  DEMO: TRỢ LÝ ẢO TỐI ƯU PHÒNG NGỦ BẰNG VLM (END-TO-END)")
    print("=" * 65)

    if not os.path.exists(image_path):
        print(f"❌ Lỗi: Không tìm thấy file ảnh tại đường dẫn: {image_path}")
        print("👉 Vui lòng để 1 file ảnh (vd: room.jpg) vào thư mục dự án rồi chạy lại.")
        return

    print(f"• File ảnh đầu vào: {image_path}")
    print(f"• Base URL        : {Config.QWEN_BASE_URL}")
    print(f"• Model Name      : {Config.QWEN_MODEL_NAME}")
    print("-" * 65)

    # 1. Mã hóa ảnh sang Base64
    print("-> Bước 1: Đang mã hóa ảnh sang Base64...")
    base64_image = encode_image_to_base64(image_path)

    # 2. Khởi tạo OpenAI Client kết nối tới server trường
    client = OpenAI(
        base_url=Config.QWEN_BASE_URL,
        api_key=Config.QWEN_API_KEY,
        default_headers={"User-Agent": "HCMUS-Student-Client/1.0"}
    )

    # 3. Kỹ nghệ câu lệnh (Prompt Engineering) cho VLM
    prompt_instruction = """Bạn là trợ lý ảo chuyên gia về công thái học và sắp xếp không gian phòng ngủ.
Hãy quan sát kỹ bức ảnh chụp phòng ngủ được cung cấp và thực hiện các yêu cầu sau:

1. ĐÁNH GIÁ HIỆN TRẠNG PHÒNG:
- Liệt kê các đồ vật nội thất đang nhìn thấy trong ảnh.
- Nhận xét những điểm bất hợp lý về mặt không gian (ví dụ: lối đi bị chặn, bàn học thiếu sáng, phòng bừa bộn).

2. ĐỀ XUẤT CÁCH SẮP XẾP MỚI TỐI ƯU:
- Đề xuất vị trí mới cho từng món đồ lớn (giường, bàn học, tủ quần áo, ghế) theo nguyên tắc công thái học:
  + Tủ áo và giường nên áp sát góc tường để giải phóng sàn.
  + Bàn học ưu tiên cạnh cửa sổ để đón ánh sáng tự nhiên.
  + Hành lang lối đi từ cửa phòng phải thông thoáng (rộng ít nhất 60cm).

3. THỨ TỰ SẮP XẾP / DI DỜI TỪNG BƯỚC:
- Hướng dẫn tuần tự từ Bước 1, Bước 2, Bước 3,... người dùng cần di chuyển món nào trước, món nào sau để không bị cản đường hay kẹt vị trí khi dọn dẹp.

4. GỢI Ý ĐỒ DÙNG THIẾT YẾU CÒN THIẾU:
- Đối chiếu với chuẩn phòng ngủ tiện nghi để chỉ ra những vật dụng thiết yếu mà phòng hiện đang thiếu (ví dụ: đèn học bảo vệ mắt, rèm cản nhiệt, sọt rác, giá treo áo khoác).

Hãy trình bày súc tích, rõ ràng, gạch đầu dòng mạch lạc bằng tiếng Việt."""

    print("-> Bước 2: Đang gửi ảnh và câu hỏi tới mô hình AI...")
    try:
        response = client.chat.completions.create(
            model=Config.QWEN_MODEL_NAME,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt_instruction},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            temperature=0.3,
            max_tokens=1000
        )

        result_content = response.choices[0].message.content

        print("\n" + "=" * 65)
        print("  KẾT QUẢ ĐỀ XUẤT TỪ TRỢ LÝ AI (QWEN VLM):")
        print("=" * 65)
        print(result_content.strip())
        print("=" * 65)

    except Exception as e:
        print(f"\n❌ LỖI KHI GỌI API: {type(e).__name__} - {e}")
        print("\n👉 Gợi ý:")
        print("Nếu server trường báo lỗi không hỗ trợ 'image_url', có nghĩa là model hiện tại chỉ nhận text.")
        print("Khi đó ta sẽ hỏi quản trị viên trường tên model Vision chính xác, hoặc chuyển sang gọi VLM hỗ trợ ảnh.")

if __name__ == "__main__":
    # Tên file ảnh phòng mẫu để test (bạn có thể đổi thành tên ảnh của bạn)
    sample_image = "room_sample.jpg"
    
    # Nếu truyền ảnh từ dòng lệnh: py demo_vlm_cli.py my_room.png
    if len(sys.argv) > 1:
        sample_image = sys.argv[1]
        
    analyze_and_rearrange_bedroom(sample_image)