# 02_SYSTEM_ARCHITECTURE

## Overview

Hệ thống được thiết kế nhằm nghiên cứu khả năng vận hành trạm 5G theo hướng tiết kiệm năng lượng nhưng vẫn đảm bảo QoS thông qua Reinforcement Learning. Phiên bản đầu tập trung vào việc so sánh Reactive RL và Predictive RL trong cùng một mô phỏng để trả lời trực tiếp câu hỏi nghiên cứu.

Kiến trúc tổng thể gồm các thành phần sau:

- Scenario Configuration
- Traffic Generator
- Forecast Module
- 5G Simulation Environment
- RL Agent
- Evaluation & Logging

Forecast Module là thành phần nghiên cứu chính của bản v1, không phải phần mở rộng ở cuối roadmap.

## 1. Scenario Configuration

Chứa các thông số của từng kịch bản mô phỏng:

- Indoor Hotspot
- Dense Urban
- Rural
- High Speed Rail
- Metro

Module này chỉ lưu cấu hình và không sinh dữ liệu động.

## 2. Traffic Generator

Sinh dữ liệu lưu lượng mạng theo thời gian dựa trên kịch bản mô phỏng.

Ví dụ trong kịch bản tàu cao tốc:

- Tàu đi vào vùng phủ sóng
- Số lượng UE tăng mạnh
- Traffic Demand tăng đột biến
- Tàu rời vùng phủ sóng

Đầu ra:

- Traffic Load
- UE Count
- Mobility Events

## 3. Forecast Module

Sinh dự báo tải mạng ngắn hạn từ lịch sử traffic và trạng thái gần nhất của môi trường.

Đầu ra:

- PredictedTrafficLoad
- Forecast Horizon
- Forecast Confidence

Trong bản v1, module này có thể dùng Oracle Forecast để cô lập tác động của thông tin tương lai; các phiên bản sau sẽ thay bằng mô hình học được như LSTM, GRU hoặc Temporal CNN.

## 4. 5G Simulation Environment

Mô phỏng trạng thái mạng 5G bằng các phép tính vectorized trên NumPy.

Tính toán các chỉ số:

- RSRP
- SINR
- Capacity
- PRB Usage
- Latency
- Energy Consumption

Môi trường phải tuân thủ Gymnasium API để có thể ghép trực tiếp với các baseline PPO, A2C hoặc DQN.

## 5. RL Agent

Nhận trạng thái mạng hiện tại, ForecastState và bối cảnh năng lượng, sau đó đưa ra quyết định vận hành.

Output:

- ActionIndex
- Decoded PowerLevel
- OperationMode

Trong bản đầu, joint action được mã hóa thành không gian rời rạc để tránh mixed action space và làm ổn định huấn luyện.

## 6. Evaluation & Logging

Đánh giá hiệu năng hệ thống.

### QoS Metrics

- Latency
- Drop Call Rate
- PRB Usage

### Energy Metrics

- Energy Consumption
- Energy Saving
- Carbon Emission

### AI Metrics

- Reward
- Cumulative Reward
- Convergence

### Reproducibility Artifacts

- Seed
- Scenario version
- Forecast version
- Reward config
- Action mapping
- Checkpoint and log files

## 7. Engineering Requirements

- Simulator và training job được đóng gói bằng Docker để tái lập kết quả.
- Các phép tính ở hot path phải vectorized; hạn chế vòng lặp per-UE hoặc per-cell.
- Workflow CI phải chạy smoke test, kiểm tra Gymnasium interface và xuất log, artifact.
- Cấu hình experiment, seed và action mapping phải được version hóa cùng với kết quả đánh giá.
- Để tránh lỗi Data Leakage và phục vụ việc lấy dữ liệu tương lai (t+H) cho mô hình dự báo trong V1, Traffic Generator không được sinh dữ liệu động (on-the-fly) tại mỗi step. Thay vào đó, nó phải sinh sẵn toàn bộ chuỗi dữ liệu (Time-series array) của một Episode ngay tại hàm `env.reset()`. Môi trường 5G và Oracle Forecast sẽ sử dụng kỹ thuật trượt cửa sổ (Sliding Window) để đọc mảng tĩnh này trong hàm `env.step()`. Điều này đảm bảo tính nhất quán của dữ liệu giữa các bước và cho phép mô hình dự báo truy cập vào thông tin tương lai một cách hợp lý mà không gây ra lỗi Data Leakage.