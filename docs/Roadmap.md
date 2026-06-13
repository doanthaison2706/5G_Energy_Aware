# Lộ Trình Dự Án

## Quy tắc lộ trình

- Ưu tiên alignment và validate Telecom Core Viettel-like.
- Tách milestone nền tảng kỹ thuật khỏi kết quả nghiên cứu AI.
- Xem Indoor Hotspot là scenario kiểm soát đầu tiên, không phải phạm vi cuối.
- Không claim multi-scenario trước khi có behavior, test và evaluation.
- Trì hoãn RAN realism rộng tới khi V2/V3 ổn định, trừ khi cần sửa một mismatch
  Viettel-like core.

## V0: Validate Reactive Core và pipeline

**Mục tiêu:** validate Viettel-like core path đầu tiên, reward, Gymnasium API,
static baseline, Reactive PPO pipeline và phương pháp evaluation trên Indoor
Hotspot.

### Đã triển khai

- Core simulator module và control loop.
- Gymnasium environment Indoor Hotspot.
- Discrete joint power/mode action abstraction.
- Static baseline và rule-based baseline.
- PPO pipeline nhỏ M9.1.
- M9.2 runner và một calibration run.

### Đang thực hiện

- Tuning M9.2 và independent multi-seed training.
- Telecom Core alignment và audit tài liệu.

### Dự kiến trong V0

- M10 so sánh với static policy và rule-based policy.
- Báo cáo V0 evaluation có thể tái lập.
- Validate scenario bổ sung trước mọi claim multi-scenario.
- Bổ sung theo giai đoạn serving cell, association, disconnect/reconnect và
  handover Viettel-like còn thiếu.

**Cổng hoàn thành V0:** V0 chỉ hoàn thành sau khi đạt tiêu chí M9.2, hoàn thành
M10 evaluation và có tài liệu bằng chứng. Calibration run thành công không đồng
nghĩa V0 hoàn thành.

## V1: Predictive RL với Oracle Forecast

**Mục tiêu:** cô lập việc thông tin traffic ngắn hạn hoàn hảo có cải thiện quyết
định trên cùng core và evaluation protocol đã validate hay không.

Công việc dự kiến:

- Oracle Forecast observation.
- Huấn luyện predictive policy.
- So sánh có kiểm soát với Reactive RL V0.

## V2: Predictive RL với Learned Forecast

**Mục tiêu:** thay Oracle Forecast bằng prediction được học và định lượng ảnh
hưởng của forecast error.

Công việc dự kiến:

- Forecast dataset và split tránh data leakage.
- Learned forecasting model.
- Phân tích forecast error và policy robustness.
- Evaluation có thể so sánh với V0 và V1.

V0-V2 ưu tiên làm lớp nghiên cứu AI ổn định trên Telecom Core đáng tin cậy.

## V3: AI so với policy vận hành viễn thông truyền thống

**Mục tiêu:** đánh giá Reactive RL, Oracle Forecast RL và Learned Forecast RL
so với policy vận hành viễn thông truyền thống.

Đây là giai đoạn phù hợp để đưa ra claim rộng hơn về giá trị policy, nhưng chỉ
dùng các scenario và telecom behavior đã validate.

## V4: Vận hành mạng bền vững dựa trên AI

**Mục tiêu:** mở rộng policy objective sang renewable usage, carbon, electricity
cost và quyết định bền vững dài hạn trong khi giữ QoS.

## RAN realism sau V2/V3

Sau khi lớp AI và policy benchmark ổn định, Telecom Core có thể được nâng cấp
dần về RAN realism rộng hơn. Các nâng cấp phải giữ traceability với baseline
Viettel-like core và ghi rõ assumption thay đổi.
