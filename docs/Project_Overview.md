# Tổng Quan Dự Án

## Định vị dự án

**5G Energy Aware** là bản tái triển khai theo từng giai đoạn bằng
Python/Gymnasium của các hành vi lõi được reverse-engineer từ Viettel Energy
Saving Challenge, sau đó được mở rộng bằng một lớp nghiên cứu AI độc lập cho
bài toán vận hành mạng tiết kiệm năng lượng.

Dự án:

- Không phải toy simulator được tự nghĩ từ đầu mà không có reference behavior.
- Không phải wrapper trực tiếp của simulator Viettel.
- Chưa phải simulator RAN hoàn chỉnh hoặc đạt cấp độ thương mại.
- Là nền tảng nghiên cứu ưu tiên tái hiện và validate Telecom Core Viettel-like
  trước khi nghiên cứu các policy AI trên core đó.

`Viettel-like` nghĩa là alignment về hành vi với challenge core được
reverse-engineer trong phạm vi bằng chứng hiện có. Thuật ngữ này không claim
tương đương source code, được vendor chứng nhận hoặc tái hiện đầy đủ mọi hành vi.

Ranh giới chính thức giữa Telecom Core, nền tảng Gymnasium và nghiên cứu AI được
định nghĩa trong `Telecom_Core_Boundary.md`.

## Mô hình ba lớp

### Lớp 1: Tái triển khai Telecom Core Viettel-like

Lớp này sở hữu scenario state, traffic, mobility, radio/network KPI, energy,
telecom behavior liên quan tới reward và simulator transition loop.

Ưu tiên hiện tại là alignment core này với Viettel-like behavior trước khi thêm
RAN realism rộng hơn. Serving cell, persistent association,
disconnect/reconnect và handover là các target behavior được bổ sung theo từng
giai đoạn. Một số phép tính nền đã có, nhưng lifecycle hoàn chỉnh chưa được
triển khai.

### Lớp 2: Nền tảng kỹ thuật Python/Gymnasium

Lớp này đóng gói Telecom Core thành môi trường nghiên cứu có thể tái lập:

- Implementation bằng Python và NumPy.
- Gymnasium API.
- Discrete joint action phục vụ RL.
- Static policy và pipeline huấn luyện PPO.
- Test, log, checkpoint, seed và experiment artifact.

Discrete action và `OperationMode` là abstraction hướng tới RL. Chúng mã hóa
quyết định trên power-control core, không thay thế hoặc phủ nhận power-control
behavior bên dưới.

### Lớp 3: Phần mở rộng nghiên cứu AI

Đây là đóng góp nghiên cứu độc lập của dự án:

- Reactive RL.
- Oracle Forecast RL.
- Learned Forecast RL.
- So sánh với policy vận hành viễn thông truyền thống.
- Nghiên cứu vận hành mạng bền vững trong tương lai.

## Giai đoạn hiện tại: Validate core và pipeline V0

V0 không phải simulator cuối cùng. Đây là giai đoạn kiểm soát đầu tiên dùng
**Indoor Hotspot** để validate simulator core, reward, Gymnasium contract,
static baseline và PPO pipeline trước khi mở rộng scenario và evaluation.

### Đã triển khai

- Cấu hình Indoor Hotspot và scenario loader có chuẩn hóa.
- Traffic theo episode được sinh trước và indoor random-walk mobility.
- Các phép tính radio/KPI vectorized ở mức đơn giản hóa.
- Chọn serving cell tức thời theo received power mạnh nhất.
- Energy model, reward, simulator control loop và Gymnasium environment.
- Mapping 33 action rời rạc: 11 power level x 3 operation mode.
- Static baseline policy.
- Pipeline PPO nhỏ M9.1.
- Full-training runner M9.2 và một calibration run đã hoàn thành.

### Đang thực hiện

- Tuning M9.2 và huấn luyện PPO độc lập trên nhiều seed.
- Review hành vi calibration, gồm rủi ro policy gần-static.
- Alignment Telecom Core V0 với Viettel-like behavior.

### Dự kiến trong V0

- Hoàn thành M9.2 theo acceptance criteria đã công bố.
- M10 đánh giá với static baseline và rule-based baseline.
- Báo cáo đánh giá V0 có thể tái lập và nêu rõ giới hạn.
- Validate scenario bổ sung trước khi claim multi-scenario.
- Bổ sung theo giai đoạn serving cell và connection lifecycle Viettel-like.

### Nghiên cứu tương lai

- V1: Oracle Forecast.
- V2: Learned Forecast.
- V3: AI policy so với policy vận hành viễn thông truyền thống.
- V4: Vận hành mạng bền vững dựa trên AI.
- Nâng cấp RAN realism rộng hơn sau khi V2/V3 ổn định.

## Câu hỏi nghiên cứu

AI sử dụng trạng thái hiện tại và thông tin dự báo có thể vận hành Telecom Core
tiết kiệm năng lượng Viettel-like hiệu quả hơn policy phản ứng và policy viễn
thông truyền thống trong khi vẫn giữ constraint QoS hay không?

Câu hỏi này được trả lời theo từng giai đoạn. V0 chỉ thiết lập reactive baseline
và validate nền tảng cho các so sánh sau.

## Giới hạn phạm vi

Repository hiện tại không được mô tả là đã hoàn thành:

- Multi-scenario validation hoặc benchmark.
- Full Viettel behavior parity.
- Persistent association, disconnect/reconnect hoặc handover.
- V0 evaluation cuối hoặc bằng chứng PPO vượt static baseline.
- Oracle Forecast hoặc Learned Forecast agent.
- Kết luận AI vượt policy viễn thông truyền thống.
- RAN realism cấp thương mại, Open RAN integration hoặc deployment readiness.

## Tiêu chí thành công theo lớp

### Telecom Core

- Core transition và KPI truy vết được tới Viettel-like reference behavior
  hoặc được ghi rõ là approximation.
- Connection và mobility behavior còn thiếu được triển khai, test theo giai đoạn.

### Nền tảng kỹ thuật

- Gymnasium environment, reward, training, artifact và evaluation có thể tái lập.
- Claim phân biệt rõ smoke validation, calibration và research evaluation.

### Nghiên cứu AI

- Reactive, Oracle Forecast và Learned Forecast policy được đánh giá trong điều
  kiện có thể so sánh.
- Giai đoạn sau so sánh AI với policy viễn thông truyền thống và báo cáo giới
  hạn trên các scenario đã validate.
