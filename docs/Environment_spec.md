# Đặc Tả Môi Trường

## 1. Phạm vi

Tài liệu này đặc tả Gymnasium environment V0 hiện tại và tách nó khỏi
observation V1/V2 dự kiến cùng target Telecom Core.

V0 validate reactive RL pipeline trên Indoor Hotspot. Đây chưa phải simulator
cuối hoặc environment multi-scenario đã hoàn thành.

## 2. Ranh giới lớp

- **Telecom Core Viettel-like** sinh network, energy và reward behavior.
- **Nền tảng Python/Gymnasium** cung cấp observation và discrete action
  abstraction.
- **Lớp nghiên cứu AI** huấn luyện policy trên interface đó.

Discrete action và `OperationMode` là abstraction kỹ thuật RL trên power-control
core. Chúng không claim hệ thống viễn thông reference cung cấp native action
interface giống hệt.

## 3. MDP V0 hiện tại

```text
MDP = <S, A, R, gamma>
```

`MDP_Formalization.md` là đặc tả canonical có thể audit cho state đầy đủ,
observation, action, reward và timing. Cụ thể, 11 giá trị Gymnasium expose là
aggregate observation của simulator-level MDP, không phải full Markov state;
do đó interface policy V0 là POMDP. Tài liệu hiện tại giữ vai trò contract API
và tóm tắt implementation.

### Quan sát

V0 cung cấp aggregate observation 11 chiều:

```text
BaseState_t = [
  PRBUsage_t,
  CPUUsage_t,
  RSRP_t,
  SINR_t,
  Latency_t,
  TrafficLoad_t,
  DropCallRisk_t,
  SolarPower_t,
  TimeOfDay_t,
  PreviousPowerLevel_t,
  PreviousOperationMode_t
]
```

Đây là reactive state đã triển khai. State mang tính tổng hợp và chưa chứa
persistent connection lifecycle state theo từng UE.

### Quan sát dự báo dự kiến

```text
V1 State = [BaseState_t, OracleForecastState_t]
V2 State = [BaseState_t, PredictedForecastState_t]
```

Traffic-series object có thể trả future load window, nhưng forecast-enabled
environment và agent V1/V2 chưa được triển khai.

### Hành động

```text
a_t in {0, 1, ..., 32}
ActionIndex = PowerLevelIndex * 3 + OperationModeIndex
PowerLevel in {0.0, 0.1, ..., 1.0}
OperationMode in {Performance, Balanced, Green}
```

Hành động hiện tại là global: cùng một decoded power level được truyền tới mọi
cell. `OperationMode` thay đổi energy-model multiplier và switching cost.

Tham chiếu Viettel Challenge được reverse-engineer dùng continuous power ratio
theo từng cell. Vì vậy global discrete joint action của V0 là abstraction rõ
ràng trên bài toán power-control, không phải claim action semantics giống hệt.

### Phần thưởng

```text
r_t =
  alpha * NormalizedEnergySaving_t
  - beta * CappedQoSViolationPenalty_t
  - gamma * SwitchingPenalty_t
```

Các QoS component đã triển khai gồm latency, drop-call risk, PRB usage và CPU
usage. Raw component violation vẫn được log trong khi tổng QoS penalty được cap
để tránh outage reward cliff không bị chặn.

Energy saving được đo so với vận hành Performance ở công suất tối đa.

## 4. Phép tính viễn thông hiện tại

Radio path hiện tại là approximation vectorized đơn giản hóa để validate core và
RL pipeline:

```text
TxPower_i = MinTxPower + PowerLevel * (MaxTxPower - MinTxPower)

PathLoss_ij =
  32.4 + 17.3 log10(distance_ij) + 20 log10(frequency_GHz) + shadowing

ReceivedPower_ij = 10^(RSRP_ij / 10) * fast_fading_gain
ServingCell_j = argmax_i ReceivedPower_ij
SINR_j = ServingPower_j / (Interference_j + ThermalNoise)
```

Bandwidth được chia đều giữa các UE được chọn cho mỗi serving cell tức thời.
Sau đó simulator suy ra capacity, PRB usage, latency và drop-call risk.
Capacity được scale theo power level với minimum-capacity factor có cấu hình để
giữ trade-off power/QoS trong V0. Đây là approximation phục vụ validation core,
không phải scheduler model.

Các công thức này mô tả implementation hiện tại. Không được dùng để claim
Viettel parity đầy đủ hoặc 3GPP/RAN realism hoàn chỉnh.

## 5. Serving cell và vòng đời kết nối

### Đã triển khai

- Chọn serving cell tức thời theo received power mạnh nhất.
- Đếm UE theo cell được chọn ở mỗi step.
- Drop-call risk từ signal, SINR và serving-cell load condition.

### Chưa triển khai

- Persistent serving-cell state qua nhiều step.
- Attach/association lifecycle rõ ràng.
- Disconnect và reconnect state transition.
- Handover trigger, hysteresis, timing và interruption behavior.

Đây là các target Telecom Core Viettel-like cần được đưa vào và validate theo
từng giai đoạn.

## 6. Trạng thái kịch bản

Indoor Hotspot là scenario V0 có kiểm soát. Các cấu hình JSON khác có thể được
load, nhưng generic traffic/mobility/layout path chưa tạo thành support
scenario-faithful.

Multi-scenario support cần scenario-specific behavior, test, baseline và
evaluation trước khi được claim.

## 7. Trạng thái đánh giá

### Đã triển khai

- Validate Gymnasium interface.
- Random policy và fixed-policy rollout.
- Static baseline và rule-based baseline.
- PPO smoke pipeline.
- M9.2 đã hoàn thành với tuning, training trên năm seed và official PPO
  checkpoint.
- M10 readiness framework cho baseline và sweep toàn bộ fixed action.

### Dự kiến trong V0

- M10 chính thức so sánh Reactive PPO với non-learning baseline.
- Báo cáo V0 evaluation có thể tái lập.

Chưa có bằng chứng hiện tại cho claim PPO vượt baseline hoặc tổng quát hóa qua
nhiều scenario.
