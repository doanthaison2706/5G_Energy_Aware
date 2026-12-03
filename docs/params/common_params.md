# Thông số chung của 8 kịch bản (Tầng 5)

> **Trạng thái:** bản 5, 2026-11-22 (bản 4: 2026-11-18; chỉ đổi mục 6: đóng P20, ghi kết quả tra `t_wake`; bản 3: 2026-11-17; bản 2: 2026-10-22; bản 1: 2026-10-20). Bản 4: schema 0.4.0 (88 khóa) đã dựng và Sơn chốt D1 đến D9; chỉ đổi dòng 7 của mục 2 và mục 6. Phần còn lại là nội dung bản 3. Bản 3 đồng bộ nhãn nguồn sau các phiên v9 đến v11 (nf_db, n_rb, A3, RLF, shadow fading, O2I), thêm khối RLF (N2a), mục 4 (S3 scheduler, S4 hiệu suất phổ, S5 latency, khóa tạm 2026-11-17), mục 5 (scope simulator) và viết lại mục 6 (còn mở). Áp dụng cho cả 8 kịch bản; giá trị riêng từng kịch bản nằm ở file ghi chú của kịch bản đó.
> **Nhãn nguồn:** `3gpp` · `public_source (paper)` · `derived` · `project_assumption`. Số của gói thi chỉ để đối chiếu, không dùng làm nguồn.
> **Độ chắc:** 🟢 cao · 🟡 vừa (chưa kiểm bản gốc) · 🔴 thấp (không có nguồn độc lập, phải quét độ nhạy).

---

## 1. Đã khóa từ Indoor, áp cho cả 8

| Mục | Giá trị | Nhãn | Lý do | Độ chắc |
|---|---|---|---|---|
| Máy thu: `nf_db` | 9 | `3gpp` (từ 2026-11-15) | TR 38.913 V19.0.0 Table 7.10.1-2 ghi UE receiver noise figure 9 dB; TR 36.872 V12.1.0 cũng ghi UE noise figure 9 dB (ảnh 2026-11-11). Giá trị và JSON không đổi, chỉ đổi nhãn. Xem lại khi tần số khác 4 GHz | 🟡 |
| Máy thu: `sinr_min_db` | −6 | `project_assumption` | Không có số dB riêng trong 3GPP: TS 38.133 V19.6.0 Table 8.1.1-1 chỉ cho BLER 10% (Qout) và 2% (Qin). Quét độ nhạy | 🔴 |
| Nhiễu nền mỗi sóng con | −174 + 10·log10(SCS tính Hz) dBm | `derived` | Nhiệt nhiễu −174 dBm/Hz nhân băng thông một sóng con | 🟢 |
| Ngưỡng kết nối RSRP | nhiễu nền + `nf_db` + `sinr_min_db` | `derived` | Suy từ đầu vào, core tự tính, không lưu cứng | 🟢 |
| Mô hình điện | EARTH: bật = n_trx·P0 + slope·P_tx, với P_tx là tổng công suất phát của cả cell (W); ngủ = n_trx·P_sleep | `public_source (paper)` | Auer et al., IEEE Wireless Commun. 18(5), 2011. Số là LTE 2010, chỉ dùng cấu trúc. **Hàng (macro, micro, RRH, pico) chọn riêng từng kịch bản** | 🟡 |
| CPU | cpu = idle + (design − idle)·[w·PRB/PRB_design + (1−w)·UE/UE_design]; idle 10%, design 60%, w 0,5, ngưỡng 85%, không chặn 95%, cell ngủ không tính | `project_assumption` | Thông số chip nhà mạng là bí mật doanh nghiệp, nên mô hình tự đặt | 🔴 |
| Hồ sơ tải | 3 mức 0,2 / 0,5 / 1,0 so với cao điểm, mỗi episode chọn một mức theo seed | số mức: `3gpp` (38.913 §7.19); giá trị: `project_assumption` | 38.913 gợi ý ít nhất 3 mức tải | 🟡 |
| PRB cao điểm thiết kế | 0,75 (quét 0,6 / 0,8) | `project_assumption` | Thiết kế theo mức cao điểm có dư địa | 🔴 |
| QoS | drop < 1%; latency 50 ms | `project_assumption` | Quét độ nhạy; cách đo drop rate: xem mục 3 (N2) | 🔴 |
| Cơ chế mô phỏng | UE khởi tạo kết nối cell RSRP tốt nhất ở t = 0; mọi cell bật; không warm-up; action có hiệu lực từ physics step đầu; sleep + `t_wake_s`; forced handover khi cell sắp ngủ | `project_assumption` / `3gpp` (A3, RLF: ✅ đã đối chiếu bản gốc 2026-11-15) | Quyết định Tầng 4 (nhật ký 2026-10-08) | 🟡 |
| Cách test | Hai file train và test1 cùng schema, chỉ khác ở `shifted_params`; commit và tag Git trước khi train; seed (≥ 10) ở file cấu hình thí nghiệm | `project_assumption` | Nhật ký 2026-10-08 | 🟢 |
| Băng tần 4 GHz | một sóng mang 100 MHz, SCS 30 kHz, 273 RB; 200 MHz của 38.913 giữ làm ghi chú yêu cầu tối đa | `project_assumption` | Giữ cách của Indoor | 🟡 |

## 2. Khóa ngày 2026-10-20 (gói B)

| # | Khóa JSON | Giá trị chung | Nhãn | Lý do | Độ chắc |
|---|---|---|---|---|---|
| 1 | `prb_threshold_pct` | 95; **bắt buộc quét 85 / 90 / 95** | `project_assumption` | 3GPP không quy định ngưỡng PRB; 95% là mốc "sắp quá tải" để còn dư địa. Không có nguồn độc lập, ghi thẳng trong bài | 🔴 |
| 2 | `ho_a3_offset_db`, `ho_hysteresis_db`, `ho_ttt_ms` | cơ chế A3 + hysteresis + TTT chung; **giá trị riêng từng kịch bản**, hiện `null` | cơ chế: `3gpp` (TS 38.331 V19.4.0 §5.5.4.4, event A3) ✅ đã đối chiếu bản gốc 2026-11-15; giá trị: KB 2 đã khóa tạm riêng (xem ghi chú KB 2), các KB khác chờ | A3 là điều kiện chuẩn chuyển cell. Đã kiểm: `a3-Offset` là INTEGER −30..30 (đơn vị 0,5 dB), `timeToTrigger` là ENUMERATED có ms320 | 🟢 cơ chế; 🟡 giá trị |
| 3 | `physics_step_s` | tham số theo kịch bản, chốt bằng test hội tụ; `control_step_s` chia hết cho nó; `ho_ttt_ms` là bội của nó | `project_assumption` | 500 km/h ≈ 138,9 m/s (`derived`) nên bước 1 s quá thô; TTT không là bội của bước thì không đếm chính xác | 🟢 logic |
| 4 | quy tắc lệch Test-1 | `n_ue_per_trxp` × 1,1 (làm tròn lên); `traffic_scale` = 1,1; tốc độ UE khai báo riêng từng kịch bản | `project_assumption` | Khái quát từ một điểm dữ liệu là Indoor (10→11, 1,0→1,1) | 🟡 |
| 5 | tần số mặc định | KB 1, 2, 4, 8: 4 GHz; KB 6, 7: 700 MHz; KB 5: ~6 GHz; **KB 3: hoãn** | lựa chọn: `3gpp` (38.913 §6.1); việc chọn: `project_assumption` | KB 3 có cả 700 MHz và 4 GHz; chốt bằng link budget khi làm KB 3 | 🟢 / 🔴 (KB 3) |
| 6 | `n_rb` (tra bảng) | 20 MHz/15 kHz = 106; 40 MHz/15 kHz = 216; 100 MHz/30 kHz = 273 | `3gpp` (TS 38.104 V19.4.0, Table 5.3.2-1) ✅ | ✅ Sơn dán lại bảng 2026-11-15: đúng cả ba số (còn cho 40 MHz/30 kHz = 106). Ảnh không hiện tiêu đề tài liệu, ghi version khi tiện | 🟢 |
| 7 | schema 0.4.0 (88 khóa; thay 0.3.0, 63 khóa) | một khung chung cho 8 kịch bản (D1), cấu trúc phẳng, thông số theo lớp cell là mảng song song `layer_*` (D2, D3); thêm khóa cho O2I, lớp cell, cụm UE, quy tắc tầng độ cao UE, scheduler, hiệu suất phổ, RLF, latency, handover; ô không áp dụng là `null`. Danh sách 88 khóa nằm ở `indoor_params_notes.md` và `dense_urban_params_notes.md` | thiết kế (Sơn chốt D1 đến D9 ngày 2026-11-18) | 38.913: Dense urban có 80/20% UE hai tốc độ và hai lớp cell; Rural 50/50% | 🟢 |

## 3. Khóa ngày 2026-10-21

| # | Mục | Quyết định | Nhãn | Lý do | Độ chắc |
|---|---|---|---|---|---|
| N1 | Nhiễu giữa cell | **Hướng B:** nhiễu từ cell láng giềng j tại UE = công suất phát của j × suy hao đường truyền từ j tới UE × mức dùng PRB của j ở physics step trước. Cell ngủ: nhiễu = 0. **Hướng A** (mọi cell thức phát hết công suất) giữ làm đối chứng cận bi quan khi quét độ nhạy: mức tiết kiệm nằm trong khoảng A–B | `project_assumption` | Cell rảnh thì hàng xóm nghe rõ hơn, nên mô hình thể hiện đúng giá trị của việc giảm tải. Không có nguồn độc lập cho cách tỉ lệ hóa này. Vòng nhiễu → PRB → SINR gỡ bằng quy ước dùng PRB của physics step trước; core lưu thêm một mảng PRB mỗi cell | 🟡 |
| N2 | Cách đo drop rate | Ba sự kiện drop: (a) RLF: SINR cell phục vụ < `sinr_min_db` liên tục quá `rlf_timer_s`; (b) handover thất bại: SINR cell đích < `sinr_min_db`; (c) forced handover không có đích. Mẫu số = số UE. Drop rate = tổng drop ÷ tổng UE, **gộp qua ≥ 10 seed**; mức đích **dưới 1%** (target, không phải cam kết). Báo thêm khoảng tin cậy, tỉ lệ episode có drop, episode xấu nhất (minh bạch, không dùng để chấm). Core xuất hai số thô (số drop, số UE) để lớp AI tự chọn cách làm mượt reward. Các khóa RLF (`rlf_timer_s`, `rlf_n310`, `rlf_n311`, `rlf_in_sync_offset_db`): giá trị đã khóa tạm 2026-11-15 (hàng N2a ngay dưới); thêm ở schema 0.4.0 | cơ chế RLF: `3gpp` (TS 38.331 V19.4.0 §5.3.10; T310, N310, N311 mặc định ở §9.2.3) ✅ đã đối chiếu bản gốc 2026-11-15; số "≥ 10", ngưỡng 1%: `project_assumption` | Ngoài đời drop call rate là tỉ lệ gộp trên nhiều cuộc gọi (theo trí nhớ, chưa kiểm). Seed là phương pháp Monte Carlo của mô phỏng, không phải thủ tục nhà mạng: không viết "theo chuẩn nhà mạng". TR 38.901 NOTE 5 dưới Table 7.5-6 Part-3 (phần InF) khuyên dùng nhiều seed khi kịch bản nhỏ (`3gpp`, không nêu con số 10; ✅ ảnh 2026-11-15) | 🟡 |
| N2a | RLF (khóa tạm 2026-11-15, thay cho "giá trị timer `project_assumption`" ở N2, mục (a)) | `rlf_timer_s` = 1,0 (T310 = 1000 ms), `rlf_n310` = 1, `rlf_n311` = 1. Out-of-sync khi SINR < `sinr_min_db`; in-sync khi SINR ≥ `sinr_min_db` + `rlf_in_sync_offset_db` (2 dB, quét 0 / 2 / 4). T310 khởi động khi có N310 chỉ thị out-of-sync liên tiếp, dừng khi có N311 chỉ thị in-sync liên tiếp, hết hạn thì RLF. **Quy ước của mô phỏng:** mỗi lần đánh giá (mỗi physics step) coi là một chỉ thị; N310/N311 trong chuẩn đếm chỉ thị từ lớp dưới, không mặc nhiên là số mẫu SINR hay số slot (ghi rõ trong bài). Áp chung 8 kịch bản | mặc định T310, N310, N311: `3gpp` (TS 38.331 V19.4.0 §9.2.3; cơ chế §5.3.10.1 đến 5.3.10.3); Qout/Qin theo BLER 10% / 2%: `3gpp` (TS 38.133 V19.6.0 Table 8.1.1-1); offset 2 dB và quy ước đếm: `project_assumption` | Qin ứng với BLER 2% thấp hơn Qout 10% nên cần SINR cao hơn; hiệu 2 dB do dự án đặt vì 3GPP không cho số dB. Tên khóa là tên tạm, chốt ở schema 0.4.0 | 🟡 |
| N3 | Shadow fading | Có tương quan không gian, là hàm của vị trí (hai điểm gần nhau thì SF gần nhau), không bốc độc lập mỗi step. Correlation distance của SF: Indoor-Office LOS 10 m, NLOS 6 m; RMa LOS 37 m, NLOS 120 m, O2I 120 m. UMa 37 / 50 / 7 m và UMi-Street Canyon 10 / 13 / 7 m (LOS / NLOS / O2I; Table 7.5-6 Part-1, trang 52–53; ✅ ảnh 2026-11-12 và 2026-11-15). σ_SF vẫn lấy từ Table 7.4.1-1 (riêng RMa-O2I là 8 dB theo Table 7.5-6) | `3gpp` (TR 38.901 j50 Table 7.5-6) | Ở 500 km/h SF đổi sau cỡ 0,27–0,86 s (RMa), nhanh hơn control step 1 s: củng cố việc tách physics step. Công thức R(Δx) = exp(−Δx/d_cor) ✅ (TR 38.901 §7.4.4, phương trình 7.4-5, trang 41; Codex đọc bản gốc 2026-11-15); note 6 (fc = 6 GHz cho LSP phụ thuộc tần số) chỉ áp cho các LSP không dùng, path loss vẫn dùng fc thật ⚠️ | 🟡 |
| N4 | O2I (suy hao xuyên tòa nhà) | Công thức cả ba bảng đã đọc (Table 7.4.3-1 vật liệu; 7.4.3-2 low-loss/high-loss; 7.4.3-3 tương thích ngược cho UMa/UMi dưới 6 GHz: PL_tw 20 dB, PL_in = 0,5·d2D-in, σ_SF 7 dB). **KB 2 chọn 7.4.3-3** (P2, khóa tạm 2026-11-15; ✅ ảnh bảng, câu phạm vi UMa/UMi ở §7.4.3.1 do Codex đọc bản gốc). `o2i_enabled` = false cho Indoor | `3gpp` (TR 38.901 j50 §7.4.3) | Nếu dùng 7.4.3-2 thì tỉ lệ kính thường/kính phủ kim loại là tham số do dự án đặt (`project_assumption`, chưa có nguồn cho Việt Nam). Hệ số Table 7.4.3-3 ✅ đối chiếu ảnh 2026-11-15; Table 7.4.3-1 và 7.4.3-2 chưa dùng | 🟡 |
| N5 | Version tài liệu | TR 38.901 = V19.5.0 (2026-09); TR 38.913 = V19.0.0 (2025-09); TS 38.104 = V19.4.0 (2026-04) | `3gpp` | Bìa/chân trang Sơn đã chụp (38.901, 38.104); 38.913 Sơn xác nhận qua trang 26 | 🟢 |

## 4. Khóa ngày 2026-11-17 (áp chung 8 kịch bản)

| # | Mục | Quyết định | Nhãn | Lý do | Độ chắc |
|---|---|---|---|---|---|
| S3 | Scheduler | Chạy mỗi physics step; PRB là số thực (chia thời gian giữa các slot). Nhu cầu mỗi UE theo hồ sơ tải; PRB cần của UE: `n_u = R_u ÷ (η_u × 12 × SCS)`; khi thiếu PRB thì **chia công bằng theo nhu cầu (max-min)**; nhu cầu chưa phục vụ dồn thành **backlog theo UE** sang step sau. Mức dùng PRB của cell `u_cell` = PRB đã cấp ÷ `n_rb`, tối đa 1, dùng cho nhiễu N1, CPU và ngưỡng PRB. Khóa tên tạm `scheduler_policy` | `project_assumption`, quét độ nhạy | Cách chia cụ thể không do 3GPP quy định (⚠️ trí nhớ, chưa kiểm). Fast fading ngoài phạm vi nên proportional fair gần như chia đều; max-min là bản gọn nhất. Khi bánh đủ thì chính sách không ảnh hưởng | 🟡 |
| S4 | SINR → hiệu suất phổ | **Truncated Shannon**: η = 0 nếu SINR < `se_snr_min_db`; η = α·log2(1 + SINR tuyến tính) ở giữa; η = `se_max_bps_hz` khi vượt trần. Baseline: α = 0,6; `se_snr_min_db` = −10; `se_max_bps_hz` = 4,4. Quét α 0,5 / 0,6 / 0,75 và trần 4,4 / 5,5547 (CQI 15 của bảng 38.214). Không tính overhead điều khiển (hệ số 1 − overhead triệt tiêu khi hiệu chỉnh mốc PRB, `derived`). Mbps mỗi UE do core tự tính ở điểm thiết kế: `R = design_peak_prb_ratio × n_rb × 12 × SCS ÷ (design_ue_per_trxp × trung bình điều hòa của η)`. η = 0 thì không cấp PRB. Khóa tên tạm `se_model`, `se_alpha`, `se_snr_min_db`, `se_max_bps_hz` | công thức và ba số: `3gpp` (TR 36.942 V19.0.0 Annex A.2 Table A.1, DL; Codex đọc bản gốc 2026-11-17); áp cho NR: `project_assumption` | Bộ số là E-UTRA (LTE 2010, 64QAM), chưa phản ánh 256QAM của NR: ghi vào bài. Bảng CQI (TS 38.214 V19.5.0 Table 5.2.2.1-2) dùng kiểm chéo, không có ngưỡng SINR cho từng CQI nên không dùng làm ánh xạ. SNIR_MAX suy ra: 22,05 dB ứng trần 4,4 (`derived`, không lưu). `se_snr_min_db` (sàn của hiệu suất phổ) khác `sinr_min_db` (ngưỡng RLF) | 🟡 |
| S5 | Latency | `d_u = latency_base_ms + B_u ÷ X_u` (B_u backlog của UE, X_u tốc độ UE thực sự được phục vụ trong step); `latency_base_ms` = 4; X_u = 0 thì chặn ở `latency_cap_ms` = 500. UE không có serving cell không tính latency (đã tính ở drop). Chỉ số mạng = **trung bình theo UE** (không theo cell); P95 theo UE chỉ báo cáo kèm. Backlog theo UE khi chuyển cell. Quét `latency_base_ms` 0 / 4 / 10; thêm trần backlog nếu thấy nổ | công thức: `derived` (định luật Little); số: `project_assumption` (4 ms tham chiếu mục tiêu độ trễ mặt phẳng người dùng eMBB của TR 38.913, ⚠️ số mục chưa kiểm) | Là độ trễ hàng đợi ở tầng lập lịch, không phải độ trễ đầu cuối (HARQ, backhaul, lõi ngoài phạm vi). Ví dụ: thiếu 20% PRB kéo dài 0,2 s đã chạm 50 ms | 🟡 |

Ghi chú: S3, S4, S5 do Sơn khóa tạm ngày 2026-11-17; giá trị cần dùng bao nhiêu sẽ chứng thực bằng quét khi code thực nghiệm. Các khóa JSON mới thêm ở schema 0.4.0.

---

## 5. Scope simulator (mức trừu tượng)

Giả sử: **mạng của một nhà mạng đơn lẻ**. Agent điều khiển ở **mức cell** (cell = TRxP = một sector macro hoặc một micro); mỗi cell có hành động bật/ngủ (kèm `t_wake`) và công suất phát trong dải động.

| Lớp | IN (core mô hình) | Đơn giản hóa | OUT |
|---|---|---|---|
| Sóng vô tuyến | path loss LOS/NLOS, shadow fading, O2I, Doppler ✅ | gain ăng-ten mỗi sector là một giá trị cố định 🟡 | fast fading, MIMO, búp sóng (Idea_Bin #9) |
| Tài nguyên vô tuyến | SINR, PRB ✅; scheduler IN | scheduler ở mức phân bổ PRB theo bước vật lý, không theo slot 🟡; ánh xạ SINR → hiệu suất phổ: truncated Shannon (S4, khóa tạm 2026-11-17) | HARQ (Idea_Bin #18); ghép sóng mang |
| Kết nối | handover A3 + TTT, RLF, forced handover khi cell ngủ ✅ | — | idle mode/paging, conditional handover, dual connectivity, báo hiệu Xn/NG |
| Năng lượng | EARTH theo cell, bật/ngủ + `t_wake`, dải công suất phát ✅ | CPU: mô hình tự đặt ✅ | ngủ nhiều mức (Idea_Bin #16); công suất dùng chung cấp site ⏳ chờ kiểm |
| Kiến trúc | cell là đơn vị điều khiển ✅ | một agent tập trung, thông tin đầy đủ 🟡 | CU/DU/RU, RIC/E2, trễ lệnh (Idea_Bin #17) |
| Dịch vụ, UE | eMBB, hồ sơ tải 3 mức non-full-buffer ✅; UE di chuyển theo tốc độ ✅ | — | URLLC, mMTC, slicing, pin UE, loại UE |
| Hướng truyền | đường xuống (DL) 🟡 | — | đường lên (UL) ⏳ chờ kiểm |
| Vận hành | chính sách luật làm baseline ✅ | không viết cứng "cell phủ nền không được ngủ": agent học qua phạt drop 🟡 | giới hạn số lần bật/tắt, lịch bảo trì, SLA hợp đồng |
| Mạng ngoài | một mạng của một nhà mạng đơn lẻ ✅ | — | backhaul, lõi, nhiều nhà mạng, nhiễu ngoài vùng |

**Hệ quả của scheduler IN:** không chạy theo slot (slot 30 kHz = 0,5 ms, physics step cỡ 0,04 s thì mỗi step có 80 slot); ánh xạ SINR → hiệu suất phổ đã chốt ở S4 (mục 4); PRB của cell phụ thuộc cả vị trí UE; mốc tải thiết kế 0,75 PRB quy ra Mbps mỗi UE bằng chính hiệu suất phổ này.

**Giới hạn cần ghi vào bài:** nếu công suất dùng chung cấp site (điều hòa, BBU) không được mô hình, kết quả tiết kiệm có thể cao hơn thực tế (⚠️ trí nhớ); chu kỳ điều khiển 1 s ngắn hơn nhiều so với bật/tắt cell ngoài đời (⚠️ trí nhớ).

---

## 6. Còn mở (chung cho 8)

| Việc | Ghi chú |
|---|---|
| Nguồn cho `t_wake` | Đã tra TR 38.864 V18.1.0 §5.1 Table 5.1-4 (2026-11-22): chỉ có tổng thời gian vào/ra ngủ (deep 50 ms / 10 s, light 6 ms / 640 ms), không có 1 s riêng cho pha đánh thức; giữ `project_assumption`, quét 0 đến 10 s |
| S1 (UL) và S2 (công suất dùng chung cấp site) | Sơn kiểm code Indoor; scope tạm: DL-only, công suất dùng chung ngoài phạm vi |
| Giá trị handover từng KB, riêng theo tốc độ | KB 2 đã khóa tạm; Indoor và KB còn lại chờ |
| Schema 0.4.0 | ✅ dựng 2026-11-18 (bốn JSON, hai notes); chờ Sơn chạy test trên máy và tuyên bố đóng KB 2 |
| `physics_step_s`, `episode_length_s` | KB 2 đã khóa tạm; Indoor và KB còn lại chờ |
| Tần số KB 3 | Chốt bằng link budget khi làm KB 3; việc G (băng tần 5G ở Việt Nam) còn mở |
| Penetration loss toa tàu; RRH–ray 5 m hay 100 m; hàng EARTH RRH | KB 4 và KB 8 |
| Version tài liệu | TS 38.104 bảng RB và Table 5.3.5-1: ảnh không hiện tiêu đề, ghi version khi tiện |
