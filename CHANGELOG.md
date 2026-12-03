# Changelog

## [0.2.0] - 2026-11-28

- Đánh giá RLF theo cửa sổ SINR 400/200 ms và nhịp chỉ thị riêng (QĐ-19), đồng bộ với ngưỡng SINR −8 dB của cấu hình (QĐ-20). Đặt lại lịch sử SINR khi gắn, handover hoặc drop (R-3.7, R-4.17, R-4.41, R-4.43, R-4.44, R-4.47).

## [0.1.0] - 2026-11-22

- Dựng workspace uv và gói simulator độc lập với NumPy để giữ ranh giới import (R-3.1, R-8.1, R-8.9, R-8.11).
- Thêm loader Indoor, kiểm hai file cùng cặp và đối chiếu 88 khóa với bảng tham số để phát hiện sai lệch đầu vào (R-2.1, R-2.2, R-2.3, R-8.4).
- Tính `cfg_hash` từ JSON chuẩn tắc để nhận diện cấu hình đã nạp (R-8.6).
- Tách RNG theo nguồn và theo cell để thứ tự bốc giữa các nguồn không làm đổi kết quả (R-3.5, R-4.50).
- Khai báo `ConfigError` và `CoreInvariantError` để phân biệt cấu hình sai với bất biến nội bộ bị vi phạm (R-5.6).
- Công bố phiên bản gói và kiểm khớp với changelog để truy vết bản simulator (R-8.10).

### 2026-11-26

- Bước 1 — Thêm trạng thái, link budget và lập lịch để tính SINR, chia PRB và cập nhật backlog (R-3.7, R-4.11, R-4.13a, R-4.20, R-4.22 đến R-4.23).
- Bước 2 — Thêm máy trạng thái kết nối để xử lý ưu tiên forced handover, RLF và A3/TTT (R-4.41 đến R-4.49).
- Bước 3 — Thêm kênh Indoor, trường tương quan và tốc độ thiết kế để tái lập suy hao và nhu cầu tải (R-4.7 đến R-4.10, R-4.51 đến R-4.58).
- Bước 4 — Nối di chuyển, năng lượng, chuyển mode và KPI vào Core để chạy đúng thứ tự physics step và trả sự kiện trong bộ nhớ (R-3.8 đến R-3.10, R-4.24 đến R-4.35, R-4.59, R-5.6, R-8.3).
- Bước 5 — Chạy tích hợp hai kịch bản, thêm test bất biến và tái lập để kiểm kết quả xuyên suốt episode (R-1.1, R-3.5, R-4.26, R-6.2, R-8.12).

### 2026-11-27

- Bước 6 — Quét seed 0–9 với ba chính sách, thêm test tải, hội tụ, hiệu năng và phiên bản để lấy số trước khi chốt đóng băng (R-6.2, R-8.2, R-8.8 đến R-8.12, mục 7.3 và 7.5). Phiên bản Core là 0.1.0.
