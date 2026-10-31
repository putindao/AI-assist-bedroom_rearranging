"""
Script Kiểm Tra Kết Nối API Qwen FIT-HCMUS sử dụng thư viện OpenAI chuẩn
"""
import sys
from openai import OpenAI
from config import Config

# Cấu hình UTF-8 để in tiếng Việt trên console Windows
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

def main():
    print("=" * 65)
    print("  KIỂM TRA KẾT NỐI API FIT-HCMUS BẰNG OPENAI SDK CHUẨN")
    print("=" * 65)

    base_url = Config.QWEN_BASE_URL
    api_key = Config.QWEN_API_KEY
    model_name = Config.QWEN_MODEL_NAME

    print(f"• Base URL   : {base_url}")
    print(f"• Model Name : {model_name}")
    print("-" * 65)

    # Khởi tạo OpenAI Client với server của trường
    client = OpenAI(
        base_url=base_url,
        api_key=api_key,
        # Giả lập header chuẩn để tránh bị firewall trường chặn
        default_headers={"User-Agent": "HCMUS-Student-Client/1.0"}
    )

    # 1. Bước kiểm tra danh sách Model có trên server trường
    print("-> Bước 1: Lấy danh sách các Model khả dụng trên server...")
    try:
        models_response = client.models.list()
        available_models = [m.id for m in models_response.data]
        print(f"✅ Các model được hỗ trợ trên server: {available_models}")
        
        # Nếu model trong .env chưa chuẩn thì báo ngay
        if model_name not in available_models and len(available_models) > 0:
            print(f"⚠️ Chú ý: Model '{model_name}' có thể chưa khớp. Nên chọn 1 trong các tên trên!")
    except Exception as e:
        print(f"⚠️ Không lấy được danh sách model (có thể endpoint /models bị khóa): {e}")

    # 2. Bước gửi tin nhắn Chat thử nghiệm
    print("\n-> Bước 2: Gửi câu hỏi thử nghiệm tới Qwen...")
    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": "Bạn là chuyên gia tư vấn sắp xếp nội thất phòng ngủ."},
                {"role": "user", "content": "Chào bạn, hãy giới thiệu ngắn gọn trong 1 câu: Bạn là ai và giúp được gì?"}
            ],
            temperature=0.3,
            max_tokens=100
        )

        content = response.choices[0].message.content
        print("\n✅ KẾT NỐI THÀNH CÔNG RỰC RỠ!")
        print("-" * 65)
        print("Phản hồi từ Qwen:")
        print(content.strip())
        print("-" * 65)

    except Exception as e:
        print(f"\n❌ LỖI KHI GỌI API: {type(e).__name__} - {e}")

if __name__ == "__main__":
    main()