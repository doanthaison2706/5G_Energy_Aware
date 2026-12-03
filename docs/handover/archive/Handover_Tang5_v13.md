# Handover Tầng 5 — v13

> **Cập nhật:** 2026-11-18 (v13, thay v12). Dùng để mở cuộc trò chuyện mới.
> **Một câu:** Bảng thông số (Tầng 5) của **Indoor và Dense urban (KB 2) đã xong ở dạng JSON schema 0.4.0 và qua test trên máy Sơn**. Chat mới sẽ **bàn rộng** (kế hoạch, SRS, code thực nghiệm...), **không tìm thêm thông số nào**.
> **Cách dùng file này:** v13 gọn hơn v12 có chủ đích. Chi tiết từng khóa nằm ở hai file notes; chi tiết quyết định nằm ở `HSR_Scenario_Definition.md` và `common_params.md`. Đừng dựng lại chúng ở đây.

---

## 1. Đề tài và nguyên tắc (nhắc nhanh)

- Đề tài: **AI agent điều khiển trạm BTS 5G tiết kiệm năng lượng** (NCKH, sau đó KLTN). Đường sắt tốc độ cao Bắc–Nam chỉ là 1 trong 8 kịch bản, chỉ nhắc khi chủ đề đúng là kịch bản đó.
- **Rebuild 100%.** Không dùng tài liệu cũ của dự án. **Core trước, AI sau:** core hoàn thiện và đóng băng version rồi mới cắm AI.
- **8 kịch bản** (thứ tự TR 38.913 §6.1.1–6.1.8, hoán đổi Highway và High speed): 1 Indoor hotspot, 2 Dense urban, 3 Rural, 4 Urban macro, 5 Highway, 6 Extreme long distance coverage, 7 Urban coverage for massive connection, 8 High speed. **Làm theo bậc thang**, mỗi bậc một bản core đóng băng.
- **Mỗi số một nhãn nguồn:** `3gpp`, `public_source (paper)`, `derived`, `project_assumption`. Số của gói thi Viettel **chỉ để đối chiếu riêng tư**, không làm nguồn, không chép vào bộ thông số, không đưa vào repo công khai. Dữ liệu vòng chung kết tuyệt đối không dùng.
- **JSON chỉ lưu đầu vào;** giá trị suy ra được thì core tự tính, giá trị tính tay chỉ để làm test.

## 2. Cách làm việc với Sơn (quan trọng)

- Sơn **không phải dân viễn thông**: giải thích đơn giản, có ví dụ cụ thể, tránh diễn giải kỹ thuật khô.
- **Hạn chế tìm thêm tài liệu ngoài.** Ở chat mới, không tra thêm thông số hay tài liệu 3GPP nào trừ khi Sơn yêu cầu. Số `project_assumption` thì Sơn sẽ chứng thực bằng quét tham số khi chạy code, không cần tra nguồn.
- Sau mỗi bước xong, **tổng hợp ngay trong chat** các công thức và tham số đã chọn kèm nhãn nguồn (Sơn tự ghi sổ); không tạo file md riêng cho phần tổng hợp đó.
- Khi Sơn nói "tiếp" hoặc "đồng bộ": **nói rõ trước sẽ làm gì và tạo bao nhiêu file**.
- Mỗi lượt một quyết định. Sơn hay trả lời ngắn ("Oki", "khoá tạm nhá"): hiểu là khóa tạm, và nói rõ cách mình hiểu.
- Quy ước "khóa tạm": giá trị là tham số, đổi được sau khi có nguồn hoặc kết quả quét, không phải viết lại thiết kế.

## 3. Trạng thái hiện tại

| Hạng mục | Trạng thái |
|---|---|
| Tầng 1–4 | ✅ khóa |
| Tầng 5, cột Indoor | ✅ JSON schema **0.4.0**, giá trị giữ nguyên 0.3.0 |
| Tầng 5, cột **KB 2 Dense urban** | ✅ JSON schema 0.4.0, cả hai lớp (macro UMa, micro UMi-SC) đủ giá trị và nhãn; nhiều khóa là **khóa tạm** 🟡 |
| Schema 0.4.0 | ✅ 88 khóa, Sơn chốt D1–D9 (2026-11-18); `test_schema.py` **tất cả PASS** trên máy Sơn |
| Đóng KB 2 | 🟡 Claude đề xuất đóng cột KB 2 của Tầng 5; **Sơn chưa tuyên bố chính thức** (hỏi lại nếu cần ghi nhật ký) |
| KB 3–8 | ⏳ chưa làm (thứ tự ở mục 1) |
| Code core, SRS | ⏳ chưa có dòng code nào; Sơn dự định: SRS → docs → code một mạch; chưa có commit Git cho core |

**"Đóng KB 2" nghĩa là gì (và không phải gì):** test chỉ kiểm file nhất quán (đủ khóa, khớp notes, số tính tay đúng), **không** kiểm giá trị đúng nguồn 3GPP. "Hoàn thiện 100%" theo định nghĩa mục 2 của `HSR_Scenario_Definition.md` là cổng của **core** (bất biến vật lý, chạy hết episode, đóng băng version), chưa bắt đầu.

## 4. Bộ file đã có (Sơn đã chép vào thư mục `3GPP/Ngày 18 tháng 11`)

| File | Vai trò |
|---|---|
| `indoor_train.json`, `indoor_test1.json` | Kịch bản 1, schema 0.4.0 (88 khóa) |
| `dense_urban_train.json`, `dense_urban_test1.json` | Kịch bản 2, schema 0.4.0 (88 khóa) |
| `indoor_params_notes.md`, `dense_urban_params_notes.md` | Mỗi khóa JSON đúng một dòng: giá trị, nhãn nguồn, tham chiếu, giải thích; mục 3 là **đáp án để viết test** của core |
| `common_params.md` (bản 4) | Thông số chung của 8 kịch bản (N1–N5, S3–S5, scope simulator, còn mở chung) |
| `HSR_Scenario_Definition_patch_v12.md` | Dòng nhật ký và mục 12 mới. ⏳ **Chưa rõ Sơn đã ghép vào `HSR_Scenario_Definition.md` chưa** (bản đó là 5.3 nháp, còn thiếu các phần riêng của bản 5.2): hỏi |
| `test_schema.py` | Chạy `python test_schema.py` ở thư mục chứa 4 JSON + 2 notes (hoặc thêm đường dẫn thư mục làm đối số). Chỉ cần Python 3 |
| `Idea_Bin.md` | Kho ý tưởng (#1–#18), chỉ mở sau khi xong Tầng 5; ý mới ném vào đây |

Các file khác từng có: `Viettel_Package_Analysis.md` (phân tích gói thi, riêng tư, coi như xong), `Handover_Tang5_v1…v12` (đã bị v13 thay).

## 5. Những điều đã khóa mà code sẽ cần ngay

**Schema:** một khung chung 88 khóa cho 8 kịch bản; cấu trúc **phẳng**; thông số theo lớp cell là **mảng song song `layer_*`**; nhóm UE là mảng song song `ue_group_*`; ô không áp dụng là `null`; train và test1 chỉ khác `shifted_params` + 5 khóa định danh (`name`, `description`, `role`, `base_ref`, `declared_on`).

**Mô phỏng (Tầng 4, 5):**
- Agent điều khiển **ở mức cell** (cell = TRxP = một sector macro hoặc một micro): mỗi cell bật/ngủ (kèm `t_wake_s`) và công suất phát trong dải động. Một mạng của một nhà mạng đơn lẻ; một agent tập trung.
- Hai bước thời gian: **control step 1 s** (agent) và **physics step** (KB 2: 0,04 s, chốt bằng test hội tụ). Action chọn đầu control step, có hiệu lực từ physics step đầu tiên.
- Kết nối: UE khởi tạo kết nối cell RSRP tốt nhất ở t = 0, mọi cell bật, không warm-up. Handover A3 + hysteresis + TTT (KB 2: 3 dB / 1 dB / 320 ms). RLF: T310 = 1 s, N310 = N311 = 1. Forced handover khi cell sắp ngủ; không có đích thì tính drop.
- Kênh: TR 38.901 j50 (V19.5.0). Shadow fading **có tương quan không gian** (hàm của vị trí). O2I: Table 7.4.3-3 cho Dense urban.
- Nhiễu giữa cell: **hướng B** (nhiễu của cell láng giềng tỉ lệ với mức dùng PRB của nó ở physics step trước); hướng A giữ làm đối chứng cận bi quan.
- Scheduler IN: PRB số thực, max-min theo nhu cầu, backlog theo UE. SINR → hiệu suất phổ: **truncated Shannon** (α 0,6; −10 dB; trần 4,4 bps/Hz). Latency = `latency_base_ms` + backlog ÷ tốc độ được phục vụ, trung bình theo UE. HARQ OUT, MIMO/fast fading OUT, UL ⏳ (S1), công suất dùng chung cấp site OUT ⏳ (S2).
- Năng lượng: mô hình EARTH theo cell (nền, ngủ, đường thẳng theo công suất phát); CPU: mô hình tự đặt (`project_assumption`).
- **Drop rate:** tổng drop ÷ tổng UE, **gộp qua ≥ 10 seed**, mức đích **< 1%** (target, không phải cam kết). Drop gồm RLF, handover thất bại, forced handover không đích. Ngưỡng latency 50 ms, ngưỡng PRB 95% (bắt buộc quét 85/90/95), CPU 85%.
- Hồ sơ tải 3 mức 0,2 / 0,5 / 1,0 so với cao điểm, mỗi episode chọn một mức theo seed; mốc thiết kế PRB 0,75 ở 10 UE mỗi TRxP.
- **Test-1** (lệch tải và người dùng, khai báo trước khi train, không chỉnh sau): `n_ue_per_trxp` 10 → 11, `traffic_scale` 1,0 → 1,1, tốc độ UE × 5/3 (Indoor 3 → 5; Dense urban 3, 30 → 5, 50). Commit và gắn tag Git trước khi train. Seed (≥ 10) nằm ở cấu hình chạy, không nằm trong file kịch bản. Khoảng quét độ nhạy cũng thuộc cấu hình thí nghiệm.

**Đáp án test KB 2 (`derived`, đã khớp trong `test_schema.py`):** 84 cell (21 macro + 63 micro) ở 7 site; 210 UE train, 231 test1 (19 site: 228 cell, 570 / 627 UE); điện macro bật 46 dBm ≈ 447,1 W, micro bật 38 dBm ≈ 128,4 W; nhiễu nền ≈ −129,23 dBm/sóng con; ngưỡng kết nối RSRP ≈ −126,23 dBm; PRB cao điểm test1 = 0,9075. Indoor: 12 cell, 120 / 132 UE, tx_min 3 dBm. Danh sách đầy đủ ở mục 3 của hai file notes.

## 6. Còn mở (đều **không chặn** việc bàn kế hoạch hay code)

| Việc | Ghi chú |
|---|---|
| S1: đường lên (UL) | Sơn kiểm code Indoor; scope tạm DL-only |
| S2: công suất dùng chung cấp site | Sơn kiểm; scope tạm OUT, ghi vào phần giới hạn của bài (kết quả tiết kiệm có thể cao hơn thực tế) |
| P20: hệ số P_LOS UMa và UMi-SC (Table 7.4.2-1) | Cần 1 ảnh trang bảng; **chặn SRS**, không chặn JSON |
| `t_wake_s` = 1 s | `project_assumption`, quét 0–10 s; nguồn TR 38.864 chưa rõ |
| Indoor còn `null` | `ho_*`, `physics_step_s`, `episode_length_s` (chốt khi làm core / SRS) |
| Một số ô ⚠️ spot-check | spot-check 38.901 Table 7.2-1 (chiều cao anten KB 2); số mục TR 38.913 cho mục tiêu latency 4 ms; tiêu đề tài liệu của bảng RB |
| KB 3–8 | Rural trước. Tần số KB 3 chốt bằng link budget khi làm; RRH–ray 5 m hay 100 m (KB 8); penetration loss toa tàu (KB 4); hàng EARTH RRH |
| Mốc ngày kích hoạt "đường lui" mức 1 | Chưa đặt (việc O) |

## 7. Câu hỏi để chat mới bắt đầu (Sơn quyết, mỗi lượt một cái)

1. **Kế hoạch code thực nghiệm.** Hai hướng Claude đã nêu: (a) bắt đầu SRS + core cho Indoor và Dense urban ngay (hai kịch bản đã có JSON), hoặc (b) làm thêm bảng thông số KB 3 (Rural) rồi mới code. Sơn đã nói nhiều lần muốn xong KB 2 rồi đi code thực nghiệm ("delay lâu quá rồi"), nên (a) là hướng nghiêng. **Chưa quyết.**
2. Nếu chọn (a): thứ tự trong SRS (loader JSON + validate → kênh + SINR → kết nối/handover/RLF → scheduler → năng lượng → KPI → giao diện cho AI), danh sách test theo "hoàn thiện 100%" (bất biến vật lý, hành vi theo kịch bản, chạy hết episode bằng chính sách luật), cấu trúc repo, Git tag.
3. Việc nhỏ cần Sơn: tuyên bố đóng KB 2; ghép patch v12 vào definition; kiểm S1, S2.

## 8. Lưu ý hay gây nhầm

- **Tên khóa đã đổi so với 0.3.0:** `carrier_ghz` → `layer_carrier_ghz`, `h_bs_m` → `layer_h_bs_m`, `tx_max_dbm` → `layer_tx_max_dbm`, `h_ut_m` → `ue_group_h_ut_m` (và các khóa `layer_*` khác của mục công suất, kênh).
- `n_ue_per_trxp` = số UE mỗi TRxP **của lớp nền** (Indoor: mỗi trạm; Dense urban: mỗi macro TRxP, tính chung cả vùng, cả UE rải đều lẫn UE theo cụm).
- "Macro TRxP = sector" là cách đọc `project_assumption`: mỗi ô macro có 3 macro + 9 micro = **12 cell**; viết "12 cell mỗi ô macro", không viết "mỗi site".
- `se_snr_min_db` (sàn hiệu suất phổ) **khác** `sinr_min_db` (ngưỡng RLF).
- Số của gói thi và công thức trong `Viettel_Package_Analysis.md` chỉ để tham chiếu hành vi (ví dụ các bẫy của simulator mẫu); không dùng làm giá trị hay nguồn.
- Nếu có chỗ nào trong file này mâu thuẫn với `HSR_Scenario_Definition.md` hoặc hai file notes, **tin file notes và definition**, rồi báo Sơn.
