# Kho Ý Tưởng

> **Mục đích:** chỗ để ném ý tưởng mới mà không làm đổi phạm vi đã khóa trong
> `HSR_Scenario_Definition.md`.
>
> **Quy tắc:**
> 1. Mỗi ý tưởng **một dòng**, không phân tích dài.
> 2. Thêm vào kho **không** thay đổi phạm vi.
> 3. Chỉ mở kho ra xem sau khi xong Tầng 5 (bảng thông số).
> 4. Muốn đưa một ý tưởng vào phạm vi thì phải ghi một dòng vào nhật ký quyết
>    định (mục 13 của `HSR_Scenario_Definition.md`), rồi chuyển dòng đó sang mục
>    "Đã đưa vào phạm vi" bên dưới.
> 5. Thông số cần tìm nguồn không phải ý tưởng; chúng nằm ở mục 12 của
>    `HSR_Scenario_Definition.md`.

## Đang ở trong kho

| # | Ngày | Ý tưởng | Ghi chú ngắn |
|---|---|---|---|
| 1 | 2026-09-19 | Nhiều tàu cùng chiều, lịch dày | |
| 2 | 2026-09-19 | Liên lạc điều hành tàu chuyên dụng (GSM-R/FRMCS) | chưa xác minh áp dụng thế nào ở Việt Nam |
| 3 | 2026-09-19 | Tàu nhanh bỏ ga (episode không reset ở ga bị bỏ qua) | baseline hiện tại là dừng mọi ga |
| 4 | 2026-09-19 | Bật 3 depot thành ga; thêm ga tiềm năng (Nghi Sơn, Chân Mây, La Gi, Cam Lâm) | depot: tàu đỗ nhiều nhưng không khách, tải gần 0 |
| 5 | 2026-09-19 | Kịch bản "ga cao điểm": ép hai tàu gặp nhau ở ga để stress agent | lịch tàu nền đã có thời gian dừng nên hai tàu ở ga vẫn xuất hiện tự nhiên |
| 6 | 2026-09-19 | UE xe ven cao tốc làm tải nền | cần giả định trạm dùng chung giữa tàu và xe, chưa có nguồn |
| 7 | 2026-09-19 | Indoor Hotspot cho sảnh ga | lớp cell và nhóm UE khác; mỗi ga quy hoạch 250–300 ha nên không chỉ là một sảnh |
| 8 | 2026-09-19 | Hold-out theo chặng: train một số chặng, test chặng chưa gặp | thay cho cách chia train/zero-shot theo kịch bản |
| 9 | 2026-10-07 | Điều chỉnh búp sóng làm đòn bẩy tiết kiệm năng lượng (BTC gợi ý) | cần mô hình ăngten/beam, chưa có nguồn |
| 10 | 2026-10-07 | Hầm (đoạn tàu chạy trong hầm) trong mô hình kênh | cần nguồn profile hầm, việc K; nguồn ~70% trên cao và hầm là cũ |
| 11 | 2026-10-08 | ISD dày hơn ở ga (ISD(x) không hằng số) | cần nguồn ISD ở ga; cùng nhóm #7 |
| 12 | 2026-10-08 | 2 kịch bản test mới hoàn toàn do Sơn tự xây | đưa vào phạm vi sau Tầng 5 (cần dòng nhật ký quyết định) |
| 13 | 2026-10-08 | Test-2: lệch thêm hạ tầng (ISD, công suất) ngoài tải và người dùng | để sau khi core ổn |
| 14 | 2026-10-10 | Indoor siêu dày (mật độ đô thị cực cao) làm kịch bản nâng cấp từ Indoor | cần mô-đun kênh mới và mô hình nhiễu giữa cell; công thức Indoor hiện tại không dùng được hết; có thể cùng nhóm #12 |
| 15 | 2026-11-02 | 30 GHz cho lớp micro (và/hoặc macro) của Dense urban | cần mô hình búp sóng (cùng nhóm #9), băng thông tới 1 GHz; làm lại `n_rb`, nhiễu nền, ngưỡng RSRP; 38.913 §6.1.2 Step 2 cho phép |
| 16 | 2026-11-02 | Ngủ nhiều mức (symbol/slot, light sleep) | cần mô hình công suất theo mức ngủ; ứng viên nguồn TR 38.864 (Rel-18), chưa đọc |
| 17 | 2026-11-02 | Kiến trúc CU/DU/RU kèm trễ lệnh điều khiển | scope hiện chỉ có cell là đơn vị điều khiển, agent tập trung, không trễ |
| 18 | 2026-11-02 | HARQ | scheduler đã IN, HARQ OUT; thêm nếu cần độ thật của lớp MAC |

## Đã đưa vào phạm vi

(chưa có)

## Đã loại

(chưa có)
