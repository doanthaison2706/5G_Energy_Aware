# 03_ENVIRONMENT_SPEC

## 1. Purpose

Tài liệu này định nghĩa môi trường Reinforcement Learning cho bài toán:

Predictive Energy-aware Reinforcement Learning for Sustainable 5G Base Station Operation

Mục tiêu của môi trường là cho phép Agent học cách vận hành trạm 5G sao cho cân bằng giữa:

- Chất lượng dịch vụ viễn thông (QoS)
- Hiệu quả sử dụng năng lượng
- Chi phí điện
- Phát thải carbon
- Khả năng thích ứng trước biến động tải mạng

Phiên bản đầu ưu tiên khả năng so sánh rõ ràng giữa Reactive RL và Predictive RL, nên thiết kế action space và reward được giữ đủ đơn giản để giảm rủi ro mixed action space và reward hacking.


## 2. MDP Formulation

Bài toán được mô hình hóa dưới dạng một Markov Decision Process (MDP):

```text
MDP = <S, A, R, γ>
```

Trong đó:

- S: Không gian trạng thái
- A: Không gian hành động
- R: Hàm phần thưởng
- γ: Hệ số chiết khấu phần thưởng tương lai

## 3. State Space

Tại thời điểm t, trạng thái s_t mô tả tình hình hiện tại của mạng, bối cảnh năng lượng và thông tin dự báo tải.

BaseState_t = [NetworkState_t, EnergyState_t, PreviousAction_t]

V0:
s_t = BaseState_t

V1:
s_t = [BaseState_t, OracleForecastState_t]

V2:
s_t = [BaseState_t, PredictedForecastState_t]

## 3.1 Network State

Nhóm trạng thái viễn thông mô tả tình trạng vận hành của trạm 5G.

text NetworkState_t = [     PRBUsage_t,     CPUUsage_t,     RSRP_t,     SINR_t,     Latency_t,     TrafficLoad_t,     DropCallRisk_t ] 

Ý nghĩa:

- PRBUsage_t: Mức sử dụng tài nguyên vô tuyến tại thời điểm t
- CPUUsage_t: Mức tải xử lý của trạm
- RSRP_t: Công suất tín hiệu thu được
- SINR_t: Tỷ số tín hiệu trên nhiễu
- Latency_t: Độ trễ dịch vụ
- TrafficLoad_t: Tải mạng hiện tại
- DropCallRisk_t: Nguy cơ rớt kết nối hoặc suy giảm QoS

## 3.2 Forecast State

Nhóm trạng thái dự báo giúp Agent có khả năng ra quyết định chủ động.

text ForecastState_t = [     PredictedTrafficLoad_{t+1},     PredictedTrafficLoad_{t+2},     ...,     PredictedTrafficLoad_{t+H} ] 

Trong đó H là độ dài cửa sổ dự báo.

Ở giai đoạn đầu, ForecastState có thể được xây dựng bằng Oracle Forecast để kiểm tra giả thuyết:

> Nếu Agent biết trước xu hướng tải mạng, nó có thể vận hành hiệu quả hơn Reactive Agent hay không?

Ở các giai đoạn sau, Oracle Forecast có thể được thay bằng mô hình dự báo như LSTM, GRU hoặc Temporal CNN.

## 3.3 Energy State

Nhóm trạng thái năng lượng mô tả bối cảnh vận hành bền vững.

V0/V1 chỉ dùng năng lượng mặt trời và thời điểm trong ngày để giữ state gọn và tập trung vào giả thuyết dự báo tải.

text EnergyState_t = [     SolarPower_t,     TimeOfDay_t ]

Ý nghĩa:

- SolarPower_t: Mức năng lượng mặt trời khả dụng tại thời điểm t
- TimeOfDay_t: Thông tin thời gian trong ngày, hỗ trợ mô hình hóa chu kỳ tải và năng lượng

Trong V2, state năng lượng được mở rộng thêm GridPrice_t và CarbonIntensity_t để phục vụ các nghiên cứu carbon-aware hoặc cost-aware.

## 3.4 Previous Action

text PreviousAction_t = [     PowerLevel_{t-1},     OperationModeIndex_{t-1} ] 

Thành phần này giúp Agent nhận biết trạng thái vận hành trước đó, hạn chế việc thay đổi công suất hoặc chế độ vận hành quá đột ngột.

## 4. Action Space

Để tránh mixed action space, phiên bản đầu rời rạc hóa mức công suất và gộp cùng OperationMode thành một action discrete duy nhất.

text a_t ∈ {0, 1, 2, ..., 32}

Mỗi action index ánh xạ tới:

text PowerLevel_t ∈ {0.0, 0.1, 0.2, ..., 1.0}

text OperationMode_t ∈ {Performance, Balanced, Green}

text ActionIndex_t = PowerLevelIndex_t × 3 + ModeIndex_t

Trong đó:

- PowerLevelIndex_t ∈ {0, ..., 10}
- ModeIndex_t ∈ {0, 1, 2}

OperationMode ảnh hưởng đến cách simulator tính energy và penalty.

Performance:
- ưu tiên QoS
- QoS penalty cao
- energy saving thấp hơn

Balanced:
- cân bằng QoS và energy

Green:
- ưu tiên energy saving
- switching/energy policy nghiêng về tiết kiệm
- vẫn bị phạt mạnh nếu vi phạm QoS

Thiết kế này giúp policy dùng chung một discrete head ổn định hơn với các thuật toán như PPO hoặc A2C. Nếu cần thử nghiệm sâu hơn, có thể chuyển sang kiến trúc multi-head hoặc parameterized action space ở giai đoạn sau.

## 5. Reward Function

Mục tiêu của Agent là tối đa hóa năng lượng tiết kiệm trong khi không vượt quá các ràng buộc QoS.

text r_t = α × EnergySaving_t - β × QoSViolationPenalty_t - γ × SwitchingPenalty_t 

Trong đó:

- EnergySaving_t = EnergyBaseline_t - EnergyConsumption_t
- QoSViolationPenalty_t là tổng phạt khi Latency, DropCallRate, PRBUsage hoặc CPUUsage vượt ngưỡng an toàn, được giới hạn tối đa ở `5.0` trước khi đưa vào reward.
- SwitchingPenalty_t phạt việc thay đổi PowerLevel hoặc OperationMode quá thường xuyên.

*(Lưu ý kỹ thuật: EnergyBaseline_t được định nghĩa là mức năng lượng tiêu thụ tối đa của trạm nếu tại thời điểm t trạm hoạt động ở mức PowerLevel = 1.0 và OperationMode = Performance. Việc đặt baseline ở mức tối đa này đảm bảo mọi hành động cắt giảm công suất hợp lý của Agent đều trả về một giá trị EnergySaving_t dương để làm phần thưởng).*

Latency outage vẫn được ghi nhận ở khoảng `5000 ms` để phục vụ quan sát và đánh giá. Các thành phần vi phạm QoS thô vẫn được log, nhưng tổng QoS penalty dùng trong reward được cap để tránh một outage đơn lẻ tạo reward không bị chặn.

Các biến GridCost_t, CarbonEmission_t và RenewableUtilization_t được ghi nhận ở giai đoạn đánh giá để so sánh các chính sách, nhưng không nằm trong reward của bản v1.

Nếu cần nghiên cứu sâu hơn về carbon-aware control, có thể tách thêm một reward variant riêng thay vì nhồi tất cả thành phần vào cùng một công thức.

## 6. Constraints

Hệ thống bị xem là vi phạm nếu một trong các điều kiện sau xảy ra:

text Latency_t > LatencyThreshold DropCallRate_t > DropCallThreshold PRBUsage_t > PRBThreshold CPUUsage_t > CPUThreshold 

Các ngưỡng cụ thể phụ thuộc vào từng kịch bản mô phỏng.

## 7. Baselines and Variants

Để đánh giá hiệu quả của Agent, hệ thống sẽ so sánh với các baseline sau:

### Static Policy

Trạm vận hành theo công suất cố định hoặc lịch bật/tắt cố định.

### Reactive RL

Agent chỉ sử dụng trạng thái hiện tại, không có ForecastState.

### Predictive RL

Agent sử dụng trạng thái hiện tại kết hợp với ForecastState.

### Predictive Energy-aware RL

Agent sử dụng cả:

- Network State
- Forecast State
- Energy State

và đưa ra hành động rời rạc [PowerLevel, OperationMode] để cân bằng giữa QoS và hiệu quả năng lượng.

### Constrained RL

Biến thể tối ưu hóa năng lượng dưới các ràng buộc QoS cứng, dùng để kiểm tra xem reward tối giản có giúp ổn định huấn luyện tốt hơn hay không.

## 8. Design Notes

Phiên bản đầu tiên của môi trường ưu tiên tính nhất quán và khả năng nghiên cứu hơn độ chính xác thương mại.

Mục tiêu không phải là tái tạo hoàn toàn hệ thống BTS thực tế, mà là xây dựng một môi trường đủ hợp lý để đánh giá chính sách AI trong bài toán vận hành năng lượng bền vững cho mạng 5G.

- Environment phải tuân thủ Gymnasium API.
- Các phép tính radio và QoS nên được vectorized bằng NumPy để giảm chi phí huấn luyện.
- Toàn bộ experiment nên chạy được trong Docker và xuất log cùng seed để tái lập kết quả.
- CI cơ bản nên kiểm tra shape của observation, action mapping và khả năng reset/step của môi trường.
