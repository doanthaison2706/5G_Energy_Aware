# 04_SIMULATOR_DESIGN

## Purpose

Simulator được xây dựng nhằm tạo môi trường nghiên cứu cho Reinforcement Learning Agent trong bài toán vận hành trạm 5G theo hướng tiết kiệm năng lượng và đảm bảo QoS.

Simulator không nhằm tái tạo hoàn toàn mạng thương mại mà tập trung vào các mối quan hệ chính giữa traffic, forecast, quyết định vận hành và các KPI mạng. Thiết kế phải đủ đơn giản để vector hóa bằng NumPy, chạy ổn định theo API Gymnasium và hỗ trợ so sánh Reactive RL với Predictive RL.

text Scenario Configuration -> Traffic Generation -> Forecast Module -> RL Decision -> Environment Update -> QoS & Energy Evaluation 

---

## Core Entities

### Base Station (BTS)

Mỗi BTS bao gồm:

- Tx Power
- Power Level
- Operation Mode
- Energy Consumption

### Forecast Module

Mô-đun dự báo được dùng để tạo ra tín hiệu dự báo tải ngắn hạn cho Agent.

Nó bao gồm:

- History Window
- Forecast Horizon
- Predicted Traffic Load

### User Equipment (UE)

Mỗi UE được mô tả bởi:

- Position
- Mobility State
- Traffic Demand

### Environment

Môi trường chứa:

- Traffic Pattern
- Mobility Events
- Solar Context
- Grid Context
- Forecast State

---

## Simulation Flow

text Scenario Configuration -> Traffic Generation -> Forecast State Update -> RL Decision -> Power Adjustment -> QoS Evaluation -> Energy Evaluation 

---

## Network Model

Simulator tính toán các chỉ số mạng chính bằng các phép toán vectorized:

- RSRP
- SINR
- Capacity
- PRB Usage
- CPU Usage
- Latency
- Drop Call Risk

Các mô hình được xây dựng theo hướng đơn giản hóa từ tài liệu 3GPP và các nghiên cứu học thuật.

---

## Energy Model

Năng lượng tiêu thụ của BTS gồm:

text Energy Consumption = Base Power + Dynamic Power 

Trong đó:

- Base Power: công suất nền của trạm
- Dynamic Power: công suất phụ thuộc vào mức phát sóng và tải mạng

Simulator đồng thời theo dõi:

- Solar Power Available
- Grid Energy Usage
- Carbon Emission

---

## Supported Scenarios

Phiên bản đầu hỗ trợ:

- Indoor Hotspot
- Dense Urban
- Rural
- High Speed Rail
- Metro

Các kịch bản được định nghĩa thông qua file cấu hình riêng.

---

## Design Assumptions

- Tập trung vào nghiên cứu RL và Energy Management.
- Không mô phỏng đầy đủ scheduler, beamforming hoặc vendor-specific optimization.
- Ưu tiên tính nhất quán và khả năng mở rộng hơn độ chính xác thương mại.
- Action space được mã hóa dưới dạng discrete joint action để tránh mixed action space.
- Simulator phải tuân thủ Gymnasium API và được đóng gói trong Docker để tái lập kết quả.
- Hot path không nên phụ thuộc vào vòng lặp per-UE nếu có thể vector hóa bằng NumPy.
- Simulator giả định toàn bộ chu kỳ traffic của một tập đã được sinh sẵn (Pre-generated). Forecast Module sẽ hoạt động bằng cách trích xuất một mảng NumPy tĩnh với độ dài `Forecast Horizon` (H) từ mảng traffic này, bắt đầu từ vị trí thời gian t+1, nhằm mô phỏng việc biết trước tương lai trong V1 mà không gây lỗi tham chiếu. Điều này cho phép đánh giá tác động của thông tin dự báo một cách rõ ràng mà không bị rối loạn bởi các yếu tố khác của môi trường hoặc mô hình dự báo học được.
- Reward được thiết kế theo hướng constrained optimization, tập trung vào việc tối ưu hóa energy saving với ràng buộc QoS rõ ràng, thay vì cố gắng tối ưu hóa nhiều mục tiêu cùng lúc. Điều này giúp giảm rủi ro reward hacking và làm rõ tác động của các yếu tố khác nhau trong reward function.

## Simulator Outputs

Tại mỗi timestep, simulator xuất:

### Network Metrics

- PRB Usage
- CPU Usage
- RSRP
- SINR
- Latency
- Drop Call Risk

### Energy Metrics

- Energy Consumption
- Grid Cost
- Carbon Emission
- Solar Utilization

### RL Metrics

- State
- Action
- Reward
- Forecast State
- Action Index

---

## Future Extensions

Các phiên bản tiếp theo có thể mở rộng:

- Learned Forecast Model
- Multi-cell Coordination
- Open RAN Integration
- Digital Twin Support

Những nội dung này không nằm trong phạm vi của phiên bản hiện tại.