# Ghi chú tham số Indoor — `indoor_train.json` và `indoor_test1.json`

> **Cập nhật:** 2026-11-22 (Indoor đóng; nội dung bảng không đổi so với 2026-11-20). Indoor đã chốt các khóa handover, bước vật lý, độ dài episode và mô hình di chuyển UE theo KB 2. Schema **0.4.0** (88 khóa) được Sơn chốt qua D1 đến D9 ngày 2026-11-18. Lần nâng schema đổi tên theo D3 và thêm khóa theo D8. File này giải thích **từng khóa** của hai file JSON Indoor. 2026-11-28: `sinr_min_db` -6 -> -8 và quy ước RLF theo SRS 0.6.0.
> JSON chỉ giữ giá trị (cấu trúc phẳng, gọn); mọi **nhãn nguồn, tham chiếu, lý do** nằm ở
> đây. Quy tắc của dự án (mỗi số một nhãn nguồn) vẫn giữ: mỗi khóa JSON phải có đúng
> một dòng trong bảng ở mục 2, và test tự động kiểm điều này.
>
> **Chú giải nhãn:** `3gpp` = tiêu chuẩn 3GPP · `public_source (paper)` = bài báo công khai ·
> `derived` = tính từ số khác · `project_assumption` = giả định của dự án (kèm quét độ nhạy).
> Số của gói thi không dùng làm giá trị.

---

## 1. Cách đọc

- **Tên khóa mang đơn vị:** `_ghz`, `_mhz`, `_khz`, `_m`, `_kmh`, `_dbm`, `_db`, `_w`, `_s`, `_ms`.
  `_pct` là phần trăm (0 đến 100); `_ratio` là tỉ lệ (0 đến 1).
- **Mảng song song:** các khóa `layer_*` song song với `layer_name`; các khóa `ue_group_*` song song với `ue_group_env`. Vị trí thứ i của mọi mảng cùng nhóm là cùng một lớp hoặc nhóm.
- **`null`** nghĩa là *không áp dụng* hoặc *chưa chốt*; mục 6 liệt kê từng ô.
- **Chỉ lưu đầu vào.** Giá trị suy ra được (số cell, số UE, công suất nền, ngưỡng RSRP...) core tự tính; mục 3 là đáp án để viết test.
- **Mọi khóa đều có tác dụng.** Không để khóa "cho đủ" mà code không đọc. Khóa chỉ dành cho kịch bản kia là `null`.
- **Khoảng quét độ nhạy không nằm trong file kịch bản.** Chúng thuộc cấu hình thí nghiệm (mục 5).

---

## 2. Bảng tham số

### Định danh

| Khóa | Train | Test-1 | Nhãn nguồn | Tham chiếu | Giải thích |
|---|---|---|---|---|---|
| `name` | `"Indoor Hotspot - train"` | `"Indoor Hotspot - test 1"` | — | — | Tên để người đọc nhận ra file. |
| `description` | `"Kịch bản 1 (Indoor hotspot), file train: tải thiết kế."` | `"Kịch bản 1 (Indoor hotspot), file test 1: đông hơn và nặng tải hơn train."` | — | — | Mô tả một câu. |
| `scenario` | `"indoor_hotspot"` | = | — | — | Mã kịch bản. Loader dùng mã này để chọn các luật riêng của kịch bản. |
| `role` | `"train"` | `"test1"` | — | — | Vai trò của file: `train` hoặc `test1`. |
| `schema_version` | `"0.4.0"` | = | — | — | Phiên bản schema. 0.x là chưa đóng băng; schema đóng băng cùng bản core. |
| `base_ref` | `null` | `"indoor_train.json"` | — | — | File gốc mà file test lệch ra. Train để `null`. |
| `shifted_params` | `[]` | `["n_ue_per_trxp", "ue_group_speed_kmh", "traffic_scale"]` | — | — | Danh sách khóa được phép khác giữa test và train. Test tự động kiểm hai file chỉ khác đúng các khóa này (và 5 khóa định danh). |
| `declared_on` | `"2026-10-18"` | = | — | — | Ngày khai báo biên độ lệch của Test-1. Bằng chứng thật là hash của commit Git (commit và gắn tag trước khi train). |

### Sóng và kênh

| Khóa | Train | Test-1 | Nhãn nguồn | Tham chiếu | Giải thích |
|---|---|---|---|---|---|
| `bandwidth_mhz` | `100` | = | `project_assumption` | K2-4 (khóa tạm 2026-11-02); đối chiếu TR 38.913 §6.1 | Độ rộng sóng mang mô phỏng: một sóng mang NR ở FR1. TR 38.913 cho tới 200 MHz ở 4 GHz; 200 MHz giữ làm ghi chú yêu cầu tối đa (NOTE 2 của §6.1.2 yêu cầu bài viết mô tả cách quy đổi). Cùng `scs_khz` quyết định dung lượng và cách chia công suất cho các sóng con. |
| `scs_khz` | `30` | = | `project_assumption` | — | Khoảng cách giữa các sóng con (kHz). |
| `n_rb` | `273` | = | `3gpp` | TS 38.104 V19.4.0 Table 5.3.2-1 ✅ (2026-11-15) | Số RB (đơn vị tài nguyên) ứng với 100 MHz và SCS 30 kHz; là giá trị tra bảng nên là đầu vào. Việc chọn 100 MHz và 30 kHz vẫn là `project_assumption`. |
| `o2i_enabled` | `false` | = | `derived` | TR 38.901 j50 §7.4.3 (kịch bản) | Có tính suy hao xuyên tường tòa nhà (O2I) hay không. Indoor: trạm đã ở trong tòa nhà nên không có. Dense urban: có, cho UE nhóm trong nhà. |
| `o2i_model` | `null` | = | `3gpp`; ánh xạ lớp → bảng `project_assumption` | TR 38.901 V19.5.0 Table 7.4.3-3; P2 (khóa tạm 2026-11-15) | Tên bảng O2I dùng cho UE trong nhà. Hằng số của bảng (PL_tw 20 dB, PL_in = 0,5·d2D-in, σ_SF 7 dB) nằm trong code, JSON chỉ lưu tên (D6). Chọn 7.4.3-3 vì dành cho mô phỏng một tần số dưới 6 GHz của UMa/UMi (tương thích TR 36.873) và vì 7.4.3-2 cần tỉ lệ nhà low-loss/high-loss mà chưa có nguồn cho Việt Nam. Indoor: `null`. |

### Lớp cell

| Khóa | Train | Test-1 | Nhãn nguồn | Tham chiếu | Giải thích |
|---|---|---|---|---|---|
| `layer_name` | `["indoor_trxp"]` | = | — | — | Tên từng lớp cell. Các khóa `layer_*` là mảng song song với khóa này: mỗi vị trí là một lớp (D2). |
| `layer_layout` | `["grid_rows"]` | = | `3gpp` | TR 38.913 §6.1.2 (macro lục giác, micro random drop); TR 38.901 Figure 7.2-1 (Indoor) | Kiểu bố trí từng lớp: macro lưới lục giác; micro rải ngẫu nhiên; Indoor xếp hàng. |
| `layer_carrier_ghz` | `[4.0]` | = | `3gpp` (giá trị); `project_assumption` (một tần số chung cho hai lớp) | TR 38.913 §6.1.2 ("around 4 GHz"); K2-1 | Tần số sóng mang từng lớp (GHz). Tần số càng cao thì sóng yếu đi càng nhanh theo khoảng cách. 30 GHz cho micro nằm ở `Idea_Bin.md` #15. |
| `layer_channel_pathloss` | `["InH-Office"]` | = | `3gpp`; ánh xạ lớp → mô hình `project_assumption` | TR 38.901 j50 Table 7.4.1-1 (hệ số UMa và UMi-SC ✅ đối chiếu bản gốc 2026-11-17) | Công thức path loss từng lớp. Công thức nằm trong code, JSON chỉ lưu tên. §6.1.2 không nêu tên mô hình kênh, nên việc macro = UMa, micro = UMi-SC là lựa chọn của dự án. |
| `layer_channel_los_probability` | `["InH-Office-open"]` | = | `3gpp` | TR 38.901 j50 Table 7.4.2-1 (✅ hệ số P_LOS UMa/UMi-SC đã đối chiếu 2026-11-22, P20) | Công thức xác suất đường nhìn thẳng (LOS) từng lớp. Indoor dùng open office. |
| `layer_sf_corr_dist_m` | `[[10, 6, null]]` | = | `3gpp` | TR 38.901 Table 7.5-6 Part-1 (trang 52–53) ✅ | Correlation distance của shadow fading (m) theo lớp, thứ tự [LOS, NLOS, O2I]. Macro UMa 37 / 50 / 7; micro UMi-SC 10 / 13 / 7; Indoor-Office 10 / 6 / không có. Shadow fading là hàm của vị trí: R(Δx) = exp(−Δx/d_cor) (§7.4.4). |
| `layer_h_bs_m` | `[3]` | = | `3gpp` | TR 36.873 V12.7.0 Table 6-1 ✅ (25 UMa, 10 UMi); TR 38.901 Table 7.2-1 (✅ spot-check 2026-11-22); Indoor: Table 7.2-2 | Chiều cao anten trạm từng lớp (m). Indoor: gắn trần. |
| `layer_min_bs_ut_distance_2d_m` | `[0]` | = | `3gpp` | TR 36.873 V12.7.0 Table 6-1 ✅; TR 36.872 (macro–UE 35 m); TR 38.901 Table 7.2-1 (micro–UE 10 m); Indoor: Table 7.2-2 | Khoảng cách ngang tối thiểu trạm - người dùng (m) từng lớp (D5: thay hai khóa `*_ue_min_m` riêng). |
| `layer_cell_selection_bias_db` | `[0]` | = | `project_assumption` | P13 (khóa tạm 2026-11-15) | Bias chọn cell từng lớp (dB), mô hình hóa qua `cellIndividualOffset` (Ocn). Luật chọn cell: RSRP cao nhất, bias 0 nghĩa là không ưu tiên lớp nào. Quét micro 0 / 8. |

### Hình học

| Khóa | Train | Test-1 | Nhãn nguồn | Tham chiếu | Giải thích |
|---|---|---|---|---|---|
| `room_size_m` | `[120, 50, 3]` | = | `3gpp` | TR 38.901 j50 Table 7.2-2 | Phòng: rộng × dài × cao (m). Chỉ Indoor; Dense urban `null`. |
| `layout_rows` | `2` | = | `3gpp` | TR 38.901 j50 Figure 7.2-1 | Số hàng trạm (Indoor). |
| `layout_sites_per_row` | `6` | = | `3gpp` | TR 38.901 j50 Figure 7.2-1 | Số trạm mỗi hàng (Indoor). Tổng số trạm 2 × 6 = 12 (core tự tính). |
| `layout_x0_m` | `10` | = | `3gpp` | TR 38.901 j50 Figure 7.2-1 | Khoảng cách từ tường tới trạm đầu tiên của mỗi hàng (m). |
| `layout_x_step_m` | `20` | = | `3gpp` | TR 38.901 j50 Figure 7.2-1 | Bước giữa hai trạm liền nhau trong một hàng (m). Trạm ở x = 10, 30, 50, 70, 90, 110. |
| `layout_row_y_m` | `[15, 35]` | = | `3gpp` | TR 38.901 j50 Figure 7.2-1 | Vị trí y của hai hàng: hàng trên cách tường 15 m, hàng dưới cách hàng trên 20 m. |
| `n_sites` | `null` | = | `project_assumption`; "7 hoặc 19 đều được phép": `3gpp` | K2-6; TR 36.872 (ảnh 2026-11-11) | Số site macro mô phỏng (Dense urban): 7 site lục giác, chưa wrap-around, kiểm cuối ở 19 site; chỉ làm wrap-around nếu hai kết quả chênh nhiều. Indoor tính từ `layout_*`, nên `null`. |
| `isd_m` | `20` | = | `3gpp` | TR 38.913 §6.1.2 (Dense urban macro ISD 200 m); Indoor: §6.1.1, TR 38.901 Table 7.2-2 | Khoảng cách giữa hai trạm gần nhau (m) của lớp nền. |
| `cells_per_site` | `1` | = | `project_assumption` | K2-5; TR 38.913 Clause 3.1 | Số cell macro mỗi site ("macro TRxP = sector"). Cách đọc này là `project_assumption`: định nghĩa TRxP của 3GPP không có chữ "sector". Indoor: mỗi trạm một TRxP. |
| `micro_per_macro_trxp` | `null` | = | `project_assumption` | NOTE 4 của TR 38.913 §6.1.2 (6 hoặc 10 không bị loại trừ) | Số micro mỗi macro TRxP: 3 → mỗi ô macro có 3 macro + 9 micro = 12 cell. Là tham số, quét độ nhạy; 0 cho biến thể macro-only (đối chứng và để đặt mốc thiết kế PRB). |
| `cluster_radius_m` | `null` | = | `3gpp` | TR 36.872 V12.1.0, Annex A §A.1.1 (Scenario 1), trang 75–76 | Bán kính cụm UE quanh micro (m). Quét 40. Chỉ mượn số của TR 36.872, không sao chép cấu trúc cụm 4–10 small cell. |
| `micro_micro_min_m` | `null` | = | `3gpp` | TR 36.872 V12.1.0 (small cell–small cell) | Khoảng cách tối thiểu giữa hai micro (m). |
| `macro_micro_min_m` | `null` | = | `project_assumption` | K2-3 dòng 7 | Khoảng cách tối thiểu macro - micro (m). Quét 50 đến 75. Con số 105 m của TR 36.872 không dùng (gắn với macro ISD 500 m). |
| `cell_radius_m` | `null` | = | — | — | Không áp dụng cho cả hai kịch bản (thay bằng `isd_m`, `room_size_m`). Giữ `null` để cùng khung với 8 kịch bản. |

### Người dùng

| Khóa | Train | Test-1 | Nhãn nguồn | Tham chiếu | Giải thích |
|---|---|---|---|---|---|
| `n_ue_per_trxp` | `10` | `11` | `3gpp` (train); `project_assumption` (test) | TR 38.913 §6.1.2 NOTE 6; §6.1.1 | Số người dùng mỗi TRxP **của lớp nền** (D4). Indoor: mỗi trạm. Dense urban: mỗi macro TRxP, tính chung cả vùng (UE rải đều lẫn UE theo cụm). Tổng UE = giá trị này × số macro TRxP (Dense urban) hoặc × số cell (Indoor); core tự tính. |
| `ue_distribution` | `"uniform"` | = | `3gpp` (tỉ lệ cụm); cách ghép cụm quanh từng micro `project_assumption` | TR 36.872 V12.1.0; TR 38.913 §6.1.2; Indoor: TR 38.901 Table 7.2-2 | Cách rải người dùng. Dense urban: một phần quanh các micro, phần còn lại đều. Indoor: đều trong phòng. |
| `ue_cluster_share_ratio` | `null` | = | `3gpp` | TR 36.872 V12.1.0 (2/3 UE trong cụm, 1/3 rải đều) | Tỉ lệ UE nằm trong cụm quanh micro (làm tròn từng macro TRxP: 10 UE → 7 cụm + 3 đều). |
| `ue_group_share_ratio` | `[1.0]` | = | `3gpp` | TR 38.913 §6.1.2 (80% trong nhà, 20% ngoài trời); K2-7 | Tỉ lệ mỗi nhóm người dùng (tổng = 1). Các khóa `ue_group_*` là mảng song song: mỗi vị trí là một nhóm. Tỉ lệ trong nhà là giá trị suy ra, không lưu cứng. |
| `ue_group_env` | `["indoor"]` | = | `3gpp` | TR 38.913 §6.1.2 | Môi trường từng nhóm, một trong `indoor`, `outdoor`, `in_vehicle`, `in_train`. |
| `ue_group_speed_kmh` | `[3]` | `[5]` | `3gpp` (train); `project_assumption` (test) | TR 38.913 §6.1.2 (3 km/h trong nhà, 30 km/h ngoài trời); P19 | Tốc độ từng nhóm (km/h). Test-1: nhân 5/3, làm tròn (quy tắc chung, khái quát từ một điểm dữ liệu là Indoor). |
| `ue_group_h_ut_m` | `[1]` | = | `3gpp` | TR 36.873 V12.7.0 Table 6-1 ✅ (Dense urban); TR 38.901 j50 Table 7.2-2 (Indoor) | Chiều cao nền của UE từng nhóm (m). Dense urban: h_UT = 3(n_fl − 1) + 1,5 m, ngoài trời n_fl = 1 nên 1,5 m. Indoor: 1 m (đã đổi tên từ `h_ut_m`). |
| `ue_group_floor_height_m` | `[null]` | = | `3gpp` | TR 36.873 V12.7.0 Table 6-1 ✅ | Chiều cao mỗi tầng (m) của quy tắc độ cao theo tầng; nhóm ngoài trời và Indoor không có tầng nên `null` (D9). |
| `ue_group_n_floors_max_range` | `[null]` | = | `3gpp` (khoảng); cách bốc `project_assumption` | TR 36.873 V12.7.0 Table 6-1 ✅; P18 (Sơn chọn nâng cấp 2026-11-17) | Khoảng của tổng số tầng N_fl ~ U(4, 8); mỗi UE trong nhà bốc n_fl ~ U(1, N_fl) theo seed. Độ cao trung bình UE trong nhà ≈ 9,0 m, toàn mạng ≈ 7,5 m (`derived`). Đối chiếu "mọi UE 1,5 m" giữ làm quét độ nhạy. |
| `ue_mobility_model` | `"straight_random_heading_reflect"` | = | `project_assumption` (giống KB 2, quét độ nhạy) | P15 (khóa tạm 2026-11-15) | Đồng bộ với KB 2 (2026-11-20). UE đi thẳng theo hướng ngẫu nhiên và phản xạ ở biên. |

### Tải

| Khóa | Train | Test-1 | Nhãn nguồn | Tham chiếu | Giải thích |
|---|---|---|---|---|---|
| `design_peak_prb_ratio` | `0.75` | = | `project_assumption` | P8 | Mốc thiết kế: lúc cao điểm, ở tải thiết kế (`design_ue_per_trxp`, `traffic_scale` = 1), tài nguyên sóng (PRB) được dùng 75%. Dense urban đặt tại macro TRxP ở biến thể macro-only. Từ mốc này core suy ra Mbps mỗi người dùng (qua S4). Không dịch chuyển giữa train và test. |
| `design_ue_per_trxp` | `10` | = | `3gpp` | TR 38.913 §6.1.2 NOTE 6; §6.1.1 | Mốc thiết kế về số người mỗi TRxP, không dịch chuyển giữa train và test. |
| `traffic_scale` | `1.0` | `1.1` | `project_assumption` | — | Hệ số nhân tải mỗi người dùng; 1,0 là tải thiết kế. |
| `load_profile_ratios` | `[0.2, 0.5, 1.0]` | = | `project_assumption` | gợi ý ≥ 3 mức: TR 38.913 §7.19 | Ba mức tải so với cao điểm, theo thứ tự thấp, trung bình, cao điểm. Rơi vào ba vùng hành vi: ngủ nhiều, ngủ vừa, gần như không ngủ. |
| `load_profile_selection` | `"by_seed_per_episode"` | = | `project_assumption` | — | Mỗi episode chọn một mức theo seed. |
| `scheduler_policy` | `"max_min_fair"` | = | `project_assumption` | S3 (khóa tạm 2026-11-17) | Cách chia PRB khi thiếu: chia công bằng theo nhu cầu (max-min); nhu cầu chưa phục vụ dồn thành backlog theo UE sang step sau. Chạy mỗi physics step, PRB là số thực. |

### Hiệu suất phổ

| Khóa | Train | Test-1 | Nhãn nguồn | Tham chiếu | Giải thích |
|---|---|---|---|---|---|
| `se_model` | `"truncated_shannon"` | = | `3gpp` (công thức); áp cho NR `project_assumption` | TR 36.942 V19.0.0 Annex A.2 Table A.1 (DL); S4 (khóa tạm 2026-11-17) | Ánh xạ SINR → hiệu suất phổ: η = 0 nếu SINR < `se_snr_min_db`; η = α·log2(1 + SINR) ở giữa; η = `se_max_bps_hz` khi vượt trần. Bộ số là E-UTRA (LTE 2010, 64QAM), chưa phản ánh 256QAM của NR: ghi vào bài. |
| `se_alpha` | `0.6` | = | `3gpp` | TR 36.942 V19.0.0 Table A.1 (DL: α = 0,6) | Hệ số suy giảm α. Quét 0,5 / 0,6 / 0,75. |
| `se_snr_min_db` | `-10` | = | `3gpp` | TR 36.942 V19.0.0 Table A.1 (DL: SNIR_MIN = −10 dB) | Sàn của hiệu suất phổ (dB); dưới mức này η = 0 và không cấp PRB. Khác `sinr_min_db` (ngưỡng RLF). |
| `se_max_bps_hz` | `4.4` | = | `3gpp` | TR 36.942 V19.0.0 Table A.1 (DL: ThruMAX = 4,4 bps/Hz) | Trần hiệu suất phổ (bps/Hz). Quét 4,4 / 5,5547 (CQI 15 của TS 38.214 Table 5.2.2.1-2). |

### Công suất

| Khóa | Train | Test-1 | Nhãn nguồn | Tham chiếu | Giải thích |
|---|---|---|---|---|---|
| `layer_tx_max_dbm` | `[23]` | = | macro 46: `3gpp`; micro 38: `3gpp` (trần theo loại trạm), việc coi micro = Medium Range `project_assumption`; Indoor `project_assumption` | KB 2: TR 38.913 V19.0.0 Table 7.10.1-2 và TR 36.873 Table 6-1 (macro 46); TS 38.104 Table 6.2.1-1 (micro: Medium Range BS ≤ 38 dBm). Indoor: dưới trần 24 dBm của Local Area BS | Tổng công suất phát tối đa của cả cell (dBm). 46 dBm gắn với 10 MHz (LTE) trong khi dự án dùng 100 MHz; giữ 46 / 38 làm baseline bảo thủ. Quét macro 46 / 49 / 56 và micro 38 / 41 (49 và 56 vượt miền EARTH 40 W: ngoại suy tuyến tính, ghi rõ trong bài). Indoor quét 20 đến 24. |
| `layer_tx_dynamic_range_db` | `[20]` | = | `project_assumption` | P6 (Sơn: dùng lại quy tắc Indoor) | `tx_min` = `tx_max` − giá trị này (core tự tính: macro 26, micro 18, Indoor 3 dBm). Là biên dưới của không gian hành động, không phải giới hạn vật lý; bắt buộc quét 10 / 20 / 30. |
| `layer_power_model_class` | `["pico"]` | = | `project_assumption` | P7 | Hàng của mô hình EARTH dùng cho từng lớp. Không có câu nào của 3GPP nói Indoor = Pico hay lớp micro = EARTH Micro. |
| `layer_n_trx` | `[2]` | = | `public_source (paper)`; `n_trx` `derived` từ Table I | Auer 2011 (EARTH), Table I và II | Số chuỗi thu phát mỗi cell. Macro: 3 sector × 2 anten = 6 mỗi site → 2 mỗi sector; micro: 1 × 2 = 2. |
| `layer_p0_w_per_trx` | `[6.8]` | = | `public_source (paper)` | Auer 2011 (EARTH), Table II | Công suất điện nền mỗi chuỗi khi bật (W). Cả cell = `n_trx` × giá trị này (macro 260 W, micro 112 W, Indoor 13,6 W). |
| `layer_p_sleep_w_per_trx` | `[4.3]` | = | `public_source (paper)` | Auer 2011 (EARTH), Table II | Công suất điện mỗi chuỗi khi ngủ (W). Cả cell ngủ: macro 150 W, micro 78 W, Indoor 8,6 W. |
| `layer_power_slope` | `[4.0]` | = | `public_source (paper)` | Auer 2011 (EARTH), Table II | Hệ số Δp: điện bật = `n_trx` × P0 + Δp × công suất phát (W). Số EARTH là LTE 2010, chỉ dùng cấu trúc mô hình. |
| `t_wake_s` | `1` | = | `project_assumption` | D7 (Sơn chốt 2026-11-18); TR 38.864 V18.1.0 §5.1 Table 5.1-4 đã tra 2026-11-22: không có 1 s riêng cho pha đánh thức; giữ `project_assumption` | Thời gian đánh thức cell (s). Bài EARTH không có. Quét 0 đến 10. |

### Máy thu và RLF

| Khóa | Train | Test-1 | Nhãn nguồn | Tham chiếu | Giải thích |
|---|---|---|---|---|---|
| `nf_db` | `9` | = | `3gpp` (từ 2026-11-15) | TR 38.913 V19.0.0 Table 7.10.1-2; TR 36.872 V12.1.0 | Độ ồn của máy thu điện thoại (dB). Chưa kiểm cho từng băng tần; xem lại khi tần số khác 4 GHz. |
| `sinr_min_db` | `-8` | = | `project_assumption` | TS 38.133 V19.6.0 Table 8.1.1-1 chỉ cho BLER 10% / 2%, không có số dB; TR 36.839 V11.1.0 Bảng 5.2.1.3.1 tr. 11 (Qout = -8 dB, Qin = -6 dB; LTE HetNet 2 GHz / 10 MHz; áp cho NR là giả định); đổi từ -6 ngày 2026-11-28 (QĐ-20) | Ngưỡng out-of-sync (dB) so với SINR đánh giá trên cửa sổ theo R-4.17. T310 hết hạn thì tính là RLF (drop). Core suy ra ngưỡng kết nối RSRP từ nhiễu nền, `nf_db` và giá trị này. |
| `rlf_timer_s` | `1.0` | = | `3gpp` | TS 38.331 V19.4.0 §9.2.3 (T310 = 1000 ms); §5.3.10 | Bộ định thời RLF của lớp cao (T310, s), chạy theo chỉ thị và bộ đếm ở QĐ-19. Quét theo N2a. |
| `rlf_n310` | `1` | = | `3gpp` | TS 38.331 V19.4.0 §9.2.3 | Số chỉ thị out-of-sync liên tiếp để khởi động T310. Chỉ thị do lớp vật lý phát theo SRS_Indoor.md 0.6.0 R-4.17: đánh giá trên cửa sổ 400 ms (out) và 200 ms (in), phát mỗi 40 ms; lớp cao đếm N310 / N311 / T310 (QĐ-19). |
| `rlf_n311` | `1` | = | `3gpp` | TS 38.331 V19.4.0 §9.2.3 | Số chỉ thị in-sync liên tiếp lớp cao đếm để dừng T310 theo R-4.17 (QĐ-19). |
| `rlf_in_sync_offset_db` | `2` | = | `project_assumption` | TS 38.133 Table 8.1.1-1 (Qin ứng BLER 2% thấp hơn Qout 10%) | In-sync khi SINR đánh giá trên cửa sổ 200 ms ≥ `sinr_min_db` + giá trị này (= −6 dB), khớp Qin của TR 36.839. 3GPP không cho số dB nên 2 dB do dự án đặt; quét 0 / 2 / 4. |

### QoS

| Khóa | Train | Test-1 | Nhãn nguồn | Tham chiếu | Giải thích |
|---|---|---|---|---|---|
| `drop_threshold_pct` | `1` | = | `project_assumption` | — | Mức đích của tỉ lệ drop (%), không phải cam kết. Cách đo: tổng drop ÷ tổng UE, gộp qua ≥ 10 seed; drop gồm RLF, handover thất bại, forced handover không có đích (N2). |
| `latency_threshold_ms` | `50` | = | `project_assumption` | — | Ngưỡng độ trễ trung bình theo UE (ms). |
| `latency_base_ms` | `4` | = | `project_assumption` | S5 (khóa tạm 2026-11-17); mục tiêu độ trễ eMBB của TR 38.913 (⚠️ số mục chưa kiểm) | Độ trễ nền (ms): d_u = `latency_base_ms` + B_u ÷ X_u (backlog chia tốc độ được phục vụ). Là độ trễ hàng đợi ở tầng lập lịch, không phải đầu cuối. Quét 0 / 4 / 10. |
| `latency_cap_ms` | `500` | = | `project_assumption` | S5 (khóa tạm 2026-11-17) | Trần độ trễ (ms) khi X_u = 0. |
| `cpu_threshold_pct` | `85` | = | `project_assumption` | P8 | Ngưỡng CPU của chip xử lý (%), không chặn ở 95. |
| `cpu_idle_pct` | `10` | = | `project_assumption` | P8 | Mô hình CPU: mức CPU khi không có tải (%). |
| `cpu_design_pct` | `60` | = | `project_assumption` | P8 | Mô hình CPU: mức CPU ở tải thiết kế (%). Thông số chip nhà mạng là bí mật doanh nghiệp nên mô hình tự đặt. |
| `cpu_prb_weight` | `0.5` | = | `project_assumption` | P8 | Mô hình CPU: phần CPU phụ thuộc tải sóng; phần còn lại (1 − giá trị này) phụ thuộc số UE kết nối. Cell ngủ không tính CPU. |
| `prb_threshold_pct` | `95` | = | `project_assumption` | gói chung #1 (2026-10-20) | Ngưỡng PRB (%): trên mức này coi như tắc. Chung cho 8 kịch bản; bắt buộc quét 85 / 90 / 95. |

### Handover

| Khóa | Train | Test-1 | Nhãn nguồn | Tham chiếu | Giải thích |
|---|---|---|---|---|---|
| `ho_a3_offset_db` | `3` | = | `project_assumption` (giống KB 2, quét độ nhạy) | TS 38.331 V19.4.0 §5.5.4.4, §6.3.2; P13 (khóa tạm 2026-11-15) | Đồng bộ với KB 2 (2026-11-20). Quét: 1 / 3 / 6 dB. |
| `ho_hysteresis_db` | `1` | = | `project_assumption` (giống KB 2, quét độ nhạy) | P13 | Đồng bộ với KB 2 (2026-11-20). Quét: 0 / 1 / 2 dB. |
| `ho_ttt_ms` | `320` | = | `project_assumption` (giống KB 2, quét độ nhạy) | TS 38.331 V19.4.0 (IE TimeToTrigger); P13 | Đồng bộ với KB 2 (2026-11-20). Quét: 160 / 320 / 640 ms. TTT phải là bội của `physics_step_s`. |

### Mô phỏng

| Khóa | Train | Test-1 | Nhãn nguồn | Tham chiếu | Giải thích |
|---|---|---|---|---|---|
| `control_step_s` | `1` | = | `project_assumption` | Tầng 4 câu 2 | Bước điều khiển của agent (s); phải chia hết cho `physics_step_s`. |
| `physics_step_s` | `0.04` | = | `project_assumption` (giống KB 2, quét độ nhạy) | P15 (khóa tạm 2026-11-15) | Đồng bộ với KB 2 (2026-11-20). Bước vật lý 0,04 s. Quét: test hội tụ với 0,02 và 0,01 s. |
| `episode_length_s` | `600` | = | `project_assumption` (giống KB 2, quét độ nhạy) | P15 | Đồng bộ với KB 2 (2026-11-20). Quét: 300 / 1200 s. JSON chốt 600 s và được ưu tiên so với 300 s trong docs Indoor. |
| `init_connection` | `"best_rsrp_at_t0"` | = | `project_assumption` | Tầng 4 câu 8 | Lúc bắt đầu, mỗi UE đã kết nối vào cell có RSRP tốt nhất (dưới ngưỡng thì không kết nối). |
| `init_cell_state` | `"on"` | = | `project_assumption` | Tầng 4 câu 8 | Lúc bắt đầu mọi cell bật. |
| `warmup_s` | `0` | = | `project_assumption` | Tầng 4 câu 8 | Không warm-up; KPI chấm từ step đầu. |

---

## 3. Giá trị core tự tính (đáp án để viết test)

Đã tính lại bằng script ngày 2026-10-18; hai dòng cuối (tỉ lệ trong nhà, số drop tối đa) thêm ngày 2026-10-22, kiểm tay.

| Đại lượng | Công thức | Train · Test-1 |
|---|---|---|
| Số trạm, số cell | `layout_rows × layout_sites_per_row`; × `cells_per_site` | 12; 12 |
| Số UE | `n_ue_per_trxp × số cell` | 120 · 132 |
| Công suất nền, ngủ (cả cell) | `n_trx × p0_w_per_trx`; `n_trx × p_sleep_w_per_trx` | 13,6 W; 8,6 W |
| Điện khi phát tối đa | 13,6 + `power_slope` × 0,1995 W (23 dBm) | ≈ 14,398 W |
| `tx_min` | `tx_max_dbm − tx_dynamic_range_db` | 3 dBm |
| Số sóng con; độ lệch RSRP | 12 × `n_rb`; 10·log10(3276) | 3276; ≈ 35,15 dB |
| Nhiễu nền mỗi sóng con | −174 + 10·log10(`scs_khz` × 1000) | ≈ −129,23 dBm |
| Ngưỡng kết nối RSRP | nhiễu nền + `nf_db` + `sinr_min_db` | ≈ −128,23 dBm |
| PRB cao điểm | `design_peak_prb_ratio × (n_ue_per_trxp / design_ue_per_trxp) × traffic_scale` | 0,75 · 0,9075 |
| CPU | `idle + (design − idle) × [w × PRB/0,75 + (1 − w) × UE/10]` | (PRB 0; UE 0) → 10%; (0,75; 10) → 60%; (0,75; 20) → 85% |
| PRB mỗi cell theo mức tải | 0,75 × `load_profile_ratios` | 0,15 · 0,375 · 0,75 |
| Tỉ lệ UE trong nhà | tổng `ue_group_share_ratio` của các nhóm có `ue_group_env` = indoor | 1,0 |
| Số drop tối đa để drop rate < 1% (gộp 10 seed) | UE × 10 seed × 1%, làm tròn xuống, trừ 1 nếu chia hết | 1200 UE → 11 · 1320 UE → 13 |

Kênh Indoor (fc = 4 GHz): PL_LOS(d3D = 10 m) ≈ 61,74 dB; PL_NLOS ≈ 70,59 dB; P_LOS tại d2D-in = 5 / 49 / 100 m = 1 / ≈ 0,537 / ≈ 0,424; d3D tối thiểu = 2 m.

Ví dụ hành vi (tính thô, dồn người đều sang cell còn thức): mức thấp, ngủ 8/12 cell → cell còn lại ≈ 0,45; mức trung bình, ngủ 6/12 → ≈ 0,75; cao điểm, ngủ 1/12 → ≈ 0,82.

---

## 4. Test-1 và hồ sơ tải

- Test-1 lệch đúng ba khóa: `n_ue_per_trxp` 10 → 11, `traffic_scale` 1,0 → 1,1, `ue_group_speed_kmh` [3] → [5]. PRB cao điểm ≈ 0,91: nặng hơn train rõ rệt nhưng còn dư khoảng 9% so với 100%, nên test còn công bằng (có cách giữ drop dưới 1%).
- `design_peak_prb_ratio` và `design_ue_per_trxp` là **mốc thiết kế**, không dịch chuyển. Nếu dịch chuyển cùng lúc với số UE thì hai tham số chồng nhau (phương án 14 UE và PRB 0,80 từng bị loại vì lý do này).
- Hồ sơ tải 0,2 / 0,5 / 1,0 dùng chung cho train và test.
- Biên độ được khai báo trước khi train, không chỉnh sau khi xem kết quả. Seed (từ 10 seed trở lên) nằm ở cấu hình chạy.

---

## 5. Khoảng quét độ nhạy (cấu hình thí nghiệm)

| Khóa | Quét |
|---|---|
| `layer_tx_max_dbm` | 20 đến 24 |
| `layer_tx_dynamic_range_db` | 10, 20, 30 (bắt buộc; nếu agent cứ chạm biên dưới thì nới biên) |
| `t_wake_s` | 0 đến 10 |
| `design_peak_prb_ratio` | 0,6 và 0,8 |
| `cpu_design_pct`; `cpu_threshold_pct` | 50 đến 70; 80 đến 90 |
| `layer_power_model_class` | femto và micro |
| `prb_threshold_pct` | 85, 90, 95 (bắt buộc) |

---

## 6. Ô `null` còn lại

| Khóa | Lý do | Việc cần làm |
|---|---|---|
| `cell_radius_m` | không áp dụng cho Indoor | không |
| `o2i_model`, `n_sites`, `micro_per_macro_trxp`, `cluster_radius_m`, `micro_micro_min_m`, `macro_micro_min_m`, `ue_cluster_share_ratio`, `ue_group_floor_height_m`, `ue_group_n_floors_max_range` | chỉ dành cho Dense urban (hoặc kịch bản có O2I, nhiều lớp) | không |
| phần tử cuối của `layer_sf_corr_dist_m` (O2I) | Indoor không có O2I | không |

Ghi chú: schema 0.4.0 đã thêm RLF, scheduler, hiệu suất phổ, latency, danh sách lớp cell (D8); các khóa chỉ dành cho Dense urban (`o2i_model`, `n_sites`, `micro_per_macro_trxp`, cluster, `ue_cluster_share_ratio`, `ue_group_floor_height_m`, `ue_group_n_floors_max_range`) là `null` ở Indoor.

---

## 7. Nhóm nào dùng chung cho cả 8 kịch bản?

"Dùng chung" có hai nghĩa: **cùng khóa** (cùng schema) và **cùng giá trị**. Cả 8 file có cùng khóa; còn giá trị thì như sau.

| Nhóm | Cùng khóa | Cùng giá trị? |
|---|---|---|
| Sóng, kênh, hình học, người dùng | có | không, riêng từng kịch bản |
| Tải (mốc thiết kế, hồ sơ tải) | có | phương pháp chung; giá trị mặc định chung, đổi khi có lý do |
| Công suất | có | mô hình EARTH chung; tham số theo loại trạm (macro, RRH, micro, pico) |
| Máy thu | có | phương pháp chung; `nf_db` xem lại khi tần số khác 4 GHz |
| QoS: drop, latency, CPU | có | 🟡 đề xuất dùng chung (1%, 50 ms, mô hình CPU), đổi khi có lý do |
| **`prb_threshold_pct`** | có | ✅ **một giá trị chung 95** (khóa 2026-10-20) |
| **Handover (`ho_*`)** | có | **cơ chế chung, giá trị riêng theo tốc độ** |
| Mô phỏng: `control_step_s`, `init_*` | có | chung (Tầng 4 câu 8 áp dụng cho cả 8); `physics_step_s` riêng theo tốc độ |

**PRB.** Khái niệm dùng cho cả 8. Đã khóa một ngưỡng chung 95% (đường trên 95% coi như tắc), cao hơn mốc thiết kế 75% và cao hơn PRB cao điểm của Test-1 (≈ 91%). Dùng chung để đỡ phải quyết 8 lần; chỉ tách khi một kịch bản có lý do.

**Handover.** Cơ chế A3 + TTT áp dụng cho mọi UE ở cả 8 kịch bản (Tầng 4 câu 5). Nhưng giá trị nên phụ thuộc tốc độ: người đi bộ trong phòng khác tàu 350 đến 500 km/h (tàu cần chuyển cell nhanh hơn nhiều). TS 38.331 quy định tập giá trị cho phép của các tham số này (đã kiểm bản gốc 2026-11-15: `timeToTrigger` là ENUMERATED có ms320; `a3-Offset` là INTEGER −30..30, đơn vị 0,5 dB), còn chọn giá trị nào là việc của nhà mạng. Kịch bản quan trọng nhất là High Speed (mức 2).

---

## 8. Yêu cầu gợi ý cho SRS

1. File kịch bản là JSON phẳng, mọi khóa có đơn vị trong tên (hoặc hậu tố `_pct`, `_ratio`).
2. Loader từ chối khóa lạ và báo lỗi khi thiếu khóa bắt buộc; `null` hợp lệ chỉ ở khóa được phép `null` (mục 6).
3. Mỗi khóa JSON có đúng một dòng trong file ghi chú, với nhãn nguồn thuộc danh sách hợp lệ (test tự động).
4. File test chỉ khác file train ở các khóa trong `shifted_params` (test tự động).
5. Không lưu giá trị suy ra; core tính, test đối chiếu với mục 3.
6. Commit và gắn tag Git trước khi train; schema đóng băng cùng bản core.
7. Khoảng quét độ nhạy nằm ở cấu hình thí nghiệm, không nằm ở file kịch bản.
