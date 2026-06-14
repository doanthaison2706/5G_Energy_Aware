# Thiết Kế Kỹ Thuật Indoor Hotspot

## Vai trò trong dự án

Indoor Hotspot là scenario kiểm soát đầu tiên dùng để validate Telecom Core
Viettel-like, Gymnasium API, reward và PPO pipeline. Đây không phải phạm vi
scenario cuối cùng và không chứng minh multi-scenario support.

## Cấu hình hiện tại

Kịch bản được lưu trong repository định nghĩa:

- 12 site/cell một sector.
- Carrier 4 GHz và system bandwidth 200 MHz.
- 120 UE với indoor mobility trong boundary.
- 300 step, mỗi step một giây cho mỗi episode.
- Dải transmit power 10-23 dBm.
- Tham số cell power: 15 W idle và 50 W tối đa.

## Hành vi đã triển khai

### Traffic và mobility

- Toàn bộ episode traffic series được sinh khi reset.
- Traffic kết hợp chu kỳ trơn, burst và seeded noise.
- Số UE active thay đổi theo traffic load.
- UE dùng random-walk mobility trong boundary.

### Radio và serving cell

- Base station dùng grid layout được sinh tự động.
- Radio path tính path loss, shadowing, fast fading, received power, SINR,
  capacity, PRB usage, latency và drop-call risk ở mức đơn giản hóa.
- Capacity được scale theo power level bằng approximation có kiểm soát để tạo
  trade-off power/QoS cần thiết cho validation V0.
- Serving cell của mỗi UE được tính lại ở mỗi step theo received power mạnh nhất.
- Bandwidth được chia đều giữa các UE được chọn cho một cell.

Phép tính serving cell này hữu ích nhưng chưa phải association hoặc handover
model có trạng thái lâu dài.

### Energy và action

- Gymnasium action là global discrete joint action gồm power level và operation
  mode.
- Power level điều khiển transmit-power và energy calculation.
- Operation mode là abstraction hướng tới RL, thay đổi energy multiplier.
- Reward cân bằng normalized energy saving, QoS violation có cap và switching
  cost.

## Giới hạn hiện tại

- Global action không điều khiển độc lập từng cell.
- Association chưa có persistence, hysteresis hoặc handover lifecycle.
- Disconnect và reconnect chưa phải transition rõ ràng.
- Mobility, topology và propagation còn đơn giản hóa.
- Calibration result trên Indoor Hotspot không đủ cho kết luận rộng về scenario
  hoặc RAN.

## Mục tiêu Telecom Core Viettel-like

Indoor Hotspot core cần được mở rộng theo giai đoạn để có:

1. Persistent serving-cell state.
2. Association và re-association rõ ràng.
3. Disconnect và reconnect transition.
4. Handover condition và ảnh hưởng transition.
5. Test nối các behavior trên với kết quả QoS, energy và reward.

Các target này cần dựa trên bằng chứng Viettel-like behavior trước khi thêm độ
phức tạp RAN realism không liên quan.

## Vai trò validate

V0 dùng scenario này để trả lời các câu hỏi kỹ thuật:

- Simulator có tạo transition ổn định và truy vết được không?
- Reward có phản ứng đúng với power, QoS và switching không?
- Gymnasium contract có luôn hợp lệ không?
- PPO có train được theo cách tái lập không?
- Reactive PPO có vượt non-learning baseline trong M10 evaluation đầy đủ không?

Bốn câu đầu đã có bằng chứng một phần hoặc hoàn thành. M10 readiness framework
đã xác nhận baseline/core có tín hiệu phân biệt, nhưng so sánh Reactive PPO
chính thức vẫn thuộc kế hoạch V0.
