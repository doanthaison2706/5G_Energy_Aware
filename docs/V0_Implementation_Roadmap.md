# Lộ Trình Triển Khai V0

## Mục tiêu

V0 validate Viettel-like Telecom Core path đầu tiên và pipeline kỹ thuật
Python/Gymnasium/PPO trên Indoor Hotspot.

V0 không phải simulator cuối. V0 không gồm Oracle Forecast, Learned Forecast,
multi-scenario evaluation đã hoàn chỉnh hoặc RAN realism rộng.

## Chú giải trạng thái

- **Đã triển khai:** có code và test/artifact.
- **Đang thực hiện:** implementation hoặc bằng chứng bắt buộc chưa hoàn chỉnh.
- **Dự kiến trong V0:** bắt buộc trước khi gọi V0 hoàn thành.
- **Nghiên cứu tương lai:** thuộc giai đoạn sau V0.

## Trạng thái cột mốc

| Milestone | Phạm vi | Trạng thái |
|---|---|---|
| M0 | Nền tảng repository | Đã triển khai |
| M1 | Cấu hình và loader Indoor Hotspot | Đã triển khai |
| M2 | Traffic, mobility, radio, energy và action module | Đã triển khai cho V0 path có kiểm soát |
| M3 | Validate simulator smoke tích hợp | Đã triển khai |
| M4 | Reward function | Đã triển khai, vẫn cần evaluation |
| M5 | Simulator control loop | Đã triển khai |
| M6 | Gymnasium environment | Đã triển khai |
| M7 | Validate environment | Đã triển khai |
| M8 | Static baseline và rule-based baseline | Đã triển khai |
| M9.1 | Validate PPO pipeline nhỏ | Đã triển khai |
| M9.2 | Chất lượng và độ ổn định full PPO training | Đã hoàn thành |
| M10 | Reactive PPO so với baseline | Đang thực hiện: readiness framework đã triển khai |

## Khả năng V0 đã triển khai

- Scenario kiểm soát Indoor Hotspot.
- Traffic sinh trước và mobility trong boundary.
- Radio/KPI path vectorized đơn giản hóa.
- Chọn serving cell tức thời.
- Energy model và constrained reward.
- Global joint power/mode action `Discrete(33)`.
- Gymnasium environment và validation test.
- Static/rule-based baseline runner.
- PPO smoke runner và full-training runner.
- M9.2 hoàn thành: tuning, full training trên năm seed và official checkpoint đã
  được audit.
- M10 readiness framework đánh giá baseline, toàn bộ fixed action và các điều
  kiện tối thiểu của Telecom Core trước khi so sánh PPO chính thức.

## Đang thực hiện

### M9.2 đã hoàn thành

Tuning `tuning_rollout_1024` và năm final seed độc lập đã tạo checkpoint trên
core immediate-action cũ. Toàn bộ artifact đã được chuyển vào
`artifacts/legacy_pre_p0/`; chúng chỉ giữ vai trò historical trace, không phải
checkpoint chấp nhận cho M10 trên Telecom Core hiện tại. Xem
`M9_Completion_Summary.md` để có evidence, checksum và giới hạn runtime.

### Đồng bộ Telecom Core

P0 contract đã hoàn tất: source/assumption registry, unique scenario IDs,
`CoreControl` boundary, one-step pending-action timing và version/scenario
metadata cho artifact đã được kiểm tra bằng test. Các mục còn lại dưới đây là
backlog P1 của domain connection lifecycle, không phải blocker của P0 API.

Serving-cell calculation hiện tại chưa phải connection lifecycle hoàn chỉnh.
Persistent association, disconnect/reconnect và handover vẫn là target
Viettel-like core theo giai đoạn.

## Dự kiến trong V0

### Đánh giá M10

Đánh giá Reactive PPO với policy Performance, Balanced, Green và rule-based
theo protocol có thể tái lập.

Readiness framework hiện đã triển khai và xác nhận trên Indoor Hotspot:

- Power level tạo trade-off có thể quan sát giữa energy và QoS.
- Rule-based policy có thể tốt hơn fixed action tốt nhất trên seed kiểm tra.
- Toàn bộ 33 fixed action có thể được sweep và xuất báo cáo JSON/CSV.
- `OperationMode` hiện còn dominance trong energy model và được báo cáo như một
  giới hạn, không được che giấu.

Framework này chưa load hoặc đánh giá checkpoint Reactive PPO, do đó không phải
M10 chính thức và không chứng minh PPO vượt baseline.

Output bắt buộc:

- Metric energy và QoS.
- Phân tích switching và action distribution.
- Bằng chứng từ independent seed.
- Phân tích PPO thật sự phản ứng theo state hay gần-static.
- Giới hạn gắn rõ với Indoor Hotspot.

### Validate khả năng kịch bản

Các cấu hình scenario bổ sung có thể được phát triển và test trong V0, nhưng
không được claim multi-scenario trước khi có scenario-specific behavior, test,
baseline và evaluation.

## Cổng hoàn thành V0

V0 chỉ hoàn thành khi:

1. Đạt acceptance criteria M9.2, gồm tuning và independent multi-seed evidence.
2. M10 baseline comparison hoàn thành và có tài liệu.
3. Core limitation và Viettel-like alignment gap được ghi rõ.
4. Mọi scenario capability được claim có scenario-specific validation evidence.

Trạng thái hiện tại: **V0 chưa hoàn thành**.

Lưu ý cách đếm: roadmap được đánh số từ M0 đến M10, vì vậy có 11 milestone được
đánh số. M9 được tách thành M9.1 và M9.2 để phân biệt smoke pipeline với bằng
chứng chất lượng huấn luyện.

## Nghiên cứu tương lai

- V1: Oracle Forecast.
- V2: Learned Forecast.
- V3: AI so với policy vận hành viễn thông truyền thống.
- V4: Vận hành mạng bền vững dựa trên AI.
- RAN realism rộng hơn sau khi V2/V3 ổn định.
