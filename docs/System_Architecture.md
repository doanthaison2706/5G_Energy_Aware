# Kiến Trúc Hệ Thống

## Nguyên tắc kiến trúc

Hệ thống được tổ chức thành ba lớp để tách claim về Telecom Core alignment,
hạ tầng kỹ thuật và nghiên cứu AI.

```text
Lớp 3: Phần mở rộng nghiên cứu AI
  Reactive RL -> Oracle Forecast -> Learned Forecast -> Policy Benchmark
                              |
Lớp 2: Nền tảng kỹ thuật Python/Gymnasium
  Gymnasium API -> action abstraction -> training -> logging -> evaluation
                              |
Lớp 1: Tái triển khai Telecom Core Viettel-like
  scenario -> traffic/mobility -> radio/connection behavior -> energy/reward
```

## Lớp 1: Tái triển khai Telecom Core Viettel-like

Telecom Core là bản tái triển khai behavior theo từng giai đoạn, học từ quá
trình reverse-engineer Viettel Energy Saving Challenge. Khi chưa tái dựng được
behavior chính xác, implementation phải được ghi là approximation thay vì được
trình bày như telecom truth mới.

### Đã triển khai trong V0

- Cấu hình scenario Indoor Hotspot.
- Traffic theo episode được sinh trước.
- Indoor random-walk UE mobility.
- Phép tính đơn giản hóa cho RSRP, SINR, capacity, PRB usage, latency và
  drop-call risk.
- Chọn serving cell tức thời theo received power mạnh nhất.
- Tính energy và reward ở mức tổng hợp.
- Simulator transition loop.

### Mục tiêu Telecom Core Viettel-like

- Persistent serving-cell state.
- Quy tắc association và re-association.
- Transition disconnect và reconnect rõ ràng.
- Điều kiện handover, hysteresis và ảnh hưởng transition.
- Scenario-specific behavior được validate ngoài Indoor Hotspot.

Các target này chưa hoàn chỉnh chỉ vì radio model hiện trả về mảng
`serving_cell` ở mỗi step.

Ranh giới trách nhiệm chi tiết giữa Telecom Core, Gymnasium và AI được định
nghĩa tại `Telecom_Core_Boundary.md`.

## Lớp 2: Nền tảng kỹ thuật Python/Gymnasium

Lớp này giúp Telecom Core có thể dùng cho nghiên cứu AI có thể tái lập.

### Đã triển khai trong V0

- Contract Gymnasium `reset()` và `step()`.
- Reactive observation 11 chiều.
- Mapping joint action `Discrete(33)`.
- Static baseline và rule-based baseline runner.
- PPO smoke runner và full-training runner.
- Quản lý seed, metric, checkpoint và test.

### Abstraction action

Mỗi action được giải mã thành:

```text
[PowerLevel, OperationMode]
```

`PowerLevel` điều khiển power-control model. `OperationMode` là abstraction phục
vụ RL, thay đổi multiplier của energy policy và switching behavior. Joint
discrete encoding là lựa chọn kỹ thuật để ổn định huấn luyện RL, không phải
claim power control viễn thông vốn chỉ có dạng rời rạc hoặc mode-based.

## Lớp 3: Phần mở rộng nghiên cứu AI

### V0: Reactive RL

Chỉ dùng trạng thái hiện tại và action trước đó. Công việc hiện tại validate
scenario đầu tiên, reward, Gymnasium contract, PPO pipeline và V0 evaluation.

### V1: Oracle Forecast

Thêm traffic tương lai từ episode series được sinh trước để cô lập giá trị của
thông tin dự báo. Cấu trúc traffic hiện có thể trả future window, nhưng
environment/agent Oracle Forecast chưa được triển khai.

### V2: Learned Forecast

Thay thông tin tương lai hoàn hảo bằng prediction được học và đo ảnh hưởng của
forecast error.

### V3 và V4

V3 so sánh AI policy với policy vận hành viễn thông truyền thống. V4 mở rộng
nghiên cứu sang vận hành mạng bền vững dựa trên AI.

## Khả năng kịch bản

Indoor Hotspot là scenario V0 duy nhất đã được validate. Loader có thể đọc các
cấu hình scenario khác và implementation hiện có generic fallback, nhưng việc
có cấu hình không đồng nghĩa behavior đã được hỗ trợ, scenario-faithful hoặc
được benchmark.

Multi-scenario vẫn là khả năng dự kiến cho tới khi mỗi scenario có telecom
behavior, test, baseline và evaluation evidence phù hợp.

## Yêu cầu tái lập

- Version hóa scenario, reward, action mapping, seed và dependency.
- Phân biệt smoke run, calibration run, tuning, multi-seed result và final
  evaluation.
- Ghép PPO checkpoint đúng với trạng thái `VecNormalize`.
- Không suy diễn kết luận nghiên cứu rộng từ một scenario hoặc một training seed.
