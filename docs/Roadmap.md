# 07_ROADMAP

## Project Goal

Xây dựng hệ thống Predictive Energy-aware Reinforcement Learning giúp vận hành trạm 5G hiệu quả hơn về năng lượng trong khi vẫn đảm bảo QoS.

---

# Version Plan

## V0 — Reactive Baseline

### Objective

Xây dựng simulator cơ bản và baseline phản ứng theo trạng thái hiện tại.

### Scope

- Scenario Configuration
- Traffic Generator
- 5G Simulation Environment
- Energy Model
- Static Policy
- Reactive RL Agent

### State

text Network State + [SolarPower_t, TimeOfDay_t]

### Forecast

Không sử dụng forecast.

### Action

text ActionIndex / Discrete Joint Action [PowerLevel, OperationMode]

### Success Criteria

- Simulator chạy ổn định
- Baseline hoạt động được
- Reactive RL train được
- Có log QoS và Energy

---

## V1 — Predictive RL with Oracle Forecast

### Objective

Kiểm chứng giả thuyết:

> Nếu Agent biết trước tải mạng trong tương lai gần, nó có thể vận hành hiệu quả hơn Reactive Agent hay không?

### Scope

- Oracle Forecast
- Forecast State
- Predictive RL Agent
- So sánh với V0

### State

text Network State + [SolarPower_t, TimeOfDay_t] + Oracle Forecast State

### Forecast

Oracle Forecast lấy trực tiếp traffic tương lai từ simulator.

### Action

text ActionIndex / Discrete Joint Action [PowerLevel, OperationMode]

### Success Criteria

- Predictive RL tốt hơn Reactive RL trong kịch bản tải biến động
- Giảm QoS violation
- Giảm hoặc giữ ổn định Energy Consumption

---

## V2 — Predictive RL with Learned Forecast

### Objective

Thay Oracle Forecast bằng mô hình dự báo thực tế.

### Scope

- Forecast Model
- LSTM / GRU / Temporal CNN
- Predictive RL with Forecast Error
- So sánh với V1

### State

text Network State + [SolarPower_t, GridPrice_t, CarbonIntensity_t, TimeOfDay_t] + Predicted Forecast State

### Forecast

Dự báo tải mạng bằng mô hình học máy.

### Action

text ActionIndex / Discrete Joint Action [PowerLevel, OperationMode]

### Success Criteria

- Forecast Model đạt sai số chấp nhận được
- Hiệu năng V2 gần với V1
- Phân tích được ảnh hưởng của Forecast Error tới RL Agent

---

## V3 — Research Prototype

### Objective

Đóng gói kết quả nghiên cứu thành prototype có thể trình diễn.

### Scope

- Experiment Logging
- Result Visualization
- Dashboard
- Report / Paper Draft

### Success Criteria

- Có thể chạy lại thí nghiệm
- Có biểu đồ so sánh V0, V1, V2
- Có dashboard hoặc notebook trình diễn kết quả

---

# Current Priority

Tập trung hoàn thành:

text V0 → V1 

Chưa triển khai V2 hoặc V3 cho đến khi V0 và V1 có kết quả ổn định.

---

# Out of Scope for V1

- Open RAN
- Multi-Agent RL
- Digital Twin
- 6G
- Real BTS Deployment
- Commercial-grade simulator