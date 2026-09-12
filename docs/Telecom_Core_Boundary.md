# Ranh Giới Telecom Core

## 1. Mục đích

Tài liệu này xác định ranh giới trách nhiệm giữa:

1. **Lớp 1 - Tái triển khai Telecom Core theo hành vi Viettel-like**.
2. **Lớp 2 - Nền tảng kỹ thuật Python/Gymnasium**.
3. **Lớp 3 - Phần mở rộng nghiên cứu AI**.

Ranh giới này giúp phân biệt hành vi viễn thông cần giữ đúng với reference
Viettel Challenge và các abstraction được thêm vào để huấn luyện, đánh giá AI.

## 2. Nguyên tắc ranh giới

- Telecom Core sở hữu quy luật chuyển trạng thái mạng và ý nghĩa KPI viễn thông.
- Gymnasium sở hữu cách đóng gói trạng thái, hành động và episode cho AI.
- AI sở hữu chính sách ra quyết định, không sở hữu quy luật vật lý hoặc KPI.
- Reward dùng KPI từ Telecom Core nhưng là contract nghiên cứu, không mặc nhiên
  đồng nghĩa với scoring gốc của Viettel Challenge.
- Mọi khác biệt với reference behavior phải được ghi rõ là abstraction,
  approximation hoặc backlog alignment.

## 3. Nội dung thuộc Telecom Core

### Trạng thái và thực thể viễn thông

- Cell, UE và serving cell.
- Traffic demand và tải cell.
- Mobility và vị trí UE.
- Association, disconnect, reconnect và handover.
- Tx power và tác động của power control.
- RSRP, RSRQ, SINR, capacity, PRB, CPU, latency và drop.
- Năng lượng tiêu thụ gắn với vận hành mạng.
- Thứ tự cập nhật và độ trễ tác động giữa các timestep.

### Quy tắc và constraint

- Ngưỡng KPI theo scenario.
- Điều kiện kết nối và mất kết nối.
- Điều kiện chọn serving cell và handover.
- Cách tổng hợp KPI theo UE, cell và toàn mạng.
- Điều kiện episode/scenario bị xem là vi phạm.

## 4. Nội dung không thuộc Telecom Core

### Thuộc nền tảng Python/Gymnasium

- `observation_space`, `action_space`, `reset()` và `step()`.
- Chuẩn hóa observation bằng `VecNormalize`.
- Quản lý seed cho training/evaluation.
- Artifact, checkpoint, manifest và callback ghi metric.
- Discrete joint action dùng để ổn định pipeline RL.

### Thuộc lớp nghiên cứu AI

- PPO và các thuật toán học khác.
- Reactive RL, Oracle Forecast và Learned Forecast.
- Kiến trúc neural network và hyperparameter.
- Cách chọn checkpoint và protocol so sánh policy.

### Thuộc nghiên cứu bền vững tương lai

- Tối ưu carbon, giá điện, renewable và battery.
- Các mục tiêu này chỉ trở thành Telecom Core concern khi đã được mô hình hóa
  thành context vận hành rõ ràng; trước đó chúng là extension nghiên cứu.

## 5. Contract qua ranh giới

### Đầu vào Telecom Core

- Scenario đã được chuẩn hóa.
- `CoreControl` đã được validate; raw action index không đi vào core.
- Seed và trạng thái episode cần thiết.

### Đầu ra Telecom Core

- Trạng thái mạng và năng lượng sau transition.
- KPI chi tiết và KPI tổng hợp.
- Trạng thái kết nối và event viễn thông.
- Thông tin đủ để reward/evaluation tính toán minh bạch.

### Contract hiện tại của V0

`V0GymEnv` nhận một global discrete joint action:

```text
[PowerLevel, OperationMode]
```

Đây là abstraction của Lớp 2. Adapter Gymnasium giải mã index thành
`DecodedAction`, rồi chuyển thành `CoreControl` trước khi gọi
`V0Simulator.step()`. Telecom Core không nhận raw `Discrete(33)` index hoặc
`DecodedAction`; `ActionMapping` chỉ tồn tại ở wrapper/evaluation layer. Core
trả `requested_control` và `applied_control`; wrapper có thể bổ sung trace
`requested_action`/`applied_action` cho artifact experiment. Reference Viettel
Challenge sử dụng continuous power ratio theo từng cell. Vì vậy V0 chưa có
action semantics tương đương hoàn toàn với reference.

## 6. Quyền sở hữu reward và scoring

- Telecom Core cung cấp KPI và constraint có ý nghĩa viễn thông.
- Reward V0 thuộc contract giữa Telecom Core và AI research; nó được thiết kế
  để huấn luyện Reactive PPO.
- Evaluation sử dụng KPI độc lập với reward để phát hiện reward hacking.
- Scoring gốc của Viettel Challenge là reference behavior riêng, không được
  đồng nhất với reward V0 nếu chưa có bằng chứng alignment.

## 7. Trạng thái ranh giới hiện tại

### Đã triển khai

- Traffic, mobility, radio/KPI, energy và simulator loop cho Indoor Hotspot.
- Instantaneous serving-cell selection.
- `CoreControl` domain boundary và one-step pending-action timing.
- Gymnasium wrapper và discrete action abstraction.
- Reward V0, baseline và PPO pipeline.

### Chưa hoàn chỉnh trong Telecom Core (P1, không phải P0 contract)

- Persistent serving-cell state.
- Association/re-association lifecycle.
- Disconnect/reconnect transition.
- Handover trigger, hysteresis, timing và outcome.
- Per-cell power-control alignment với reference.
- Scenario-specific core behavior ngoài Indoor Hotspot.

## 8. Quy tắc thay đổi

Một thay đổi được xem là **Telecom Core change** nếu nó làm thay đổi:

- transition của mạng;
- KPI hoặc constraint;
- serving-cell/connection behavior;
- tác động của power control;
- energy behavior gắn với vận hành cell;
- semantics hoặc timing của scenario.

Telecom Core change phải:

1. Nêu reference hoặc giả định được dùng.
2. Chỉ rõ khác biệt trước và sau thay đổi.
3. Có test hành vi tương ứng.
4. Đánh giá ảnh hưởng tới reward, baseline và kết quả AI cũ.
5. Không âm thầm được trình bày như RAN realism nếu mục tiêu thực tế là sửa
   alignment với Viettel-like core.

## 9. Quy tắc claim

Chỉ được claim một behavior thuộc Viettel-like Telecom Core khi:

- behavior đã được triển khai;
- có bằng chứng trace về reference;
- có test hoặc evaluation xác nhận;
- limitation còn lại được ghi rõ.

Việc có class, field, config hoặc metric cùng tên không đủ để claim behavior đã
hoàn chỉnh.
