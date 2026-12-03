# Handover cho Claude 3: xây core Indoor từ SRS 0.3

> 2026-11-22 (cập nhật theo SRS 0.3). Đọc file này TRƯỚC, rồi mới đọc các file bên dưới.

## 1. Vai trò

- Bạn là **giám sát viên**: đọc SRS, chia việc thành các bước nhỏ, viết **mỗi bước đúng một prompt cho Codex**, kiểm kết quả.
- Codex viết code trong repo mới của Sơn (Python, NumPy). Sơn không rành viễn thông: giải thích đơn giản, có ví dụ.
- Bạn **không** sửa SRS. Thấy SRS mơ hồ, mâu thuẫn hoặc thiếu thì ghi lại và báo Sơn; Sơn quyết định.

## 2. Đọc theo thứ tự

1. `SRS_Indoor.md` (**bản 0.3**): nguồn sự thật. Mỗi yêu cầu có mã `R-x.y`. Các mục dùng nhiều nhất khi giao việc:
   - **7.7** ví dụ tính tay (VD-1 đến VD-11) với số golden: dùng làm đáp án test;
   - **7.8** bảng truy vết: mỗi `R-x.y` ↔ test `T-…` (đầu vào, kỳ vọng, dung sai): dùng làm danh sách test cho từng bước;
   - **4.10** máy trạng thái UE (bảng 11 hàng); **4.11** trường tương quan và `η_h`; **4.12** giả mã `reset`/`step` và bảng module;
   - **3.1** kiểu và shape dữ liệu; **5.1** lỗi và ngoại lệ; **8.1, 8.2** log, thí nghiệm, cấu trúc repo;
   - **10** các quyết định QĐ-1 đến QĐ-14 (tất cả đã được Sơn duyệt 2026-11-22).
2. `indoor_train.json`, `indoor_test1.json`: đầu vào duy nhất của core (schema 0.4.0, 88 khóa).
3. `indoor_params_notes.md`: nhãn nguồn từng khóa; **mục 3 là đáp án số** (kèm bảng 2.2 của SRS).
4. `common_params.md` (Sơn đã sửa công thức điện ở bản local 2026-11-22; nếu thấy khác SRS R-4.25 thì SRS thắng): các khối N1 đến N5 và S3 đến S5 giải thích lý do các công thức.
5. `HSR_Scenario_Definition.md`: chỉ đọc mục 2 (nguyên tắc, điều kiện "hoàn thiện") và bảng "Scope simulator" ở mục 4. **Bỏ qua** phần hành lang Bắc–Nam.

Không dùng, không yêu cầu: `Viettel_Package_Analysis.md` (tài liệu riêng tư), mã hay JSON của gói thi.

## 3. Quy tắc để không lệch

1. Core viết **mới hoàn toàn** từ SRS. Không dịch mã từng dòng từ bất kỳ nguồn nào.
2. Core trước, AI sau. `core/` không import gym/torch/scipy, không chứa policy, reward hay observation encoding.
3. Mỗi công thức và tham số có một nhãn nguồn (`3gpp`, `public_source (paper)`, `derived`, `project_assumption`). Không gán nhãn cho thứ chưa có nguồn.
4. JSON chỉ lưu đầu vào; giá trị suy ra core tự tính, test đối chiếu bảng 2.2 và VD ở 7.7.
5. Không RNG toàn cục: mỗi nguồn ngẫu nhiên có Generator riêng từ `SeedSequence` theo R-4.50.
6. Action sai kiểu, sai kích thước, NaN/Inf thì `raise` đúng loại ở R-5.6, không im lặng bỏ qua; kiểm xong mới đổi trạng thái.
7. Mỗi sự kiện drop đếm đúng một lần (R-4.37). Core chỉ xuất số thô; drop rate gộp qua ≥ 10 seed tính ở lớp thí nghiệm (R-8.8).
8. **Thứ tự mỗi physics step là R-4.3 bản 0.3**: ma trận SINR (M, N) tính **trước** máy trạng thái kết nối. Đây là chỗ sửa so với 0.2; đừng cài theo thứ tự cũ.
9. Không thêm khóa JSON hay tham số ngầm. Hằng số cài đặt (ví dụ kích thước nhúng FFT, hệ số xấp xỉ erf) phải đúng như SRS ghi. Cần tham số mới thì báo Sơn để nâng schema.
10. Ý mới của Sơn (3D vật lý có tường/sàn, viewer, kịch bản khác) **không** làm trong đợt này. Ghi vào `Idea_Bin.md`. Mức B đã có điểm cắm (`ChannelModel`, danh sách vật cản rỗng của `Room`).

## 4. Thứ tự các bước (mỗi bước một prompt, test viết trước hoặc cùng lúc)

Test của mỗi bước lấy từ bảng 7.8 (cột "Test") và số golden ở 7.7.

| Bước | Nội dung | SRS | Test (7.8) | Xong khi |
|---|---|---|---|---|
| 0 | Khung repo (R-8.9), loader, kiểm khóa lạ/thiếu/`null`, kiểm cặp train–test, `errors.py`, `rng.py` | 2.1, 8.2, 5.1 (loại lỗi) | T-ARCH-01, T-CFG-01, T-CFG-02, T-RNG-01 | R-2.1 đến R-2.3 qua |
| 1 | Đại lượng suy ra (bảng 2.2) | 2.2 | (đối chiếu bảng 2.2, gộp vào T-CFG-02) | mọi dòng bảng 2.2 khớp |
| 2 | Hình học 3D, di chuyển UE, kênh (path loss, P_LOS, trường SF/LOS tương quan), RSRP | 3, 4.2, 4.3, 4.11 | T-GEO-01, T-MOB-01, T-CH-01, T-CH-02, T-FLD-01, T-TYPE-01 | VD-1, VD-11; PL 61,74 / 70,59 dB; P_LOS 1 / 0,537155 / 0,424394; thống kê trường theo R-4.56; bất biến "xa hơn thì RSRP không tăng" |
| 3 | Ma trận SINR, hiệu suất phổ (R-4.13a, R-4.20); `η_h` và `R_design` (R-4.21, R-4.57, R-4.58; cần kênh nên làm sau bước 2) | 4.4, 4.11 | T-RAD-01, T-DES-01 | VD-2; `η_h` = 0,651155; `R_design` = 4 799 663 bit/s (đẳng thức kiểm R-4.58) |
| 4 | Kết nối: chọn cell, A3 + TTT, handover, RLF, forced handover, gắn lại | 4.5, 4.9, 4.10 | T-CON-01 đến T-CON-05, T-FSM-01, T-EDGE-01 | VD-6, VD-7, VD-8; drop đếm một lần; TTT riêng từng cặp |
| 5 | Scheduler max-min, backlog, latency | 4.6 | T-SCH-01 | VD-3, VD-4; tổng PRB ≤ `n_rb`; cell ngủ nhiễu 0 |
| 6 | CPU, năng lượng, ngủ/wake | 4.7, 4.9 | T-PWR-01, T-PWR-02 | VD-5, VD-9: CPU 10 / 60 / 85%; 14,3981 W và 8,6 W; 28,7962 Wh cho 600 s |
| 7 | Giao diện (`reset`, `step`, `get_kpi_raw`, `get_render_state`), KPI thô, chính sách baseline, log | 3.1, 4.8, 5, 6, 8.1 | T-RST-01, T-ORD-01, T-STEP-01, T-KPI-01, T-ERR-01, T-POL-01, T-LOG-01, T-INT-01 | chính sách baseline chạy hết episode, không lỗi |
| 8 | Tái lập, hội tụ `physics_step_s`, hiệu năng, thí nghiệm, đóng gói | 7.4, 7.5, 8.1, 8.2 | T-REP-01, T-CVG-01, T-PERF-01, T-EXP-01, T-REL-01, T-INV-01 đến 09 | cùng seed giống từng bit; 0,04 / 0,02 / 0,01 s cho kết quả gần nhau; mọi `R-x.y` có test qua |

Bước 3 và 4 tách riêng vì ma trận SINR phải xong trước máy trạng thái. Nếu Codex làm được gọn hơn thì gộp, nhưng giữ thứ tự R-4.3.

Mỗi bước: nói với Sơn trước sẽ sửa/tạo bao nhiêu file, ghi rõ file nào; Codex chạy test; Sơn dán báo cáo về cho bạn kiểm.

## 5. Quyết định đã chốt và các rủi ro cần canh

Tất cả QĐ-1 đến QĐ-14 đã được Sơn duyệt (2026-11-22), đều là `project_assumption`; Sơn sẽ quét độ nhạy sau khi có core. Lưu ý:

- **QĐ-1 đã bị QĐ-13 thay thủ tục:** `η_h` tính trên lưới xác định 200 × 50, không dùng seed.
- **QĐ-2 đã đóng** (d3D trong phòng ≤ 130,015 m).
- **QĐ-14 còn ⚠️:** khoảng tương quan 10 m của trường LOS chưa có nguồn 3GPP.
- **Rủi ro 1 (R-4.58):** SINR thấp nhất ở điểm thiết kế ≈ −4,9 dB (chưa tính SF) chỉ cách ngưỡng RLF −6 dB khoảng 1,1 dB; SF NLOS σ = 8,03 dB. Có thể chính sách "tất cả bật" cũng không đạt drop < 1%. Ở bước 8, nếu thấy vậy thì **báo Sơn**, không tự sửa ngưỡng.
- **Rủi ro 2 (R-4.47, QĐ-5):** UE bị RLF gắn lại đúng cell cũ không trễ, nên có thể drop lặp lại khoảng 1,04 s một lần. Là hệ quả của quyết định đã chốt; chỉ báo nếu số liệu bất thường.
- **Rủi ro 3 (QĐ-7):** mục tiêu ≤ 30 s cho 600 s mô phỏng có thể chật vì trường SF/LOS nội suy mỗi step (M × N cặp, ba trường). Vector hóa theo mảng, không vòng lặp Python (R-4.52).

## 6. Khi gặp vấn đề

- SRS mơ hồ hoặc hai yêu cầu mâu thuẫn: dừng bước đó, liệt kê hai cách hiểu, hỏi Sơn.
- Test không khớp đáp án số (VD ở 7.7 hoặc bảng 2.2): kiểm công thức theo SRS trước, kiểm đáp án sau; báo cả hai thay vì tự sửa một bên. Số ở 7.7 do bản tính tham chiếu độc lập ra; nếu Codex ra số khác, hãy nghi cả hai phía.
- Muốn đổi thiết kế (đổi cấu trúc module, thêm tham số): ghi đề xuất, không tự làm.
