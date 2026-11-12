"""
Tự động vẽ một ảnh phòng ngủ 3D phối cảnh (room_sample.jpg) để test pipeline
"""
from PIL import Image, ImageDraw, ImageFont

def create_sample_bedroom(filename="room_sample.jpg"):
    img = Image.new("RGB", (1000, 750), color=(240, 240, 245))
    draw = ImageDraw.Draw(img)

    # 1. Vẽ tường và sàn nhà (Góc phối cảnh)
    # Tường trái (Xám nhạt)
    draw.polygon([(0, 0), (250, 200), (250, 750), (0, 750)], fill=(225, 228, 235))
    # Tường chính diện
    draw.polygon([(250, 200), (850, 200), (850, 750), (250, 750)], fill=(235, 238, 245))
    # Sàn nhà (Gỗ nâu nhạt)
    draw.polygon([(0, 750), (250, 600), (850, 600), (1000, 750)], fill=(210, 180, 140))

    # 2. Cửa sổ bên tường chính diện đón sáng
    draw.rectangle([600, 240, 780, 420], fill=(180, 220, 245), outline=(100, 140, 180), width=4)
    # Rèm cửa
    draw.rectangle([580, 230, 610, 440], fill=(240, 200, 200))
    draw.rectangle([770, 230, 800, 440], fill=(240, 200, 200))

    # 3. Giường ngủ (Kê giữa phòng - chưa hợp lý)
    draw.rectangle([350, 480, 650, 680], fill=(160, 180, 220), outline=(80, 100, 140), width=3)
    # Gối & Chăn
    draw.rectangle([370, 500, 460, 550], fill=(255, 255, 255))
    draw.rectangle([480, 560, 640, 670], fill=(120, 140, 190))

    # 4. Tủ quần áo (Bên trái)
    draw.rectangle([100, 280, 240, 620], fill=(160, 110, 80), outline=(100, 70, 50), width=3)

    # 5. Bàn học & Ghế (Bên phải, hơi xa cửa sổ)
    draw.rectangle([720, 480, 880, 580], fill=(180, 140, 100), outline=(120, 90, 60), width=3)
    # Laptop trên bàn
    draw.rectangle([760, 500, 820, 540], fill=(50, 50, 50))
    # Ghế
    draw.ellipse([760, 590, 820, 650], fill=(80, 80, 90))

    # 6. Ghi chú nhãn
    draw.text((430, 600), "GIUONG NGU", fill=(30, 30, 50))
    draw.text((120, 450), "TU AO", fill=(255, 255, 255))
    draw.text((750, 550), "BAN HOC", fill=(30, 30, 50))
    draw.text((650, 320), "CUA SO", fill=(30, 60, 90))

    img.save(filename)
    print(f"✅ Đã tạo thành công ảnh phòng mẫu: {filename}")

if __name__ == "__main__":
    create_sample_bedroom()