# Nghiên Cứu Tương Lai

## Ranh giới phạm vi

Tài liệu này ghi nhận công việc sau giai đoạn validate V0 hiện tại. Nội dung ở
đây không mô tả capability đã triển khai.

## V1: Oracle Forecast

Dùng thông tin traffic ngắn hạn hoàn hảo để cô lập giá trị của forecast-aware
control trên cùng Telecom Core, reward và evaluation protocol như V0.

## V2: Learned Forecast

Thay Oracle Forecast bằng learned forecast, định lượng prediction error và đo
ảnh hưởng của sai số tới chất lượng, độ bền vững của policy.

## V3: AI so với policy vận hành viễn thông truyền thống

### Câu hỏi nghiên cứu

AI-based control có thể vượt policy vận hành viễn thông truyền thống trong bài
toán energy-aware operation trên các scenario Viettel-like đã validate không?

### Policy ứng viên

- Static policy Performance, Balanced và Green.
- Rule-based telecom operation policy.
- Reactive RL.
- Oracle Forecast RL.
- Learned Forecast RL.

### Yêu cầu đánh giá

- Telecom behavior riêng theo scenario đã được validate.
- Independent training seed và fixed evaluation seed.
- Metric energy, QoS, stability, switching và fairness.
- Phân tích rõ hành vi policy gần-static.

Multi-scenario benchmark chỉ thuộc giai đoạn này sau khi multi-scenario core đã
được triển khai và validate.

## V4: Vận hành mạng bền vững dựa trên AI

### Câu hỏi nghiên cứu

AI có thể đồng thời tối ưu network operation và sustainable energy usage trong
khi giữ QoS viễn thông không?

### Phần mở rộng ứng viên

- Renewable generation và forecasting.
- Tương tác battery và grid.
- Carbon intensity và dynamic electricity pricing.
- Quyết định với horizon dài hơn.

## Nâng cấp RAN realism về sau

RAN realism rộng hơn nên được thêm dần sau khi V2/V3 ổn định:

- Topology và mobility riêng theo scenario phong phú hơn.
- Propagation và interference chi tiết hơn.
- Scheduler và resource-allocation behavior.
- Connection và handover realism ngoài phạm vi Viettel-like core.
- Khả năng Open RAN hoặc digital-twin integration.

Các phần mở rộng không được làm mất baseline Viettel-like core ban đầu hoặc làm
mất hiệu lực so sánh cũ mà không có migration study.
