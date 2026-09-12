# Telecom Core Fidelity Contract

> **Vai trò:** tài liệu này là checklist và contract phát triển cho Telecom
> Core 5G RAN của dự án. Mục tiêu là xây một simulator system-level
> **3GPP-grounded, Viettel-like** đủ tin cậy để làm nền cho nghiên cứu AI; đây
> không phải claim tái tạo source code, cấu hình nội bộ hay vận hành thực tế
> của Viettel.
>
> **Quy tắc quan trọng:** Telecom Core là một platform có thể tiếp tục nâng
> cấp. Tuy nhiên, mỗi thí nghiệm/paper phải pin chính xác core version,
> scenario version, seed và configuration. Không so sánh kết quả AI giữa hai
> phiên bản có transition hoặc KPI khác nhau như thể đó là cùng environment.

---

## 1. Định vị và ranh giới

Simulator mô hình hóa quan hệ system-level sau:

```text
scenario/topology -> UE population, traffic, mobility -> propagation/radio
                 -> association/handover -> scheduling/capacity -> KPI/QoS
                 -> energy -> network transition kế tiếp
```

Telecom Core chỉ sở hữu các thực thể, quy luật chuyển trạng thái, KPI, energy
và timing có ý nghĩa viễn thông. Nó **không** sở hữu PPO, observation dành
riêng cho agent, reward weight, checkpoint hay train/test split.

```text
Telecom Core (domain) -> Simulator API (metrics + control) -> AI experiments
```

Chi tiết ownership hiện có được mô tả tại `Telecom_Core_Boundary.md`. Tài liệu
này bổ sung một chuẩn fidelity và backlog domain, không thay thế contract API
V0 trong `MDP_Formalization.md`.

### Claim được phép dùng

- **3GPP-grounded:** thành phần được chọn từ một tài liệu 3GPP/nguồn công khai
  đã pin số hiệu, release/version, clause và test tương ứng.
- **Viettel-like:** hành vi có evidence quan sát/reverse-engineer từ Challenge
  hoặc dùng assumption được ghi minh bạch để gần hành vi đó.
- **Project assumption:** phần chưa có nguồn công khai hay evidence đủ mạnh;
  phải configurable và không được mô tả là Viettel hoặc 3GPP fact.

Không dùng các cụm “giống hệt Viettel”, “3GPP-compliant” hay “mô phỏng mạng
thực tế” cho toàn hệ thống nếu chưa có validation đủ cho claim đó.

---

## 2. Baseline đang có

| Domain | Hiện trạng có bằng chứng trong code | Fidelity hiện tại |
| --- | --- | --- |
| Scenario | 8 JSON được loader chuẩn hóa; num sites/sectors, frequency, bandwidth, ISD, UE count, KPI threshold, power và traffic parameter được đọc | Nền tảng tốt; mới Indoor Hotspot có test domain rõ |
| Topology | `MobilityModel` sinh vị trí cell bằng grid tổng quát từ số cell và boundary | Approximation; chưa biểu diễn sector orientation, hex/linear/indoor layout thật theo scenario |
| Traffic | Series tái lập được sinh trước episode, có load/demand/UE count/event | Synthetic; chưa có traffic theo service class hoặc trace/calibration |
| Mobility | Vị trí UE, tốc độ và random-walk có seed | Generic; chưa có pedestrian/vehicle/train/highway behavior riêng |
| Propagation/radio | RSRP, shadowing ngẫu nhiên, fading, thermal noise, full-reuse interference và SINR | Simplified; chưa map path-loss/LOS-NLOS/correlation theo 3GPP scenario |
| Resource/capacity | Chia đều bandwidth, Shannon-like capacity, PRB proxy | Chưa có scheduler, CQI/MCS/BLER/HARQ; có capacity factor được thêm để giữ trade-off RL |
| Connection | Chọn strongest received power ở mỗi step | Chưa có serving-cell state, association lifecycle, handover, outage recovery |
| QoS | PRB, CPU proxy, latency proxy, drop/outage risk | KPI hữu ích cho V0 nhưng chưa phải end-to-end QoS model |
| Energy | Base + dynamic power theo load/power, energy/grid/solar log | Aggregate approximation; `OperationMode` là abstraction RL, không phải vendor mode đã xác thực |
| Timing/control | Transition, switching cost, requested/applied action và seed rõ | One-step pending-action delay đã implement trong `p0-delay-v1`; action control vẫn là global abstraction |
| Reproducibility | Config, seed, tests, artifact pipeline đã có | Tốt cho V0; thiếu validation matrix trên 8 scenario |

Kết luận: V0 là **prototype có nền domain tốt**, không phải Telecom Core
high-fidelity đã hoàn thành. Các simplification trên không phải lỗi nếu được
đặt đúng chỗ và nâng cấp có kiểm soát; chúng chỉ không được dùng để overclaim.

---

## 3. Chuẩn nguồn và assumption

Mọi rule mới ảnh hưởng tới transition/KPI phải có entry trong sổ nguồn với tối
thiểu các trường sau:

| Trường | Nội dung bắt buộc |
| --- | --- |
| `component` | Ví dụ `urban_macro_path_loss`, `handover_ttt`, `cell_power_model` |
| `source_kind` | `3gpp`, `challenge_evidence`, `public_measurement`, hoặc `project_assumption` |
| `source` | Tên tài liệu/dataset/trace; với 3GPP ghi số TS/TR |
| `release_version_clause` | Release, version và clause/bảng/công thức đã dùng |
| `scenario_scope` | Scenario và frequency range áp dụng |
| `rationale` | Vì sao chọn rule/parameter này |
| `validation` | Test, invariant hoặc trace đối chiếu |
| `owner_status` | implemented / calibrated / planned / rejected |

Các nhóm chuẩn cần pin trước khi implement high-fidelity radio/RAN:

- `3GPP TR 38.901`: deployment scenario và channel model system-level.
- `3GPP TS 38.300`: kiến trúc/tổng quan NR và NG-RAN.
- `3GPP TS 38.213`, `TS 38.214`, `TS 38.215`: physical-layer control, data
  procedure và measurement liên quan tới abstraction đã chọn.
- `3GPP TS 38.321` và `TS 38.331`: MAC/RRC khi mở rộng scheduling và mobility.

Chỉ chọn **một baseline release/version** cho một mốc simulator. “Chuẩn mới
nhất” không phải là baseline tái lập được vì tiêu chuẩn có thể được cập nhật.

---

## 4. Contract target của Telecom Core

### 4.1 Scenario và topology

Core phải hiểu scenario như một domain profile, không chỉ là tập number trong
JSON. Mỗi profile cần có:

- deployment type, band/frequency, bandwidth, site/cell/sector và antenna;
- layout đúng loại: indoor, hexagonal macro, linear railway/highway, isolated
  rural hoặc dạng khác có căn cứ;
- sector azimuth/beam abstraction và cell coverage boundary khi cần;
- UE distribution phù hợp profile; không dùng random uniform toàn map cho mọi
  scenario;
- `scenario_id` duy nhất và immutable. Hiện `urban_macro_advanced.json` phải
  có id riêng, không dùng chung `urban_macro`.

### 4.2 Traffic và mobility

- Traffic demand phải có temporal correlation, peak behavior và phân biệt rõ
  load aggregate với demand UE/service.
- Mobility phải tách pedestrian indoor, urban vehicle, rural vehicle, train
  và highway vehicle; tốc độ, hướng, boundary và event phải có ý nghĩa domain.
- `active UE` phải có identity bền qua step để phục vụ connection lifecycle.
- Nếu dùng synthetic traffic, cần công bố generator và calibration target;
  không gọi đó là traffic thật của Viettel.

### 4.3 Propagation và radio

- Chọn path-loss, LOS/NLOS, shadow fading và fast fading theo profile/frequency
  đã pin từ nguồn. Shadowing/spatial state cần có correlation theo thời gian
  và không gian ở mức abstraction được chọn.
- Tính received power, interference, noise và SINR theo cùng unit/convention;
  test các monotonic relationship trước khi dùng cho AI.
- Ghi rõ antenna gain, cable/penetration loss, frequency range và bandwidth
  assumption thay vì để hidden default trong code.

### 4.4 Association, handover và connection lifecycle

- Lưu `serving_cell` theo từng UE qua timestep.
- Có association/re-association, radio-link/outage detection, disconnect và
  reconnect rõ ràng.
- Handover cần trigger, measurement window, hysteresis, time-to-trigger,
  execution delay/interruption và outcome; nếu một parameter là assumption thì
  vẫn phải configurable và test được.
- KPI phải phân biệt drop vì radio outage, overload và handover failure.

### 4.5 Resource và QoS

- Thay equal bandwidth sharing bằng scheduler abstraction có tên rõ, ví dụ
  round-robin trước; thêm proportional-fair khi có validation target.
- Mapping SINR -> spectral efficiency/CQI/MCS phải được chọn/pin theo mức
  fidelity; Shannon capacity chỉ là baseline approximation, không phải MCS
  model.
- Nếu claim reliability/throughput thực hơn, bổ sung BLER/HARQ hoặc ghi rõ
  chúng ngoài scope.
- Latency phải có thành phần transmission/queueing hợp lý; CPU usage chỉ được
  dùng khi có model compute/RAN function rõ, nếu không xem là proxy KPI.

### 4.6 Energy và network control

- Energy Core nhận per-cell control có nghĩa domain (ít nhất power ratio hoặc
  Tx power theo cell); controller AI có thể quantize action ở wrapper.
- `Discrete(33)` và `OperationMode` hiện tại được giữ như baseline experiment,
  không được xem là interface Telecom Core lâu dài.
- Tách power amplifier/RF/baseband/idle hoặc dùng mô hình aggregate có nguồn;
  đơn vị phải nhất quán giữa W, Wh và kWh.
- Xác định action timing bằng evidence. Nếu reference có delay một step, core
  phải có pending-action state và test transition tương ứng.

### 4.7 Simulator API và AI boundary

Core trả về domain state và KPI có cấu trúc: per-UE, per-cell, aggregate,
connection event và energy. AI wrapper quyết định observation nào được expose.

Reward không thuộc physics: nó chuyển KPI/constraint thành objective của một
thí nghiệm. Đổi reward weight không được coi là core change; đổi KPI, transition
hoặc action timing là core change và phải version bump.

---

## 5. Priority backlog trước nghiên cứu AI chính thức

### P0 — Contract và tính nhất quán

1. Hoàn thành `Telecom_Core_Source_Registry.md` cho rule/parameter đang có;
   cập nhật entry cùng mọi core change tiếp theo.
2. Sửa unique ID cho `urban_macro_advanced`; test loader/reset/step cho cả 8
   scenario.
3. Tách domain control `CoreControl` khỏi `Discrete(33)` trong kiến trúc;
   wrapper V0 giữ mapping discrete để bảo toàn API experiment.
4. Chốt timing semantics theo evidence reference, implement one-step pending
   action và version core `p0-delay-v1`.
5. Khi core được đóng băng để khởi động lại AI/evaluation, pin version
   scenario/config/dependency cho mọi experiment; manifest/report mới phải lưu
   core version và scenario ID. Artifact trước thời điểm đóng băng chỉ được giữ
   như legacy và không được so sánh với core mới.

### P1 — Các thiếu hụt làm sai động lực học đáng kể

1. Scenario-specific topology và mobility, ưu tiên Highway/High Speed/Rural.
2. Persistent association, handover và disconnect/reconnect lifecycle.
3. Channel model profile-aware theo baseline 3GPP đã chọn, gồm LOS/NLOS.
4. Scheduler/resource model tối thiểu có nghĩa domain và queue/latency model.
5. Energy model có provenance; tách energy physics khỏi `OperationMode` của RL.

### P2 — Nâng fidelity sau khi P1 đã validation

- Spatial consistency đầy đủ hơn, beamforming/antenna pattern, MIMO abstraction.
- CQI/MCS/BLER/HARQ và scheduler nâng cao.
- Service slices/QoS flow, multi-carrier, dual connectivity hoặc network-level
  coordination khi câu hỏi nghiên cứu thật sự cần chúng.

Không đưa P2 vào paper đầu tiên nếu chưa có data/validation target; complexity
không tự động làm simulator đáng tin hơn.

---

## 6. Validation gates

Một component chỉ được nâng claim fidelity khi qua đủ ba lớp:

| Gate | Bằng chứng cần có |
| --- | --- |
| Unit/domain invariant | Ví dụ tăng distance không tăng RSRP; tăng interference không tăng SINR; overload không giảm latency |
| Scenario behavior | Ví dụ highway có mobility/handover pressure khác indoor; rural nhạy coverage hơn dense urban |
| Reference/calibration | So với công thức/bảng chuẩn, trace Challenge hoặc public measurement trong phạm vi có dữ liệu |

Mỗi thay đổi Telecom Core phải thêm:

1. test trước/sau mô tả behavior;
2. config/version và provenance;
3. báo cáo thay đổi KPI/baseline trên scenario bị ảnh hưởng;
4. quyết định rõ có cần retrain toàn bộ AI hay không.

### Điều kiện “research-ready” cho một core release

- 8 scenario load, reset, chạy hết episode và có smoke evaluation không lỗi.
- Mỗi scenario có topology/mobility/traffic behavior phù hợp profile, không chỉ
  khác vài con số JSON.
- KPI and energy đều có unit, source/assumption và domain tests.
- Handover/connection lifecycle và control timing có semantics rõ.
- Reward/evaluation nằm ngoài core và dùng được cùng KPI core.
- Có changelog để biết checkpoint AI thuộc core version nào.

---

## 7. Quy tắc version hóa

- **Patch:** refactor không đổi kết quả với cùng config/seed.
- **Minor:** thêm metric/API hoặc scenario mới nhưng không đổi transition của
  profile đã có.
- **Major:** đổi propagation, topology, association/handover, scheduler,
  energy dynamics, action semantics hoặc timing.

Core major change làm các checkpoint, baseline và kết quả AI cũ thành artifact
của version cũ. Chúng vẫn có giá trị lịch sử, nhưng phải retrain trước khi so
sánh với phiên bản mới.

---

## 8. Quyết định hiện tại

1. Xem V0 là baseline prototype, không phải simulator cuối.
2. Phát triển core theo hướng 3GPP-grounded/Viettel-like, với assumption công
   khai thay cho chi tiết nội bộ không thể biết.
3. Không trộn implementation Telecom Core mới với claim AI; mỗi core release
   cần validation trước khi dùng làm environment của paper.
4. Chỉ bắt đầu kết luận Reactive/Forecast RL trên một core version đã được
   đóng băng cho nghiên cứu đó.
