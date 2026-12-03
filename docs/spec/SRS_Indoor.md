# SRS – Core mô phỏng viễn thông Indoor Hotspot (KB 1)

> **Bản 0.6.3, 2026-11-29:** chỉ sửa nhãn cấu hình của số đo lịch sử ở R-4.42, R-4.43, R-4.47 (và R-4.58 nếu có nhắc); không đổi gì khác.

> **Bản 0.6.2, 2026-11-29:** chỉ sửa chữ cho khớp code simulator 0.2.0 và ghi quyết định đã chốt (R-2.1, R-4.34a, R-4.42, R-4.43, R-4.50, R-4.60, R-5.6, R-8.5, R-8.6, mục 10); không đổi công thức, hành vi, golden, QĐ.

> **Bản 0.6.1, 2026-11-28:** chỉ đồng bộ chữ với code simulator 0.2.0 (R-2.2, R-3.2a, R-3.10, R-4.30, R-4.50, R-4.60, R-5.6, R-8.5, R-8.9, R-8.10, bảng 7.8, mục 10); không đổi công thức, hành vi, golden, QĐ.

> **Bản 0.6.0, 2026-11-28 (Sơn duyệt QĐ-19, chọn QĐ-20 = -8):** đổi quy ước RLF (R-4.17, R-4.41, R-4.43 hàng 4-6, R-4.44, R-4.47 phần hệ quả, R-4.58 phần lưu ý, R-3.7, mục 2.2, QĐ-19 mới) và ngưỡng `sinr_min_db` từ -6 sang -8 dB (mục 2.2, VD-1 chỉ chữ ngưỡng, VD-6, VD-7 viết lại, VD-8, T-CON-02, QĐ-20 đóng). Golden VD-1 (số RSRP), VD-2 đến VD-5, VD-9 đến VD-11 KHÔNG đổi. Không đổi công thức nào khác, QĐ-1 đến QĐ-18. SRS 0.6.0 dùng `sinr_min_db = -8`. JSON KB 1, 2, 3 (train, test1) đã đổi sinr_min_db = -8 ngày 2026-11-28; simulator 0.2.0 (2026-11-28) đã cài quy ước RLF của QĐ-19; test T-CON-03 / T-FSM-01 / golden VD-6, VD-7, VD-8 đã theo 0.6.0. (R-4.17 vá I = ceil, thêm VD-7 (f))

> **Bản:** 0.5.1, 2026-11-26 — chỉ đổi cách ghi dung sai golden và hai chỗ làm rõ; không đổi công thức, golden, QĐ, mã R.
> VD-1: sửa số in P_LOS hàng d2D = 10 m.
> 0.5.1 do Codex sửa tạm theo yêu cầu của Sơn; Claude 1 nên rà lại khi quay lại.
> **Mã/mục bị chạm ở 0.5.1:** R-4.34a, R-4.59, mục 7.7, bảng 7.8.
> **Bản 0.5.0 (giữ để truy vết):** 0.5.0, 2026-11-26 (Sơn tạm chốt bộ mặc định ngày 2026-11-26; `project_assumption`, đổi được trước freeze). **Chỉ đổi phân công trách nhiệm giữa module, chữ ký giao diện, vài điều khoản mâu thuẫn, bảng test và đường dẫn test.** **Không đổi** công thức, hành vi mô phỏng, golden (7.7, VD-1 đến VD-11), số kiểm (`η_h` = 0,651155; `R_design` = 4 799 663 bit/s), QĐ-1 đến QĐ-15, mã `R-x.y` đã có (mã mới thêm dạng `R-x.ya`).
> **Mã R bị ảnh hưởng ở 0.5 (lý do):** R-3.2a (enum và mảng trạng thái ở `state.py`), R-3.4 (kênh nhận `Generator` thuần, tránh vòng import), R-3.7 (`tx_dbm` cập nhật mọi mode), R-3.10 (`StepResult.events`), R-4.1 (một nơi bốc UE và mức tải), R-4.28 (`n_clipped` đếm cả cell ngủ), R-4.34 và **R-4.34a mới** (`apply_control` thuộc `energy/`), R-4.50 (`spawn` trả `SeedSequence`, bọc `Generator(PCG64)`), R-4.57 (khóa cache), R-4.59, R-4.60, R-5.6 (dòng bảng cell ngủ), R-8.3, R-8.5 (log do `experiments` ghi), R-8.9, R-8.12; bảng 7.8 và đường dẫn test; QĐ-16 đến QĐ-18 mới.
> **Test mới / đổi ở 0.5:** mới T-DOM-01, T-RNG-02, T-BKL-01; T-LOG-01 tách thành T-LOG-01a (`simulator`) và T-LOG-01b (`experiments`); đổi T-CH-02, T-ORD-01, T-ERR-01, T-TYPE-01, T-REL-01; bảng 7.8 thêm cột "gói"; T-ARCH-01 ở `tests/architecture/`; T-STEP-01 vào danh sách đường dẫn; quy ước ID test nằm trong tên hàm.
> **Bản 0.4 (giữ để truy vết):** 0.4, 2026-11-24 (Sơn duyệt 2026-11-23). **Chỉ đổi cấu trúc repo, đường dẫn, tên module và điều khoản kiến trúc** (R-1.3, R-3.1, R-3.2a mới, R-3.4, R-4.50, R-4.57, R-4.59, R-4.60, R-6.2, R-8.1, R-8.4, R-8.7 đến R-8.12, T-ARCH-01, T-ORD-01, T-CH-02, T-REL-01, bảng đường dẫn test ở 7.8, QĐ-15 mới). **Không đổi** công thức, hành vi mô phỏng, golden (7.7), RNG, QĐ-1 đến QĐ-14, mã `R-x.y`.
> **Bản 0.3 (giữ để truy vết):** 0.3, hoàn chỉnh 3/3 (G1 đến G12), 2026-11-22. Phần mới đánh dấu R-3.6 đến R-3.10, R-4.22 đến R-4.23 (viết lại), R-4.28 đến R-4.40, R-5.6 đến R-5.8, R-4.41 đến R-4.60, R-8.5 đến R-8.12, QĐ-8 đến QĐ-14 (Sơn đã duyệt 2026-11-22); mục 7.7 (ví dụ tính tay, G7) và 7.8 (truy vết yêu cầu → test, G8). **Sửa thứ tự R-4.3** (SINR tính trước máy trạng thái). **Phạm vi:** chỉ kịch bản Indoor, chạy từng kịch bản riêng lẻ. Hình học 3D ở **mức A** (xem mục 9).
> **Đầu vào duy nhất của core:** `indoor_train.json`, `indoor_test1.json` (schema 0.4.0). Giải thích từng khóa: `indoor_params_notes.md`.
> **Ngoài file này:** agent AI, reward, viewer, KB 2 đến 8, hành lang Bắc–Nam. Core viết **mới hoàn toàn**, không dịch mã gói thi.
> **Nhãn nguồn:** `3gpp` · `public_source (paper)` · `derived` · `project_assumption`. ⚠️ = chưa xác nhận bản gốc, phải kiểm trước khi code.
> **Mã yêu cầu:** `R-x.y`. Mỗi `R` phải có ít nhất một test (mục 7). Chỗ ghi **[QĐ-n]** là quyết định mở, mặc định ở mục 10.

---

## 1. Mục tiêu và phạm vi

- **R-1.1** Core mô phỏng mạng 12 cell trong một phòng, trả về năng lượng và KPI theo từng control step, để lớp AI điều khiển bật/ngủ và công suất phát mỗi cell.
- **R-1.2** Scope (đã khóa): một nhà mạng; điều khiển ở mức cell; **chỉ đường xuống (DL)**; có scheduler (max-min); eMBB non-full-buffer theo hồ sơ tải 3 mức. **Không có:** fast fading, MIMO, búp sóng, HARQ, idle mode, CU/DU/RU, công suất dùng chung cấp site, UL.
- **R-1.3** `simulator/` không chứa policy, observation encoding hay reward, và **không import** gì từ `ai/`, `experiments/`, `web/`. Luật phụ thuộc: `simulator` ← `ai` ← `experiments` ← `web/backend`; **chỉ cấm import ngược**, không bắt buộc đi qua tầng trung gian: `experiments` gọi trực tiếp `ai` và `simulator`; `web/backend` gọi trực tiếp `simulator` (QĐ duyệt 2026-11-23).
- **R-1.4** Core đóng băng theo version; sửa core là bản mới (changelog, seed).

## 2. Đầu vào và giá trị suy ra

### 2.1 Loader

- **R-2.1** Từ chối khóa lạ; báo lỗi khi thiếu khóa bắt buộc; `null` chỉ hợp lệ ở khóa được phép (mục 6 của `indoor_params_notes.md`). Chỉ chấp nhận `schema_version == "0.4.0"`.
  Kiểm kiểu giá trị JSON (theo code `scenario/config.py`): khóa kiểu số thực nhận số JSON là `int` hoặc `float`. Khóa kiểu số nguyên chỉ nhận `int` (giá trị `3.0` bị từ chối). `bool` và chuỗi không được ép sang số. Mảng kiểm kiểu từng phần tử rồi đóng băng thành tuple.
- **R-2.2** File test chỉ được khác file train ở các khóa trong `shifted_params` (cộng 5 khóa định danh `name`, `description`, `role`, `base_ref`, `shifted_params`). Loader kiểm khi nạp cặp và yêu cầu `scenario`, `schema_version` bằng nhau. `declared_on` được so như khóa thông thường, chỉ được khác nếu nằm trong `shifted_params` của test1.
  Không thêm ràng buộc `declared_on` luôn bằng nhau (QĐ 2026-11-29): giữ hành vi hiện tại.
- **R-2.3** Các khóa mảng `layer_*`, `ue_group_*` của Indoor có đúng 1 phần tử.

### 2.2 Đại lượng core tự tính (đáp án test)

| Đại lượng | Công thức | Giá trị (train · test1) |
|---|---|---|
| Số cell | `layout_rows × layout_sites_per_row × cells_per_site` | 12 |
| Vị trí cell | x = `layout_x0_m + k·layout_x_step_m` (k = 0..5), y ∈ `layout_row_y_m`, z = `layout_h_bs` = 3 | x = 10, 30, …, 110; y = 15, 35 |
| Số UE | `n_ue_per_trxp × số cell` | 120 · 132 |
| Công suất nền / ngủ (cả cell) | `n_trx·p0`, `n_trx·p_sleep` | 13,6 W · 8,6 W |
| Điện khi bật ở tx_max | 13,6 + `power_slope`·P_tx(W) | 14,398 W (23 dBm = 0,1995 W) |
| `tx_min` | `tx_max − tx_dynamic_range` | 3 dBm |
| Số sóng con | `12 × n_rb` | 3276 |
| Độ lệch RSRP | 10·log10(3276) | ≈ 35,15 dB |
| Nhiễu nền / sóng con (RE) | −174 + 10·log10(`scs_khz`·1000) | ≈ −129,23 dBm; kèm `nf_db` = 9 → ≈ −120,23 dBm |
| Ngưỡng kết nối RSRP | nhiễu nền (RE) + `nf_db` + `sinr_min_db` | ≈ −128,23 dBm |
| PRB cao điểm thiết kế | `design_peak_prb_ratio × (n_ue_per_trxp / design_ue_per_trxp) × traffic_scale` | 0,75 · 0,9075 |
| PRB mỗi cell theo mức tải | 0,75 × `load_profile_ratios` | 0,15 · 0,375 · 0,75 |
| Số physics step mỗi control step | `control_step_s / physics_step_s` | 25 |
| Số physics step mỗi episode | `episode_length_s / physics_step_s` | 15 000 |
| TTT | `ho_ttt_ms / (physics_step_s·1000)` | 8 step |
| Số step cửa sổ out-of-sync / in-sync | `T_eval_out / physics_step`, `T_eval_in / physics_step` (R-4.17) | 10 / 5 |
| Khoảng chỉ thị RLF (step) | `max(1, ceil(T_ind / physics_step))` | 1 |
| Số drop tối đa để drop rate < 1% (gộp 10 seed) | UE × 10 × 1%, làm tròn xuống, trừ 1 nếu chia hết | 11 · 13 |

`sinr_min_db = -8` (QĐ-20): `Θ = -8 dB`, `Θin = Θ + rlf_in_sync_offset_db = -6 dB`.

Ghi chú `derived`: tắt công suất phát từ 23 xuống 3 dBm chỉ tiết kiệm 4·(0,1995 − 0,002) ≈ 0,79 W mỗi cell (≈ 5,5%); cho cell ngủ tiết kiệm 14,398 − 8,6 ≈ 5,8 W (≈ 40%). Đòn bẩy chính là **ngủ cell**.

## 3. Kiến trúc và thực thể

- **R-3.1** Hai phần: `simulator/` (package `energy5g-sim`; mô phỏng, thuần Python + NumPy, không phụ thuộc gym/torch/scipy) và adapter Gymnasium (thuộc `ai/`, ngoài SRS này). `simulator/` chạy được độc lập bằng script.
- **R-3.2** Thực thể: `Room` (kích thước, danh sách vật cản **rỗng** ở mức A), `Cell` (id, vị trí 3D, mode, tx, bộ đếm wake), `UE` (id, vị trí 3D, hướng, serving, trạng thái RLF/TTT, backlog), `ChannelModel` (giao diện cắm được), `Scheduler`, `EnergyModel`, `KpiAccumulator`.
- **R-3.2a** (0.4) Năm **miền thay thế**, mỗi miền là một giao diện (Protocol) trong `simulator/`: `propagation` (`ChannelModel`, R-3.4), `mobility` (mô hình di chuyển UE), `connectivity` (máy trạng thái kết nối, R-4.41 đến R-4.49), `scheduling` (scheduler, R-4.22), `energy` (CPU, điện, sleep/wake, R-4.24 đến R-4.27). Mức A cài một bản cho mỗi miền; thay một miền (ví dụ kênh mức B) là cài đặt khác của đúng giao diện đó, **không sửa** miền khác. `link/` là phép tính chung (RSRP từ suy hao, SINR, η), không phải miền thay thế; năm miền thay thế là `propagation`, `mobility`, `connectivity`, `scheduling`, `energy`. (0.5) Enum `mode` (0 sleep, 1 waking, 2 on) và định nghĩa các mảng trạng thái R-3.7 đặt ở **module lá** `simulator/src/energy5g_sim/state.py` (không nằm trong `energy/`); mọi miền import từ đây, không import chéo giữa các miền.
- **R-3.3** Mọi vị trí là mảng NumPy (x, y, z) mét. Cell z = 3, UE z = 1 (`ue_group_h_ut_m`).
- **R-3.4** `ChannelModel` (miền `propagation`) là giao diện **thuần hình học**, chốt ở **QĐ-15 (Option A)**: `reset(cfg, rngs)` với `rngs` là mapping từ tên trường đến tuple `numpy.random.Generator` thuần do engine ghép từ `RandomStreams` (R-4.50). Kênh dùng mapping này để dựng trường (R-4.51), không phụ thuộc vào lớp trạng thái RNG. `loss_db(cell_pos_m, ue_pos_m) -> (loss_db (M,N) f64, los (M,N) bool)` với `loss_db = PL + SF_dB` (R-4.7 đến R-4.10, R-4.53, R-4.54); `median_loss_db(cell_pos_m, ue_pos_m) -> (M,N) f64` **tất định** (không SF, không seed; LOS nếu `P_LOS ≥ 0,5`), dùng cho `design_rate` (R-4.57). Kênh **không** biết `tx`, `mode`, `n_rb`. Phần `link/` tính `rsrp = tx_dbm − 10·log10(12·n_rb) − loss_db` (`rsrp_from_loss`), đặt NaN cho cell không `on`. Mức A cài `InHOfficeChannel`; mức B (tường, sàn) chỉ thay phần suy hao bằng cài đặt khác. Số liệu (golden, RNG, `η_h`) không đổi so với 0.3, chỉ đổi chỗ đặt phép tính RSRP.
- **R-3.5** Không dùng RNG toàn cục. Mỗi nguồn ngẫu nhiên có một `numpy.random.Generator` riêng sinh từ `SeedSequence(seed).spawn(...)`: vị trí/hướng UE, LOS và shadow fading, chọn mức tải. Kết quả không phụ thuộc thứ tự gọi hàm.

### 3.1 Kiểu và hình dạng dữ liệu (G1)

- **R-3.6** Quy ước: N = số cell (12), M = số UE (120 hoặc 132). Số thực là `float64`; số nguyên là `int32` (id, bộ đếm step) hoặc `int8` (enum); logic là `bool`. **Không dùng `float32`** trong core (để tái lập từng bit, mục 7.4). Thời gian: `step` là số nguyên physics step; `sim_time_s = step · physics_step_s` tính từ `step`, không cộng dồn. Hậu tố tên biến cho đơn vị: `_m`, `_dbm`, `_db`, `_w`, `_bps`, `_bit`, `_ms`, `_s`, `_kwh`, `_pct` (0 đến 100), `_ratio` (0 đến 1).
- **R-3.7** Trạng thái nội bộ (mảng NumPy; mã enum chi tiết của UE ở G3, bước 2):

| Mảng | Shape | dtype | Đơn vị / giá trị | Ghi chú |
|---|---|---|---|---|
| `cell.pos_m` | (N, 3) | f64 | m | z = 3 |
| `cell.mode` | (N,) | i8 | 0 = sleep, 1 = waking, 2 = on | |
| `cell.tx_dbm` | (N,) | f64 | dBm | tx yêu cầu đã clip; **cập nhật ở mọi mode** (sleep, waking, on), là tx dùng khi wake (R-4.34a) |
| `cell.wake_left_step` | (N,) | i32 | step | 0 khi không waking |
| `cell.u_ratio`, `cell.u_prev_ratio` | (N,) | f64 | 0..1 | PRB dùng ở step này / step trước; 0 nếu cell không `on` |
| `cell.n_ue` | (N,) | i32 | UE | |
| `cell.cpu_pct` | (N,) | f64 | % | NaN nếu cell không `on` |
| `cell.p_w` | (N,) | f64 | W | |
| `ue.pos_m` | (M, 3) | f64 | m | z = 1 |
| `ue.heading_rad` | (M,) | f64 | rad | |
| `ue.serving` | (M,) | i32 | id cell, −1 = chưa kết nối | |
| `ue.rsrp_dbm` | (M, N) | f64 | dBm | NaN với cell không `on` |
| `ue.sinr_db` | (M,) | f64 | dB | NaN nếu không có serving |
| `ue.sinr_hist_db` | (M, W_out) | f64 | dB | vòng đệm SINR serving, W_out = số step cửa sổ out-of-sync (10 ở 0,04 s); chỉ `hist_len` mẫu gần nhất hợp lệ |
| `ue.hist_len` | (M,) | i32 | mẫu | 0..W_out; 0 khi NONE hoặc vừa đặt lại |
| `ue.ttt_cnt` | (M, N) | i32 | step | −1 = timer TTT không chạy; ≥ 0 = số step đã trôi từ lúc bắt đầu (R-4.45) |
| `ue.n310_cnt`, `ue.n311_cnt` | (M,) | i32 | chỉ thị | |
| `ue.t310_step` | (M,) | i32 | step | −1 = T310 không chạy |
| `ue.demand_bps`, `ue.served_bps` | (M,) | f64 | bit/s | |
| `ue.backlog_bit` | (M,) | f64 | bit | ≥ 0 |
| `ue.prb_alloc` | (M,) | f64 | PRB (số thực) | |
| `ue.latency_ms` | (M,) | f64 | ms | NaN nếu UE không được phục vụ bởi cell `on` |

- **R-3.8** `Observation` (dataclass đóng băng; mảng là **bản sao**, sửa chúng không đổi core). Test: sửa `obs.cell_cpu_pct[0]` rồi `step` tiếp, kết quả không đổi.

| Trường | Shape / kiểu | Đơn vị |
|---|---|---|
| `cell_mode` | (N,) i8 | enum như R-3.7 |
| `cell_tx_dbm` | (N,) f64 | dBm |
| `cell_n_ue` | (N,) i32 | UE |
| `cell_u_ratio` | (N,) f64 | 0..1 |
| `cell_cpu_pct` | (N,) f64 | %; NaN nếu không `on` |
| `cell_p_w` | (N,) f64 | W |
| `sim_time_s` | float | s |
| `energy_kwh` | float | kWh tích lũy từ đầu episode |
| `power_w` | float | W, tổng N cell ở physics step cuối |
| `n_connected` | int | UE |
| `latency_mean_ms` | float | ms; NaN nếu không UE nào có mẫu |

- **R-3.9** `CoreControl`: `sleep` (N,) `bool` ndarray; `tx_dbm` (N,) ndarray kiểu số thực. Quy tắc kiểm: R-5.6.
- **R-3.10** `StepResult`: `obs: Observation`; `kpi: KpiRaw` (của control step vừa chạy); `terminated: bool` (luôn `False`: Indoor không có điều kiện kết thúc tự nhiên); `truncated: bool` (`True` ở control step thứ 600, tức physics step 15 000); `events: list[dict]` (sự kiện của control step, R-8.3, R-8.5); `info: dict` gồm `clipped` (N,) bool và `step_index` int (số thứ tự control step vừa chạy, đếm từ 1).

## 4. Hành vi mô phỏng

### 4.1 Thời gian và thứ tự

- **R-4.1** `reset(cfg, seed)`: chọn mức tải của episode (một trong `load_profile_ratios`, theo seed, giữ không đổi cả episode); rải UE đều trong phòng (UE cách tường ≥ 0), hướng đi bốc đều [0, 2π) (cả hai do `mobility/place_ues` bốc từ `streams.ue_pos` và `streams.ue_heading`, thứ tự x → y → hướng; mức tải do `engine` bốc từ `streams.load_level`; mỗi nguồn chỉ bốc ở một nơi); mọi cell bật ở `tx_max` (**[QĐ-12]**); mỗi UE kết nối cell có RSRP cao nhất nếu ≥ ngưỡng kết nối, không thì chưa kết nối; không warm-up.
- **R-4.2** Một `step(control)` = 1 control step = 25 physics step. **Control được áp trước physics step đầu** và giữ suốt control step (Tầng 4 câu 4). Không thêm trễ nhân tạo; chỉ có trễ vật lý (`t_wake`, TTT).
- **R-4.3** Thứ tự mỗi physics step (**sửa ở 0.3**: ma trận SINR tính *trước* máy trạng thái, vì RLF và handover cần SINR; ở 0.2 SINR nằm sau máy trạng thái nên vòng phụ thuộc không giải được):
  0. (chỉ ở physics step đầu của control step) áp control (R-4.34); 1. cập nhật di chuyển UE; 2. `channel.loss_db` rồi `rsrp_from_loss` cho mọi cặp (UE, cell `on`) (R-3.4); 3. ma trận SINR (M, N) theo `u_prev` (R-4.13a); 4. máy trạng thái kết nối (R-4.41 đến R-4.49: forced handover, RLF, A3 + TTT, gắn lại); 5. scheduler, latency (R-4.22); 6. CPU; 7. công suất và năng lượng; 8. ghi KPI, giảm bộ đếm wake (R-4.35); 9. `u_prev ← u`.
- **R-4.4** Episode kết thúc sau 15 000 physics step (600 s). Không có tín hiệu `done` giả: core báo `terminated`/`truncated` đúng nghĩa, kể cả transition cuối.

### 4.2 Di chuyển UE

- **R-4.5** `straight_random_heading_reflect` (`project_assumption`): UE đi thẳng với tốc độ `ue_group_speed_kmh` (3 km/h ≈ 0,833 m/s; test1: 5), chạm biên phòng thì phản xạ. z cố định.

### 4.3 Kênh (mức A, `3gpp`: TR 38.901 V19.5.0)

- **R-4.6** d2D = khoảng cách ngang cell–UE; d3D = √(d2D² + (3 − 1)²) (≥ 2 m).
- **R-4.7** Path loss InH-Office, fc = `layer_carrier_ghz` (GHz):
  `PL_LOS = 32,4 + 17,3·log10(d3D) + 20·log10(fc)`;
  `PL'_NLOS = 38,3·log10(d3D) + 17,30 + 24,9·log10(fc)`; `PL_NLOS = max(PL_LOS, PL'_NLOS)`.
  Khớp giá trị kiểm: d3D = 10 m, fc = 4 GHz → 61,74 dB (LOS), 70,59 dB (NLOS).
  Đã đối chiếu bản gốc (TR 38.901 V19.5.0, §7.4.1 Table 7.4.1-1, 2026-11-22): khoảng hiệu lực d3D = 1–150 m cho cả LOS và NLOS, fc từ 0,5 đến 100 GHz. Trong phòng d3D ≈ 2–130,015 m nên không cần ngoại suy. Dùng công thức **baseline**, không dùng dòng Optional. Core `raise` nếu d3D ngoài [1, 150] m (**[QĐ-2]** đã đóng).
- **R-4.8** Xác suất LOS (Open office, `3gpp`), d = d2D-in:
  `P_LOS = 1` nếu d ≤ 5 m; `exp(−(d − 5)/70,8)` nếu 5 < d ≤ 49; `0,54·exp(−(d − 49)/211,7)` nếu d > 49.
  Giá trị kiểm: d = 5 / 49 / 100 m → 1 / 0,537155 / 0,424394 (đã đối chiếu Table 7.4.2-1; d là d2D-in, với Indoor bằng d2D; bảng không nêu giới hạn trên của d).
- **R-4.9** Trạng thái LOS/NLOS mỗi cặp (UE, cell) là **hàm của vị trí**, không bốc độc lập mỗi step: dùng trường ngẫu nhiên đều tương quan không gian cố định theo seed, bốc LOS khi giá trị < P_LOS (**[QĐ-3]**).
- **R-4.10** Shadow fading có tương quan không gian: R(Δx) = exp(−Δx/d_cor), d_cor = 10 m (LOS), 6 m (NLOS) (`layer_sf_corr_dist_m`; `3gpp` Table 7.5-6, §7.4.4). σ_SF (Table 7.4.1-1, Indoor-Office, đã đối chiếu bản gốc): LOS 3 dB, NLOS 8,03 dB (baseline).
- **R-4.11** `RSRP_{u,c}(dBm) = P_tx,c − 10·log10(12·n_rb) − PL − SF`. Gain ăng-ten cố định 0 dB (**[QĐ-4]**, `project_assumption`). `P_tx,c` là **tổng công suất phát của cả cell**. (0.4: phép tính này nằm ở `link/rsrp_from_loss`, `loss_db = PL + SF_dB` do `ChannelModel` trả, R-3.4.)
- **R-4.12** `O2I` không áp dụng (`o2i_enabled = false`).

### 4.4 Nhiễu và SINR (hướng B, `project_assumption`)

- **R-4.13** `SINR_{u,c} = S / (I + N)` (tuyến tính), S = RSRP của cell phục vụ; `I = Σ_{j ≠ c, j thức} RSRP_{u,j} · u_j(prev)`; `u_j(prev)` là mức dùng PRB của cell j ở physics step trước (0..1); N = nhiễu nền RE + `nf_db`. **Cell ngủ: nhiễu = 0.** Hướng A (mọi cell thức phát hết công suất, `u_j = 1`) là cấu hình đối chứng bật được bằng một cờ trong cấu hình thí nghiệm (không phải khóa JSON).
- **R-4.13a** (0.3) Ma trận SINR `SINR[u, c]` (M, N) là SINR của UE u **nếu** c là serving, tính cho mọi cặp có c `on`; ô khác là NaN. Với `lin[u,j] = 10^(RSRP/10)` (mW; 0 nếu j không `on`), `W = lin · u_prev` (theo cột j), `I[u,c] = max(0, Σ_j W[u,j] − W[u,c])`, `SINR[u,c] = lin[u,c] / (I[u,c] + N)`; `N = 10^((−174 + 10·log10(scs_khz·1000) + nf_db)/10)` mW. SINR của serving là `SINR[u, serving[u]]`; SINR đích handover là `SINR[u, target]`. `u_prev` khởi tạo bằng 0 ở `reset` (**[QĐ-12]**); hướng A thì `u_prev ≡ 1`.

### 4.5 Kết nối, handover, RLF

- **R-4.14** Chọn cell: RSRP cao nhất trong các cell **đang thức** (bias = 0).
- **R-4.15** Handover A3 (`3gpp`, TS 38.331 §5.5.4.4). Điều kiện vào: `Mn − Hys > Mp + Off` (Ofn = Ocn = Ofp = Ocp = 0) với `Hys = ho_hysteresis_db` = 1, `Off = ho_a3_offset_db` = 3, tức neighbor phải hơn serving > 4 dB. Điều kiện rời: `Mn + Hys < Mp + Off`. Timer TTT **riêng cho từng cặp (UE, neighbor)**; đủ `ho_ttt_ms` liên tục thì handover; điều kiện rời thì timer về 0.
- **R-4.16** Handover thành công nếu SINR của cell đích ≥ `sinr_min_db` tại thời điểm thực hiện (không dùng bảng xác suất tự đặt). Thất bại = **drop loại (b)**.
- **R-4.17** (0.6, QĐ-19) RLF. Cơ chế: `3gpp` (TS 38.331 V19.4.0 §5.3.10, §9.2.3; TS 38.133 V19.6.0 §8.1.2.2, §8.1.6). Hằng cửa sổ và bộ lọc: `project_assumption`. Tách hai việc: (i) lớp vật lý đánh giá chất lượng trên cửa sổ rồi phát chỉ thị; (ii) lớp cao đếm N310, N311 và chạy T310.
  - Hằng (không phải khóa JSON, đặt tên trong `connectivity/`): `T_SSB = 40 ms` (giả định); với `P = 1` (không DRX, không gap): `T_eval_out = max(200 ms, 10·T_SSB) = 400 ms`; `T_eval_in = max(100 ms, 5·T_SSB) = 200 ms`; `T_ind = max(10 ms, T_SSB) = 40 ms` (TS 38.133 V19.6.0 Bảng 8.1.2.2-1, §8.1.6). Số step: `W_out = T_eval_out / physics_step` (= 10), `W_in = T_eval_in / physics_step` (= 5), `I = max(1, ceil(T_ind / physics_step))` (= 1); ceil vì khoảng cách giữa hai chỉ thị phải ≥ `T_ind` (TS 38.133 §8.1.6). Nếu `T_eval_out` hoặc `T_eval_in` không là bội của `physics_step_s` thì `ConfigError`.
  - Mỗi physics step, mỗi UE `CONN` còn serving sau forced handover (R-4.42 nhánh 1) ghi `S = SINR[u, serving]` (dB) vào vòng đệm. Mẫu đầu của một UE vừa gắn (reset, gắn lại, handover) được ghi ở physics step kế tiếp sau khi gắn.
  - Ở step có chỉ số physics step toàn cục (tính từ 1) chia hết cho `I`, đánh giá: chỉ thị in-sync nếu `hist_len >= W_in` và trung bình số học `W_in` mẫu gần nhất `>= Θin`; chỉ thị out-of-sync nếu `hist_len >= W_out` và trung bình số học `W_out` mẫu gần nhất `< Θ` (so sánh chặt). Cả hai cùng thỏa thì phát in-sync (ưu tiên, `project_assumption`). Không thỏa gì thì không có chỉ thị, bộ đếm giữ nguyên (TS 38.331 §5.3.10 Note 2). Nếu `I > 1`, chỉ thị chỉ phát ở step toàn cục chia hết cho `I`; cửa sổ vừa đầy có thể phải đợi tối đa `I - 1` step (`project_assumption`).
  - Trung bình là trung bình số học theo dB (`project_assumption`; ⚠️ TR 36.839 chỉ nói lọc tuyến tính trên cửa sổ trượt, không nói miền dB hay tuyến tính; quét thêm trung bình tuyến tính).
  - Lớp cao theo R-4.43 hàng 4 đến 7. `T310 = rlf_timer_s` (= 25 step), `n310 = rlf_n310`, `n311 = rlf_n311`, `Θ = sinr_min_db` (= −8, QĐ-20), `Θin = sinr_min_db + rlf_in_sync_offset_db` (= −6).
  - Tiền lệ: TR 36.839 V11.1.0 §5.2.1.2-5.2.1.3 (tr. 8-11), Qout = -8 dB, Qin = -6 dB.
- **R-4.18** Cell chuyển sang ngủ: UE đang phục vụ bị forced handover sang cell thức có RSRP cao nhất ≥ ngưỡng kết nối; không có đích = **drop loại (c)**. Chi tiết, thứ tự và kiểm SINR đích: R-4.41 đến R-4.49.
- **R-4.19** UE chưa kết nối hoặc vừa drop: thử gắn lại mỗi physics step vào cell thức tốt nhất nếu RSRP ≥ ngưỡng kết nối (**[QĐ-5]**). UE vừa bị drop ở step này chỉ thử gắn lại từ step kế tiếp (R-4.47). Mỗi sự kiện drop đếm **đúng một lần**.

### 4.6 Tải, scheduler, hiệu suất phổ, latency

- **R-4.20** Hiệu suất phổ (`3gpp`, TR 36.942 V19.0.0 Annex A.2 Table A.1; áp cho NR là `project_assumption`): `η = 0` nếu SINR < `se_snr_min_db` (−10 dB); `η = se_alpha·log2(1 + SINR_tuyến_tính)` ở giữa; `η = se_max_bps_hz` (4,4) khi vượt trần.
- **R-4.21** Tốc độ yêu cầu mỗi UE (`derived`): `R_u = R_design · traffic_scale · load_ratio`, với `R_design = design_peak_prb_ratio · n_rb·12·SCS · η_h / design_ue_per_trxp` (**sửa ở 0.3**: bản 0.2 chia cho `η_h`, sai vì `n_u = R/(η·B_prb)` đã chia η một lần; sửa theo mốc "design_ue_per_trxp UE chiếm `design_peak_prb_ratio · n_rb` PRB"); `η_h` là trung bình điều hòa của η tại điểm thiết kế, tính **một lần khi nạp cấu hình** theo thủ tục cố định (**[QĐ-1]**, thủ tục sửa ở **[QĐ-13]**, R-4.57). UE đã kết nối luôn có nhu cầu `R_u` (non-full-buffer nằm ở `load_ratio`).
- **R-4.22** Scheduler (`project_assumption`; viết lại ở 0.3). Đơn vị: tốc độ bit/s, backlog bit, thời gian s, Δt = `physics_step_s`; băng thông một PRB `B_prb = 12·scs_khz·1000` = 360 000 Hz; PRB là số thực. Chạy mỗi physics step, mỗi cell `on` riêng, theo thứ tự R-4.3 (sau khi `serving` đã cập nhật):
  1. Tập `S_c` = UE có `serving = c`. Với `u ∈ S_c`: lượng cần phục vụ `D_u = R_u·Δt + backlog_u` (bit). Nếu `η_u > 0`: `n_u = D_u / (Δt·η_u·B_prb)`; nếu `η_u = 0`: `n_u = 0`, UE không được phục vụ.
  2. Water-filling (R-4.22b).
  3. `served_u = a_u·η_u·B_prb·Δt` (bit); `X_u = served_u / Δt`; `backlog_u ← max(0, D_u − served_u)`; `u_c = min(1, Σ a_u / n_rb)`.
  4. UE chưa kết nối, hoặc serving không `on`: `n = a = X = 0`, `backlog = 0` (xóa), không có mẫu latency. Khi handover, `backlog_u` được **giữ nguyên** và cell mới phục vụ từ physics step đó.
  Cell không có UE: `u_c = 0`.
- **R-4.22b** Water-filling (thuật toán cố định, quyết định được):
  ```
  cap = n_rb
  order = [u in S_c với n_u > 0] sắp tăng dần theo (n_u, id)
  k = len(order)
  for u in order:
      a_u = min(n_u, cap / k); cap -= a_u; k -= 1
  a_u = 0 với mọi u còn lại
  ```
  Hệ quả (có test): `a_u ≤ n_u`; `Σ a_u ≤ n_rb` (kiểm với dung sai 1e-9, vi phạm thì `CoreInvariantError`); UE bị thiếu có `a_u` bằng nhau; kết quả không phụ thuộc thứ tự lưu UE.
- **R-4.23** Latency (`derived` từ định luật Little; số `project_assumption`): với UE có serving `on`: `d_u = min(latency_cap_ms, latency_base_ms + 1000·backlog_u / X_u)` (ms; `backlog_u` là giá trị **sau** cập nhật ở R-4.22 bước 3); `X_u = 0` thì `d_u = latency_cap_ms`. Backlog 0 và `X_u > 0` thì `d_u = latency_base_ms` (4 ms). UE không có serving `on` không có mẫu. **[QĐ-8]** (trần áp luôn, không chỉ khi `X_u = 0`).

### 4.7 CPU và năng lượng

- **R-4.24** CPU (`project_assumption`): `cpu_c = idle + (design − idle) · [w · u_c / design_peak_prb_ratio + (1 − w) · n_UE,c / design_ue_per_trxp]`, idle = 10, design = 60, w = `cpu_prb_weight` = 0,5. **Không chặn ở 95%.** Cell ngủ: bị loại khỏi KPI CPU/PRB. Kiểm: (PRB 0; 0 UE) → 10%; (0,75; 10 UE) → 60%; (0,75; 20 UE) → 85%.
- **R-4.25** Năng lượng (`public_source (paper)`: Auer 2011, EARTH, hàng Pico): cell bật `P = n_trx·p0 + power_slope·P_tx(W)`; cell ngủ `P = n_trx·p_sleep`; `P_tx(W) = 10^((tx_dBm − 30)/10)`. **Lưu ý:** công thức này đặt `P_tx` là tổng cell (khớp 13,6 + 4,0·0,1995 = 14,398 W). Cell **đang wake** tiêu thụ như cell bật ở `tx` đã yêu cầu (**[QĐ-6]**).
- **R-4.26** Tích phân: `E += Σ_c P_c · physics_step_s / 3 600 000` (kWh) **mỗi physics step**. Đơn vị W, Wh, kWh nhất quán; test đối chiếu.
- **R-4.27** Sleep/wake: lệnh ngủ có hiệu lực ngay (từ physics step đầu của control step); lệnh đánh thức đặt cell vào trạng thái `waking` trong `t_wake_s` (= 1 s, `project_assumption`), **không phục vụ UE** trong thời gian đó; hết thời gian thì `on`. Lệnh ngủ lên cell đang `waking` hủy việc đánh thức.

### 4.8 Gộp KPI trong control step (G4)

- **R-4.28** Mỗi physics step core ghi mẫu; cuối control step gộp thành `KpiRaw` của control step đó, đồng thời cộng dồn vào `KpiRawEpisode` (cùng trường). Quy tắc gộp:

| Trường | Kiểu | Trong control step (25 physics step) | Trong episode |
|---|---|---|---|
| `drop_a`, `drop_b`, `drop_c` | int | tổng | tổng |
| `ho_ok`, `ho_fail`, `ho_forced_ok` | int | tổng | tổng |
| `n_ue` | int | hằng | hằng |
| `n_connected_mean` | float | trung bình theo physics step | trung bình theo physics step |
| `latency_mean_ms` | float | trung bình các **mẫu** (UE, physics step) có serving `on`; NaN nếu 0 mẫu | trung bình mọi mẫu của episode (không lấy trung bình của các trung bình) |
| `latency_p95_ms` | float | `numpy.percentile(mẫu, 95, method="linear")` | như trên, trên mọi mẫu episode |
| `cpu_max_pct` | float | max qua cell `on` và 25 step; NaN nếu không có cell `on` | max |
| `u_max_ratio` | float | như `cpu_max_pct` | max |
| `n_cpu_over` | int | tổng số cặp (cell `on`, physics step) vi phạm CPU | tổng |
| `n_prb_over` | int | tương tự cho PRB | tổng |
| `n_clipped` | int | số phần tử `tx_dbm` bị clip (đếm cả cell ngủ và `waking`, R-4.34a) | tổng |
| `energy_kwh` | float | tổng R-4.26 | tổng |
| `power_mean_w` | float | trung bình theo physics step | trung bình |

- **R-4.29** Vi phạm: `cpu_pct ≥ cpu_threshold_pct`; `100·u_ratio ≥ prb_threshold_pct`; chỉ xét cell `on`. Nhất quán R-6.1 (đạt khi **dưới** ngưỡng). **[QĐ-10]**
- **R-4.30** `Observation` lấy giá trị ở **physics step cuối** của control step (không trung bình), trước khi giảm `wake_left` của step đó. Với cấu hình Indoor mặc định và lệnh giữ cell thức, cell vừa được lệnh đánh thức ở control step k vẫn hiện `waking` ở Observation của k và hiện `on` từ Observation của k+1. `latency_mean_ms` của `Observation` là trung bình theo UE tại physics step đó.
- **R-4.31** Mẫu latency của episode lưu đủ (≤ 15 000 × 132 ≈ 2 triệu số `float64`, ~16 MB); lớp thí nghiệm có thể tính lại P95 từ đây.

### 4.9 Trường hợp biên (G11)

- **R-4.32** Biên phòng: vị trí hợp lệ là x ∈ [0, 120], y ∈ [0, 50]; UE nằm đúng biên **không** phản xạ. Nếu sau cập nhật x < 0 thì x ← −x và đảo thành phần x của hướng; x > 120 thì x ← 240 − x và đảo; y tương tự với 50. (Bước đi ≈ 0,033 m nên không cần phản xạ nhiều lần.)
- **R-4.33** "Cell thức" ở R-4.3, R-4.13, R-4.14, R-4.15 nghĩa là **`mode = on`**. Cell `waking` không được chọn làm serving hay đích handover, không phát nhiễu (kể cả hướng A), không phục vụ UE, nhưng **tiêu điện như cell bật** ở `tx` yêu cầu (QĐ-6). **[QĐ-9]**
- **R-4.34** Bảng chuyển mode theo lệnh (áp trước physics step đầu của control step):

| Mode hiện tại | `sleep[c] = True` | `sleep[c] = False` |
|---|---|---|
| `on` | → `sleep`; forced handover (R-4.18) | không đổi |
| `waking` | → `sleep`; `wake_left = 0` (hủy) | không đổi, tiếp tục đếm |
| `sleep` | không đổi | → `waking`, `wake_left = round(t_wake_s / physics_step_s)` (= 25); nếu `t_wake_s = 0` thì → `on` ngay |

- **R-4.34a** (0.5, QĐ-16) Phân công: bảng R-4.34 do `energy.apply_control(control)` (miền `energy/`) thực hiện: chuyển mode, `wake_left`, clip `tx_dbm` vào [`tx_min`, `tx_max`], sinh sự kiện `cell_mode` và `clip`; trả `(newly_sleeping, events)` với `newly_sleeping` (N,) bool đánh dấu các cell vừa chuyển sang `sleep`. Engine truyền mảng này cho `connection_step`, hiện chỉ kiểm shape và không quyết định hành vi. Forced handover xác định từ `serving` trỏ tới cell không `on` (R-4.42). Nhãn nguồn sự kiện nằm ở `handover.forced` và `drop.kind = "c"`. Không có trường riêng nhận diện cell vừa chuyển sang ngủ. `engine` chỉ kiểm kiểu, shape, NaN (R-5.6) rồi điều phối; `reset` gọi `energy.init_cells(cfg)`. `cell.tx_dbm` (đã clip) được cập nhật ở **mọi mode**, `n_clipped` và `info["clipped"]` đếm cả cell ngủ và `waking`; cell `waking` nhận cập nhật tx và tiêu điện theo tx hiện tại (QĐ-6, R-4.25). Số liệu golden không đổi.
- **R-4.35** Đếm wake: ở cuối mỗi physics step, cell `waking` giảm `wake_left` đi 1; về 0 thì chuyển `on` và có hiệu lực **từ physics step kế tiếp**. Với `t_wake_s = 1`, cell `waking` suốt 25 physics step của control step đó và `on` từ control step sau.
- **R-4.36** Ngủ cả 12 cell: mọi UE đang kết nối bị forced handover không đích, mỗi UE một drop loại (c) tại physics step đó; không UE nào gắn lại được; `power_w = 12 × 8,6 = 103,2 W`; `latency_mean_ms`, `cpu_max_pct`, `u_max_ratio` là NaN; không lỗi.
- **R-4.37** Mỗi UE có **tối đa một sự kiện drop mỗi physics step**. Nếu cùng step có nhiều nguyên nhân thì ưu tiên (c) (cell ngủ) > (a) (T310 hết hạn) > (b) (handover thất bại); các nguyên nhân còn lại bị bỏ, và T310/TTT của UE được đặt lại.
- **R-4.38** UE ngay trên đầu cell: d2D = 0, d3D = 2 m, `P_LOS = 1`. Hợp lệ.
- **R-4.39** Số UE M = 0: core chạy bình thường (mảng shape (0, …)), mọi bộ đếm 0, trung bình NaN. Loader JSON vẫn yêu cầu `n_ue_per_trxp ≥ 1`; M = 0 chỉ dùng trong test dựng cấu hình bằng mã.
- **R-4.40** `reset` gọi lần hai bắt đầu một episode mới hoàn toàn (trạng thái, bộ sinh số, tích lũy) từ `(cfg, seed)` mới; không còn dấu vết episode trước.

### 4.10 Máy trạng thái UE (G3)

- **R-4.41** Trạng thái UE: `NONE` (`serving = −1`) và `CONN` (`serving ≥ 0`). Trong `CONN`, trạng thái RLF suy ra từ bộ đếm: `SYNC` (`t310_step = −1`) hoặc `T310` (`t310_step ≥ 0`). **Đặt lại** một UE nghĩa là: `ttt_cnt[u,:] = −1`, `n310_cnt = n311_cnt = 0`, `t310_step = −1`, `hist_len = 0`. UE vào `NONE` còn bị xóa `backlog`. Đặt lại cũng xảy ra khi UE gắn vào cell mới (gắn lại hoặc handover thành công).
- **R-4.42** Thứ tự xét ở bước 4 của R-4.3, theo từng UE (mỗi UE tối đa một nhánh dưới đây trong một physics step; các UE không ảnh hưởng nhau trong cùng step vì SINR đã tính xong từ `u_prev`, nên kết quả không phụ thuộc thứ tự duyệt UE):
  1. UE `CONN` có serving không `on`: forced handover (R-4.48). UE đã xử lý ở đây bị loại khỏi 2 và 3.
  2. UE `CONN` còn lại: cập nhật RLF (R-4.44); nếu T310 hết hạn thì drop (a) và bị loại khỏi 3.
  3. UE `CONN` còn lại: A3 + TTT (R-4.45), handover (R-4.46).
  4. UE `NONE` **ngay từ đầu physics step**: thử gắn lại (R-4.47).
  Thứ tự 1, 2, 3 cho ra đúng ưu tiên (c) > (a) > (b) của R-4.37.

  Ghi chú (0.6.3): UE có ứng viên handover đủ điều kiện (`ttt_cnt >= TTT_step`, SINR đích `>= Θ` nếu xét A3) ở đúng physics step T310 hết hạn bị RLF xử lý trước và thành drop (a), theo thứ tự (c) > (a) > (b) của R-4.37. Số đo lịch sử (bước 11, SRS 0.5.1, quy ước RLF cũ (mỗi physics step là một chỉ thị), `all_on`, tải ép 1,0, train, 3 seed): 40/1.677 (2,4%) ở C0 (`Θ = -6` dB) và 7/133 (5,3%) ở C1 (`Θ = -8` dB), gộp 47/1.810 (2,6%). Giữ nguyên thứ tự. Chưa đo lại chỉ số này sau 0.6.0. Đảo thứ tự là tùy chọn khảo sát nếu số đo mới cho thấy tỉ lệ này đáng kể.

- **R-4.43** Bảng máy trạng thái (`s` = serving; `Θ = sinr_min_db`). Hàng 4–6 dựa vào chỉ thị của R-4.17.

| # | Trạng thái | Điều kiện (xét theo thứ tự) | Hành động | Trạng thái mới |
|---|---|---|---|---|
| 1 | CONN | cell `s` không `on`, không có đích hợp lệ (R-4.48) | drop (c) | NONE |
| 2 | CONN | cell `s` không `on`, có đích t, `SINR[u,t] ≥ Θ` | `serving = t`; đặt lại; `ho_forced_ok++` | CONN (SYNC) |
| 3 | CONN | cell `s` không `on`, có đích t, `SINR[u,t] < Θ` | drop (b); `ho_fail++` | NONE |
| 4 | CONN | có chỉ thị out-of-sync (R-4.17) | `n310_cnt++`, `n311_cnt = 0`; nếu `t310_step = -1` và `n310_cnt >= rlf_n310` thì `t310_step = 0` (T310 bắt đầu) | CONN |
| 5 | CONN | có chỉ thị in-sync (R-4.17) | `n311_cnt++`, `n310_cnt = 0`; nếu T310 chạy và `n311_cnt >= rlf_n311` thì `t310_step = -1`, `n311_cnt = 0` | CONN |
| 6 | CONN | không có chỉ thị (cửa sổ chưa đủ, hoặc vùng đệm, hoặc step không chia hết cho `I`) | bộ đếm giữ nguyên | CONN |
| 7 | CONN | T310 đang chạy và không vừa bắt đầu ở step này: `t310_step++`; `t310_step ≥ T310_step` (= `round(rlf_timer_s / physics_step_s)` = 25) | drop (a) | NONE |
| 8 | CONN | có neighbor đạt `ttt_cnt ≥ TTT_step` (= 8) và SINR đích `≥ Θ` | `serving = target`; đặt lại; `ho_ok++` | CONN (SYNC) |
| 9 | CONN | có neighbor đạt `ttt_cnt ≥ TTT_step` và SINR đích `< Θ` | drop (b); `ho_fail++` | NONE |
| 10 | NONE (đầu step) | có cell `on` với RSRP tốt nhất ≥ ngưỡng kết nối | `serving = cell đó`; đặt lại | CONN (SYNC) |
| 11 | NONE (đầu step) | không có | không đổi | NONE |

  Ghi chú hàng 6 (0.6.3): khi kết quả đánh giá nằm ở vùng đệm [Θ, Θin) và không phát chỉ thị (R-4.17), T310 tiếp tục chạy. Theo TS 38.331 §5.3.10, để dừng T310 do chất lượng phục hồi cần N311 chỉ thị in-sync liên tiếp. Qin (BLER 2%) đòi chất lượng cao hơn Qout (BLER 10%). Số đo lịch sử (bước 10, SRS 0.5.1, quy ước RLF cũ (mỗi physics step là một chỉ thị), `all_on`, tải ép 1,0, train, 3 seed): số drop (a) hết hạn khi UE đã ở vùng đệm là 531/1.677 (31,7%) ở C0 (`Θ = -6` dB) và 45/133 (33,8%) ở C1 (`Θ = -8` dB), gộp 576/1.810 (31,8%). Chưa đo lại với quy ước cửa sổ của 0.6.0. Với quy ước cửa sổ, cần xét R-4.17 để xác định chỉ thị ngay cả khi một mẫu tức thời nằm trong vùng đệm.

  Mọi drop: `serving = −1`, đặt lại, xóa backlog, ghi log (R-8.5). `drop_b` và `ho_fail` luôn bằng nhau.
- **R-4.44** RLF: thứ tự trong một step là (i) cập nhật bộ đếm theo hàng 4, 5, 6; (ii) nếu T310 đang chạy và **không** vừa bắt đầu ở step này thì tăng `t310_step` rồi kiểm hết hạn (hàng 7). Do đó T310 hết hạn đúng `T310_step` physics step sau step bắt đầu. Nhận xét `derived`: khi SINR xấu liên tục từ mẫu đầu, chỉ thị out-of-sync đầu tiên ở step `W_out` (= 10), T310 bắt đầu ở step đó và hết hạn ở step `W_out + T310_step` (= 35), tức 1,4 s sau khi gắn. RSRP dưới ngưỡng kết nối thì `SINR < Θ`, nên UE vẫn đi qua RLF, không drop tức thì.
- **R-4.45** A3 + TTT, với UE `CONN` ở serving s, mỗi cell c ≠ s **đang `on`**: điều kiện vào `E = (RSRP[u,c] − Hys > RSRP[u,s] + Off)`, điều kiện rời `Lv = (RSRP[u,c] + Hys < RSRP[u,s] + Off)`. Với `ttt_cnt[u,c]`: nếu `−1` (chưa chạy) và `E` thì đặt `0` (bắt đầu); nếu đang chạy thì `Lv` → `−1`, ngược lại `+1` (kể cả khi nằm giữa hai điều kiện, theo 3GPP: timer chỉ dừng khi thỏa điều kiện rời). Cell c không `on` hoặc c = s: `ttt_cnt = −1`. Đạt `ttt_cnt ≥ TTT_step` = `ho_ttt_ms / (physics_step_s·1000)` (= 8, tức 8 × 40 ms = 320 ms) thì ứng viên handover.
- **R-4.46** Nếu có nhiều ứng viên cùng step, chọn cell có RSRP lớn nhất, hòa thì id nhỏ nhất; các `ttt_cnt` còn lại bị đặt lại cùng với UE. Handover thành công hay thất bại theo SINR đích (hàng 8, 9).
- **R-4.47** Gắn lại (hàng 10): chọn cell `on` có RSRP lớn nhất (hòa thì id nhỏ nhất); không kiểm SINR (**[QĐ-5]**). Ngưỡng kết nối là ≈ −128,23 dBm (bảng 2.2). Cùng quy tắc dùng cho gắn kết nối đầu tiên ở `reset` (R-4.1). Hệ quả đã đo (bước 10–11, SRS 0.5.1, quy ước RLF cũ (mỗi physics step là một chỉ thị), `all_on`, tải ép 1,0, train, 3 seed): ở C0 (`Θ = -6` dB), tỉ lệ gắn lại sau drop (a) đúng cell có RSRP mạnh nhất lúc T310 khởi động là 1.191/1.677 (71,0%), còn gắn lại đúng cell serving ngay trước drop là 35/1.677 (2,1%). Ở C1 (`Θ = -8` dB), hai số tương ứng là 69/133 (51,9%) và 0/133 (0,0%). Gộp hai cấu hình, hai số tương ứng là 1.260/1.810 (69,6%) và 35/1.810 (1,9%). Gắn lại chọn RSRP mạnh nhất nên thường sang cell khác serving cũ. Sau 0.6, một vòng gắn lại đến drop (a) kế tiếp dài tối thiểu `W_out + T310_step` step (= 35 step = 1,4 s).
- **R-4.48** Forced handover (**[QĐ-11]**): đích là cell `on` khác s có RSRP lớn nhất và ≥ ngưỡng kết nối. Không có ⇒ drop (c). Có đích nhưng `SINR[u,t] < Θ` ⇒ drop (b), cùng kiểm với handover thường. Thành công đếm `ho_forced_ok` (không đếm `ho_ok`).
- **R-4.49** Test: (i) mỗi hàng của bảng có ít nhất một test dựng trạng thái nhỏ (1 đến 2 cell, 1 UE) cho đúng kết quả; (ii) T310 hết hạn đúng ở step `bắt đầu + 25`; (iii) TTT kích hoạt đúng ở step `bắt đầu + 8`; (iv) xáo thứ tự UE trong mảng không đổi kết quả (sau khi sắp lại theo id); (v) tổng drop bằng `drop_a + drop_b + drop_c` và `drop_b = ho_fail`.

### 4.11 Trường tương quan và `η_h` (G5)

- **R-4.50** Nguồn ngẫu nhiên: `root = SeedSequence(seed)`; `children = root.spawn(6)` theo thứ tự cố định `[ue_pos, ue_heading, load_level, field_los, field_sf_los, field_sf_nlos]`; với ba nguồn `field_*`, mỗi nguồn `children[i].spawn(N)[c]` là một `SeedSequence`; `Generator` riêng của cell c là `Generator(PCG64(ss))`. `make_streams(seed, n_cells)` (của `kernel/rng.py`) trả `RandomStreams`. Ba tuple `field_los`, `field_sf_los`, `field_sf_nlos` chứa các `Generator` riêng theo cell cho LOS, SF-LOS, SF-NLOS. Engine ghép ba tuple thành mapping theo tên trường trước khi gọi `channel.reset(cfg, rngs)` (R-3.4). Số lần gọi ở nguồn này không ảnh hưởng nguồn khác (R-3.5). Bốc ở `reset`: `x ~ U(0,120)`, rồi `y ~ U(0,50)` (hai lệnh `uniform` với size M), hướng `U(0, 2π)`, mức tải `integers(0, len(load_profile_ratios))`. (0.4: `make_streams` nằm ở `simulator/src/energy5g_sim/kernel/rng.py`; thứ tự `spawn` và mọi giá trị bốc không đổi so với 0.3.)
- **R-4.51** Lưới trường: bước `g = 1 m`, nút `(i, j)` ở `(i·g, j·g)`, `i = 0..120`, `j = 0..50` (121 × 51 nút). Mỗi cell có **3 trường độc lập**: `ξ_los`, `ξ_sf_los`, `ξ_sf_nlos` (phân bố chuẩn đơn vị, tương quan đẳng hướng `exp(−r/d_cor)`). Sinh bằng nhúng vòng (circulant embedding, chỉ cần NumPy): kích thước nhúng `px × py` = lũy thừa của 2 nhỏ nhất ≥ `2·nx` và ≥ `2·ny` (256 × 128); `c[i,j] = exp(−hypot(min(i, px−i)·g, min(j, py−j)·g)/d_cor)`; `λ = Re(fft2(c))`; nếu `min(λ) < −1e-9` thì `CoreInvariantError`, ngược lại `λ ← max(λ, 0)`; `ξ = Re(fft2(sqrt(λ)·(a + i·b)) / sqrt(px·py))[:nx, :ny]` với `a`, `b` là hai mảng `standard_normal((px, py))` bốc lần lượt (a rồi b) từ Generator của trường đó. (Đã kiểm 2026-11-22: λ dương cho `d_cor` = 6 và 10 m, `min λ` ≈ 0,070 và 0,042.)
- **R-4.52** Nội suy tại vị trí `(x, y)`: nút gốc `i = min(⌊x/g⌋, nx−2)`, `j = min(⌊y/g⌋, ny−2)`; `fx = x/g − i`, `fy = y/g − j`; trọng số song tuyến `w = [(1−fx)(1−fy), fx(1−fy), (1−fx)fy, fx·fy]`. Nội suy thô làm phương sai tụt (0,87 đến 0,95 đã đo), nên **chuẩn hóa**: `ξ(x,y) = (w·ξ_nút) / sqrt(wᵀ K w)` với `K[a,b] = exp(−dist(a,b)/d_cor)` giữa 4 nút (dist = 0, g, g, g·√2 theo cặp). `wᵀKw` tính theo từng cặp (UE, cell) bằng mảng, không dùng vòng lặp Python.
- **R-4.53** Trạng thái LOS (**[QĐ-3]**): `u = Φ(ξ_los)` rồi `LOS ⇔ u < P_LOS(d2D)` (R-4.8). `d_cor` của `ξ_los` = **10 m** (**[QĐ-14]**, `project_assumption`, ⚠️ chưa tìm được giá trị 3GPP cho trạng thái LOS của Indoor). `Φ(z) = 0,5·(1 + erf(z/√2))` với erf xấp xỉ Abramowitz–Stegun 7.1.26 (`t = 1/(1 + 0,3275911·|x|)`, đa thức hệ số 0,254829592; −0,284496736; 1,421413741; −1,453152027; 1,061405429; `erf(x) = sign(x)·(1 − poly(t)·e^(−x²))`), sai số tuyệt đối ≤ 1,5e-7 (đo 1,4e-7 so với `math.erf`); `derived`, test đối chiếu `math.erf`.
- **R-4.54** Shadow fading: `SF_dB = σ · ξ_sf` với trường và hệ số theo trạng thái LOS của cặp: LOS dùng `ξ_sf_los`, `d_cor = layer_sf_corr_dist_m[0][0]` (10 m), `σ = 3 dB`; NLOS dùng `ξ_sf_nlos`, `d_cor = layer_sf_corr_dist_m[0][1]` (6 m), `σ = 8,03 dB`. Đổi trạng thái LOS làm SF nhảy tức thời (chấp nhận được, `project_assumption`). `RSRP = P_tx − 10·log10(12·n_rb) − PL − SF_dB` (R-4.11).
- **R-4.55** Các trường của các cell khác nhau là độc lập; bỏ qua tương quan SF giữa các cell (`project_assumption`; ⚠️ 3GPP có mô tả tương quan giữa các link tới các cell khác nhau, chưa kiểm cho Indoor).
- **R-4.56** Test trường (dùng ≥ 2000 trường, tolerance cho phép nhiễu lấy mẫu): phương sai tại nút trong [0,97; 1,03]; tương quan tại lag 1, 3, 6, 12 m lệch `exp(−lag/d_cor)` không quá 0,03 (đã đo: lag 6 m, `d_cor` 6 m → 0,367 so với 0,368; `d_cor` 10 m → 0,549 so với 0,549); phương sai sau chuẩn hóa tại điểm ngoài lưới trong [0,92; 1,08]; cùng seed cho cùng trường từng bit; đổi thứ tự gọi các hàm không đổi trường.
- **R-4.57** `η_h` (**[QĐ-13]**, thay thủ tục QĐ-1 bản 0.2; **không dùng seed**): lưới điểm xác định `200 × 50` tâm ô trên phòng (`x_i = (i + 0,5)·120/200`, `y_j = (j + 0,5)·50/50`, `i = 0..199`, `j = 0..49`), UE cao 1 m; mọi cell `on` ở `tx_max`; kênh **trung vị** qua `ChannelModel.median_loss_db` (không SF, không seed; LOS nếu `P_LOS(d2D) ≥ 0,5`, ngược lại NLOS) rồi `rsrp_from_loss`; serving = cell RSRP lớn nhất; `I = 0,75 · Σ (cell khác)` với `0,75 = design_peak_prb_ratio`; η theo R-4.20; `η_h = (số điểm) / Σ(1/η)`. Mọi điểm phải có `η > 0`, nếu không `ConfigError`. Khóa cache `design_rate` = `cfg_hash` + tên lớp `ChannelModel` (tránh lấy nhầm `η_h` của kênh khác). Giá trị kiểm (tính 2026-11-22): **`η_h` = 0,651155**; SINR tại các điểm nằm trong **[−4,87; 13,13] dB**; η trong [0,2442; 2,6589], trung bình 0,8151. Độ nhạy theo độ mịn lưới (100 × 40 và 240 × 100 cho 0,65129 và 0,65099) đủ nhỏ.
- **R-4.58** `R_design = design_peak_prb_ratio · n_rb · 12 · scs_khz·1000 · η_h / design_ue_per_trxp` = **4 799 663 bit/s** (≈ 4,80 Mbps; kiểm sai số tương đối 1e-5). **Đẳng thức kiểm (bắt buộc, bắt được lỗi công thức):** tại điểm thiết kế, `n_u = R_design / (η_u · B_prb)` cho từng điểm lưới của R-4.57; trung bình `n_u` trên lưới nhân `design_ue_per_trxp` phải bằng `design_peak_prb_ratio · n_rb` = 204,75 PRB (tức 0,75 cell). Với `η_h` ở trên, `n_u` trung bình = 20,475 PRB. Lưu ý `derived`: SINR thấp nhất ở điểm thiết kế (≈ −4,9 dB, chưa tính SF) cách ngưỡng RLF `Θ = −8 dB` khoảng 3,1 dB (0.5.1 dùng `Θ = −6`, khoảng 1,1 dB), trong khi SF NLOS có σ = 8,03 dB; UE rìa vẫn có thể bị RLF khi mọi cell bật ở mức tải cao. Dữ liệu bước 10–11 (SRS 0.5.1, quy ước RLF cũ (mỗi physics step là một chỉ thị), `all_on`, tải ép 1,0, train, 3 seed): với mọi drop (a) (C0 và C1), khi T310 bắt đầu, SINR < Θ do nhiễu và SNR ≥ Θ. Là mục theo dõi ở T-SCN-01, không chặn freeze.

### 4.12 Giả mã (G2)

- **R-4.59** `reset` và `step` theo đúng thứ tự R-4.3 (hàm thuần: nhận mảng, trả mảng, ghi chú shape ở R-3.7):

```
reset(cfg, seed):
    validate seed                                   # R-5.6
    streams = make_streams(seed, n_cells)           # R-4.50; n_cells là số cell của kịch bản
    rngs = {"field_los": streams.field_los, "field_sf_los": streams.field_sf_los,
            "field_sf_nlos": streams.field_sf_nlos}
    eta_h, R_design = design_rate(cfg)              # R-4.57, R-4.58 (cache theo cfg_hash + lớp ChannelModel)
    channel.reset(cfg, rngs=rngs)   # R-3.4: Generator thuần; 3 trường x N cell, R-4.51
    load_ratio = cfg.load_profile_ratios[streams.load_level.integers(0, len(...))]
    ue.pos, ue.heading = mobility.place_ues(cfg, streams.ue_pos, streams.ue_heading)   # R-4.1
    energy.init_cells(cfg)                          # mode = on, tx_dbm = tx_max, wake_left = 0 ; u_prev = 0   # QĐ-12
    loss_db, los = channel.loss_db(cell.pos, ue.pos) ; rsrp = rsrp_from_loss(cell.tx_dbm, cell.mode, loss_db) ; sinr = compute_sinr_matrix(rsrp, u_prev)
    ue.serving = attach_best(rsrp)                  # R-4.47 (hàng 10)
    reset_all_ue_counters() ; backlog = 0 ; step = 0 ; energy_kwh = 0
    return Observation

step(control):
    validate(control)                               # R-5.6, lỗi thì không đổi trạng thái
    newly_sleeping, events = energy.apply_control(control)   # R-4.34, R-4.34a; clip tx (R-5.2); sự kiện cell_mode, clip
    kpi = new_control_kpi()
    for k in range(steps_per_control):              # 25
        move_ues()                                  # R-4.5, R-4.32
        loss_db, los = channel.loss_db(cell.pos, ue.pos)   # propagation (R-3.4)
        rsrp = rsrp_from_loss(cell.tx_dbm, cell.mode, loss_db)                     # (M,N); NaN nếu cell không on
        sinr = compute_sinr_matrix(rsrp, u_prev)    # R-4.13a
        ev = connection_step(rsrp, sinr, newly_sleeping if k == 0 else None)   # R-4.42 .. R-4.48; chỉ kiểm shape của newly_sleeping
        sch = schedule(sinr)                        # R-4.22; ra a_u, X_u, backlog, u, latency
        cpu = compute_cpu(sch.u)                    # R-4.24
        p_w = compute_power()                       # R-4.25, R-4.27
        energy_kwh += p_w.sum() * dt_s / 3.6e6      # R-4.26
        kpi.add(ev, sch, cpu, p_w)                  # R-4.28
        events += ev.events                         # gộp theo (step, thứ tự sinh), R-3.10
        tick_wake()                                 # R-4.35
        u_prev = sch.u
        step += 1
    return StepResult(obs, kpi, events, terminated=False, truncated=(step >= n_steps), info)
```
- **R-4.60** (0.4) Bảng module (gói `simulator/`, xem R-8.9) và đầu vào / đầu ra. Đường dẫn trong cột Module tính từ `simulator/src/energy5g_sim/`.

| Module | Hàm chính | Vào | Ra |
|---|---|---|---|
| `scenario/config.py` | `load_pair(train_path, test_path)`, `load(path)` | đường dẫn JSON | `ScenarioConfig` đóng băng, `cfg_hash` |
| `state.py` (module lá) | `Mode` (enum), định nghĩa mảng R-3.7 | | dùng chung; không import miền nào |
| `kernel/rng.py` | `make_streams(seed, n_cells)` | `seed`, `n_cells` | `RandomStreams` (R-4.50) |
| `engine/design.py` | `design_rate(cfg, channel=None)` | cấu hình, kênh có `median_loss_db` (tùy chọn) | `η_h`, `R_design` (R-4.57, R-4.58) |
| `engine/assembly.py` | `build_core(cfg, seed)` | cấu hình, seed | `Core` đã reset với các miền mặc định (R-3.2a) |
| `engine/kpi.py`, `engine/sim.py` | `KpiAccumulator`; `Core.reset`, `Core.step` | R-5.1; các mẫu mỗi physics step | R-3.8, R-3.10; `KpiRaw` (R-4.28) |
| `kernel/errors.py` | `ConfigError`, `CoreInvariantError` | | R-5.6 |
| `propagation/channel.py` | `InHOfficeChannel.reset(cfg, rngs)`, `.loss_db`, `.median_loss_db` | `cell_pos_m`, `ue_pos_m`; trường | `loss_db` (M, N), cờ `los` (M, N) |
| `propagation/fields.py` (trường, bố trí cell) | `build_fields`, `sample_fields`, `place_cells` | cấu hình, streams; `pos` | trường (N, nx, ny) × 3; `ξ` (M, N) × 3; `cell.pos_m` |
| `mobility/__init__.py` | `place_ues(cfg, rng_pos, rng_heading)`, `move_ues` | cấu hình, `Generator`, `ue.pos`, `ue.heading` | `ue.pos_m`, `ue.heading_rad` mới |
| `link/__init__.py` | `rsrp_from_loss`, `sinr_matrix`, `spectral_eff` | `loss_db`, `cell.tx_dbm`, `cell.mode`, `u_prev` | `rsrp_dbm` (M, N), `sinr_db` (M, N), η |
| `connectivity/__init__.py` | `connection_step` | `rsrp`, `sinr`, trạng thái UE, `newly_sleeping` (từ `energy.apply_control`, chỉ kiểm shape), `ue.sinr_hist_db`, `ue.hist_len` | cập nhật `serving` và bộ đếm; danh sách sự kiện |
| `scheduling/__init__.py` | `schedule` | `serving`, η, `backlog`, `R_u` | `prb_alloc`, `served_bps`, `backlog`, `u_ratio`, `latency_ms` |
| `energy/__init__.py` | `init_cells`, `apply_control`, `cpu`, `power`, `tick_wake` | `cfg`; `control`; `cell.*`, `u_ratio`, `n_ue` | `cell.*` ban đầu; `(newly_sleeping, events)`; `cpu_pct`, `p_w`, `cell.mode` mới |

Các cột Vào/Ra là bản tóm tắt; chữ ký đầy đủ nằm ở code. Khi tên tham số khác nhau, code là chuẩn về tên; SRS là chuẩn về hành vi.


## 5. Giao diện tới AI layer

- **R-5.1** `reset(cfg, seed) -> Observation`; `step(control: CoreControl) -> StepResult`; `get_kpi_raw() -> KpiRaw`; `get_render_state() -> dict` (chỉ đọc).
- **R-5.2** `CoreControl`: `sleep[N]` (bool), `tx_dbm[N]` (float). Core **kiểm kiểu và dải**: sai kích thước, NaN/Inf hoặc không đúng kiểu thì `raise` (TypeError/ValueError), **không im lặng bỏ qua**. `tx_dbm` nằm ngoài [`tx_min`, `tx_max`] bị clip và ghi cờ `clipped`. Việc giải mã action rời rạc/liên tục thuộc adapter, không thuộc core.
- **R-5.3** `Observation` (số thô, chưa chuẩn hóa): mỗi cell: mode (on/sleep/waking), `tx_dbm`, số UE, `u_c`, `cpu`, `P_cell`; mạng: thời gian, năng lượng tích lũy (kWh), công suất tức thời (W), số UE kết nối, latency trung bình. Việc chuẩn hóa và chọn feature là của lớp AI.
- **R-5.4** `KpiRaw` mỗi control step và tích lũy episode: số drop theo loại (a/b/c), số UE, số handover thành công/thất bại, latency trung bình theo UE và P95, `cpu_c`/`u_c` tối đa, số cell vượt `cpu_threshold_pct`/`prb_threshold_pct`, năng lượng. **Drop rate không do core tính cuối cùng:** tỉ lệ gộp (tổng drop ÷ tổng UE qua ≥ 10 seed, đích < 1%) tính ở lớp thí nghiệm.
- **R-5.5** `get_render_state()` trả: vị trí 3D từng cell và UE, mode và tx mỗi cell, `u_c`, serving của mỗi UE, cờ trạng thái RLF/drop. Hàm chỉ đọc, không đổi trạng thái. Viewer (nếu có) là phần riêng, **không thuộc tiêu chí nghiệm thu của core**.

### 5.1 Lỗi và ngoại lệ (G9)

- **R-5.6** Phân loại (hai ngoại lệ `ConfigError`, `CoreInvariantError` đặt ở `kernel/errors.py`, xem R-4.60):
  1. **Lỗi cấu hình** (loader): `ConfigError(ValueError)`, raise trước khi tạo core.
  2. **Dùng sai API**: raise `TypeError` / `ValueError` / `RuntimeError` theo bảng dưới. Việc kiểm xảy ra **trước khi đổi bất kỳ trạng thái nào** (không có control step dở dang).
  3. **Vi phạm bất biến nội bộ**: `CoreInvariantError(RuntimeError)`, ghi log rồi raise, không tự sửa. Gồm: NaN/Inf trong trạng thái số thực (trừ các ô NaN có chủ đích ở R-3.7), `Σ a_u > n_rb + 1e-9`, d3D ngoài [1, 150] m, serving trỏ tới cell không `on`.
  4. **Tình huống hợp lệ đáng chú ý**: không raise; ghi cờ hoặc bộ đếm.

| Tình huống | Hành vi |
|---|---|
| `step` hoặc `get_kpi_raw` hoặc `get_render_state` trước `reset` | `RuntimeError` |
| `step` sau khi `truncated = True` | `RuntimeError` (phải `reset`) |
| `control` không phải `CoreControl` | `TypeError` |
| `sleep` không phải ndarray `bool`; `tx_dbm` không phải ndarray kiểu số thực (nhận `float32`/`float64`, chuyển `float64`; từ chối kiểu nguyên) | `TypeError` |
| shape khác (N,) | `ValueError` |
| `tx_dbm` có NaN/Inf | `ValueError` |
| `tx_dbm` ngoài [`tx_min`, `tx_max`] | clip, `info["clipped"][c] = True`, cộng `n_clipped` |
| `tx_dbm` của cell đang ngủ hoặc `waking` | không lỗi; clip và cập nhật `cell.tx_dbm` như mọi mode; `n_clipped` đếm cả cell này; dùng khi wake (R-4.34a) |
| `seed` | Phải là `int` hoặc `numpy.integer` không âm. `bool` và kiểu khác bị từ chối (`TypeError`). Số âm gây `ValueError`. |

`Core.reset` cũng có thể phát `ConfigError`, ví dụ khi cửa sổ RLF không là bội của `physics_step_s` (R-4.17). `ConfigError` và `CoreInvariantError` định nghĩa ở `kernel/errors.py`.

- **R-5.7** Lỗi và cờ không làm hỏng trạng thái: sau một `step` bị raise ở loại 2, gọi lại `step` với control đúng cho cùng kết quả như chưa từng gọi sai.
- **R-5.8** `KpiRaw` và `Observation` có định nghĩa ở R-3.8 và R-4.28; core không tự tính drop rate (R-5.4).

## 6. KPI và chính sách baseline

- **R-6.1** Ngưỡng KPI (từ JSON, `project_assumption`): drop < 1%, latency TB < 50 ms, CPU < 85%, PRB < 95%.
- **R-6.2** Các chính sách **không học** để kiểm (không phải nghiên cứu AI): (a) `all_on` (tất cả bật, tx_max); (b) `sleep_k` (tất cả ngủ trừ k cell); (c) `random` (có seed) nằm ở `ai/baselines/` (không thuộc `simulator/`). Để nghiệm thu độc lập, `tests/simulator/` có fixture cục bộ cho `all_on` và `sleep_k` (R-8.12). Mỗi chính sách chạy hết episode, không lỗi, KPI hợp lý (T-POL-01 ở giai đoạn tích hợp).

## 7. Bất biến và test

**7.1 Đáp án số** (từ mục 2.2): mọi dòng của bảng 2.2; ngưỡng −128,23 dBm; PL/P_LOS ở các điểm kiểm (R-4.7, R-4.8); ba ví dụ CPU (R-4.24); điện 14,398 / 8,6 W.

**7.2 Bất biến miền** (theo `HSR_Scenario_Definition.md`, mục 2):
- xa hơn (cùng trạng thái LOS) thì RSRP không tăng; tx tăng thì RSRP không giảm;
- nhiễu tăng thì SINR không tăng; SINR tăng thì η không giảm;
- tải tăng ở cùng trạng thái thì latency không giảm; tổng PRB cấp mỗi cell ≤ `n_rb`;
- max-min: không UE nào được cấp nhiều hơn nhu cầu; UE còn thiếu có phần cấp bằng nhau;
- cùng trạng thái cell, công suất phát tăng hoặc tải tăng thì năng lượng không giảm;
- cell ngủ: nhiễu bằng 0, không phục vụ UE, không vào KPI CPU/PRB, điện = 8,6 W;
- cell `waking`: không phục vụ UE; sau `t_wake_s` thì phục vụ;
- mỗi sự kiện drop đếm đúng một lần; UE không nhảy vị trí vô lý giữa hai physics step;
- tích phân năng lượng khớp tay trên kịch bản nhỏ (ví dụ 12 cell bật 600 s ở 23 dBm = 172,78 W × 600 s ≈ 28,8 Wh).

**7.3 Hành vi theo kịch bản:** test1 (132 UE, ×1,1 tải) có PRB cao điểm ≈ 0,9075 > train 0,75; mức tải 0,2 cho phép ngủ nhiều cell mà drop vẫn < 1%, mức 1,0 thì không (kiểm bằng chính sách 6.2b).

**7.4 Tính tái lập:** cùng (cấu hình, seed) cho kết quả giống từng bit; đổi thứ tự gọi hàm không đổi kết quả (R-3.5).

**7.5 Hội tụ:** chạy `physics_step_s` 0,04 / 0,02 / 0,01; kết quả KPI và năng lượng không đổi đáng kể thì giữ 0,04 (`project_assumption`).

**7.6 Loader:** khóa lạ, thiếu khóa, `null` sai chỗ, cặp train/test lệch khóa không được phép đều bị từ chối.

**7.7 Ví dụ tính tay (golden, G7).** Số tính độc lập với core bằng một bản tính tham chiếu nhỏ (2026-11-22), đủ để kiểm bằng tay. Số in ở mục này là giá trị làm tròn để kiểm tay. Test so với giá trị tính chính xác từ công thức, với dung sai 1e-9 tương đối, trừ khi ví dụ ghi dung sai tuyệt đối. Khi đối chiếu số in với giá trị tính chính xác, dung sai bằng nửa đơn vị của chữ số cuối cùng đã in.

*VD-1 Link budget* (R-4.6, R-4.7, R-4.8, R-4.11, R-4.38). Cell 0 ở (10, 15, 3), `tx = 23 dBm`, SF = 0, `10·log10(12·273) = 35,1534 dB`. Test dùng dung sai tuyệt đối 1e-3 dB cho PL và RSRP, 1e-6 cho P_LOS, so với giá trị tính từ công thức. Ở d2D = 10 m, P_LOS tính theo R-4.8 là 0,931814546139. Số in 0,9318 có dung sai làm tròn 5e-5.

| UE (x, y, 1) | d2D (m) | d3D (m) | PL_LOS (dB) | PL_NLOS (dB) | P_LOS | RSRP (dBm) |
|---|---|---|---|---|---|---|
| (10, 15) | 0 | 2,0000 | 49,6490 | 49,6490 (NLOS lấy `max` với LOS) | 1 | LOS: −61,8025 |
| (20, 15) | 10 | 10,1980 | 61,8885 | 70,9175 | 0,9318 | LOS: −74,0420 |
| (110, 35) | 101,9804 | 102,0000 | 79,1900 | 109,2207 | 0,420442 | LOS: −91,3434; NLOS: −121,3741 (vẫn ≥ ngưỡng kết nối −128,2288) |

*VD-2 SINR và η* (R-4.13, R-4.13a, R-4.20). Nhiễu `N = −120,2288 dBm` mỗi RE. UE có serving A với RSRP −70 dBm và một cell B với RSRP −80 dBm. SINR của A theo `u_prev` của B: `0,5` → **13,0095 dB**; `0` (hoặc B ngủ) → **50,2288 dB**; `1` (hướng A) → **9,9996 dB**. η theo SINR: −11 dB → 0; −10 → 0,082502; 0 → 0,6; 10 → 2,075659; 20 → 3,994927; 25 → 4,4. Dung sai tuyệt đối so với giá trị tính từ công thức là 1e-3 dB cho SINR và 1e-6 cho η.

*VD-3 Water-filling* (R-4.22b). `n_rb = 273`. `n = [40, 100, 200]` → `a = [40, 100, 133]`. `n = [100, 100, 100]` → `a = [91, 91, 91]` (Σ = 273).

*VD-4 Bit, backlog, latency* (R-4.22, R-4.23). `η = 1`, Δt = 0,04 s, `B_prb = 360 000 Hz`, 3 UE cùng một cell, `R_u = 36 Mbps` (⇒ mỗi UE cần `n = 100` PRB). Step 1: `D = 1 440 000` bit; `a = 91`; phục vụ `1 310 400` bit; `backlog = 129 600` bit; `X = 32,76 Mbps`; latency `= 4 + 1000·129 600 / 32 760 000 =` **7,9560 ms**; `u = 1,0`. Step 2 (cùng R): `D = 1 569 600`; `n = 109`; `a = 91`; `backlog = 259 200`; latency **11,9121 ms**. Giá trị tham chiếu của latency tính theo R-4.23 là 7,956043956044 ms ở step 1 và 11,912087912088 ms ở step 2.

*VD-5 CPU, điện, năng lượng* (R-4.24 đến R-4.26). CPU (`idle 10, design 60, w 0,5`): `(u, n_UE)` = (0; 0) → 10%; (0,75; 10) → 60%; (0,75; 20) → **85%** (= ngưỡng ⇒ vi phạm, R-4.29); (0,15; 10) → 40%; (0,375; 5) → 35%. Điện một cell ở 23 dBm: `13,6 + 4,0·0,199526 =` **14,3981 W**; ở 3 dBm: 13,6080 W (−5,49%); ngủ: 8,6 W (−40,27%). Mười hai cell bật: 172,7773 W ⇒ 600 s = **28,7962 Wh = 0,0287962 kWh**; một physics step = 1,91975e-6 kWh; một control step = 0,0479937 Wh. Tám cell ngủ + bốn bật: 126,3924 W (−26,85% so với 172,7773 W). Ngủ cả 12: 103,2 W.

Giá trị tham chiếu tính theo R-4.25 và R-4.26:

- Một cell ở 23 dBm là 14,398104925988 W, ở 3 dBm là 13,607981049260 W.
- Mười hai cell bật là 172,777259111851 W. Trong 600 s, năng lượng là 28,796209851975 Wh = 0,028796209852 kWh. Một physics step là 1,919747323465e-06 kWh, một control step là 0,047993683087 Wh.
- Tám cell ngủ và bốn cell bật là 126,392419703950 W. Ngủ cả 12 cell là 103,2 W.

*VD-6 A3 + TTT* (R-4.15, R-4.16, R-4.45, R-4.46). Serving A có RSRP −80 dBm không đổi; cell B; `Hys = 1`, `Off = 3` ⇒ điều kiện vào `E ⇔ B > −76`, điều kiện rời `Lv ⇔ B < −78`, vùng đệm `[−78; −76]`; `TTT_step = 8`; SINR đích ≥ −8 dB. (a) B = −75 mọi step → timer bắt đầu step 1, handover ở **step 9**. (b) B = −75 (step 1 đến 3), −77 (step 4, 5: đệm, timer vẫn chạy), −82 (step 6: `Lv`, timer về −1), −75 (từ step 7) → timer bắt đầu step 7, handover ở **step 15**. (c) như (b) nhưng step 6 là −75 (không có `Lv`) → handover ở **step 9**.

*VD-7 RLF* (R-4.17, R-4.43, R-4.44, R-4.47). `Θ = -8`, `Θin = -6`, `n310 = n311 = 1`, `T310_step = 25`, physics_step 0,04 s ⇒ `W_out = 10`, `W_in = 5`, `I = 1`. UE gắn lúc reset (step 0); SINR serving ghi ở mỗi step từ step 1.

- (a) SINR = -9 mọi step: chỉ thị out-of-sync đầu tiên ở step 10, T310 bắt đầu step 10, hết hạn **step 35** (drop (a)); UE gắn lại từ step 36 nếu RSRP >= ngưỡng kết nối (-128,23 dBm).
- (b) SINR = -9 ở step 1 đến 12, rồi -5 từ step 13: T310 bắt đầu step 10; chỉ thị out-of-sync ở step 10, 11, 12, 13, 14 (trung bình 10 mẫu ở step 13 và 14 lần lượt -8,6 và -8,2); step 15: trung bình 10 mẫu -7,8 (không out) và trung bình 5 mẫu -6,6 < -6 (không in), không chỉ thị; chỉ thị in-sync ở step 16 (trung bình 5 mẫu -5,8) ⇒ T310 **dừng ở step 16**, không drop.
- (c) SINR = -7 mọi step (vùng đệm [-8; -6)): không có chỉ thị nào, T310 không bao giờ bắt đầu.
- (d) SINR = -9 ở step 1 đến 12, rồi -6,25 (vùng đệm) từ step 13: T310 bắt đầu step 10; chỉ thị out-of-sync ở step 10 đến 15 (trung bình 10 mẫu ở step 15 là -8,175); từ step 16 trung bình 10 mẫu là -7,9 hoặc cao hơn nên không out, và trung bình 5 mẫu không bao giờ đạt -6 nên không in; T310 không dừng, hết hạn **step 35**.
- (e) như (a) nhưng physics_step 0,02 s (`W_out = 20`, `W_in = 10`, `I = 2`, `T310_step = 50`): chỉ thị đầu ở step 20, T310 bắt đầu step 20, hết hạn **step 70** (1,4 s). Dung sai: chính xác (số step nguyên).
- (f) physics_step 0,025 s (`W_out = 16`, `W_in = 8`, `I = ceil(1,6) = 2`, `T310_step = 40`), SINR = -9 mọi step: chỉ thị đầu ở step 16, T310 bắt đầu step 16, hết hạn **step 56**.

*VD-8 Forced handover và ngủ* (R-4.18, R-4.36, R-4.48). UE đang phục vụ bởi A; control `sleep[A] = True`. (a) RSRP B = −90, C = −95, `SINR[u,B] ≥ −8` → ở physics step 1: handover sang B, `ho_forced_ok = 1`, không drop, `ho_ok = 0`. (b) RSRP B = C = −130 (< −128,23) → `drop_c = 1`, UE `NONE`, không gắn lại. (c) như (a) nhưng `SINR[u,B] = −9` → `drop_b = 1`, `ho_fail = 1`. (d) UE có T310 đang chạy (`t310_step = 10`) khi A ngủ, không có đích → chỉ `drop_c`, không có `rlf expire`. (e) Ngủ cả 12 cell: `drop_c` bằng số UE đang kết nối lúc đó (≤ 120, tại physics step 1), `power_w = 103,2`, `latency_mean_ms`, `cpu_max_pct`, `u_max_ratio` là NaN.

*VD-9 Wake* (R-4.27, R-4.34, R-4.35). `t_wake_s = 1`. Lệnh `sleep[c] = False` lên cell đang ngủ ở control step k: `wake_left = 25` lúc bắt đầu; `mode = waking` suốt physics step 1 đến 25 của control step k (`wake_left` giảm 25 → 0 ở cuối step 25); `mode = on` từ physics step 1 của control step k+1. Trong lúc `waking`: không phục vụ, không phát nhiễu, `p_w = 14,3981 W` (ở 23 dBm, dùng giá trị tham chiếu tương ứng ở VD-5).

*VD-10 Trường và `η_h`* (R-4.56 đến R-4.58). `η_h = 0,651155`; `R_design = 4 799 663 bit/s`; mỗi UE ≈ 20,475 PRB, 10 UE = 204,75 PRB (0,75 cell); SINR thiết kế trong [−4,87; 13,13] dB. Tính giá trị tham chiếu của `η_h` và `R_design` theo R-4.57 và R-4.58. Số thống kê trường theo R-4.56.

*VD-11 Phản xạ biên* (R-4.32). Tốc độ 3 km/h ⇒ mỗi physics step 0,033333 m. UE ở (119,99; 25), hướng 0 rad → sau một step: x = 240 − 120,023333 = **119,976667**, hướng **π**. UE ở (0,01; 25), hướng π → x = **0,023333**, hướng **0**. Quãng đường chính xác mỗi step là 1/30 m, nên x sau phản xạ lần lượt là 35 993/300 m và 7/300 m. Dung sai tuyệt đối 1e-9 m so với các giá trị tính chính xác.

**7.8 Truy vết yêu cầu → test (G8).** Mỗi `R-x.y` có ít nhất một test. Tên test là `T-<khu vực>-<số>`; "VD" là ví dụ ở 7.7.

| Mã R | Test | Gói | Đầu vào | Kỳ vọng | Dung sai |
|---|---|---|---|---|---|
| R-1.1, R-1.2 | T-INT-01 | simulator | `reset` + 600 `step`, chính sách (a), cả train và test1 | 600 `StepResult`; `truncated` chỉ ở step 600; năng lượng cuối = 28,7962 Wh (chính xác 28,796209851975 Wh); không có trường UL | 1e-9 tương đối so với giá trị chính xác; số in ở 7.7 so với nửa chữ số cuối |
| R-1.3, R-1.4, R-3.1, R-8.1, R-8.9 | T-ARCH-01 | architecture (đa gói) | quét import (AST) mọi file `simulator/`; quét import ngược giữa `simulator`, `ai`, `experiments`, `web/backend`; so `simulator.__version__` với `CHANGELOG.md` | `simulator/` không import gym, torch, scipy, `ai`, `experiments`, `web`; không có import ngược theo thứ tự `simulator` ← `ai` ← `experiments` ← `web/backend` (nhảy tầng được phép); version khớp | chính xác |
| R-2.1 | T-CFG-01 | simulator | JSON hợp lệ; thêm một khóa lạ; xóa một khóa; `null` ở khóa không cho phép | hợp lệ qua; ba trường hợp sau đều `ConfigError` | chính xác |
| R-2.2, R-2.3, R-8.4 | T-CFG-02 | simulator | cặp (train, test1) hợp lệ; test1 lệch thêm một khóa ngoài `shifted_params`; mảng `layer_*` dài 2; đối chiếu khóa JSON với dòng của `indoor_params_notes.md` | hợp lệ qua; hai trường hợp sau `ConfigError`; khóa ↔ dòng ghi chú một-một | chính xác |
| R-3.2, R-3.3, R-4.6, R-4.38 | T-GEO-01 | simulator | dựng phòng; VD-1 điểm (10, 15) | cell x = 10 đến 110, y = 15 / 35, z = 3; UE z = 1; `float64`; d2D = 0, d3D = 2 | 1e-12 |
| R-3.4 | T-CH-02 | simulator | thay `ChannelModel` bằng lớp giả trả `loss_db` hằng 80 dB (và `los` bất kỳ); lớp giả cài cả `median_loss_db` | RSRP = 23 − 10·log10(12·273) − 80 ≈ 23 − 35,1534 − 80 mọi cặp (do `link/` tính); core chỉ gọi qua giao diện; `median_loss_db` của lớp giả dùng được cho `design_rate`; khóa cache gồm tên lớp kênh nên `η_h` không lấy nhầm của kênh khác | 1e-9 dB tuyệt đối so với giá trị tính chính xác; số in ở 7.7 so với nửa chữ số cuối |
| R-3.2a | T-DOM-01 | simulator | mỗi trong 5 miền (`propagation`, `mobility`, `connectivity`, `scheduling`, `energy`) thay bằng một lớp giả đúng giao diện, các miền còn lại giữ nguyên; kiểm `simulator/state.py` là module lá | `reset` và `step` chạy qua; core chỉ gọi qua giao diện của miền bị thay; không miền nào import chéo miền khác (chỉ import `state.py`) | chính xác |
| R-3.5, R-4.50 | T-RNG-01 | simulator | cùng seed, hai thứ tự gọi nguồn ngẫu nhiên khác nhau | trạng thái sau `reset` giống từng bit; seed khác thì khác | bit-exact |
| R-3.5, R-4.1, R-4.50 | T-RNG-02 | simulator | sau `reset`, chặn `numpy.random` toàn cục (hàm cấp module như `rand`, `seed`) rồi chạy 600 `step` | không lần gọi nào chạm RNG toàn cục; `KpiRawEpisode` bằng đúng kết quả khi không chặn | bit-exact |
| R-3.6 đến R-3.10, R-5.1, R-5.3, R-5.5, R-5.8 | T-TYPE-01 | simulator | `reset`, một `step` | dtype và shape đúng bảng R-3.7, R-3.8; `terminated = False`; `events` là list[dict]; `obs` là bản sao; `get_render_state` chỉ đọc (gọi hai lần giống nhau) | chính xác |
| R-4.1, R-4.40 | T-RST-01 | simulator | `reset(cfg, 7)` hai lần; `reset` giữa episode | mọi cell `on`, `tx = tx_max`, `u_prev = 0`; mức tải thuộc `load_profile_ratios`; serving là cell RSRP tốt nhất nếu ≥ ngưỡng tính theo mục 2.2 (≈ −128,23 dBm); hai lần giống từng bit; mọi tích lũy bị xóa | bit-exact |
| R-4.2, R-4.3, R-4.34a, R-4.59, R-4.60 | T-ORD-01 | simulator | `step` có theo dõi (spy) các module | 25 vòng mỗi control step; thứ tự gọi theo R-4.3, gồm `channel.loss_db` → `rsrp_from_loss` → `sinr_matrix` → `connection_step`; `energy.apply_control` gọi một lần ở đầu control step; tên hàm và chữ ký khớp bảng R-4.60 (không kiểm tên file) | chính xác |
| R-4.4 | T-STEP-01 | simulator | chạy 600 `step` | `truncated = True` đúng ở step 600; step 601 `RuntimeError` | chính xác |
| R-4.5, R-4.32 | T-MOB-01 | simulator | VD-11; chạy 15 000 physics step | VD-11 khớp; mỗi step đi đúng tốc độ × 0,04 m; mọi vị trí trong phòng; không có bước nhảy lớn hơn tốc độ × 0,04 | 1e-9 m tuyệt đối so với giá trị tính chính xác; số in ở 7.7 so với nửa chữ số cuối |
| R-4.7, R-4.8, R-4.11, R-4.12 | T-CH-01 | simulator | VD-1; PL(d3D = 10 m) ≈ 61,74 / 70,59; P_LOS(5, 49, 100 m) | khớp giá trị tính theo công thức; RSRP không phụ thuộc O2I | 1e-3 dB cho PL và RSRP, 1e-6 cho P_LOS, đều tuyệt đối so với giá trị tính chính xác; số in so với nửa chữ số cuối |
| R-4.9, R-4.10, R-4.51 đến R-4.56 | T-FLD-01 | simulator | ≥ 2000 trường mỗi loại | phương sai, tương quan, chuẩn hóa nội suy, tái lập, độc lập thứ tự gọi, như R-4.56 | theo R-4.56 |
| R-4.13, R-4.13a, R-4.20 | T-RAD-01 | simulator | VD-2 | SINR và η khớp; B ngủ ⇒ nhiễu 0; SINR tăng thì η không giảm | 1e-3 dB cho SINR, 1e-6 cho η, đều tuyệt đối so với giá trị tính chính xác; số in ở 7.7 so với nửa chữ số cuối |
| R-4.14, R-4.19, R-4.47 | T-CON-01 | simulator | UE `NONE`, RSRP ba cell (có trường hợp hòa); VD-7 (a) bước 36 | gắn cell RSRP lớn nhất, hòa thì id nhỏ; dưới ngưỡng thì không gắn; UE vừa drop gắn lại từ step sau | chính xác |
| R-4.15, R-4.16, R-4.45, R-4.46 | T-CON-02 | simulator | VD-6 (a), (b), (c); hai neighbor cùng đạt TTT; SINR đích −9 dB | handover ở step 9 / 15 / 9; chọn RSRP lớn nhất; SINR đích < −8 ⇒ `drop_b`, `ho_fail` | chính xác |
| R-4.17, R-4.44 | T-CON-03 | simulator | VD-7 (a) đến (f); kiểm `hist_len` về 0 sau handover thành công, gắn lại, drop; ca out và in cùng thỏa thì phát in-sync | T310 bắt đầu, dừng, hết hạn đúng step của VD-7; `hist_len` đặt lại đúng | chính xác |
| R-4.18, R-4.36, R-4.48 | T-CON-04 | simulator | VD-8 (a) đến (e) | kết quả của VD-8 | chính xác |
| R-4.37 | T-CON-05 | simulator | UE gặp đủ ba nguyên nhân cùng step (cell serving ngủ, T310 chạm hạn, A3 đạt) | đúng một drop, loại (c); T310 và TTT đặt lại | chính xác |
| R-4.41 đến R-4.43, R-4.49 | T-FSM-01 | simulator | 11 hàng của bảng R-4.43, mỗi hàng một kịch bản nhỏ (1 đến 2 cell, 1 UE); xáo thứ tự UE; hàng 4, 5, 6 dựng với vòng đệm đã đầy (`hist_len = W_out`) | trạng thái và bộ đếm mới đúng từng hàng; kết quả không đổi khi xáo thứ tự; `drop_b = ho_fail`; tổng drop = a + b + c | chính xác |
| R-4.21, R-4.57, R-4.58 | T-DES-01 | simulator | VD-10 | `η_h` và `R_design` khớp; **đẳng thức kiểm R-4.58 (10 × trung bình `n_u` = 204,75 PRB, sai số 1e-9)**; mọi điểm lưới có η > 0 (nếu không `ConfigError`) | 1e-9 tương đối so với giá trị chính xác; số in ở 7.7 so với nửa chữ số cuối. Kiểm riêng `R_design` theo dung sai 1e-5 tương đối của R-4.58 |
| R-4.22, R-4.22b, R-4.23 | T-SCH-01 | simulator | VD-3, VD-4; UE có η = 0 | khớp; UE η = 0 ⇒ `X = 0`, latency = 500 ms | 1e-9 tương đối so với giá trị chính xác; số in ở 7.7 so với nửa chữ số cuối |
| R-4.22 | T-BKL-01 | simulator | UE có `backlog > 0`: (i) handover thành công (VD-6); (ii) UE vào `NONE` do drop | (i) `backlog` giữ nguyên qua handover và cell mới phục vụ từ physics step đó; (ii) `backlog` về 0 | chính xác |
| R-4.24 | T-PWR-01 | simulator | VD-5 (CPU) | 10 / 60 / 85 / 40 / 35% | 1e-9 |
| R-4.25 đến R-4.27, R-4.33 đến R-4.35 (gồm R-4.34a) | T-PWR-02 | simulator | VD-5 (điện), VD-9; sáu ô của bảng R-4.34 | điện, năng lượng, wake khớp; cell `waking` không phục vụ, không phát nhiễu | 1e-9 tương đối so với giá trị chính xác; số in ở 7.7 so với nửa chữ số cuối |
| R-4.28 đến R-4.31, R-5.4 | T-KPI-01 | simulator | chuỗi mẫu biết trước (25 mẫu latency; hai control step; 0 mẫu; không cell `on`) | mean, P95 (`numpy.percentile`, `linear`), tổng, max khớp; episode tính theo mẫu, không trung bình các trung bình; NaN khi 0 mẫu; CPU 85,0% là vi phạm; không có trường `drop_rate` | 1e-12 |
| R-4.39 | T-EDGE-01 | simulator | M = 0 dựng bằng mã | không lỗi; bộ đếm 0; trung bình NaN | chính xác |
| R-5.2, R-5.6, R-5.7 | T-ERR-01 | simulator | mọi hàng của bảng R-5.6 (list thay ndarray, int thay float, shape sai, NaN, `step` trước `reset`, sau `truncated`, seed sai kiểu); sau lỗi gọi `step` đúng | đúng loại lỗi; clip kèm `info["clipped"]` và `n_clipped` (kể cả cell ngủ/`waking`); trạng thái không đổi sau lỗi | chính xác |
| R-6.1, R-6.2 | T-POL-01 (tích hợp) | ai | chính sách (a), (b) với k = 6, (c) ngẫu nhiên (seed cố định) × hai file | chạy hết 600 step, không lỗi; Σ PRB ≤ `n_rb` mọi step; không NaN ngoài các ô có chủ đích; ngưỡng đọc từ JSON | chính xác |
| R-8.2 | T-PERF-01 | simulator | episode 600 s, chính sách (a); đo thời gian (không chặn CI) | ≤ 30 s (QĐ-7); vượt thì báo cáo | — |
| R-8.3, R-8.5, R-8.6 | T-LOG-01a | simulator | episode có handover, RLF, drop, đổi mode, clip; đọc `StepResult.events`; chặn `open()` khi chạy `simulator` | mỗi `ev` đúng schema R-8.5 (trừ `header`); `episode_end` ở control step cuối; không tạo file, không wall-clock; `cfg_hash` ổn định khi đổi thứ tự khóa, đổi khi đổi giá trị | chính xác |
| R-8.5, R-8.8 | T-LOG-01b | experiments | `experiments` chạy 1 episode với `log_events = true` | file JSONL đúng tên `{scenario}_{role}_{policy}_{interference}_seed{seed}.jsonl`; dòng đầu là `header` có `policy`, `interference`; các dòng sau là `events` của core | chính xác |
| R-8.7, R-8.8 | T-EXP-01 (tích hợp) | experiments | `ExperimentConfig` 10 seed với KPI giả | từ chối < 10 seed ở chế độ chính thức; `drop_rate_pct = 100·Σdrop / Σn_ue`; bootstrap giống nhau khi chạy lại; `energy_saving_pct` ghép theo seed | 1e-12 |
| R-8.9 đến R-8.12 | T-REL-01 | simulator | cây thư mục, `simulator.__version__`, `CHANGELOG.md`, `uv.lock`, `requires-python`, danh sách đóng băng | đủ mục; mọi `R-x.y` thuộc `simulator/` (cột "gói" = `simulator`) có test qua trong `tests/simulator/`, T-ARCH-01 qua ở `tests/architecture/`; T-POL-01 và T-EXP-01 không chặn | chính xác |
| mục 7.3 | T-SCN-01 | simulator | train và test1 × chính sách (a), (b); ba mức tải | PRB cao điểm 0,75 và 0,9075; đúng xu hướng nêu ở 7.3; số định lượng ghi vào báo cáo (không chặn đóng băng) | — |
| mục 7.4 | T-REP-01 | simulator | cùng (cấu hình, seed) hai lần, một lần đổi thứ tự gọi | `KpiRawEpisode` và `Observation` giống từng bit (cùng máy, cùng phiên bản NumPy) | bit-exact |
| mục 7.5 | T-CVG-01 | simulator | `physics_step_s` = 0,04 / 0,02 / 0,01 (TTT, T310, wake đổi số step tương ứng) | năng lượng, drop, latency trung bình lệch nhau dưới ngưỡng; ⚠️ ngưỡng đề xuất 5% tương đối, Sơn chốt khi có số đầu tiên | theo ngưỡng |
| mục 7.6 | T-CFG-01 | simulator | như R-2.1 | như R-2.1 | chính xác |

**Đường dẫn test (0.5):** `tests/simulator/unit/` (T-CFG, T-GEO, T-RNG, T-TYPE, T-RST, T-STEP, T-MOB, T-CH, T-DOM, T-RAD, T-CON, T-FSM, T-SCH, T-BKL, T-PWR, T-KPI, T-EDGE, T-ERR, T-FLD, T-DES, T-ORD, T-LOG-01a), `tests/simulator/invariants/` (T-INV), `tests/simulator/golden/` (VD-1 đến VD-11), `tests/simulator/integration/` (T-INT, T-SCN, T-REP, T-CVG, T-PERF, T-REL; chạy với fixture cục bộ `all_on`, `sleep_k`), `tests/architecture/` (T-ARCH-01), `tests/ai/` (T-POL-01), `tests/experiments/` (T-EXP-01, T-LOG-01b).

**Quy ước (0.5):** ID test nằm trong tên hàm test (ví dụ `test_T_SCH_01_water_filling`) để đối chiếu ID ↔ file bằng script. Cột "gói" của bảng 7.8 cho biết mã R thuộc gói nào, để tiêu chí R-8.12 đo được.

Mỗi gạch đầu dòng ở 7.2 là một test thuộc tính `T-INV-01` đến `T-INV-09`, chạy trên ≥ 20 trạng thái ngẫu nhiên (seed cố định).

## 8. Phi chức năng

- **R-8.1** Python ≥ 3.10; NumPy; vector hóa theo (UE × cell); không phụ thuộc gym/torch/scipy trong `simulator/`.
- **R-8.2** Hiệu năng mục tiêu: một episode 600 s ≤ 30 s trên laptop thông thường (**[QĐ-7]**, đề xuất).
- **R-8.3** (0.5, QĐ-17) `simulator` **không ghi file**. Sự kiện (handover, RLF, drop loại a/b/c, `cell_mode`, `clip`, `episode_end`) do core sinh vào `StepResult.events` (list dict theo schema R-8.5, sắp theo `(step, thứ tự sinh)`); mốc thời gian là thời gian mô phỏng. Mở file, ghi JSONL, tên file và header thuộc `experiments` (R-8.5).
- **R-8.4** Mỗi khóa JSON vẫn có đúng một dòng ở `docs/indoor_params_notes.md` (test tự động giữ nguyên). Tham số mới thì nâng schema, không thêm khóa lặng lẽ; không thêm khóa JSON cho propagation, connectivity, energy khi chưa nâng schema.

### 8.1 Log, cấu hình thí nghiệm, đầu ra (G10)

- **R-8.5** Log sự kiện là JSON lines, mỗi dòng một object có `step` (int, physics step), `t_s` (float, giây mô phỏng) và `ev`. Dòng đầu mỗi file là `{"ev": "header", "core_version", "cfg_hash", "seed", "scenario", "role", "policy", "interference", "numpy_version", "python_version"}`. Các `ev`:

| `ev` | Trường bổ sung |
|---|---|
| `handover` | `ue`, `from`, `to`, `forced` (bool), `ok` (bool), `sinr_db` (của cell đích) |
| `drop` | `ue`, `cell` (serving ngay trước drop; luôn ≥ 0 vì drop chỉ xảy ra với UE đang `CONN`), `kind` (`"a"`, `"b"`, `"c"`) |
| `rlf` | `ue`, `cell`, `phase` (`"start"`, `"stop"`, `"expire"`) |
| `cell_mode` | `cell`, `from`, `to` (`"sleep"`, `"waking"`, `"on"`) |
| `clip` | `cell`, `requested_dbm`, `applied_dbm` |
| `episode_end` | `KpiRawEpisode` đầy đủ |

  (0.5) Sự kiện (trừ `header`) do `simulator` sinh trong `StepResult.events` đúng schema này; `episode_end` ở control step cuối. `handover.forced` và `drop.kind = "c"` là nhãn sự kiện. Không có trường riêng nhận diện cell vừa chuyển sang ngủ (R-4.34a). `header`, các trường `policy`, `interference` và việc ghi file do `experiments` thực hiện (simulator không biết hai trường này). Không dùng wall-clock ở tên file hay nội dung. Tên file: `{scenario}_{role}_{policy}_{interference}_seed{seed}.jsonl`. Bật/tắt log bằng `log_events` (mặc định tắt khi chạy nhiều seed).
- **R-8.6** `cfg_hash` = 16 ký tự hex đầu của SHA-256 trên JSON chuẩn tắc của file kịch bản đã nạp (`json.dumps` với `sort_keys=True`, `separators=(",", ":")`, `ensure_ascii=False`, rồi mã hóa UTF-8).
- **R-8.7** Cấu hình thí nghiệm là đối tượng riêng (`ExperimentConfig`, thuộc `experiments/`, **không phải khóa JSON kịch bản**): `scenario_file`, `seeds` (list int; chạy chính thức ≥ 10), `policy` (`"all_on"`, `"sleep_k"`, `"random"`, lấy từ `ai/baselines/`; với `sleep_k` kèm `k`), `interference` (`"B"` mặc định, `"A"` đối chứng), `log_events` (bool), `out_dir`. Hướng A đặt `u_prev ≡ 1` (R-4.13a). `iter_episode()` (sinh từng `StepResult` để dùng cho viewer/web) thuộc `experiments/`; **web Phase 1** gọi thẳng `Core.reset()`, `Core.step()`, `Core.get_render_state()` của `simulator`, không bắt buộc phụ thuộc `experiments`.
- **R-8.8** Đầu ra thí nghiệm (ở `out_dir`): mỗi (policy, seed) một `episode_*.json` chứa `KpiRawEpisode`, `cfg_hash`, `core_version`, phiên bản Python/NumPy; một `summary.csv` mỗi dòng một episode. Chỉ số gộp (tính ở lớp thí nghiệm, không ở core): `drop_rate_pct = 100·Σ(drop_a + drop_b + drop_c) / Σ n_ue` qua các seed của cùng policy; khoảng tin cậy 95% theo bootstrap phần trăm trên seed (1000 lần lấy mẫu lại, seed cố định); tỉ lệ episode có drop; episode xấu nhất; `energy_saving_pct = 100·(1 − E_policy / E_all_on)` ghép theo seed.

### 8.2 Cấu trúc repo, phiên bản, môi trường (G12)

- **R-8.9** Cấu trúc repo (uv workspace, `pyproject.toml` và `uv.lock` ở gốc): `simulator/` (package `energy5g-sim`; mã nguồn tại `simulator/src/energy5g_sim/`, gồm `engine/`, `propagation/`, `mobility/`, `link/`, `connectivity/`, `scheduling/`, `energy/`, `scenario/` (`config.py`, `schema.py`), `kernel/` (`rng.py`, `errors.py`) và `state.py` (module lá, R-3.2a); bảng R-4.60), `ai/` (`baselines/` là chính sách không học, R-6.2; adapter Gymnasium), `experiments/` (`run.py`, `ExperimentConfig`, `iter_episode()`, gộp kết quả), `web/backend/` (Phase 1), `configs/` (hai JSON Indoor), `docs/` (SRS, ghi chú tham số), `tests/simulator/` (`unit/`, `invariants/`, `golden/`, `integration/`), `tests/architecture/` (test quét import chéo nhiều gói), `tests/ai/`, `tests/experiments/`, `CHANGELOG.md`. Luật import: R-1.3.
- **R-8.10** Phiên bản `simulator` theo semver, đọc được qua `energy5g_sim.__version__`; `schema_version` của JSON là số khác (0.4.0). Trước đóng băng là `0.x.y`; đóng băng là `1.0.0` gắn tag Git `sim-v1.0.0` (Sơn duyệt 2026-11-28). Mọi thay đổi ghi vào `CHANGELOG.md` (ngày, mã `R-x.y` bị ảnh hưởng, lý do). `simulator.__version__` (hiện 0.2.0, tên import `energy5g_sim.__version__`) và phiên bản SRS (0.6.x) là hai dòng phiên bản khác nhau; mọi thay đổi làm đổi kết quả số tăng `simulator.__version__` theo semver.
- **R-8.11** Môi trường: `energy5g-sim` khai báo `requires-python >= 3.10`; dev ghim 3.12 (`.python-version`); dùng uv workspace và `uv.lock` (khóa phiên bản chính xác khi đóng băng); `numpy`; `pytest`. **Không** dùng `scipy`, `torch`, `gym` trong `simulator/`. Tính tái lập từng bit (mục 7.4) chỉ đảm bảo cùng phiên bản Python, NumPy và nền tảng; phiên bản được ghi trong header log và `episode_*.json`.
- **R-8.12** Quy trình đóng băng `simulator` (khớp `HSR_Scenario_Definition.md` mục 2), **nghiệm thu độc lập** bằng test của riêng nó: mọi `R-x.y` thuộc `simulator/` có test qua (bảng 7.8, cột "gói" = `simulator`; đường dẫn ở cuối mục 7.8; T-ARCH-01 ở `tests/architecture/` cũng tính), bất biến miền qua, hai file Indoor chạy hết episode với fixture cục bộ `all_on` và `sleep_k` trong `tests/simulator/`, hội tụ `physics_step_s` (7.5) đạt, ghi version, changelog, seed. Test của `ai/baselines` (T-POL-01) và `experiments` (T-EXP-01) kiểm ở giai đoạn tích hợp, **không chặn freeze**; không bắt buộc làm simulator và AI song song.

## 9. Ngoài phạm vi và điểm mở rộng

- **Mức B (3D vật lý có che chắn):** tường, sàn, vật cản, nhiều tầng. Cần mô-đun kênh mới, khóa JSON mới (schema 0.5.0) và nguồn cho suy hao tường/sàn. Cắm vào qua `ChannelModel` (R-3.4) và danh sách vật cản của `Room` (R-3.2). Chưa có nguồn: ghi vào `Idea_Bin.md`; vào phạm vi bằng một dòng nhật ký quyết định.
- **Ngoài phạm vi bản này:** KB 2 đến 8, hành lang Bắc–Nam, UL, HARQ, fast fading, MIMO/búp sóng, ngủ nhiều mức, CU/DU/RU và trễ lệnh, công suất dùng chung cấp site, AI/reward, viewer.
- **Giới hạn cần ghi vào bài:** bỏ công suất dùng chung cấp site có thể làm tiết kiệm cao hơn thực tế; control step 1 s ngắn hơn bật/tắt cell ngoài đời; bộ số EARTH và truncated Shannon là LTE, chưa phản ánh NR.

## 10. Quyết định cần chốt

Sơn chấp nhận các mặc định bên dưới ngày 2026-11-22, gồm QĐ-11 đến QĐ-14; QĐ-15 duyệt ngày 2026-11-23; QĐ-16 đến QĐ-18 tạm chốt ngày 2026-11-26 (**chốt tạm**, đều là `project_assumption`; quét độ nhạy sau khi có core). QĐ-19 và QĐ-20 tạm chốt ngày 2026-11-28 (Sơn duyệt).

| # | Việc | Mặc định đề xuất | Nhãn |
|---|---|---|---|
| QĐ-1 | `η_h` (R-4.21): thủ tục tính | Khi nạp cấu hình, rải 10 000 điểm đều trong phòng bằng seed riêng; mỗi điểm gắn cell RSRP cao nhất; nhiễu = Σ cell khác × 0,75 (PRB thiết kế); η theo R-4.20; `η_h` = trung bình điều hòa | `project_assumption`. **Thủ tục sửa ở QĐ-13** |
| QĐ-2 | d3D ngoài khoảng hiệu lực 1–150 m | **Đóng:** trong phòng d3D ≤ 130,015 m nên không xảy ra; core `raise` nếu ngoài khoảng | `3gpp` |
| QĐ-3 | Cách bốc LOS có tương quan không gian | Lưới trường tương quan theo cặp (UE, cell), nội suy tại vị trí UE | `project_assumption` |
| QĐ-4 | Gain ăng-ten cell | 0 dB (omni, một giá trị cố định) | `project_assumption` |
| QĐ-5 | Gắn lại sau drop/chưa kết nối | Thử mỗi physics step, không trễ | `project_assumption` |
| QĐ-6 | Công suất khi cell đang wake | Bằng cell bật ở tx yêu cầu (bảo thủ, bất lợi cho agent) | `project_assumption` |
| QĐ-7 | Mục tiêu hiệu năng | ≤ 30 s cho 600 s mô phỏng | `project_assumption` |
| QĐ-8 | Trần latency (R-4.23) | Áp `min(cap, …)` luôn, không chỉ khi `X_u = 0` | `project_assumption` |
| QĐ-9 | Cell `waking` có "thức" không (R-4.33) | Không: không phục vụ, không chọn, không phát nhiễu; vẫn tiêu điện như bật | `project_assumption` |
| QĐ-10 | Vi phạm CPU/PRB | `≥` ngưỡng (đạt khi dưới ngưỡng, khớp R-6.1); ví dụ (0,75; 20 UE) → 85% đúng bằng ngưỡng nên là vi phạm | `project_assumption` |
| QĐ-11 | Forced handover khi cell ngủ (R-4.48) | Cùng kiểm SINR đích như handover thường; thất bại = drop (b); không đích = drop (c) | `project_assumption` |
| QĐ-12 | Khởi tạo `reset` (R-4.1, R-4.13a) | `tx_dbm = tx_max` ở mọi cell; `u_prev = 0` ở physics step đầu (nhiễu bước 1 hơi lạc quan; ảnh hưởng 1 step trong 15 000) | `project_assumption` |
| QĐ-13 | **Sửa QĐ-1**: thủ tục `η_h` (R-4.57) | Lưới 200 × 50 xác định thay cho 10 000 điểm bốc theo seed (bỏ nhu cầu seed ẩn, `η_h` thành hằng số cố định theo cấu hình); kênh trung vị (LOS nếu P_LOS ≥ 0,5, không SF), `tx_max`, nhiễu `0,75`; `η_h` = 0,651155, `R_design` ≈ 4,80 Mbps | `project_assumption` |
| QĐ-14 | `d_cor` của trường LOS (R-4.53) | 10 m (bằng `d_cor` SF LOS); ⚠️ chưa có nguồn 3GPP cho trạng thái LOS ở Indoor; quét 5 / 10 / 20 m | `project_assumption` |
| QĐ-15 | Channel Contract (R-3.4) | **Option A:** `ChannelModel` thuần hình học, trả `loss_db = PL + SF` (M,N) và cờ `los`; thêm `median_loss_db` tất định cho `design_rate`; `link/` tính RSRP. Lý do: nâng lên mức B (tường, sàn) chỉ thay phần suy hao. Số liệu không đổi. Đổi được trước freeze | `project_assumption` |
| QĐ-16 | Phân công `apply_control` và `tx_dbm` (R-4.34a, R-3.7, R-5.6) | `energy/` sở hữu chuyển mode, `wake_left`, clip, sự kiện `cell_mode`/`clip`; trả `newly_sleeping` cho `connectivity/`; `engine` chỉ kiểm và điều phối; `cell.tx_dbm` cập nhật ở mọi mode, `n_clipped` đếm cả cell ngủ; cell `waking` tiêu điện theo tx hiện tại | `project_assumption` |
| QĐ-17 | Chủ sở hữu log (R-8.3, R-8.5, R-3.10) | `simulator` không ghi file, trả `StepResult.events`; `experiments` ghi JSONL và điền `policy`, `interference` ở header | `project_assumption` |
| QĐ-18 | RNG (R-3.4, R-4.1, R-4.50) | Truyền `Generator` thuần cho kênh (không truyền `Streams`); `spawn` trả `SeedSequence` bọc `Generator(PCG64)`; UE và mức tải mỗi nguồn bốc ở đúng một nơi; thêm T-RNG-02 | `project_assumption` |
| QĐ-19 | Quy ước RLF (R-4.17) | Lớp vật lý đánh giá trên cửa sổ 400/200 ms (10/5 step), phát chỉ thị mỗi 40 ms (`T_SSB = 40 ms`), lọc trung bình số học dB, in-sync ưu tiên; lớp cao N310 = N311 = 1, T310 = 1 s. Thay quy ước "mỗi physics step là một chỉ thị" của 0.5.1. Quét: `T_eval` 200/100 ms (cần physics_step chia hết), trung bình tuyến tính, `rlf_n310`/`rlf_n311` trong tập hợp lệ của TS 38.331 (n310: 1, 2, 3, 4, 6, 8, 10, 20, không có 5; n311: 1, 2, 3, 4, 5, 6, 8, 10) | `project_assumption` (cơ chế `3gpp`) |
| QĐ-20 | `sinr_min_db` | -8 dB (Sơn chọn 2026-11-28). Nguồn: TR 36.839 V11.1.0 Bảng 5.2.1.3.1 tr. 11 (Qout = -8, Qin = -6 dB; LTE HetNet 2 GHz / 10 MHz, wideband CQI đã lọc); khớp `rlf_in_sync_offset_db = 2`. TS 38.133 Bảng 8.1.1-1 chỉ cho BLER 10% / 2%, không có SINR dB. TR 38.854 không có trong thư mục nên không trích. Hệ quả: ngưỡng kết nối RSRP -126,23 -> -128,23 dBm; JSON KB 1, 2, 3 và các file ghi chú đổi ở bước riêng. Quét -8 / -6 / -10 | `project_assumption` (tiền lệ LTE, áp cho NR là giả định) |

**Còn mở ở 0.6.2:**

Việc trước freeze (R-8.12): ngưỡng T-CVG-01, CLI import-linter (T-ARCH-01 ca skip), gắn tag và `uv.lock`. Workspace chưa có `ai/baselines`, `experiments/`, `web/backend/` và `uv.lock`. `ai/baselines` và `experiments/` theo dõi ở giai đoạn tích hợp theo R-8.12, không chặn freeze.

**Điểm lệch tài liệu (đã xử lý):** `common_params.md` mục 1 từng ghi điện bật = `n_trx·(P0 + slope·P_tx)`; Sơn đã sửa ở bản local ngày 2026-11-22 cho khớp `indoor_params_notes.md` (`n_trx·P0 + slope·P_tx`, `P_tx` là tổng cả cell, số 14,398 W). SRS theo R-4.25. Nhờ Sơn đưa bản `common_params.md` đã sửa vào repo `docs/`.
