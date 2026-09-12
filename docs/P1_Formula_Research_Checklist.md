# Checklist Nghiên Cứu Formula — Telecom Core P1 đến P2

> **Mục tiêu:** xác định chính xác các formula, rule và assumption cần nghiên
> cứu trước khi nâng Telecom Core sau P0. Tài liệu này là research checklist,
> không biến một formula thành behavior đã implement hay claim Viettel/3GPP
> parity.

## Trạng thái nền P0

Core release hiện tại là `p0-delay-v1`.

- Action request tại timestep `t` được đưa vào pending buffer.
- KPI, energy và reward tại `t` dùng action đã pending từ `t-1`.
- Request đầu episode cũng không tác động ngay: reset dùng Performance, power
  ratio 1.0 làm control khởi tạo.
- `info` ghi cả `requested_action` và `applied_action`.
- `V0GymEnv` decode `Discrete(33)` thành `DecodedAction`, rồi chuyển thành
  `CoreControl` trước khi gọi `V0Simulator.step()`; raw action index và
  `DecodedAction` đều bị từ chối ở core `step()`. `V0Simulator` không sở hữu
  mapping, initial action index hay policy rollout.

P0 sửa timing semantics nhưng chưa hoàn thiện energy physics, connection
lifecycle, channel profile, scheduler hay queueing. Checkpoint PPO train trên
core immediate-action trước P0 chỉ là artifact legacy; không dùng để đánh giá
core này.

## Quy tắc cho mọi formula mới

Mỗi formula/rule được đưa vào core phải có một entry trong
`Telecom_Core_Source_Registry.md` với:

1. Tên component và core version áp dụng.
2. Nguồn: `3gpp`, `challenge_evidence`, `public_measurement`, hoặc
   `project_assumption`.
3. Tài liệu, release/version, clause/table/equation cụ thể nếu có.
4. Scenario, dải tần, đơn vị, input, output và domain hợp lệ.
5. Rationale: vì sao formula phù hợp với mức abstraction đang chọn.
6. Unit test/domain invariant, scenario behavior và nếu có reference/calibration
   evidence.

Không thay formula lite bằng formula phức tạp hơn chỉ vì nó trông realistic.
Formula mới phải tương thích unit, timing, state transition và có target
validation cụ thể.

## P1.5 — Energy model có provenance, tách khỏi `OperationMode`

### Formula/rule cần nghiên cứu

- Công suất cell theo thành phần: power amplifier, RF/transceiver, baseband,
  cooling/overhead nếu scope có bao gồm.
- Quan hệ giữa transmit power/power ratio, traffic load và power consumption.
- Idle/sleep/active state nếu cần mô hình hóa; state transition và wake-up cost.
- Năng lượng theo timestep:

  \[
  E_{\mathrm{kWh}} = P_{\mathrm{W}}\,\Delta t_{\mathrm{s}} / 3{,}600{,}000.
  \]

- Solar utilization, grid power, electricity cost và carbon accounting nếu các
  metric này còn thuộc objective.
- Reconfiguration/switching energy hoặc delay, nếu reference chứng minh có.

### Input/output phải chốt

| Input | Output |
| --- | --- |
| Per-cell Tx power hoặc power ratio, load, cell state, timestep | Per-cell/aggregate W, Wh/kWh, grid W, switching energy, component breakdown |

### Nguồn nên tìm

- 3GPP/ETSI hoặc paper energy model system-level có nêu phạm vi model.
- Measurement/public dataset nếu cần calibration.
- Evidence Challenge chỉ dùng cho behavior quan sát được, không suy diễn thành
  vendor energy physics nếu không có bằng chứng.

### Validation tối thiểu

- W, Wh, kWh conversion đúng ở nhiều `time_step_s`.
- Khi Tx power/load tăng, consumption không giảm nếu cùng cell state.
- Tổng aggregate bằng tổng per-cell; grid power không âm.
- `OperationMode` của RL wrapper không còn là input native của Energy Core.

## P1.2 — Association, handover, disconnect và reconnect

### Formula/rule cần nghiên cứu

- Association: metric chọn serving cell và ngưỡng attach/reselection.
- A3 handover event, theo dạng tổng quát:

  \[
  M_{target}(t) - M_{serving}(t) > H
  \quad \text{trong ít nhất } T_{TTT}.
  \]

  Cần pin rõ metric là RSRP/RSRQ/SINR, hysteresis `H`, measurement window,
  sampling period và xử lý khi điều kiện bị gián đoạn.
- Handover execution delay/interruption, completion/failure condition.
- Radio-link failure/outage: threshold, timer và phân biệt radio outage,
  overload, handover failure.
- Disconnect/reconnect: trigger, timer, target selection và state machine.
- Success probability chỉ dùng nếu có nguồn/calibration; nếu không nên dùng
  deterministic rule có nêu assumption trước.

### State machine cần định nghĩa

```text
detached -> attaching -> active -> handover_pending -> handover_interrupting
       -> active | failed/outage -> disconnected -> reconnecting -> active
```

Mỗi transition phải nêu guard condition, timer, KPI effect và control timing.

### Validation tối thiểu

- Serving cell bền qua step khi không có event.
- Hysteresis/TTT tăng không làm handover dễ hơn.
- Handover có interruption đúng số step đã cấu hình.
- Một UE đi qua coverage boundary có attach/drop/reconnect deterministically với
  seed và trace test cố định.

## P1.1 — Scenario-specific topology và mobility

### Formula/rule cần nghiên cứu

Đây không hoàn toàn là một formula đơn lẻ; cần **profile/domain design** cho
từng scenario.

- Topology/geometry: indoor grid, UMa hexagonal/sectorized, highway/railway
  linear, rural isolated-site; cell position, sector azimuth, coverage boundary.
- UE spatial distribution: uniform, hotspot, corridor, indoor/outdoor mix.
- Mobility kinematics: speed distribution, heading, acceleration, turn/boundary
  rules và temporal correlation.
- Event process: arrival/departure, crowd/traffic event, handover pressure.

Ví dụ kinematic baseline nếu phù hợp scope:

\[
\mathbf{x}_{t+1}=\mathbf{x}_t+\mathbf{v}_t\Delta t,
\]

nhưng velocity/heading process phải khác giữa pedestrian indoor, urban vehicle,
rural vehicle, highway vehicle và train; không reuse random walk chung cho tất
cả profile.

### Ưu tiên scope

1. Highway.
2. High Speed.
3. Rural.
4. Sau khi ba profile trên có behavior/test/evaluation riêng, mới mở rộng năm
   scenario còn lại.

### Validation tối thiểu

- UE identity ổn định xuyên timestep.
- Speed/trajectory không vượt physical bounds của scenario.
- Highway/High Speed tạo handover pressure khác Indoor Hotspot.
- Rural nhạy coverage hơn dense deployment trên cùng traffic stress.

## P1.3 — Channel model profile-aware LOS/NLOS

### Formula/rule cần nghiên cứu

- Chọn **một** 3GPP baseline release/version trước khi code, thường bắt đầu từ
  TR 38.901 cho channel/deployment profile.
- LOS probability theo scenario và distance.
- Path loss LOS/NLOS theo profile, frequency, antenna heights và distance.
- Link budget: Tx power, antenna gain, cable/penetration loss, received power.
- Noise floor/noise figure, interference aggregation và SINR convention.
- Shadow fading standard deviation và spatial/temporal correlation.
- Fast fading abstraction: giữ đơn giản nếu chưa có calibration target, nhưng
  phải nêu rõ rule/seed/correlation.

Quan hệ invariant cần giữ:

\[
\mathrm{SINR}=\frac{P_{signal}}{P_{interference}+P_{noise}}.
\]

Đây là structure chung, không thay thế equation path-loss/profile cụ thể đã
pin từ nguồn.

### Validation tối thiểu

- Distance tăng không làm RSRP tăng trong cùng điều kiện channel.
- Interference/noise tăng không làm SINR tăng.
- LOS và NLOS tạo distribution/path loss khác theo profile đã chọn.
- Unit dBm, dB, W và linear SINR không bị trộn lẫn.

## P1.4 — Scheduler, resource và queue/latency

### Formula/rule cần nghiên cứu

- Scheduler baseline: round-robin có thể là rule thuật toán, không cần formula
  phức tạp; phải định nghĩa RB/time-share và fairness rõ.
- Nếu dùng proportional-fair, pin average-rate update và priority, dạng ví dụ:

  \[
  priority_i(t)=\frac{r_i(t)}{\bar r_i(t)}.
  \]

- Mapping SINR → spectral efficiency/CQI/MCS. Shannon chỉ được giữ như baseline
  approximation được ghi rõ, không gọi là MCS model.
- Service rate theo UE/cell và allocation thực tế.
- Queue transition:

  \[
  q_i(t+1)=\max(0, q_i(t)+a_i(t)-s_i(t)).
  \]

- Latency decomposition: transmission, queueing và processing component; policy
  drop khi buffer/time budget vượt threshold.
- Nếu dùng Little's law hoặc approximation queueing, nêu rõ điều kiện áp dụng;
  không suy ra latency tuyệt đối nếu arrival/service model không hỗ trợ.

### Validation tối thiểu

- Offered load tăng không làm queue/latency giảm trong điều kiện còn lại cố định.
- Capacity/allocation tăng không làm service rate giảm.
- Tổng allocated resource không vượt resource cell.
- Queue không âm, và accounting arrival/service bảo toàn theo rule đã chọn.

## P2 — Chỉ nghiên cứu sau khi P1 có validation

| Component | Formula/rule cần có |
| --- | --- |
| CQI/MCS/BLER/HARQ | SINR-to-CQI/MCS mapping, BLER curve, retransmission/combining timing |
| MIMO/beamforming | Antenna pattern, beam gain, layer/rank abstraction, interference coupling |
| Spatial consistency | Correlation model cho shadow/fading/LOS state theo không gian-thời gian |
| QoS flows/slices | Per-flow arrival, scheduler weight, delay/reliability constraint |
| Multi-carrier/dual connectivity | Carrier aggregation, association/split-bearer và cross-carrier resource rules |

Không đưa P2 vào claim/paper đầu tiên nếu chưa có source và validation target;
độ phức tạp không tự tạo ra fidelity.

## Thứ tự research và implementation đề xuất

1. **P1.5 Energy:** công thức nhỏ hơn, ảnh hưởng trực tiếp objective và đang có
   `OperationMode` lẫn với core.
2. **P1.2 Lifecycle:** A3/TTT, outage, disconnect/reconnect; cần cho động lực
   học mobility có nghĩa.
3. **P1.3 Channel:** chọn/pin profile và link budget trước khi calibrate rộng.
4. **P1.4 Queue/scheduler:** biến QoS proxy thành resource/latency model rõ.
5. **P1.1 Ba scenario ưu tiên:** Highway, High Speed, Rural; dùng lifecycle và
   channel đã có để tạo behavior scenario-specific.
6. Freeze một core release, rerun baseline/readiness, rồi mới retrain M9.2 và
   đánh giá M10.

## Mẫu gửi formula để tích hợp

Khi có một formula mới, gửi theo mẫu sau để có thể chuyển trực tiếp thành
config, registry và test:

```text
Component:
Scenario/profile áp dụng:
Source (URL/paper/3GPP document):
Release/version + clause/table/equation:
Inputs + đơn vị:
Output + đơn vị:
Formula/rule:
Parameter mặc định và domain hợp lệ:
Timing: dùng state/action nào tại timestep t?
Assumption còn lại:
Validation target/invariant:
```

Nếu source Viettel lite chỉ chỉ ra behavior mà không công bố formula, ghi nó là
`challenge_evidence`; chọn formula thay thế từ nguồn công khai hoặc project
assumption, không gắn nhãn formula đó là vendor fact.
