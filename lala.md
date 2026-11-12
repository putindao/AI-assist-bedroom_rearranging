PHẦN 1: DÀN Ý SLIDE CHI TIẾT (20 SLIDES) & LỜI THOẠI (SPEAKER NOTES)
Nhóm 1: Mở đầu & Định nghĩa Bài toán (4 phút)

Slide 1: Tiêu đề & Giới thiệu Nhóm

Tiêu đề: Smart Bedroom Layout & Organization Assistant (Trợ lý Ảo Thông minh Hỗ trợ Phân tích & Tối ưu Bố cục Phòng ngủ).
Môn học: CSC10014 – Tư duy Tính toán | GVHD: [Tên Giảng viên].
Nhóm: [Group ID] – 4 thành viên (ghi rõ vai trò từng người).
Lời thoại: "Kính chào thầy và các bạn, hôm nay nhóm em xin trình bày đồ án hệ thống trợ lý ảo thông minh giúp tối ưu không gian sống cho sinh viên và người trẻ..."

Slide 2: Đặt vấn đề & Nỗi đau Thực tế (Pain Points)

Nội dung: Phòng trọ/phòng ngủ diện tích nhỏ (
10
−
15
 m
2
10−15 m
2
), đồ đạc bừa bộn; người dùng thiếu tư duy hình học không gian (spatial awareness); khiêng vác thử - sai rất mệt và dễ gây trầy xước đồ.
Hình ảnh: Một bên là ảnh phòng trọ lộn xộn thực tế, một bên là sơ đồ di dời rối rắm.

Slide 3: Mục tiêu Dự án (Tiêu chuẩn SMART)

Specific: Biến ảnh chụp phòng thành bản đồ 2D tối ưu, lộ trình di dời từng bước và gợi ý đồ dùng thiết yếu.
Measurable: 
100
%
100% không va chạm (0% collision), giải phóng lối đi 
≥
60
 cm
≥60 cm, thời gian phản hồi 
≤
30
≤30 giây.
Achievable & Verifiable: Kiểm chứng bằng ma trận giao nhau hình học (Intersection = 0) kết hợp AI Qwen 2.5 (27B).
Nhóm 2: Vận dụng 4 Trụ cột Tư duy Tính toán (8 phút - Trọng tâm ghi điểm)

Slide 4: Tổng quan 4 Trụ cột Computational Thinking

Sơ đồ: Vẽ 4 khối liên kết: Decomposition 
→
→ Abstraction 
→
→ Pattern Recognition 
→
→ Algorithm Design.

Slide 5: Trụ cột 1 – Phân rã Bài toán (Decomposition)

Nội dung: Chia bài toán lớn thành 5 bài toán con:
Tiền xử lý dữ liệu ảnh & mặt sàn.
Nhận diện và trích xuất vật thể.
Nhận dạng mẫu & thiết lập hệ ràng buộc (CSP).
Tối ưu không gian 2D & Lập lộ trình di dời tuần tự.
AI suy luận công thái học & Gợi ý đồ dùng còn thiếu.

Slide 6: Trụ cột 2 – Trừu tượng hóa (Abstraction)

Nội dung: Loại bỏ các chi tiết nhiễu (màu sơn, hoa văn, rác vụn). Mỗi vật thể thế giới thực được trừu tượng hóa thành Bounding Box 2D trên hệ trục tọa độ 
(
𝑋
,
𝑌
)
(X,Y) kèm các thuộc tính: (x, y, width, length, orientation, requires_wall, prefers_window).
Minh họa: Khung JSON chuẩn trao đổi dữ liệu giữa các mô-đun.

Slide 7: Trụ cột 3 – Nhận dạng Mẫu (Pattern Recognition)

Nội dung: Các quy luật công thái học (Ergonomics) chuẩn:
Mẫu áp góc (Corner Anchor): Tủ áo, giường ngủ áp sát góc tường để giải phóng trung tâm phòng.
Mẫu đón sáng (Natural Light): Bàn học đặt vuông góc cửa sổ để tránh chói và không bị đổ bóng tay viết.
Mẫu luồng khí & an toàn: Đầu giường không nằm trên trục gió lùa thẳng từ cửa chính.

Slide 8: Trụ cột 4 – Thiết kế Thuật toán: Tối ưu Bố cục (Spatial Layout)

Nội dung: Thuật toán Heuristic Grid Search:
Ràng buộc cứng (Hard constraints): Nằm trong 4 bức tường, không đè lên vùng mở cửa (
0.8
m
0.8m buffer), không va chạm (
𝐴
∩
𝐵
=
∅
A∩B=∅).
Hàm tính điểm (Fitness function): Điểm thưởng cho góc tường, gần cửa sổ, đẩy trọng tâm ra biên phòng.

Slide 9: Trụ cột 4 – Thiết kế Thuật toán: Lập Lộ trình Di dời (Movement Planner)

Nội dung: Sử dụng Đồ thị Phụ thuộc Không gian (Spatial Dependency Graph) kết hợp Sắp xếp Tô-pô (Topological Sort).
Xử lý bế tắc (Deadlock): Khi 2 đồ cần đổi chỗ cho nhau (chu trình phụ thuộc), thuật toán tự động sinh bước di dời tạm thời (TEMP_MOVE) ra giữa sàn để giải phóng vị trí.
Nhóm 3: Kiến trúc Hệ thống & Trí tuệ Nhân tạo (5 phút)

Slide 10: Kiến trúc Lai (Hybrid Architecture - Điểm sáng kỹ thuật)

Điểm nhấn: Nhóm không để LLM tự tính toán tọa độ vì LLM dễ bị ảo giác không gian (hallucination).
Mô hình 3 tầng: Vision (Trích xuất) 
→
→ Toán hình học / Heuristic Python (Tính tọa độ chính xác 
100
%
100%) 
→
→ Qwen 2.5 (27B) FIT-HCMUS (Suy luận ngữ nghĩa, công thái học và gợi ý đồ dùng).

Slide 11: Tích hợp Qwen 2.5 (27B) từ Máy chủ Trường cấp

Nội dung: Kết nối qua OpenAI Python SDK chuẩn, trỏ base_url về https://api-fit.hcmus.edu.vn/v1.
Vai trò: So khớp checklist phòng ngủ tiêu chuẩn (đèn học chống cận, rèm cản nhiệt, giá treo đồ...) để gợi ý vật dụng thiết yếu còn thiếu; xuất lời giải thích bằng tiếng Việt tự nhiên.
Nhóm 4: Thiết kế Giao diện Ứng dụng (UI/UX Mockup) (5 phút)

Slide 12: Luồng trải nghiệm Người dùng (User Flow)

Tải ảnh phòng 
→
→ Nhập kích thước & Chọn tiêu chí ưu tiên 
→
→ Xem so sánh mặt bằng 2D 
→
→ Đọc hướng dẫn di dời từng bước & Gợi ý sắm đồ.

Slide 13: Giao diện Màn hình Chính (Trang Tải ảnh & Cài đặt thông số)

Hình ảnh: Screenshot màn hình 1 từ file ui_mockup.html.

Slide 14: Giao diện Kết quả (Bản đồ 2D Mặt bằng Trước vs Sau)

Hình ảnh: Screenshot màn hình 2 từ file ui_mockup.html (thể hiện rõ màu sắc của Giường, Bàn học, Tủ áo, và Lối đi màu xanh lá cây thông thoáng).

Slide 15: Giao diện Hướng dẫn Từng bước & Tư vấn AI

Hình ảnh: Screenshot danh sách Step-by-step Movement và khung chat phản hồi từ Qwen 27B.
Nhóm 5: Đánh giá, Kế hoạch & Kết luận (4 phút)

Slide 16: Kịch bản Kiểm thử Thực nghiệm (Test Cases)

Case 1: Phòng ngủ hẹp ngang (
2.5
m
×
5
m
2.5m×5m).
Case 2: Phòng có nhiều đồ đạc cồng kềnh (nguy cơ va chạm cao).
Case 3: Phòng thiếu trầm trọng đồ thiết yếu.

Slide 17: Giới hạn Đề tài & Hướng phát triển

Hiện tại: Áp dụng phòng hình chữ nhật/vuông, bản đồ 2D Top-down.
Tương lai: Mở rộng phòng có góc vát, xuất mô hình 3D tương tác.

Slide 18: Phân công Nhiệm vụ (RACI Matrix) & Quy chế Nhóm

Bảng phân công 4 thành viên (Bạn: AI & Thuật toán lõi; TV2: UI Streamlit; TV3: Dữ liệu & CV; TV4: QA & Slide báo cáo).
Mỗi thành viên đều tham gia cả 4 khâu theo đúng Rubric.

Slide 19: Lời cảm ơn & Sẵn sàng cho Phần Hỏi - Đáp (Q&A)