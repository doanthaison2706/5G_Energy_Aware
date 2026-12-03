# Định Nghĩa Bài Toán Gốc — Hành Lang Đường Sắt Tốc Độ Cao Bắc–Nam

> **Phiên bản:** 0.5.0
> **Ngày cập nhật:** 2026-11-20.
>
> Dự án được **rebuild 100%**;
> tài liệu này đứng một mình, không dựa vào tài liệu cũ của dự án. Ghi lại các
> quyết định đã khóa và những việc còn mở, tách riêng từng loại.
>
> **Trạng thái:** Tầng 5 có cột Indoor và KB 2 ở dạng JSON schema 0.4.0. KB 2 đóng 2026-11-20 (xem nhật ký mục 13).
>
> **Bản nền:** 5.3 (nháp, 2026-11-17), dựng từ bản 5.1. Đã đối chiếu patch v9, v10, v11 và v12.
> **Lịch sử bản nền:** 5.2 (2026-10-22), 5.1 (2026-10-19), 5 (2026-10-18), 4 (2026-10-08).
>
> [CHỜ SƠN GHÉP TAY] Header riêng của bản 5.2.
> Các chỗ ghép tay còn lại ở mục 4 (Cột Indoor), mục 12 (T) và mục 13.
>
> **Chú giải:** ✅ đã khóa · 🟡 đề xuất, chờ duyệt · ⏳ chưa làm hoặc cần nguồn.
>
> **Quy tắc:** con số nào cũng phải có nhãn nguồn. Ví dụ minh họa được ghi rõ là
> ví dụ. Ý tưởng mới không được sửa phạm vi đã khóa; ném vào `Idea_Bin.md`.

---

## 1. Mục tiêu (theo lời của Sơn)

- Xây một AI agent điều khiển trạm BTS 5G theo chuẩn thực tế để **tiết kiệm năng
  lượng** trong viễn thông, hướng tới xanh điện hóa.
- Bối cảnh: chuẩn viễn thông hiện tại ở Việt Nam.
- Kịch bản trọng tâm: **đường sắt tốc độ cao Bắc–Nam**, có mốc tốc độ tương lai
  500 km/h (hiện chưa có nghiên cứu tương đương).
- Trọng tâm nghiên cứu là **AI agent**. Telecom Core là nền phải xong trước.
- Sản phẩm: làm NCKH trước, sau đó nâng lên KLTN.

## 2. Nguyên tắc dự án ✅

1. **Rebuild 100%.** Core mới, bộ thông số mới. Không vá bản cũ.
2. **Core trước, AI sau.** Telecom Core được hoàn thiện, kiểm chứng và đóng băng
   phiên bản trước; AI chỉ được cắm vào và chạy trên một bản core đã đóng băng.
   Không vừa sửa core vừa huấn luyện AI.
3. **Ranh giới.** Core sở hữu mạng, KPI, năng lượng và timing. AI sở hữu policy,
   observation, reward, huấn luyện. Chính sách không học được (tĩnh, luật) được
   dùng để kiểm core, và đó không phải nghiên cứu AI.
4. **Quy tắc nguồn.** Mỗi công thức và tham số có một nhãn: `3gpp`,
   `challenge_evidence` (hành vi quan sát từ gói thi), `public_measurement`,
   `project_assumption`. Không gán nhãn nguồn cho thứ chưa có nguồn.
5. **Dữ liệu và bản quyền.**
   - Điều khoản cuộc thi (Sơn đã đọc): tài liệu không được cung cấp cho bên thứ ba.
     Phạm vi được dùng và công bố chưa được làm rõ. Sơn quyết định **không hỏi Ban
     tổ chức**, và cho biết bộ dữ liệu của cuộc thi là bản đã chỉnh sửa, không phải
     dữ liệu thật của nhà mạng. Vì chưa có xác nhận nào, các quy tắc phòng ngừa
     bên dưới được giữ nguyên.
   - Theo Sơn, tài liệu đang có là của **vòng thi online**, được gán
     link Drive trên nền tảng thi, ai có link đều tải được. Dữ liệu **vòng chung kết** khác và là bí mật
     thật: tuyệt đối không dùng bất kỳ thứ gì từ vòng chung kết.
   - Trong lúc chờ: không đưa file gốc (mã, JSON) cho ai hay công cụ nào; các phân
     tích từ gói thi giữ ở kho riêng tư, không đưa vào repo công khai.
   - Bộ thông số là **bộ riêng**, xây từ mô hình của mình, tự đặt schema, giá trị
     từ nguồn công khai. Không sửa từ JSON của cuộc thi.
   - Core viết từ đặc tả tự soạn, không dịch mã từng dòng.
   - Bài viết ghi rõ đề tài xuất phát từ cuộc thi.

🟡 **"Hoàn thiện 100%" nghĩa là gì.** Không phải hoàn hảo về vật lý, mà là một bản
core đạt đủ các điều kiện sau thì mới được đóng băng:

1. Mọi mục trong phạm vi IN của bản core đó đã cài đặt.
2. Bất biến miền đều qua test (ví dụ: xa hơn thì RSRP không tăng; nhiễu tăng thì
   SINR không tăng; tải tăng thì trễ không giảm; công suất hoặc tải tăng ở cùng
   trạng thái cell thì năng lượng không giảm; đơn vị W, Wh, kWh chuyển đúng).
3. Hành vi theo kịch bản được kiểm (ví dụ tốc độ cao tạo áp lực handover lớn hơn
   khu trong nhà).
4. Mọi tham số có nhãn nguồn.
5. Chính sách không học được chạy hết episode trên mọi kịch bản trong phạm vi, không
   lỗi và KPI hợp lý.
6. Giao diện cho AI cố định (quan sát, điều khiển, KPI) và ghi version.
7. Đóng băng: gắn version, changelog, seed. Sửa core về sau là bản mới; kết quả AI
   cũ thuộc bản cũ.

## 3. Câu hỏi nghiên cứu: hai mức lồng nhau ✅

```text
 Mức 2 (mục tiêu)   Câu hỏi trục: dải BTS dọc đường sắt tốc độ cao, bối cảnh VN
        ▲
        │  chứa
 Mức 1 (đường lui)  Câu hỏi nền: agent giảm năng lượng BTS mà vẫn giữ QoS
                    (trên kịch bản Viettel-like đã validate)
```

**Câu hỏi trục (mức 2):**

> AI agent có thể giảm năng lượng của dải BTS 5G dọc đường sắt tốc độ cao mà
> vẫn giữ QoS không, trong bối cảnh Việt Nam?

**Câu hỏi nền (mức 1, đường lui):**

> AI agent có thể giảm năng lượng của trạm BTS 5G mà vẫn giữ QoS không, trên
> các kịch bản Viettel-like đã được validate?

- **Mức 1** = chạy riêng từng kịch bản Viettel-like đã validate, chưa ghép thành
  hành lang. Cấu trúc theo từng kịch bản, gần với cuộc thi gốc.
- **Mức 2** = ghép các "khối" thành hành lang liên tục (mục 7–9).
- Claim mức 1 ghi theo số kịch bản thật sự đã validate, không nói "BTS 5G nói chung".
- ✅ **Bậc thang mức 1 = C** (khóa 2026-10-08): bắt đầu từ Indoor, thêm kịch bản khi
  phần lõi tương ứng xong; mỗi bậc là một bản core đóng băng. Hai phương án đã
  loại: A (chỉ một kịch bản Indoor), B (nhiều kịch bản ngay từ đầu).
- **Điều kiện kích hoạt đường lui:** theo tiêu chí (ví dụ đến mốc quyết định mà lõi
  hành lang chưa qua cổng "hoàn thiện" ở mục 2 thì báo cáo ở mức 1). ⏳ Mốc ngày
  chưa đặt vì chưa có ước lượng thời gian.
- **Độ mới:** mức 1 là hướng nhiều người đã làm; coi là mức sàn, không phải đích.

🟡 **Claim cần chứng minh (bản nháp):** agent tiết kiệm được X% năng lượng so với
baseline, và QoS (drop, handover, latency) không tệ hơn ngưỡng. Mức 1 chứng minh
trên từng kịch bản riêng; mức 2 trên hành lang.

## 4. Thang tầng và bảng quyết định

```text
Tầng 1  Câu hỏi nghiên cứu               ✅ khóa (hai mức)
Tầng 2  Claim + bằng chứng đủ            🟡 bản nháp
Tầng 3  Scope IN / OUT                   ✅ đóng (còn ⏳ hầm, vùng thưa/đồi núi)
Tầng 4  Core cần "đúng" tới mức nào      ✅ khóa 8/8 (2026-10-08, xem mục 13)
Tầng 5  Thông số, mỗi số 1 nhãn nguồn    🟡 Indoor đóng 2026-11-22 (xong 2026-10-18); KB 2 đã dựng bộ file (2026-11-18), KB 2 đóng 2026-11-20; 6 kịch bản còn lại ⏳
```

| Hạng mục | Quyết định | Trạng thái |
|---|---|---|
| Cách làm | Rebuild 100%; core hoàn thiện và đóng băng trước, AI sau | ✅ |
| Bài toán mức 2 | Liên tục: một episode đi xuyên nhiều loại đoạn | ✅ |
| Episode | 1 episode = 1 chặng ga → ga; kết thúc thật khi tàu dừng ở ga | ✅ |
| Tàu | 1 tàu tác nhân + tàu chiều ngược làm tải nền theo lịch cố định | ✅ |
| Tốc độ | Hàm theo vị trí `v(x)`; validate ở gần 0 (ga), tốc độ khai thác, 350; 500 là stress | ✅ |
| Ga | Baseline 23 ga hành khách; 3 depot khẩn cấp tùy chọn, mặc định TẮT | ✅ |
| Ánh xạ địa hình | Theo loại đoạn, profile chỉ làm tham chiếu (mục 9) | ✅ |
| Trong phạm vi (IN) | Hành lang Bắc–Nam; 22 chặng ga→ga; tàu tác nhân + tàu ngược chiều; `v(x)` 0→350 (500 stress); điều khiển năng lượng BTS dọc tuyến | ✅ |
| Ngoài phạm vi (OUT) | Ga hàng hóa, tàu hàng, UE xe ven cao tốc, Indoor Hotspot cho sảnh ga, tàu nhanh bỏ ga, nhiều tàu cùng chiều, GSM-R/FRMCS; TR 38.913 §6.1.9–6.1.12 (Connected Car, Air to Ground, Light aircraft, Satellite) | ✅ |
| Vị trí BTS dọc tuyến | `project_assumption` (đường chưa xây, chưa có trạm thật để đối chiếu) | ✅ |
| Hầm | Vào kho ý tưởng, không vào bản core đầu (2026-10-08) | ✅ |
| Vùng thưa/đồi núi | Chưa quyết IN hay OUT; chờ nguồn | ⏳ |
| Xanh điện hóa | Chỉ vào nếu qua cổng bằng chứng (mục 10) | ✅ cơ chế, ⏳ quyết định |
| Bậc thang mức 1 | C: bậc thang, mỗi bậc là một bản core đóng băng | ✅ |
| Kênh vô tuyến (Tầng 5) | TR 38.901 bản j50 (Rel-19) là chuẩn duy nhất; Indoor dùng InH-Office baseline và P_LOS Open office; Suburban macro chưa làm | ✅ |
| Bảng tham số (Tầng 5) | Schema 0.4.0 (88 khóa), một khung chung cho 8 kịch bản theo thứ tự TR 38.913 §6.1.1–6.1.8 (hoán đổi Highway và High speed); cấu trúc phẳng, thông số theo lớp là mảng song song `layer_*`; ô không áp dụng là `null`; JSON chỉ lưu đầu vào, giá trị suy ra do core tính | ✅ |
| Cột Indoor | Xong 2026-10-18: `indoor_train.json`, `indoor_test1.json` và `indoor_params_notes.md`. Hai JSON nâng lên schema 0.4.0 (88 khóa) ngày 2026-11-18, giá trị không đổi. Các khóa handover, `physics_step_s`, độ dài episode và mô hình di chuyển UE đã đồng bộ với KB 2 (2026-11-20; mục 12, U và V). [CHỜ SƠN GHÉP TAY] Phần sửa riêng của bản 5.2. **Đóng 2026-11-22** (Sơn duyệt; xem nhật ký mục 13). | ✅ |
| KB 2 (Dense urban) | `dense_urban_train.json`, `dense_urban_test1.json` và `dense_urban_params_notes.md` đã dựng (2026-11-18); mọi thông số hai lớp đã có giá trị và nhãn nguồn, nhiều khóa tạm. Đã đóng 2026-11-20; còn mở: chỉ `t_wake_s` (chưa có nguồn 3GPP, giữ `project_assumption`). P20 và spot-check Table 7.2-1 đã đóng 2026-11-22. | ✅ đóng 2026-11-20 |
| Scope simulator (mức trừu tượng) | Mạng của một nhà mạng đơn lẻ; IN/OUT theo 9 lớp (bảng bên dưới); scheduler IN (S3), HARQ OUT; agent điều khiển ở mức cell; S1, S2 chọn A (2026-11-20) | ✅ (2026-11-02), ✅ (2026-11-20) |
| Mốc ngày kích hoạt đường lui | Chưa đặt | ⏳ |

### Scope simulator (mức trừu tượng)

Mạng của một nhà mạng đơn lẻ. Agent điều khiển ở mức cell (cell = TRxP theo cách đọc của dự án, áp cho một sector macro hoặc một micro). Mỗi cell có hành động bật/ngủ (kèm `t_wake`) và công suất phát trong dải động.

| Lớp | IN (core mô hình) | Đơn giản hóa | OUT |
|---|---|---|---|
| Sóng vô tuyến | path loss LOS/NLOS, shadow fading, O2I, Doppler ✅ | gain ăng-ten mỗi sector là một giá trị cố định 🟡 | fast fading, MIMO, búp sóng (Idea_Bin #9) |
| Tài nguyên vô tuyến | SINR, PRB ✅; scheduler IN | scheduler ở mức phân bổ PRB theo bước vật lý, không theo slot 🟡; truncated Shannon theo S4 🟡; phân bổ max-min theo S3 🟡 | HARQ (Idea_Bin #18); ghép sóng mang |
| Kết nối | handover A3 + TTT, RLF, forced handover khi cell ngủ ✅ | — | idle mode/paging, conditional handover, dual connectivity, báo hiệu Xn/NG |
| Năng lượng | EARTH theo cell, bật/ngủ + `t_wake`, dải công suất phát ✅ | CPU: mô hình tự đặt ✅ | ngủ nhiều mức (Idea_Bin #16); công suất dùng chung cấp site OUT (S2 chọn A, 2026-11-20) |
| Kiến trúc | cell là đơn vị điều khiển ✅ | một agent tập trung, thông tin đầy đủ 🟡 | CU/DU/RU, RIC/E2, trễ lệnh (Idea_Bin #17) |
| Dịch vụ, UE | eMBB, hồ sơ tải 3 mức non-full-buffer ✅; UE di chuyển theo tốc độ ✅ | — | URLLC, mMTC, slicing, pin UE, loại UE |
| Hướng truyền | đường xuống (DL) ✅ (chọn A, 2026-11-20) | — | đường lên (UL) OUT (S1 chọn A, 2026-11-20) |
| Vận hành | chính sách luật làm baseline ✅ | không viết cứng "cell phủ nền không được ngủ": agent học qua phạt drop 🟡 | giới hạn số lần bật/tắt, lịch bảo trì, SLA hợp đồng |
| Mạng ngoài | một mạng của một nhà mạng đơn lẻ ✅ | — | backhaul, lõi, nhiều nhà mạng, nhiễu ngoài vùng |

Scheduler phân bổ PRB theo physics step và mức dùng PRB của cell phụ thuộc vị trí UE. Patch v9 nêu slot 30 kHz dài 0,5 ms và dùng bảng CQI/MCS làm ứng viên kiểm tra. Quyết định 2026-11-17 khóa tạm cách phân bổ và ánh xạ SINR → hiệu suất phổ (S3, S4) và cách tính latency (S5).

Giới hạn cần ghi trong bài theo v9. Khi bỏ công suất dùng chung cấp site (điều hòa, BBU), kết quả tiết kiệm có thể cao hơn thực tế. Chu kỳ điều khiển 1 s có thể ngắn hơn thời gian bật/tắt cell ngoài đời. Hai nhận xét này còn cần nguồn (⚠️).

## 5. Thông số tuyến và tàu (nguồn công khai)

Nhãn: `public_source (gov)` = văn bản của Chính phủ · `public_source (press)` =
báo chí dẫn số liệu · `public_source (wiki)` = nguồn thứ cấp do Sơn đọc ·
`challenge_evidence` = theo đề/gói thi · `derived` = tính từ số khác ·
`project_assumption` = giả định của dự án.

| Thông số | Giá trị | Nhãn | Ghi chú / nguồn |
|---|---|---|---|
| Chiều dài tuyến | ~1.541 km | public_source (gov) | Kế hoạch triển khai NQ 172/2024/QH15, ban hành kèm NQ 106/NQ-CP/2025 (qua thuvienphapluat.vn) |
| Tốc độ thiết kế | 350 km/h | public_source (gov) | như trên |
| Ga hành khách | 23 | public_source (gov) | như trên; danh sách ở 5b |
| Ga hàng hóa | 5 (2 ga dùng chung với ga khách, nên tổng 26 nhà ga) | public_source (press) | VietnamFinance 03/10/2024 (kết quả tư vấn TEDI–TRICC–TEDI SOUTH); có thể chưa phải thiết kế cuối |
| Số tỉnh/thành | 20 | public_source (press) | theo báo 2024; có thể đã đổi sau sáp nhập hành chính (chưa kiểm) |
| Điểm đầu / cuối | ga Ngọc Hồi (Hà Nội) / ga Thủ Thiêm (TP HCM) | public_source (press) | |
| Đường ray | Đường đôi, khổ 1.435 mm, xây mới toàn tuyến | public_source (press) | VOV; VietnamFinance |
| Điện khí hóa | Có | public_source (gov), do Sơn đọc | chưa có link |
| Khoảng cách giữa các ga | Tối thiểu ~30 km; trung bình 50–70 km | public_source (press) | VietnamFinance 2024; wiki.batdongsan.com.vn (thứ cấp). Không phải tàu nào cũng dừng mọi ga |
| Quy mô mỗi ga khách | 250–300 ha, 3 khu chức năng | public_source (press) | SGGP: khu đón tiễn/bãi đỗ xe, dịch vụ thương mại, đô thị dịch vụ |
| Tỷ lệ trên cao và hầm | ~70% | public_source (press), **cũ** | nhadautu.vn, theo nghiên cứu 2018 (1.545 km); ⏳ cần kiểm bản mới |
| Ga tiềm năng có thể bổ sung | Nghi Sơn, Chân Mây, La Gi, Cam Lâm | public_source (press) | SGGP; chỉ khi địa phương đủ nhu cầu |
| Tốc độ khai thác | 300 hoặc 320 km/h | ⏳ tham số | 300 theo wiki (Sơn); 320 theo đề xuất Bộ GTVT (VnExpress, đăng lại trên hatinh.gov.vn) |
| Thời gian Hà Nội–TP HCM | Tàu nhanh (dừng Vinh, Đà Nẵng, Nha Trang) 5h38; tàu dừng mọi ga 6h52 | public_source (wiki) | tính ở 300 km/h. VnExpress nêu khoảng 5,5 giờ |
| 3 depot | Depot bảo trì khẩn cấp; có thể xây thành nhà ga nếu cần; 1 depot phụ trợ cho ga Thủ Thiêm | public_source (wiki) | mặc định TẮT. Báo 2018 ghi 5 khu depot và 42 trạm bảo dưỡng: hai phiên bản kế hoạch khác nhau |
| Tốc độ stress | 500 km/h | `3gpp` | TR 38.913 §6.1.5 Table 6.1.5-1, đã đối chiếu ảnh ngày 2026-11-15 (mục 13, [#9]). |
| Song song cao tốc Bắc–Nam | Có (theo wiki Sơn đọc) | public_source (wiki) | ít nhất 4 ga sát nút giao/cao tốc (Phủ Lý, Ninh Bình, Vinh, Đà Nẵng) theo VietnamFinance; ⏳ chưa có tỷ lệ tuyến song song |

**Số suy ra (`derived`, làm tròn thô):**

- 5h38 = 20.280 s; 6h52 = 24.720 s.
- Vận tốc trung bình: tàu nhanh ~274 km/h; tàu dừng mọi ga ~224 km/h. Thấp hơn
  nhiều so với 300–350, tức phần lớn thời gian tàu đang tăng/giảm tốc hoặc dừng.
- Khoảng cách trung bình giữa các ga hành khách: 1.541 km / 22 khoảng ≈ 70 km.
- Độ dài một episode ga→ga: khoảng 15–19 phút, tức ~900–1.100 step nếu step 1 s.
  Rất thô, phụ thuộc lịch chạy và độ phân giải thời gian.
- Ở 350 km/h tàu đi ~97 m/s; ở 500 km/h ~139 m/s.

Lưu ý khi viết bài: đây là **phương án theo chủ trương đầu tư**, chưa phải thông
số của hệ thống đã vận hành.

### 5b. 23 ga hành khách (theo VietnamFinance, 03/10/2024)

Đơn vị hành chính theo bài viết tại thời điểm 2024, có thể đã đổi. Cấp xã/thị
trấn: 18 ga; cấp phường: 5 ga.

| # | Ga | Đơn vị (theo bài) | Ghi chú trong bài |
|---|---|---|---|
| 1 | Ngọc Hồi | xã, huyện Thanh Trì, Hà Nội | điểm đầu; cũng là ga hàng hóa |
| 2 | Phủ Lý | xã, TP Phủ Lý | gần nút giao cao tốc |
| 3 | Nam Định | xã Mỹ Hưng, huyện Mỹ Lộc | gần ga Đặng Xá hiện tại |
| 4 | Ninh Bình | xã Khánh Thượng, huyện Yên Mô | cách trung tâm ~7,5 km; ~1 km từ nút giao Mai Sơn |
| 5 | Thanh Hóa | xã, phía tây TP | |
| 6 | Vinh | xã Hưng Tây, huyện Hưng Nguyên | giữa cao tốc và tuyến tránh |
| 7 | Hà Tĩnh | xã Thạch Đài, huyện Thạch Hà | phía tây TP |
| 8 | Vũng Áng | xã Kỳ Hoa, huyện Kỳ Anh | cũng là ga hàng hóa |
| 9 | Đồng Hới | xã Nghĩa Ninh | cách trung tâm ~4,5 km |
| 10 | Đông Hà | phường Đông Lương | phía tây TP |
| 11 | Huế | xã Phú Mỹ, huyện Phú Vang | |
| 12 | Đà Nẵng | xã Hòa Sơn, huyện Hòa Vang | gần nút giao cao tốc |
| 13 | Tam Kỳ | phường Trường Xuân | gần tuyến tránh |
| 14 | Quảng Ngãi | phường Quảng Phú và xã Nghĩa Kỳ | phía tây TP |
| 15 | Bồng Sơn | xã Hoài Tân và thị trấn Bồng Sơn | |
| 16 | Diêu Trì | xã Phước An, huyện Tuy Phước | |
| 17 | Tuy Hòa | xã Hòa Thành, thị xã Đông Hòa | cách sân bay ~4,2 km |
| 18 | Diên Khánh | xã Diên Thạnh | cách trung tâm Nha Trang ~11 km |
| 19 | Tháp Chàm | phường Phước Mỹ | TP Phan Rang |
| 20 | Phan Rí | xã Phan Hòa, huyện Bắc Bình | cách trung tâm Phan Rí Cửa ~5 km |
| 21 | Mương Mán | xã Mương Mán | cách trung tâm Phan Thiết ~13,2 km |
| 22 | Long Thành | xã Bình Sơn, huyện Long Thành | khu vực trung tâm sân bay |
| 23 | Thủ Thiêm | phường An Phú, TP Thủ Đức | điểm cuối |

Ga hàng hóa thuần (ngoài phạm vi): Chu Lai, Vân Phong, Trảng Bom.

## 6. Hồ sơ tốc độ và mốc validate ✅

`v(x)`: dừng ở ga → tăng tốc → chạy đều → giảm tốc → dừng ở ga. Tốc độ tối đa
theo đoạn, gia tốc và giảm tốc là tham số (⏳ cần nguồn, không tự đặt số).

"350 km/h" nghĩa là core phải xử lý đúng tới ít nhất tốc độ này, không phải tàu
luôn chạy 350. Core phải đúng trên cả dải từ 0 đến 350.

Mốc validate: gần 0 (ở ga), tốc độ khai thác (300 hoặc 320), 350; 500 là điểm
stress, báo cáo rõ là ngoại suy. "Đúng" được định nghĩa bằng danh sách test cụ thể
(ví dụ Doppler tăng theo tốc độ, handover đủ điều kiện thì phải xảy ra, không có
UE nhảy vô lý giữa hai step), không phải lời hứa "100%".

## 7. Episode ✅

- Bắt đầu ở ga (v = 0), kết thúc khi tàu dừng ở ga kế tiếp. Baseline "dừng mọi
  ga" cho 22 chặng ứng với 23 ga.
- Độ đa dạng đến từ seed (traffic, UE, giờ trong ngày, thời gian dừng).
- ✅ Khóa 2026-10-08 (câu 8): episode không gồm thời gian dừng đầu/cuối (`dwell_tail`
  mặc định 0); UE khởi tạo đã kết nối vào cell RSRP tốt nhất ở t=0. Chi tiết ở mục 13.

## 8. Tàu và tải mạng ✅

- Một tàu tác nhân đi hết chặng. Tàu chiều ngược là **tải nền theo lịch cố định**.
- Đường đôi không làm tải tự nhiên gấp đôi. Tải một cell = số UE của các tàu đang
  nằm trong vùng phủ cell đó tại thời điểm đó.
- Số tàu trung bình trong một cell ≈ (số chuyến/giây mỗi chiều) × (thời gian một
  tàu ở trong vùng phủ) × số chiều. Ở đoạn chạy đều tàu ở trong vùng phủ chỉ vài
  chục giây; ở ga tàu dừng lâu hơn nhiều, nên xác suất hai tàu trùng nhau tại ga
  cao hơn. Thời gian dừng ở ga là tham số của lịch tàu nền.
- **Ví dụ minh họa (số chỉ để tính, không phải thông số):** vùng phủ dọc ray 2 km,
  tàu 97 m/s, mỗi chiều 10 phút một chuyến thì một tàu ở trong cell ~21 s và số
  tàu trung bình trong cell ≈ 2 × (1/600) × 21 ≈ 0,07. Tức tải bùng nổ ngắn rồi
  trống; đó là chỗ có cơ hội tiết kiệm năng lượng.
- Doppler và handover tính theo tốc độ tàu so với trạm, không cộng tốc độ hai tàu.
- Giả định: cell dọc tuyến phục vụ tàu, tải nền chỉ gồm tàu ngược chiều.
- ⏳ Cần số thật: tần suất chuyến mỗi chiều, sức chứa đoàn tàu (ra số UE mỗi tàu),
  thời gian dừng ở ga.

## 9. Ánh xạ địa hình ✅

Không ánh xạ 1-1 với các kịch bản mẫu. Mỗi **loại đoạn** lấy một profile làm
**tham chiếu** (chọn theo tên và đặc điểm; tham số từng profile ⏳ kiểm từ gói thi).

| Loại đoạn | Gồm | Profile tham chiếu | Ghi chú |
|---|---|---|---|
| Ga đô thị lõi | Thủ Thiêm | Dense Urban | chỉ 1 ga nằm trong khu đô thị lõi |
| Ga ven đô | 19 ga còn lại | Urban Macro | mặc định, chưa kiểm từng ga; phần lớn ga ở cấp xã/thị trấn |
| Ga xa trung tâm | Ninh Bình, Diên Khánh, Mương Mán | Rural | có số km trong bài; ngưỡng "xa" chọn tạm |
| Đoạn chạy đều | giữa hai ga | High Speed (bố trí tuyến tính) | mặc định |
| Highway | đoạn song song cao tốc | tham chiếu tuyến tính / đối chứng | UE xe ven cao tốc không tính |
| Vùng thưa/đồi núi | ⏳ chưa có nguồn | Extreme Rural | chỉ dùng khi có bằng chứng |
| Hầm | ⏳ chưa có profile | không có | cần nguồn |
| Indoor Hotspot | không dùng cho UE của tàu | kho ý tưởng | UE của tàu ở trong toa; sảnh ga là nhóm UE và lớp cell khác |

## 10. Xanh điện hóa (mô-đun có cổng)

- Lõi bắt buộc: giảm năng lượng tiêu thụ.
- Mô-đun xanh chỉ vào khi qua **cổng bằng chứng**: (a) có nguồn công khai về trạm
  dùng năng lượng tái tạo ở Việt Nam; (b) có công thức mô hình hóa có nguồn.
- Không phải trạm nào cũng có pin mặt trời, nên nếu vào thì là **tham số của kịch
  bản** (trạm có/không có), không phải giả định chung.
- Không đủ bằng chứng thì chuyển thành hướng mở rộng.
- Thời điểm quyết định: sau khi xong bảng thông số (Tầng 5).

## 11. Câu hỏi mở của Tầng 4 (đã khóa 8/8, 2026-10-08)

> Giữ nguyên danh sách câu hỏi để truy vết; quyết định từng câu nằm ở mục 13.

1. **Điều khiển theo từng cell** hay một mức chung. Bài toán tàu cần phân biệt cell
   phía trước tàu (phải sẵn sàng) với cell phía sau (có thể giảm).
2. **Độ phân giải thời gian.** Step 1 s ứng với 97–139 m/s là ~100–140 m mỗi step;
   handover cần timer nhỏ hơn step, nên có thể phải tách step vật lý khỏi step điều
   khiển.
3. **Sleep/tắt cell:** có hay không; nếu có cần nguồn cho công suất sleep và độ trễ
   đánh thức. Nếu không có sleep mà công suất nền chiếm phần lớn thì mức tiết kiệm
   có thể nhỏ.
4. **Timing của action:** có hiệu lực ngay hay từ step kế tiếp (kiểm từ gói thi).
5. **Kết nối:** serving cell bền, handover, drop/reconnect; mức 2 cần.
6. **Cấu trúc tuyến:** cầu cạn, mặt đất, hầm (nguồn ~70% trên cao và hầm là cũ) ảnh
   hưởng mô hình kênh.
7. **Vị trí BTS dọc tuyến** (`project_assumption`): cần quy tắc bố trí, nêu rõ trong
   bài.
8. **Khởi tạo kết nối UE** lúc bắt đầu chặng và việc có gồm thời gian dừng đầu/cuối.

## 12. Việc cần tìm nguồn hoặc kiểm tra

| ID | Việc | Ai |
|---|---|---|
| A | Tần suất chuyến mỗi chiều | Sơn đọc / Claude tìm khi được nhờ |
| B | Sức chứa đoàn tàu (số UE mỗi tàu) | như trên |
| C | Thời gian dừng ở ga | như trên |
| D | Tốc độ khai thác: 300 hay 320 | như trên |
| E | Đối chiếu riêng tư trường `ueSpeed` trong JSON High Speed của gói thi | ✅ đã đối chiếu 2026-10-08; Sơn spot-check còn chờ |
| F | Gia tốc / giảm tốc của đoàn tàu | ⏳ |
| G | Băng tần 5G được cấp ở Việt Nam, quy chuẩn kỹ thuật, cấu hình trạm thực tế của nhà mạng | ⏳ cần nguồn công khai (một phần: TS 38.104 V19.4.0 Table 6.2.1-1 cho trần công suất theo loại trạm) |
| H | Chọn một baseline 3GPP release/version. Có thể có kịch bản tàu cao tốc và mốc 500 km/h ở TR 38.913 và các phụ lục HST; **chưa kiểm** | ⏳ |
| I | Nguồn về trạm dùng năng lượng tái tạo (cổng ở mục 10) | ⏳ |
| J | Tỷ lệ tuyến chạy song song cao tốc Bắc–Nam (wiki) | Sơn |
| K | Tỷ lệ cầu cạn/hầm trong bản quy hoạch mới; nguồn cho profile hầm và vùng thưa/đồi núi | ⏳ |
| L | Số depot: 3 (wiki) hay 5 (báo 2018) | Sơn; tác động thấp vì mặc định TẮT |
| M | Tên tỉnh/đơn vị hành chính và số tỉnh sau sáp nhập | ⏳ khi viết bài |
| N | Trạm dọc đường sắt Việt Nam: chuyên dụng hay dùng chung với mạng công cộng | ⏳ |
| O | Đặt mốc ngày quyết định kích hoạt đường lui | Sơn |
| P | Từ gói thi: timing của action, có/không sleep cell, hành vi handover, tham số các profile dùng ở mục 9 | ✅ xong 2026-10-17: bản phân tích gói thi vòng online (tài liệu riêng tư, không đưa vào repo công khai) |
| Q | Cách vòng thi online phát tài liệu: link Drive gán trên nền tảng thi, ai có link đều tải được (theo Sơn). ⏳ Còn lưu lại link, ngày và ảnh chụp thông báo/điều khoản vào ghi chú riêng tư | Sơn |
| R | Khoảng lệch tham số của các file test (Test-1: tải và người dùng); ghi trước khi train | ✅ Indoor xong 2026-10-18: số UE mỗi trạm 10→11, `traffic_scale` 1,0→1,1, tốc độ UE 3→5 km/h (PRB cao điểm ≈ 0,91); **KB 2 (khai báo 2026-11-15, khóa tạm 🟡):** `n_ue_per_trxp` 10 → 11 theo schema 0.4.0 (số UE mỗi TRxP của lớp nền), `traffic_scale` 1,0→1,1, tốc độ UE nhóm trong nhà 3→5 km/h và nhóm ngoài trời 30→50 km/h (PRB cao điểm ≈ 0,91); các kịch bản khác ⏳ |
| S | Nguồn cho `t_wake`, `nf_db`, `sinr_min_db` và hệ số mô hình CPU (thông số chip nhà mạng là bí mật doanh nghiệp, nên mô hình CPU là tự đặt); Sơn tự xem các công ty lớn dùng chip gì và có công thức công khai nào không | Sơn ⏳. **Cập nhật 2026-11-15:** `nf_db` = 9 dB ✅ nâng nhãn `3gpp` (TR 38.913 Table 7.10.1-2 và TR 36.872); `sinr_min_db` giữ `project_assumption` (TS 38.133 Table 8.1.1-1 chỉ cho BLER 10% / 2%, không có số dB); `t_wake` ⏳ nguồn TR 38.864 chưa rõ đơn vị; giá trị KB 2 xem P21; CPU: tự đặt, không tìm nguồn **Cập nhật 2026-11-22:** `t_wake` đã tra TR 38.864 V18.1.0 §5.1 Table 5.1-4: chỉ có tổng thời gian vào/ra ngủ (deep 50 ms / 10 s, light 6 ms / 640 ms), không có 1 s riêng cho pha đánh thức; giữ `project_assumption`, quét 0 đến 10 s. |
| T | Kiểm `n_rb` = 273 (100 MHz, SCS 30 kHz) ở bảng RB của TS 38.104; kiểm bìa version TR 38.901 j50 và TR 38.913 | Sơn ⏳. **Cập nhật 2026-11-15:** `n_rb` ✅ 106 / 216 / 273 khớp bảng RB TS 38.104 (Sơn dán lại bảng); bìa version ✅ TR 38.901 = V19.5.0, TR 38.913 = V19.0.0. K2-4: TS 38.104 Table 5.3.5-1 ✅ ảnh xác nhận 100 MHz ở n77/n78/n79 với SCS 30 hoặc 60 kHz. [CHỜ SƠN GHÉP TAY] Phần sửa riêng của hàng T ở bản 5.2. |
| U | Tham số handover Indoor: A3 offset, hysteresis, TTT (Tầng 4 câu 5, nhãn `3gpp` còn ⚠️) | ✅ Indoor đồng bộ KB 2 (2026-11-20). **KB 2 khóa tạm 2026-11-15:** A3 offset 3 dB, hysteresis 1 dB, TTT 320 ms, bias micro 0; cơ chế A3, dải INTEGER và danh sách `timeToTrigger` ✅ đã đối chiếu (TS 38.331 V19.4.0) |
| V | Ngưỡng PRB (KPI), độ dài episode Indoor, `physics_step_s` (test hội tụ), mô hình di chuyển UE trong phòng | ✅ Indoor đồng bộ KB 2 (2026-11-20). **KB 2 khóa tạm 2026-11-15:** `physics_step_s` 0,04 s (test hội tụ so với 0,02 và 0,01), `episode_length_s` 600, UE đi thẳng hướng ngẫu nhiên và phản xạ ở biên; ngưỡng PRB 95% khóa chung 2026-10-20 (quét 85 / 90 / 95, bắt buộc) |
| W | RRH–ray 5 m hay 100 m: TR 38.913 §6.1.5 ghép 100 m với layout 4 GHz (ISD 1732 m, 2 TRxP mỗi RRH) và 5 m với layout 30 GHz (3 RRH mỗi BBU, 1 TRxP mỗi RRH); mặc định ở nhật ký 2026-10-08 (câu 7) đang trộn hai layout. Mở cho KB 8, chưa quyết. | ⏳ ảnh hưởng High Speed (KB 8). **2026-11-15:** dữ kiện ✅ ảnh TR 38.913 Table 6.1.5-1 (100 m ↔ layout quanh 4 GHz; 5 m ↔ layout quanh 30 GHz, 3 RRH mỗi BBU, 1 TRxP mỗi RRH); quyết định vẫn mở |
| X | Mô hình công suất EARTH: hàng RRH lệch giữa Table I (754,8 W cho 6 chuỗi) và Table II (84 + 2,8 × 20 = 140 W mỗi chuỗi); kiểm lại khi làm High Speed | ⏳ **2026-11-12:** ảnh Table I và II xác nhận độ lệch 125,8 / 140 W mỗi chuỗi; lời giải "mô hình linh kiện vs xấp xỉ tuyến tính" chỉ là suy luận của NotebookLM, chưa trích từ bài; kiểm lại khi làm KB 8 |
| Y | Nguồn gốc cách rải UE theo cụm và small cell để nâng nhãn K2-3 (TR 36.872 V12.1.0) | ✅ ảnh 2026-11-11; dẫn nguồn đúng (2026-11-15): Annex A, §A.1.1 "Scenario 1", trang 75–76, bảng giả định không đánh số ("Table A.1-1" trong bản là dẫn sang TR 36.819). Micro–macro 75 m giữ `project_assumption` |
| Z | Chiều cao UT của UMa và UMi theo TR 36.873 (P18) | 🟡 Sơn chọn nâng cấp 2026-11-17 theo TR 36.873 V12.7.0 Table 6-1. Ngoài trời n_fl = 1; trong nhà n_fl ~ U(1, N_fl), N_fl ~ U(4, 8); h_UT = 3(n_fl − 1) + 1,5 m. Quyết định 2026-11-12 bị đảo bởi dòng ngày 2026-11-17. Mọi UE 1,5 m giữ làm quét độ nhạy. |
| AB | Scheduler (S3); ánh xạ SINR → hiệu suất phổ (S4) | 🟡 Khóa tạm 2026-11-17. S3: max-min theo nhu cầu, PRB là số thực và backlog dồn sang physics step sau (`scheduler_policy`). S4: truncated Shannon (TR 36.942 V19.0.0 Annex A.2 Table A.1, DL; áp cho NR là `project_assumption`). Bảng CQI TS 38.214 Table 5.2.2.1-2 dùng kiểm chéo. Xem khóa JSON và giá trị tại mục 13. |
| AC | Tài liệu và mục chứa định nghĩa TRxP (K2-5) | ✅ 2026-11-15: ảnh TR 38.913 Clause 3.1, không có chữ "sector"; "macro TRxP = sector" giữ `project_assumption` |
| AD | O2I cho KB 2 (P2) | TR 38.901 V19.5.0 Table 7.4.3-3 cho cả macro và micro (PL_tw 20 dB, PL_in = 0,5·d2D-in với d2D-in 0–25 m riêng từng link, σ_P 0, σ_SF 7 dB); ✅ ảnh bảng; câu "should be used" ✅ (Codex đọc bản gốc, §7.4.3.1 trang 40). P2 đóng hẳn (2026-11-20). |
| AE | Công suất phát và dải động KB 2 (P6) | 🟡 khóa tạm 2026-11-15: `tx_max_dbm` macro 46 (`3gpp`: TR 38.913 Table 7.10.1-2, TR 36.873 Table 6-1), micro 38 (TS 38.104 Table 6.2.1-1, Medium Range); `tx_dynamic_range_db` 20; quét macro 46 / 49 / 56, micro 38 / 41 (49 và 56 vượt miền EARTH: ngoại suy) |
| AF | Hàng EARTH macro và micro (P7) | 🟡 khóa tạm 2026-11-12: macro n_trx 2, P0 130 W, P_sleep 75 W, Δp 4,7; micro n_trx 2, P0 56 W, P_sleep 39 W, Δp 2,6 (`public_source (paper)`; chọn hàng theo lớp là `project_assumption`); hàng RRH xem X |
| AG | Traffic, CPU, QoS KB 2 (P8) | 🟡 khóa tạm 2026-11-15: 10 UE mỗi macro TRxP ứng 0,75 PRB tại macro-only; CPU giữ 5 tham số Indoor; drop 1%, latency 50 ms. Mbps mỗi UE do core suy ra theo S3, S4 (AB); ngưỡng PRB 95% khóa chung 2026-10-20 (quét 85 / 90 / 95, bắt buộc) |
| AH | Shadow fading tương quan và penetration loss (P10) | 🟡 khóa tạm 2026-11-12: d_cor UMa 37 / 50 / 7 m, UMi-SC 10 / 13 / 7 m (LOS / NLOS / O2I); R(Δx) = exp(−Δx/d_cor) ✅ (§7.4.4, Codex); xe hơi μ 9 dB, σ_P 5 dB ✅ (§7.4.3.2). Còn thiếu: penetration loss toa tàu (không có ở §7.4.3), làm ở KB 4 và KB 8 |
| AI | Handover KB 2 (P13) | 🟡 khóa tạm 2026-11-15: A3 offset 3 dB, hysteresis 1 dB, TTT 320 ms, bias micro 0; quét offset 1 / 3 / 6, hysteresis 0 / 1 / 2, TTT 160 / 320 / 640, bias micro 0 / 8. Các KB khác ⏳, riêng theo tốc độ |
| AJ | `physics_step_s`, độ dài episode, di chuyển UE KB 2 (P15) | 🟡 khóa tạm 2026-11-15: 0,04 s (ước chung lớn nhất của 320 ms và 1000 ms), `episode_length_s` 600; các KB khác ⏳ |
| AK | RLF, áp chung 8 kịch bản | 🟡 khóa tạm 2026-11-15: `rlf_timer_s` 1,0 (T310), `rlf_n310` = `rlf_n311` = 1 (mặc định TS 38.331 §9.2.3); in-sync khi SINR ≥ `sinr_min_db` + 2 dB (quét 0 / 2 / 4) |
| S1 | UL (đường lên): core Indoor có tính UL không; scope DL-only | ✅ Chọn A: DL-only, `project_assumption` (2026-11-20) |
| S2 | Công suất dùng chung cấp site (điều hòa, BBU): có mô hình không; scope OUT, ghi giới hạn | ✅ Chọn A: công suất dùng chung cấp site OUT, tính điện theo cell, `project_assumption` (2026-11-20) |
| P20 | Hệ số P_LOS UMa và UMi-SC (TR 38.901 Table 7.4.2-1) | ✅ 2026-11-22: Codex đọc bản Word TR 38.901 V19.5.0 §7.4.2 và đối chiếu ảnh Sơn gửi. P_LOS = 1 khi d2D-out ≤ 18 m; ngoài đó hệ số suy giảm 36 m (UMi-SC) và 63 m (UMa); UMa có C′(h_UT) = 0 khi h_UT ≤ 13 m, ((h_UT − 13)/10)^1,5 khi 13 < h_UT ≤ 23 m. Hết chặn SRS. |
| P21 | `t_wake_s` KB 2 = 1 s | ✅ Sơn chốt 2026-11-18 (D7); nguồn TR 38.864 vẫn chưa rõ |
| P22 | Schema 0.4.0 | ✅ dựng 2026-11-18; còn chạy test trên máy Sơn |

### Sổ đăng ký tài liệu

Các phiên bản dưới đây được ghi trong v11. Sơn kiểm bìa các bản hiện chỉ xác nhận trong notebook.

| Tài liệu | Version | Dùng cho | Trạng thái |
|---|---|---|---|
| TS 38.331 | V19.4.0 | event A3, RLF (T310, N310, N311) | ✅ trong notebook |
| TS 38.133 | V19.6.0 | Qin/Qout | ✅ V19.6.0 (2026-09), Release 19: ảnh Table 8.1.1-1 (Sơn gửi 2026-11-15) |
| TS 38.214 | V19.5.0 | bảng CQI (Table 5.2.2.1-2) | ✅ trong notebook |
| TR 38.864 | V18.1.0 | ngủ nhiều mức, `t_wake` | ✅ trong notebook; chưa dùng |
| TR 36.873 | V12.7.0 | chiều cao UT (Clause 6, Table 6-1) | ✅ trong notebook |
| TS 38.101-1 | V19.7.0 | phía UE | ✅ trong notebook; chưa dùng |
| TS 38.211, TS 38.215, TR 38.802, TR 36.942 | V19.5.0, V19.4.0, V14.2.0, bản j00 | dự phòng (đo lường, link budget, truncated Shannon) | ✅ trong notebook; chưa dùng |

## 13. Nhật ký quyết định

| Ngày | Quyết định |
|---|---|
| 2026-09-19 | Định nghĩa lại bài toán: AI điều khiển BTS 5G tiết kiệm năng lượng, kịch bản trọng tâm ĐSTĐC Bắc–Nam, bối cảnh Việt Nam; NCKH → KLTN |
| 2026-09-19 | 350 km/h là mức tối thiểu của tốc độ tối đa core phải xử lý đúng; 500 km/h là stress; tốc độ là hàm theo vị trí |
| 2026-09-19 | Xanh điện hóa: có cổng bằng chứng, quyết sau Tầng 5 |
| 2026-09-19 | Bài toán mức 2 liên tục; 1 episode = 1 chặng ga→ga |
| 2026-09-19 | Baseline 23 ga hành khách; 3 depot tùy chọn, mặc định TẮT |
| 2026-09-19 | 1 tàu tác nhân + tàu chiều ngược làm tải nền theo lịch cố định |
| 2026-09-19 | Ngoài phạm vi: ga hàng hóa, tàu hàng, UE xe ven cao tốc, Indoor sảnh ga (vào kho) |
| 2026-09-19 | Ánh xạ địa hình theo loại đoạn; profile chỉ làm tham chiếu |
| 2026-09-19 | Câu hỏi nghiên cứu hai mức; mức 1 = chạy riêng từng kịch bản đã validate |
| 2026-09-19 | Mốc validate tốc độ: gần 0, tốc độ khai thác, 350; 500 stress |
| 2026-09-19 | Đóng Tầng 3 |
| 2026-09-19 | Rebuild 100%; bộ thông số riêng xây từ nguồn công khai; không đưa file gốc của cuộc thi cho bên thứ ba |
| 2026-09-19 | Core hoàn thiện và đóng băng trước, AI chỉ chạy trên bản core đã đóng băng; trọng tâm nghiên cứu là AI agent |
| 2026-09-19 | Dọn lại hai file cho đứng một mình; bỏ các dẫn chiếu tài liệu cũ |
| 2026-09-19 | Không gửi email hỏi Ban tổ chức; tự xây bộ dữ liệu riêng và giữ các quy tắc phòng ngừa (không đưa file gốc cho ai, phân tích giữ riêng tư, viết từ đặc tả riêng) |
| 2026-09-19 | Tài liệu đang có thuộc vòng thi online (theo Sơn, phát rộng hơn); dữ liệu vòng chung kết là bí mật, không dùng |
| 2026-09-19 | Tài liệu vòng online được gán link Drive trên nền tảng thi, ai có link đều tải được (theo Sơn); chuyển sang cuộc trò chuyện mới để làm Tầng 4 |
| 2026-10-08 | Bậc thang mức 1 = C (bậc thang, mỗi bậc là một bản core đóng băng) |
| 2026-10-08 | Tầng 4 câu 1: điều khiển theo từng cell, không phải một mức chung cho cả dải |
| 2026-10-08 | Tầng 4 câu 2 (khóa tạm, `project_assumption`): tách physics step nhỏ và control step, là tham số theo kịch bản. Indoor control step 1 s; High Speed mặc định 1 s kèm ablation control step nhỏ hơn. Số physics step chốt bằng test hội tụ |
| 2026-10-08 | Tầng 4 câu 3: mỗi cell có 2 trạng thái bật/ngủ cộng thời gian đánh thức `t_wake`; `P_sleep`, `t_wake` tìm nguồn công khai, không có thì `project_assumption` kèm quét độ nhạy |
| 2026-10-08 | Tầng 4 câu 4 (`project_assumption`): action chọn ở đầu control step, có hiệu lực từ physics step đầu tiên và giữ suốt step; không thêm trễ nhân tạo, chỉ có trễ vật lý (`t_wake`, timer handover). Lệnh ngủ có hiệu lực ngay, lệnh đánh thức bắt đầu đếm `t_wake` |
| 2026-10-08 | Tầng 4 câu 5 (`3gpp`, ⚠️ kiểm A3/TTT): mỗi UE có trạng thái kết nối riêng; handover theo A3 + TTT đếm theo physics step; thành công/thất bại do điều kiện vật lý, không bốc xác suất tự đặt. UE ở cell sắp ngủ bị forced handover sang cell lân cận; không có đích thì tính là drop |
| 2026-10-08 | Tầng 4 câu 6: mô hình kênh cắm theo profile, mỗi profile một công thức có nguồn (ứng viên TR 38.901, TS 38.141 ⚠️). High Speed chia đoạn mặt đất/cầu cạn với xác suất LOS cao. Doppler `f_d = v·f_c/c` (`derived`), mức ảnh hưởng lên SINR để Tầng 5. Hầm vào kho ý tưởng, không vào bản core đầu |
| 2026-10-08 | Tầng 4 câu 7 (`project_assumption`): site đặt đều theo `ISD(x)` (mặc định hằng số 1.732 m, ablation 500 m), một phía ray, mỗi site 2 sector (phía trước/phía sau). Khoảng cách tới ray mặc định 5 m theo 3GPP ⚠️ (kiểm bản gốc), ablation 100 m. Site đầu tại ga xuất phát. ISD dày hơn ở ga vào kho **Dữ kiện layout được đối chiếu ngày 2026-11-15 [#9]; quyết định áp dụng cho KB 8 xem mục 12 (W) và mục 14.** |
| 2026-10-08 | Tầng 4 câu 8 (`project_assumption`, áp dụng cho cả 8 kịch bản): UE khởi tạo đã kết nối vào cell RSRP tốt nhất ở t=0 (dưới ngưỡng thì không kết nối), mọi cell bật, không warm-up, KPI chấm từ step đầu. Episode không gồm thời gian dừng đầu/cuối (`dwell_tail` mặc định 0); kết thúc khi v = 0 tại ga cuối |
| 2026-10-08 | Đóng Tầng 4 (8/8). Bước tiếp theo: Tầng 5 (bảng thông số), bắt đầu từ Indoor |
| 2026-10-08 | Bộ thông số chạy bằng số riêng từ nguồn công khai (`configs/`); số của gói thi chỉ để đối chiếu, giữ ở thư mục riêng tư. Tham số không có nguồn: `project_assumption` kèm quét độ nhạy |
| 2026-10-08 | Thiết kế test: mỗi kịch bản có file train và file test cùng schema, test lệch một nhóm tham số (8 cặp). Test-1 lệch tải và người dùng (số UE, λ, peak, tốc độ UE). Khai báo tham số lệch và biên độ trước khi train, không chỉnh sau khi xem kết quả. Seed chỉ để lấy sai số (≥ 10 seed), không dùng để tạo độ khó |
| 2026-10-15 | Tầng 5, kênh vô tuyến: dùng 3GPP TR 38.901 bản j50 (Rel-19) làm chuẩn duy nhất (đã đối chiếu Rel-17, công thức Indoor không đổi); Indoor dùng InH-Office baseline và P_LOS Open office, nhãn `3gpp`. Suburban macro chưa làm |
| 2026-10-15 | Tầng 5, bảng tham số: một khung chung cho 8 kịch bản theo thứ tự TR 38.913 §6.1.1–6.1.8 (hoán đổi Highway và High speed); ô không áp dụng là `null`; Indoor điền trước rồi tạo JSON Indoor; `cellRadius` giữ tạm, chờ quét gói thi |
| 2026-10-15 | Ngoài phạm vi: TR 38.913 §6.1.9–6.1.12 (Connected Car, Air to Ground, Light aircraft, Satellite). Hầm giữ ở kho ý tưởng #10 |
| 2026-10-17 | Hoàn tất bản phân tích gói thi vòng online (tài liệu tham chiếu hành vi, giữ riêng tư); không còn đợt quét gói thi nào chờ |
| 2026-10-18 | Tầng 5, Indoor, hình học: chiều cao anten trạm 3 m, người dùng 1 m, phòng 120 × 50 × 3 m, 12 trạm xếp 2 hàng × 6 (x = 10 + 20k m, y = 15 và 35 m), khoảng cách 2D tối thiểu trạm–người 0, người dùng rải đều (TR 38.901 j50, Table 7.2-2 và Figure 7.2-1, `3gpp`). Bỏ `cell_radius_m` (null), thay bằng `room_size_m` |
| 2026-10-18 | Tầng 5, Indoor: `tx_max` = 23 dBm, nhãn `project_assumption` (chưa có căn cứ cứng Indoor thuộc Local Area BS), hiểu là tổng công suất phát của cả cell; nằm dưới trần 24 dBm của Local Area BS (TS 38.104 V19.4.0, Table 6.2.1-1); quét 20–24 dBm |
| 2026-10-18 | Tầng 5, Indoor: `tx_min` suy ra từ `tx_dynamic_range_db` = 20 dB (tx_min = 3 dBm), `project_assumption`; là biên dưới của không gian hành động, không phải giới hạn vật lý; bắt buộc quét 10/20/30 dB khi cài core. TS 38.104 mục 6.3.3 (dải động tổng) đo chênh giữa toàn băng và 1 RB nên không dùng làm sàn |
| 2026-10-18 | Tầng 5, công suất Indoor: mô hình EARTH (Auer 2011, IEEE Wireless Commun. 18(5)), hàng Pico (chọn Pico là `project_assumption`): `n_trx` = 2, P0 = 6,8 W và Psleep = 4,3 W mỗi chuỗi, `power_slope` = 4,0, `t_wake_s` = 1 (`project_assumption`, quét 0–10 s). Số EARTH là LTE 2010, chỉ dùng cấu trúc mô hình |
| 2026-10-18 | Tầng 5, QoS Indoor: ngưỡng drop = 1%, latency = 50 ms, `project_assumption` + quét độ nhạy |
| 2026-10-18 | Tầng 5, CPU Indoor (`project_assumption`, quét độ nhạy; thông số chip nhà mạng là bí mật doanh nghiệp nên mô hình tự đặt, không chép công thức gói thi): cpu = cpu_idle + (cpu_design − cpu_idle) × [w·PRB/PRB_design + (1−w)·UE/UE_design], cpu_idle 10%, cpu_design 60%, w 0,5, ngưỡng 85%, không chặn ở 95%, cell ngủ không tính CPU |
| 2026-10-18 | Tầng 5, băng thông Indoor: một sóng mang 100 MHz, SCS 30 kHz (273 RB), `project_assumption`; 200 MHz của TR 38.913 giữ làm ghi chú yêu cầu tối đa. ⚠️ Chưa kiểm bảng RB của TS 38.104 |
| 2026-10-18 | Tầng 5, quy tắc bảng thông số: giá trị suy ra được từ đầu vào thì không lưu cứng; JSON lưu đầu vào, core tự tính; giá trị tính tay dùng làm test đối chiếu. Indoor: `nf_db` = 9 và `sinr_min_db` = −6 (`project_assumption`); nhiễu nền và ngưỡng kết nối RSRP (≈ −126 dBm) là giá trị suy ra |
| 2026-10-18 | Tầng 5, traffic Indoor: mốc thiết kế mức dùng PRB lúc cao điểm = 0,75 (`project_assumption`, quét 0,60 và 0,80), hiểu là tải thiết kế ở 10 UE mỗi trạm; Mbps mỗi người dùng suy ra từ mốc này. Hồ sơ tải ba mức 0,2 / 0,5 / 1,0 so với cao điểm (`project_assumption`), mỗi episode chọn một mức theo seed |
| 2026-10-18 | Tầng 5, Test-1 Indoor (khai báo trước khi train; thay cho phương án 14 UE / 0,80 / 5 km/h vì chồng chéo giữa số UE và mục tiêu PRB): `n_ue_per_trxp` 10→11, `traffic_scale` 1,0→1,1, `ue_speed_kmh` 3→5; PRB cao điểm ≈ 0,91. Hai file `indoor_train.json` và `indoor_test1.json` cùng schema, test tự động kiểm hai file chỉ khác ở các khóa trong `shifted_params`; commit và gắn tag Git trước khi train; seed nằm ở file cấu hình chạy, không nằm trong file kịch bản |
| 2026-10-18 | Đóng cột Indoor của Tầng 5 (còn mở: handover A3/TTT, ngưỡng PRB, độ dài episode, `physics_step_s`, kiểm `n_rb`; xem mục 12). Bước tiếp theo: kịch bản 2 (Dense urban) theo thứ tự mục 4 |
| 2026-10-19 | Tầng 5, cấu trúc JSON kịch bản: đổi sang cấu trúc phẳng, gọn (schema 0.2.0; đơn vị trong tên khóa, `_pct` là phần trăm, `_ratio` là tỉ lệ 0–1; mọi khóa đều có tác dụng); nhãn nguồn, tham chiếu, lý do chuyển sang file ghi chú `indoor_params_notes.md` (mỗi khóa JSON đúng một dòng, test tự động kiểm); khoảng quét độ nhạy thuộc cấu hình thí nghiệm. `design_peak_prb` đổi tên thành `design_peak_prb_ratio`. Kế hoạch: làm SRS, rồi docs, rồi code một mạch |
| 2026-10-20 đến 2026-10-22 | [CHỜ SƠN GHÉP TAY] 6 dòng nhật ký của bản 5.2 (2 dòng 2026-10-20, 3 dòng 2026-10-21, 1 dòng 2026-10-22). |
| 2026-10-31 | Tầng 5, KB 2 (Dense urban): làm cả 2 lớp (macro lục giác ISD 200 m + micro random drop, 3 micro TRxP mỗi macro TRxP). Thứ tự: macro trước, micro sau. KB 2 chỉ đóng khi cả hai lớp đủ mọi thông số có nhãn nguồn. Schema 0.4.0 (danh sách lớp cell) được chốt ngày 2026-11-18; dòng này ghi kế hoạch tại thời điểm 2026-10-31. |
| 2026-11-01 | Tầng 5, KB 2: micro dùng UMi-Street Canyon, macro dùng UMa (TR 38.901 j50; ánh xạ lớp → mô hình là project_assumption, §6.1.2 không nêu mô hình). "Macro TRxP" = mỗi sector: mỗi site 3 macro + 9 micro = 12 cell; micro_per_macro_trxp = 3 là tham số (NOTE 4 §6.1.2: 6 hoặc 10 không bị loại trừ), project_assumption, ⚠️ chưa kiểm bản gốc. |
| 2026-11-02 | Tầng 5, KB 2, K2-1: tần số 4 GHz cho cả macro và micro (giá trị ~4 GHz: 3gpp, TR 38.913 §6.1.2; việc dùng một tần số chung cho hai lớp: project_assumption); 30 GHz cho micro (và/hoặc macro) vào Idea_Bin #15. Tần số là khóa riêng của từng lớp (schema 0.4.0) nên thêm 30 GHz sau không phải viết lại. |
| 2026-11-02 | Tầng 5, KB 2, K2-2 (khóa tạm): n_ue_per_macro_trxp = 10, tính chung cả vùng của một macro TRxP (gồm UE rải đều và UE theo cụm): 30 UE mỗi site, 2,5 UE mỗi cell. Số 10: 3gpp (§6.1.2 NOTE 6); cách đọc "theo vùng macro": project_assumption. NOTE 7 không tồn tại trong TR 38.913 V19.0.0 (hàng User distribution dẫn NOTE6, NOTE7 là tham chiếu treo). Quét 20 theo NOTE 6; điểm stress 10 mỗi TRxP tính cả micro. |
| 2026-11-02 | Tầng 5, KB 2, K2-4 (khóa tạm): một sóng mang 100 MHz, SCS 30 kHz, 273 RB như Indoor (project_assumption; n_rb ⚠️ chưa kiểm bảng TS 38.104). 200 MHz của §6.1.2 là aggregated; NOTE 2 yêu cầu mô tả cách quy đổi lên băng lớn kèm giới hạn công suất (việc của bài viết). |
| 2026-11-02 | Tầng 5, KB 2, K2-7: dùng Step 2 của §6.1.2 (KPI năng lượng thuộc nhóm KPI còn lại theo cách đọc NOTE 3, project_assumption); 80% trong nhà 3 km/h, 20% ngoài trời 30 km/h (3gpp). Biến thể chỉ một lớp macro (micro_per_macro_trxp = 0) làm đối chứng. Lệch với 3GPP: baseline là full buffer, dự án dùng hồ sơ tải 3 mức non-full-buffer như Indoor. |
| 2026-11-02 | Tầng 5, KB 2, K2-3 (khóa tạm): UE theo cụm quanh micro: 2/3 UE trong cụm, 1/3 rải đều vùng macro; bán kính cụm 40 m; micro random drop đều trong từng sector, 3 micro mỗi sector, bốc một lần mỗi episode theo seed; khoảng cách tối thiểu micro-macro 75 m, micro-micro 40 m; 80/20 trong nhà/ngoài trời áp cho cả hai nhóm; chọn cell theo RSRP cao nhất. Toàn bộ project_assumption, ⚠️ nguồn thứ cấp (bản nháp TR 36.843, bài báo small cell; chưa có bản gốc TR 36.872), kèm quét độ nhạy. **Các thông số rải UE theo cụm được cập nhật ở dòng K2-3 ngày 2026-11-12.** |
| 2026-11-02 | Tầng 5, KB 2, K2-6: 7 site lục giác, chưa wrap-around, kèm kiểm tra cuối ở 19 site; nếu hai kết quả chênh nhiều thì mới làm wrap-around. 84 cell, 210 UE (Test-1: 231). project_assumption. |
| 2026-11-02 | Tầng 5, KB 2, K2-5: TRxP là điểm thu phát/mảng ăng-ten phủ một khu vực (sector); một site có thể có nhiều TRxP hoặc 1 (định nghĩa do Sơn cung cấp, ⚠️ chưa ghi tài liệu/mục). Ủng hộ cách đọc macro TRxP = sector: 12 cell mỗi ô macro (3 macro + 9 micro); viết "ô macro", không viết "site". |
| 2026-11-02 | Scope simulator (mức trừu tượng): mạng của một nhà mạng đơn lẻ, bỏ mạng ngoài (backhaul, lõi, nhiều nhà mạng, nhiễu ngoài vùng); agent điều khiển mức cell; có scheduler ở mức bước vật lý, HARQ OUT; OUT: MIMO/búp sóng, fast fading, CU/DU/RU kèm trễ lệnh, ngủ nhiều mức, URLLC/mMTC/slicing, pin UE; chờ kiểm: UL (có/không), công suất dùng chung cấp site. Ghi chú: không viết "simulator của Viettel". |
| 2026-11-12 | Tầng 5, KB 2: cập nhật gói UE theo cụm (K2-3) theo TR 36.872 V12.1.0 (LTE Rel-12, 2013; Sơn gửi ảnh 2026-11-11, số mục/bảng chưa ghi). Giữ 2/3 UE trong cụm, 1/3 rải đều toàn vùng macro, 80% trong nhà và 20% ngoài trời (nâng nhãn 3gpp). Bán kính rải UE trong cụm 70 m (trước đó 40 m từ nguồn thứ cấp; quét thêm 40 m). Khoảng cách tối thiểu micro–micro 20 m (trước đó 40 m), macro–UE 35 m (3gpp). micro–UE giữ 10 m (TR 38.901 UMi; TR 36.872 ghi 5 m). micro–macro giữ 75 m (project_assumption, quét 50–75 m) vì 105 m của TR 36.872 (macro–tâm cụm) gắn với ISD 500 m, ở ISD 200 m chỉ ≈ 3,7% diện tích ô cách macro từ 105 m (derived). Cấu trúc cụm 4–10 small cell của TR 36.872 không sao chép, chỉ mượn số. Khóa tạm 🟡. |
| 2026-11-12 | Tầng 5, KB 2: P10 khóa tạm (Sơn: "tạm chốt đến #2"). Correlation distance của shadow fading lấy từ TR 38.901 Table 7.5-6 Part-1 (trang 53, hàng SF): UMa 37 / 50 / 7 m, UMi-Street Canyon 10 / 13 / 7 m (LOS / NLOS / O2I). Link macro dùng cột UMa, link micro dùng cột UMi-SC theo trạng thái LOS/NLOS của link; UE trong nhà dùng cột O2I (7 m). Nhãn 3gpp; việc ánh xạ lớp → cột theo mô hình kênh đã chọn (2026-11-01). Công thức dùng correlation distance vẫn chưa kiểm (⚠️). Khóa tạm 🟡. |
| 2026-11-12 | Tầng 5, KB 2: P18 chốt (Sơn): h_ut_m = 1,5 m cho mọi nhóm UE, là tham số theo nhóm UE (trong nhà/ngoài trời) để nâng cấp sau. project_assumption. TR 36.873 chưa tính: ảnh Table 7.2-1/7.2-2 là path loss và P_LOS của mô hình 3D LTE, không có quy tắc chọn độ cao UT. Tham chiếu: TR 36.872 ghi UE antenna height 1,5 m. Ở NLOS, 1,5 m nghiêng về phía bi quan cho vùng phủ (mỗi mét UE cao hơn giảm path loss 0,6 dB ở UMa, 0,3 dB ở UMi; derived). **Bị đảo bởi dòng ngày 2026-11-17 (P18).** |
| 2026-11-12 | Tầng 5, KB 2: P7 khóa tạm (Sơn: "tạm chốt đến #2"; chưa có lượt đề xuất riêng cho P7). Hàng EARTH (Table II): macro n_trx 2 mỗi sector, P0 130 W, P_sleep 75 W, Δp 4,7 mỗi TRX; micro n_trx 2, P0 56 W, P_sleep 39 W, Δp 2,6. Nhãn public_source (paper); n_trx derived từ Table I (sector × anten); việc coi lớp macro = EARTH Macro, lớp micro = EARTH Micro là project_assumption. Số là LTE 2010, 10 MHz, 2×2 MIMO nên chỉ dùng cấu trúc, có quét độ nhạy. EARTH giới hạn macro ≤ 46,02 dBm tổng (2 × 43 dBm), micro ≤ 41,0 dBm tổng. Khóa tạm 🟡. |
| 2026-11-15 | [#1] Tầng 5, KB 2: P2 khóa tạm (Sơn: "không có vấn đề" với đề xuất). O2I dùng Table 7.4.3-3 của TR 38.901 V19.5.0 cho cả macro (UMa) và micro (UMi-SC): PL_tw 20 dB; PL_in = 0,5·d2D-in với d2D-in là MỘT biến riêng từng link, phân bố đều 0–25 m; σ_P 0 dB; σ_SF 7 dB thay giá trị ở Table 7.4.1-1 cho UE trong nhà (UE ngoài trời giữ nguyên). `o2i_enabled` = true, áp cho 80% UE trong nhà. Lý do: (1) bảng dành cho mô phỏng một tần số dưới 6 GHz của UMa/UMi, có câu "should be used" (NotebookLM trích Clause 7.4.3.1; ⏳ Sơn xác nhận số mục); (2) Table 7.4.3-2 cần tỉ lệ nhà low-loss/high-loss cho Việt Nam mà chưa có nguồn; (3) σ_SF 7 dB đi cùng cột O2I 7 m của P10. Suy hao xuyên tòa nhà trung bình ≈ 26 dB (7.4.3-3), so với ≈ 17 dB (low-loss) và ≈ 33 dB (high-loss) của 7.4.3-2 ở 4 GHz (derived, tính tay, chưa chạy script). Nhãn 3gpp; ánh xạ lớp → bảng O2I là project_assumption. Khóa tạm 🟡. |
| 2026-11-15 | [#2] Tầng 5, KB 2: P6 khóa tạm (Sơn: "không có vấn đề" cho `tx_max_dbm`; "Chắc phải sài lại thật" cho dải động). `tx_max_dbm`: micro 38 dBm = trần Medium Range BS của TS 38.104 V19.4.0 Table 6.2.1-1 (Local Area ≤ 24 dBm; BS type 1-C và 1-H, FR1; Sơn đã chụp bảng này 2026-10-18, NotebookLM khớp); việc coi lớp micro = Medium Range là project_assumption. Macro 46 dBm: `3gpp`, TR 38.913 V19.0.0 (2025-09) Table 7.10.1-2, trang 26 (ảnh Sơn gửi: "DL Tx power 46 dBm", giả định tính MaxCL, không kèm băng thông) và TR 36.873 V12.7.0 Table 6-1 (UMa 46/49 dBm cho 10/20 MHz ở 2 GHz; ảnh Sơn gửi); khớp EARTH 2 × 20 W ≈ 46,02 dBm (derived). Wide Area BS của TS 38.104 không có trần (ảnh Sơn chụp 2026-10-18). Lưu ý băng thông: 46 dBm gắn với 10 MHz (TR 36.873) hoặc không rõ băng thông (TR 38.913), còn KB 2 dùng 100 MHz; nếu giữ mật độ công suất thì cỡ 56 dBm (derived: 46 + 10·log10(10)). Giữ 46 dBm làm baseline (bảo thủ), quét macro 46 / 49 / 56 dBm và micro 38 / 41 dBm (41 dBm là UMi 10 MHz của TR 36.873, vượt trần 38 dBm Medium Range). Dải động `tx_dynamic_range_db` = 20 dB cho cả hai lớp KB 2 (macro tx_min 26 dBm, micro 18 dBm), dùng lại quy tắc Indoor, project_assumption, quét 10/20/30 dB; là biên dưới không gian hành động của agent, không phải tuyên bố vật lý. P6 đủ khóa tạm 🟡. |
| 2026-11-15 | [#3] Tầng 5, KB 2: P18 có thêm dữ kiện, chưa đổi giá trị. TR 36.873 V12.7.0 (2017-12), Table 6-1, trang 14 (ảnh Sơn gửi 2026-11-15, ✅ đã đối chiếu; NotebookLM ghi Clause 6 là đúng) có quy tắc h_UT = 3(n_fl − 1) + 1,5 m; ngoài trời n_fl = 1; trong nhà n_fl ~ U(1, N_fl) với N_fl ~ U(4, 8) cho 3D-UMi và 3D-UMa; riêng 3D-UMa-H thì theo Note 3: 50% UE trong nhà ở tòa nhà cao N_fl ~ U(20, 30), 50% còn lại N_fl ~ U(4, 8). Cùng bảng: khoảng cách 2D tối thiểu UE–BS 10 m (UMi) và 35 m (UMa), độ cao anten BS 10 m (UMi) và 25 m (UMa), UE trong nhà 80%. `h_ut_m` vẫn 1,5 m cho mọi nhóm UE như đã chốt 2026-11-12. Sơn trả lời "không có vấn đề" cho câu hỏi giữ 1,5 m hay nâng cấp nhóm trong nhà nhưng chưa nói rõ chọn nhánh nào ⏳ Sơn xác nhận. Nâng cấp theo quy tắc trên là tùy chọn sau; `h_ut_m` đã là tham số theo nhóm UE nên không phải sửa thiết kế. Hệ quả tới path loss NLOS đã ghi ở dòng P18 ngày 2026-11-12 (derived). **Sơn chọn nhánh nâng cấp ở dòng P18 ngày 2026-11-17.** |
| 2026-11-15 | [#4] Tầng 5: kết quả tra NotebookLM (số mục, bảng, trích dẫn do NotebookLM báo; ⏳ Sơn mở bản gốc trước khi nâng nhãn 3gpp). (a) TR 36.872 V12.1.0, Annex A, §A.1.1 "Scenario 1", trang 75–76 (bảng giả định không đánh số): các số của K2-3 khớp dòng 2026-11-12 (UE cluster radius 70 m, small cell cluster radius 50 m, macro–UE 35 m, micro–UE 5 m, micro–micro 20 m, macro–tâm cụm 105 m, 2/3 trong cụm và 1/3 rải đều, UE noise figure 9 dB, UE height 1,5 m): đã có số mục/bảng. (b) TS 38.104 V19.4.0 Table 5.3.2-1: 106 / 216 / 273 RB cho 20 MHz–15 kHz, 40 MHz–15 kHz, 100 MHz–30 kHz; n77/n78/n79 băng thông kênh tối đa 100 MHz (nguồn cho K2-4 và P16; Sơn dán lại nội dung bảng RB của TS 38.104 (FR1) ngày 2026-11-15, khớp 106 / 216 / 273 và còn cho 40 MHz/30 kHz = 106: gỡ ⚠️ `n_rb`; số bảng và version chưa kèm trong lần dán; băng thông kênh tối đa của n77/n78/n79: ✅ xem [#11]). (c) TR 38.913 Clause 3.1: định nghĩa TRxP là mảng ăng-ten tại một vị trí cho một khu vực nhất định, KHÔNG nói "sector": "macro TRxP = sector" (K2-5) vẫn là cách đọc project_assumption. (d) TS 38.331 V19.4.0 (Release 19, ETSI 2026-09), §5.5.4.4: ảnh Sơn gửi 2026-11-15 ✅ xác nhận điều kiện vào A3-1 (Mn + Ofn + Ocn − Hys > Mp + Ofp + Ocp + Off) và điều kiện rời A3-2 (Mn + Ofn + Ocn + Hys < Mp + Ofp + Ocp + Off); Ofn, Ocn, Ofp, Ocp, Hys, Off đều tính bằng dB; Mn, Mp bằng dBm (RSRP); Ocn là `cellIndividualOffset` (mặc định 0), có thể dùng để mô hình hóa bias micro. Danh sách timeToTrigger (có ms320): ✅ ảnh, xem [#11]. Dải a3-Offset, hysteresis, T310, N310, N311: NotebookLM, ⏳ chưa có ảnh. Qin/Qout (TS 38.133 V19.6.0 (2026-09), Release 19, Table 8.1.1-1, trang 591; ảnh Sơn gửi 2026-11-15, ✅ đã đối chiếu): Configuration 0 là mặc định khi UE không được cấu hình `rlmInSyncOutOfSyncThreshold`, BLERout 10%, BLERin 2%. NotebookLM ghi nhầm mục 8.1.2 và 8.1.3, đúng là mục 8.1.1; ảnh không có số SINR (dB) và không có chữ "PDCCH giả định" (chỉ thấy tỉ lệ BLER), nên không có số dB để lấy từ đây. (e) TS 38.214 V19.5.0 Table 5.2.2.1-2: bảng CQI 4-bit. (f) TR 38.901 V19.5.0: R(Δx) = exp(−Δx/d_cor) (công thức 7.4-5); xe hơi μ 9 dB, σ_P 5 dB (kính phủ kim loại μ 20 dB); penetration loss toa tàu không thấy ở §7.4.3. (g) TR 38.913 §6.1.5 Table 6.1.5-1 (P4): RRH–ray 100 m ứng với layout quanh 4 GHz, 5 m ứng với layout relay quanh 30 GHz. (h) TR 38.864 V18.1.0 Table 5.1-4: có thời gian chuyển trạng thái ngủ (deep, light, micro) nhưng đơn vị công suất tương đối và nghĩa "Cat/Set" chưa rõ: chưa dùng cho `t_wake`. (i) EARTH hàng RRH, 125,8 W (Table I) và 140 W (Table II): lời giải thích "mô hình linh kiện vs xấp xỉ tuyến tính" là suy luận của NotebookLM, chưa phải trích bài. |
| 2026-11-15 | [#5] Tầng 5, KB 2: P13 khóa tạm (Sơn: "Oki"). Handover của KB 2 dùng một bộ chung cho cả hai nhóm tốc độ (cấu hình đo là của mạng, không riêng từng nhóm UE): `ho_a3_offset_db` 3, `ho_hysteresis_db` 1, `ho_ttt_ms` 320. `cell_selection_bias_db_micro` 0 (luật chọn cell: RSRP cao nhất; đóng ý "chốt cuối ở P13" của ý 12 của gói K2-3). Quét: offset 1/3/6, hysteresis 0/1/2, TTT 160/320/640, bias micro 0/8. Cơ chế: TS 38.331 V19.4.0 §5.5.4.4, điều kiện vào A3 Mn + Ofn + Ocn − Hys > Mp + Ofp + Ocp + Off (✅ ảnh; ms320 có trong danh sách timeToTrigger, xem [#11]). Giá trị là project_assumption. TTT là bội của physics step (xem P15). Khóa tạm 🟡. |
| 2026-11-15 | [#6] Tầng 5, KB 2: P15 khóa tạm (Sơn: "Oki"). `physics_step_s` = 0,04 s: là giá trị thô nhất thỏa hai quy tắc đã khóa (`control_step_s` chia hết cho nó; `ho_ttt_ms` là bội của nó), vì ước chung lớn nhất của 320 ms và 1000 ms là 40 ms (derived); mỗi control step có 25 physics step. Ở 30 km/h mỗi step đi ≈ 0,33 m, nhỏ hơn nhiều so với d_cor 10 m của SF UMi-SC LOS (đổi cỡ ≈ 1,2 s). Test hội tụ so với 0,02 và 0,01 s: kết quả không đổi thì giữ 0,04. `episode_length_s` 600 (quét 300/1200). Mô hình di chuyển UE: đi thẳng theo hướng ngẫu nhiên (bốc theo seed), phản xạ ở biên vùng. project_assumption. Khóa tạm 🟡. |
| 2026-11-15 | [#7] Tầng 5, KB 2: P19 khai báo Test-1 (Sơn: "Oki"; khai báo trước khi train, không chỉnh sau khi xem kết quả). `n_ue_per_macro_trxp` 10 → 11 (210 → 231 UE ở 7 site) và `traffic_scale` 1,0 → 1,1 theo quy tắc chung; tốc độ UE nhóm trong nhà 3 → 5 km/h, nhóm ngoài trời 30 → 50 km/h (quy tắc chung: tốc độ × 5/3, làm tròn, cùng mức lệch của Indoor). project_assumption (khái quát từ một điểm dữ liệu Indoor). Khóa tạm 🟡. |
| 2026-11-15 | [#8] Tầng 5, KB 2: lượt tra NotebookLM thứ hai (Sơn chạy lại 11 mục của danh sách spot-check; vẫn là NotebookLM, chưa phải bản gốc). Kết quả: (1) TR 38.901 V19.5.0 Clause 7.4.3.1 có câu "should be used" cho UMa/UMi, một tần số dưới 6 GHz, ngay trên Table 7.4.3-3, kèm PL_tw 20 dB, PL_in = 0,5·d2D-in (0–25 m), σ_P 0, σ_SF 7 dB thay Table 7.4.1-1: khớp ảnh Sơn gửi 2026-10-21. (2) TS 38.104 V19.4.0: Table 5.2-1 (băng hoạt động FR1), Table 5.3.5-1 (băng thông kênh BS), Table 5.3.2-1 (N_RB); n77/n78/n79 tối đa 100 MHz; TS 38.101-1 V19.7.0 có các bảng tương ứng cho UE. (7) TS 38.331: timeToTrigger là ENUMERATED {ms0, ms40, ms64, ms80, ms100, ms128, ms160, ms256, ms320, ms480, ms512, ms640, ms1024, ms1280, ms2560, ms5120}, có ms320, ms160 và ms640: đủ cho P13; a3-Offset INTEGER(−30..30) tức −15 đến +15 dB, hysteresis INTEGER(0..30) tức 0 đến 15 dB, bước 0,5 dB. (8) R(Δx) = exp(−Δx/d_cor) ở TR 38.901 §7.4.4 (công thức 7.4-5), d_cor ở Table 7.5-6 Part-1: khớp ảnh Sơn 2026-11-12. (9) xe hơi: μ 9 dB, σ_P 5 dB; kính phủ kim loại μ 20 dB (§7.4.3.2). (10) TR 38.913 Table 6.1.5-1: như lượt 1. (11) NotebookLM báo §7.10.1 không có công suất BS: SAI, xem ảnh ở [#9] (Table 7.10.1-2 có DL Tx power 46 dBm); gợi ý TR 38.802 Table A.2.1-1 không còn cần thiết. Các mục (3), (4), (5), (6) lặp lại kết quả lượt 1. Tình trạng nhãn: các số khớp ảnh Sơn đã gửi (1, 3, 8; RB 106 / 216 / 273) coi là đã đối chiếu; các mục còn lại là NotebookLM hai lượt nhất quán nhưng Sơn chưa mở bản gốc (⏳, không chặn KB 2 ngoài ms320, băng thông kênh tối đa n77/n78/n79 và câu "should be used"). |
| 2026-11-15 | [#9] Tầng 5, KB 2: đối chiếu 11 ảnh Sơn gửi cho các mục 1, 8, 9, 10, 11 của danh sách spot-check. (1) TR 38.901 Table 7.4.3-3 ✅: tiêu đề "O2I building penetration loss model for single-frequency simulations <6 GHz"; PL_tw 20 dB; PL_in = 0,5·d2D-in với d2D-in là một biến phân bố đều 0–25 m, riêng từng link ("single, link-specific"); σ_P 0 dB; σ_SF 7 dB (thay giá trị Table 7.4.1-1). Câu "should be used … UMa and UMi" nằm ngoài khung ảnh: phạm vi UMa/UMi chỉ có từ NotebookLM (hai lượt), còn tiêu đề bảng khớp tần số dưới 6 GHz một sóng mang; P2 chốt khóa tạm. (8) Table 7.5-6 Part-1 (trang 52 và 53) ✅: correlation distance SF: UMi-SC 10 / 13 / 7 m, UMa 37 / 50 / 7 m (LOS / NLOS / O2I); σ_SF của cột O2I trong bảng cũng là 7 dB, khớp Table 7.4.3-3; công thức R(Δx) = exp(−Δx/d_cor) (§7.4.4) chưa có ảnh (⏳, không chặn). Cùng loạt ảnh: Part-2 (RMa 37 / 120 / 120 m; Indoor-Office 10 / 6 m) khớp số đã dùng cho Indoor; Part-3 (InF) NOTE 5 ✅ gỡ ⏳ của ý "dùng nhiều seed": ghi chú khuyên dùng nhiều seed ngẫu nhiên để tăng độ tin cậy thống kê khi kịch bản mô phỏng nhỏ (3GPP, không quy định con số 10); Part-4 (SMa) có sẵn nếu sau này làm suburban macro. (9) TR 38.901 §7.4.3.2 ✅: PL = PL_b + N(μ, σ_P²) (7.4-4), μ 9 dB, σ_P 5 dB, sinh riêng từng UT, tùy chọn kính phủ kim loại μ 20 dB, áp dụng ít nhất 0,6–60 GHz. (10) TR 38.913 §6.1.5 Table 6.1.5-1 ✅: Macro only quanh 4 GHz: RRH–ray 100 m; Macro + relay: quanh 4 GHz 100 m, quanh 30 GHz 5 m; ISD 1732 m với hai TRxP mỗi RRH ở 4 GHz; 300 UE mỗi macro cell (giả định 1000 hành khách mỗi tàu, ít nhất 10% hoạt động); tốc độ tối đa 500 km/h (dữ kiện cho mục W, KB 8). (11) TR 38.913 V19.0.0 (2025-09) §7.10.1, trang 26, Table 7.10.1-2 ✅: UE Tx power 23 dBm, DL Tx power 46 dBm, eNB receiver noise figure 5 dB, UE receiver noise figure 9 dB, interference margin 0 dB. NotebookLM báo "§7.10.1 không có công suất BS" là sai. Ghi chú v10 (mục 6) đã ghi DL Tx power 46 dBm ở §7.10.1 (ứng viên, ⏳ kiểm) nhưng mục 3 (P17) ghi nhầm §7.10.1 không có `nf_db`; ảnh xác nhận cả 46 dBm lẫn UE NF 9 dB. Trong chat Claude đã nói nhầm "macro 46 dBm không có nguồn 3GPP". |
| 2026-11-15 | [#10] Tầng 5: `nf_db` = 9 dB (máy thu UE, DL) nâng nhãn từ project_assumption lên `3gpp`, không đổi giá trị. Nguồn: TR 38.913 V19.0.0 Table 7.10.1-2 (UE receiver noise figure 9 dB, ảnh Sơn gửi) và TR 36.872 Annex A §A.1.1 (UE noise figure 9 dB). Giới hạn: cả hai là giả định của một tính toán link budget hoặc của LTE Rel-12, không phải yêu cầu thiết bị; eNB receiver NF 5 dB chỉ dùng cho UL (S1 đang OUT). Áp cho cả 8 KB (khóa chung). `sinr_min_db` vẫn project_assumption. |
| 2026-11-15 | [#11] Tầng 5, KB 2: đóng mục 2 và 7 của danh sách spot-check (5 ảnh Sơn gửi). (7) TS 38.331 V19.4.0 Release 19 (ETSI 2026-09): IE TimeToTrigger ✅ ENUMERATED {ms0, ms40, ms64, ms80, ms100, ms128, ms160, ms256, ms320, ms480, ms512, ms640, ms1024, ms1280, ms2560, ms5120}, có ms320 (ms0 = 0 ms, ms40 = 40 ms, "and so on"; trang 1292, ảnh chụp thêm đầu trang 1293); EventTriggerConfig, eventA3 (trang 1168): a3-Offset (MeasTriggerQuantityOffset), reportOnLeave, hysteresis (Hysteresis), timeToTrigger, useAllowedCellList. Dải INTEGER của a3-Offset và hysteresis chưa có ảnh (⏳ không chặn: giá trị 3 dB và 1 dB nằm trong dải nào cũng được). (2) TS 38.104 Table 5.3.5-1 "BS channel bandwidths and SCS per operating band in FR1" ✅ (ảnh không hiện version): n77 và n78: SCS 15 kHz tối đa 50 MHz; SCS 30 và 60 kHz tối đa 100 MHz; n79: SCS 15 kHz tối đa 50 MHz; SCS 30 và 60 kHz tối đa 100 MHz. Vậy 100 MHz đòi SCS ≥ 30 kHz, khớp K2-4 (100 MHz, 30 kHz, 273 RB). Mục A của danh sách spot-check đã đóng; còn ⏳ không chặn: công thức R(Δx) §7.4.4, dải INTEGER a3-Offset và hysteresis, T310/N310/N311, câu "should be used", số bảng "A.1-1" của TR 36.872. |
| 2026-11-15 | [#12] Tầng 5, KB 2: Codex đọc bản gốc (.docx và .pdf trong thư mục 3GPP của Sơn) thay cho các ảnh bị che hoặc lỗi định dạng; số trang là trang ghi trong mục lục Word, có thể lệch khi dàn trang lại. (1) TR 38.901 V19.5.0 §7.4.4 "Autocorrelation of shadow fading", trang 41 ✅: R(Δx) = exp(−Δx/d_cor) (7.4-5), Δx trong mặt phẳng ngang, d_cor lấy ở Table 7.5-6. (2) TS 38.331 V19.4.0 §6.3.2 ✅: a3-Offset dùng MeasTriggerQuantityOffset (rsrp/rsrq/sinr INTEGER(−30..30), trang 994), giá trị thực = trường × 0,5 dB, tức −15…15 dB; Hysteresis INTEGER(0..30) (trang 917), × 0,5 dB, tức 0…15 dB. (3) T310/N310/N311 ✅: UE-TimersAndConstants (trang 1312): t310 {ms0, ms50, ms100, ms200, ms500, ms1000, ms2000}, n310 {n1, n2, n3, n4, n6, n8, n10, n20}, n311 {n1, n2, n3, n4, n5, n6, n8, n10}; RLF-TimersAndConstants (trang 1201): t310 thêm ms4000 và ms6000; §5.3.10.1 đến §5.3.10.3 (trang 205–206): N310 chỉ thị out-of-sync liên tiếp khởi động T310, N311 chỉ thị in-sync liên tiếp dừng T310, T310 hết hạn là một nguyên nhân phát hiện RLF; §9.2.3 (trang 1758): mặc định T310 = 1000 ms, N310 = 1, N311 = 1. N310/N311 đếm chỉ thị từ lớp dưới, không mặc nhiên là số mẫu SINR hay số slot. (4) TR 38.901 V19.5.0 §7.4.3.1, trang 40 ✅: câu dẫn ngay trên Table 7.4.3-3 nói mô hình xuyên tòa nhà này "should be used" cho UMa và UMi, mô phỏng một tần số dưới 6 GHz, để tương thích ngược với TR 36.873: P2 đóng hẳn. (5) TR 36.872 V12.1.0 (36872-c10.pdf): bảng giả định nằm ở Annex A, §A.1.1 "Scenario 1", trang 75–76 và KHÔNG đánh số; "Table A.1-1" trong bản là dẫn sang TR 36.819. Dẫn nguồn đúng: 3GPP TR 36.872 V12.1.0, Annex A, §A.1.1 Scenario 1, pp. 75–76, bảng giả định mô phỏng không đánh số. Mọi chỗ ghi "Table A.1-1" của TR 36.872 trong patch đã sửa theo (số bảng sai đến từ NotebookLM). Các ⏳ không chặn ở [#4], [#8] và [#11] của ngày 2026-11-15 đã đóng. |
| 2026-11-15 | [#13] Tầng 5, KB 2: P8 khóa tạm (Sơn: "OKi nhá" ngay sau đề xuất P8). `design_ue_per_trxp` = 10 UE mỗi macro TRxP (cùng số K2-2, `3gpp` NOTE 6); `design_peak_prb_ratio` = 0,75 đặt tại macro TRxP ở biến thể macro-only (`micro_per_macro_trxp` = 0, K2-7); PRB cao điểm = 0,75 × (n_ue/10) × `traffic_scale` (train 0,75; Test-1 11 UE × 1,1 = 0,9075 ≈ 0,91); không đặt mốc riêng cho lớp micro (UE theo cụm chuyển sang micro làm tải macro giảm: chỗ agent tiết kiệm). Hồ sơ tải 3 mức 0,2 / 0,5 / 1,0 chọn theo seed mỗi episode. CPU: giữ 5 tham số Indoor (`cpu_idle_pct` 10, `cpu_design_pct` 60, `cpu_prb_weight` 0,5, `cpu_threshold_pct` 85, không chặn 95%, cell ngủ không tính CPU) cho cả hai lớp, quét độ nhạy. QoS: drop 1%, latency 50 ms. Nhãn project_assumption (ngoài số 10 UE). Mbps mỗi UE do core suy ra từ mốc 0,75 nên cần S4 (SINR → hiệu suất phổ): P8 đóng phần luật, số cụ thể chờ S3 và S4. Ngưỡng PRB (KPI) vẫn mở, chung với Indoor. Khóa tạm 🟡. **Trạng thái ngưỡng PRB (KPI) xem mục 14.** |
| 2026-11-15 | [#14] Tầng 5, mọi kịch bản: RLF khóa tạm (Sơn: "Oki xong"). `rlf_timer_s` = 1,0 (T310 = 1000 ms, mặc định TS 38.331 §9.2.3; quét 0,5 / 1 / 2 s, cả ba có trong danh sách t310); `rlf_n310` = 1, `rlf_n311` = 1 (mặc định §9.2.3). Out-of-sync khi SINR < `sinr_min_db` (−6 dB); in-sync khi SINR ≥ `sinr_min_db` + 2 dB (Qin ứng với BLER 2% thấp hơn Qout 10% nên cần SINR cao hơn; hiệu 2 dB là project_assumption, quét 0 / 2 / 4 dB). Quy ước của mô phỏng: mỗi lần đánh giá (mỗi physics step) coi là một chỉ thị out-of-sync hoặc in-sync; N310/N311 trong TS 38.331 đếm chỉ thị từ lớp dưới (ghi rõ trong bài). Giá trị mặc định `3gpp`; ngưỡng SINR và quy ước đếm `project_assumption`. Khóa tạm 🟡. |
| 2026-11-17 | Tầng 5, S3 (khóa tạm, `project_assumption`): scheduler chạy mỗi physics step, PRB là số thực, chia công bằng theo nhu cầu (max-min), backlog theo UE dồn sang step sau; mức dùng PRB của cell dùng cho nhiễu, CPU và ngưỡng PRB. Khóa `scheduler_policy` |
| 2026-11-17 | Tầng 5, S4 (khóa tạm): ánh xạ SINR → hiệu suất phổ bằng truncated Shannon, α 0,6, SNIR_MIN −10 dB, ThruMAX 4,4 bps/Hz (`3gpp`: TR 36.942 V19.0.0 Annex A.2 Table A.1, DL; áp cho NR là `project_assumption`); bảng CQI TS 38.214 Table 5.2.2.1-2 chỉ để kiểm chéo. Khóa `se_model`, `se_alpha`, `se_snr_min_db`, `se_max_bps_hz` |
| 2026-11-17 | Tầng 5, S5 (khóa tạm): latency = `latency_base_ms` (4) + backlog ÷ tốc độ được phục vụ, trung bình theo UE, trần `latency_cap_ms` (500); là độ trễ hàng đợi ở tầng lập lịch, không phải đầu cuối |
| 2026-11-17 | Tầng 5, P18 **đảo** quyết định 2026-11-12 (1,5 m cho mọi UE): Sơn chọn nâng cấp theo quy tắc tầng của TR 36.873 V12.7.0 Table 6-1: h_UT = 3(n_fl − 1) + 1,5 m, ngoài trời n_fl = 1, trong nhà n_fl ~ U(1, N_fl), N_fl ~ U(4, 8); khóa tạm; đối chiếu "mọi UE 1,5 m" giữ làm quét độ nhạy |
| 2026-11-18 | Tầng 5, schema 0.4.0 (Sơn chốt D1 đến D9): một khung chung 88 khóa cho 8 kịch bản; cấu trúc phẳng, thông số theo lớp là mảng song song `layer_*`; giữ tên `n_ue_per_trxp` (nghĩa: số UE mỗi TRxP của lớp nền); `t_wake_s` KB 2 = 1 s (`project_assumption`); Indoor lên 0.4.0 cùng lúc; ba khóa độ cao theo nhóm UE |
| 2026-11-18 | Tầng 5, dựng bộ file 0.4.0: `indoor_train.json`, `indoor_test1.json`, `dense_urban_train.json`, `dense_urban_test1.json`, `indoor_params_notes.md`, `dense_urban_params_notes.md`; `common_params.md` bản 4. Test-1 KB 2 (khai báo 2026-11-15): `n_ue_per_trxp` 10 → 11, `traffic_scale` 1,0 → 1,1, tốc độ UE [3, 30] → [5, 50] km/h |
| 2026-11-20 | Tầng 5, KB 2 (Dense urban): ĐÓNG cột KB 2 ở dạng JSON schema 0.4.0 (`dense_urban_train.json`, `dense_urban_test1.json`, `dense_urban_params_notes.md`). S1: DL-only (A, `project_assumption`). S2: công suất dùng chung cấp site OUT, tính điện theo cell (A, `project_assumption`), ghi giới hạn trong bài. P2: đóng hẳn (Sơn, 2026-11-20). Khóa tạm 🟡 còn lại giữ nguyên nhãn. Đóng KB 2 nghĩa là bộ file nhất quán và đã được Sơn chấp nhận; chưa phải xác minh nguồn đầy đủ. Còn mở, chuyển sang SRS: P20 (chặn SRS), `t_wake_s` chưa có nguồn 3GPP, spot-check Table 7.2-1. |
| 2026-11-20 | Tầng 5, Indoor (KB 1) đồng bộ với KB 2: `ho_a3_offset_db` 3, `ho_hysteresis_db` 1, `ho_ttt_ms` 320, `physics_step_s` 0,04 s, `episode_length_s` 600, `ue_mobility_model` = straight_random_heading_reflect. Nhãn `project_assumption`, quét độ nhạy: A3 1 / 3 / 6 dB; hysteresis 0 / 1 / 2 dB; TTT 160 / 320 / 640 ms; episode 300 / 1200 s. Cùng bộ với KB 2 để so sánh giữa hai kịch bản. Schema 0.4.0, test_schema.py PASS. Cột Indoor vẫn 🟡 chờ Sơn duyệt đóng. |
| 2026-11-22 | Tầng 5, KB 2: đóng P20 và spot-check Table 7.2-1 (Codex đọc bản Word TR 38.901 V19.5.0, đối chiếu ảnh Sơn gửi). P20: Table 7.4.2-1, P_LOS = 1 khi d2D-out ≤ 18 m, hệ số suy giảm 36 m (UMi-SC) và 63 m (UMa), UMa có C′(h_UT) = 0 khi h_UT ≤ 13 m, ((h_UT − 13)/10)^1,5 khi 13 < h_UT ≤ 23 m. Table 7.2-1: anten UMa 25 m, UMi-SC 10 m, khớp `layer_h_bs_m` = [25, 10]. `t_wake_s` = 1 s vẫn `project_assumption`: TR 38.864 V18.1.0 §5.1 Table 5.1-4 chỉ có tổng thời gian vào/ra ngủ (deep 50 ms / 10 s, light 6 ms / 640 ms), không có số riêng cho pha đánh thức. Lưu ý (`derived`): h_UT tối đa của UE trong nhà = 3(8 − 1) + 1,5 = 22,5 m, nằm trong khoảng C′ (≤ 23 m); nếu tăng N_fl tối đa thì kiểm lại. |
| 2026-11-22 | Tầng 5, Indoor (KB 1): ĐÓNG cột Indoor ở dạng JSON schema 0.4.0 (`indoor_train.json`, `indoor_test1.json`, `indoor_params_notes.md`), Sơn duyệt. Đóng nghĩa là bộ file nhất quán và Sơn chấp nhận; chưa phải xác minh nguồn đầy đủ. Các khóa còn `project_assumption` sẽ quét độ nhạy khi có core (QĐ-1 đến QĐ-7 ở `SRS_Indoor.md` bản 0.2). Sửa công thức điện ở `common_params.md` mục 1 cho khớp notes: bật = n_trx·P0 + slope·P_tx, P_tx là tổng cell. Hai chỗ ⚠️ của kênh Indoor (σ_SF InH-Office, khoảng hiệu lực path loss) đang chờ đối chiếu bản gốc. |

## 14. Chưa giải quyết

Không còn mục mở cho KB 2 (đóng 2026-11-20). Mở cho KB 8: khoảng cách RRH–ray và layout, xem hàng W ở mục 12.
