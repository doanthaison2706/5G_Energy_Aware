# PROJECT OVERVIEW

## Project Information

### Project Name

Predictive Energy-aware Reinforcement Learning for Sustainable 5G Base Station Operation

### Project Type

Research & Development (R&D)

### Domain

- Artificial Intelligence (AI)
- Reinforcement Learning (RL)
- Telecommunications (5G Networks)
- Sustainable Energy Management

### Author

Đoàn Thái Sơn

### Status

Version 1.0 - Initial Draft

# Executive Summary

Sự phát triển của mạng 5G mang lại khả năng truyền dữ liệu tốc độ cao và độ trễ thấp, nhưng đồng thời cũng làm gia tăng đáng kể mức tiêu thụ năng lượng của các trạm phát sóng.

Trong thực tế, lưu lượng mạng thay đổi liên tục theo thời gian. Nhiều trạm BTS hoạt động ở công suất cao ngay cả khi tải mạng thấp, gây lãng phí năng lượng. Ngược lại, việc tiết kiệm năng lượng quá mức có thể làm suy giảm chất lượng dịch vụ - QoS khi xuất hiện các đợt tăng tải đột ngột như giờ cao điểm, sự kiện đông người hoặc các phương tiện giao thông công cộng có mật độ người dùng lớn.

Dự án này nghiên cứu việc ứng dụng Học tăng cường kết hợp với khả năng dự báo tải mạng nhằm xây dựng một cơ chế vận hành BTS thông minh hơn, giúp cân bằng giữa hiệu quả năng lượng và chất lượng dịch vụ.

# Vision

Xây dựng nền tảng nghiên cứu AI phục vụ vận hành mạng viễn thông bền vững. Trong dài hạn, hệ thống hướng tới khả năng hỗ trợ các nhà vận hành mạng đưa ra quyết định tối ưu năng lượng dựa trên trạng thái mạng và dự báo nhu cầu sử dụng trong tương lai.

# Mission

Thiết kế và đánh giá một hệ thống AI có khả năng:

- Quan sát trạng thái mạng hiện tại.
- Dự báo biến động tải mạng ngắn hạn.
- Đánh giá bối cảnh năng lượng.
- Chủ động điều chỉnh chiến lược vận hành BTS.
- Cân bằng giữa QoS và hiệu quả năng lượng.

# Problem Statement

Các hệ thống quản lý năng lượng BTS truyền thống thường hoạt động theo cơ chế phản ứng (Reactive Control).

Điều này dẫn tới hai vấn đề:

1. Lãng phí năng lượng trong các giai đoạn tải thấp.
2. Khó phản ứng tối ưu trước các đợt tăng tải đột ngột.

Câu hỏi nghiên cứu chính của dự án là:

"Nếu một trạm BTS có khả năng dự báo nhu cầu mạng trong tương lai gần, liệu AI có thể vận hành hiệu quả hơn so với các phương pháp chỉ dựa trên trạng thái hiện tại hay không?"

# Project Objectives

## Objective 1

Xây dựng môi trường mô phỏng BTS 5G phục vụ nghiên cứu AI.

## Objective 2

Mô hình hóa bài toán vận hành BTS dưới dạng Reinforcement Learning Environment.

## Objective 3

Tích hợp thông tin dự báo tải mạng vào quá trình ra quyết định ngay từ phiên bản đầu để so sánh Reactive RL và Predictive RL.

## Objective 4

Đánh giá khả năng cân bằng giữa:

- QoS
- Energy Consumption
- Renewable Energy Utilization
- Carbon Impact

## Objective 5

Xây dựng nguyên mẫu (Prototype) phục vụ nghiên cứu và trình diễn.

## Technical Strategy

Để giảm rủi ro kỹ thuật và làm rõ tác động của Forecast Module, phiên bản đầu của dự án sẽ đi theo các nguyên tắc sau:

- Action space được rời rạc hóa thay vì giữ mixed action space.
- Reward giai đoạn đầu được tối giản theo hướng constrained optimization: tối ưu energy saving với ràng buộc QoS rõ ràng.
- Forecast Module là thành phần chính của thí nghiệm; bản đầu dùng Oracle Forecast trước, sau đó mới thay bằng mô hình học được.
- Simulator phải vectorized, tuân thủ Gymnasium và được đóng gói bằng Docker để tăng khả năng tái lập.
- CI/CD cơ bản sẽ chạy smoke test và xuất log mỗi khi thay đổi scenario, reward hoặc action mapping.

# Scope

## In Scope

### Telecommunications

- 5G Base Station
- Traffic Load
- PRB Utilization
- SINR
- RSRP
- Latency
- QoS Metrics

### Energy

- Energy Consumption
- Solar Energy Context
- Carbon Intensity
- Grid Energy Cost

### AI

- Traffic Forecasting
- Reinforcement Learning
- PPO/A2C/DQN Evaluation

### Software

- Python Simulator
- Data Logging
- Evaluation Dashboard

---

## Out of Scope

Các nội dung sau không thuộc phạm vi của phiên bản hiện tại:

- Open RAN
- Near-RT RIC
- xApp / rApp
- Multi-Agent Reinforcement Learning
- Digital Twin
- 6G Networks
- Commercial BTS Deployment
- Smart Grid Optimization
- Microgrid Control

# Expected Deliverables

## Research Deliverables

- Literature Review
- Technical Report
- Experimental Results
- Research Paper Draft

## Software Deliverables

- 5G Simulation Environment
- Traffic Forecasting Module
- RL Agent
- Evaluation Framework
- Monitoring Dashboard

## Documentation Deliverables

- Architecture Documents
- Environment Specification
- Experiment Design
- Project Roadmap

# Success Criteria

Dự án được xem là thành công nếu đạt được các mục tiêu sau:

### Technical

- Simulator hoạt động ổn định và tái lập được trong Docker.
- RL Agent hội tụ trên action space rời rạc.
- Hệ thống đánh giá được QoS, Energy KPI và so sánh rõ ràng Predictive RL với Reactive RL.

### Research

- Chứng minh được lợi ích của Predictive RL so với Reactive RL trong cùng một bộ kịch bản.
- Có kết quả thực nghiệm rõ ràng.

### Engineering

- Code có cấu trúc rõ ràng.
- Có tài liệu kỹ thuật đầy đủ.
- Có khả năng mở rộng cho các nghiên cứu tương lai.
- Có pipeline kiểm thử tự động và log đủ để truy vết khi reward hoặc scenario thay đổi.

# Long-term Direction

Trong tương lai, dự án có thể được mở rộng theo các hướng:

- Open RAN Integration
- Multi-Agent RL
- Network Digital Twin
- AI-powered Telecom Energy Advisor
- Sustainable 6G Network Operation

Các hướng mở rộng này không nằm trong phạm vi của phiên bản hiện tại.