# Phát Biểu Bài Toán

## Bối cảnh

Vận hành tiết kiệm năng lượng trong mạng di động phải giảm tiêu thụ điện mà
không gây suy giảm QoS vượt ngưỡng chấp nhận. Viettel Energy Saving Challenge
cung cấp reference behavior để Telecom Core của dự án được reverse-engineer và
tái triển khai bằng Python.

Dự án không bắt đầu từ một simulator viễn thông tự bịa. Dự án ưu tiên xây dựng
và validate Viettel-like core, đóng gói core qua Gymnasium, sau đó dùng nền
tảng này để nghiên cứu điều khiển bằng AI.

## Bài toán kỹ thuật

Bài toán trước mắt là xây dựng môi trường Python/Gymnasium có thể tái lập, trong
đó core transition, tác động của power control, tín hiệu QoS và reward behavior
được alignment đủ tốt với Viettel Challenge behavior đã reverse-engineer để
phục vụ thí nghiệm AI có kiểm soát.

Action delay 1 step là một phần của reference behavior, nên đây là mismatch cần
sửa chứ không phải khác biệt nên giữ lâu dài trong V0.

V0 xử lý bài toán này trước trên Indoor Hotspot. Indoor Hotspot là scenario
validate có kiểm soát, không phải phạm vi cuối cùng.

## Bài toán nghiên cứu

Sau khi core và evaluation pipeline ổn định, dự án đặt câu hỏi:

> AI có thông tin dự báo có thể vận hành Telecom Core tiết kiệm năng lượng
> Viettel-like tốt hơn reactive AI và policy viễn thông truyền thống trong khi
> vẫn duy trì QoS hay không?

## Giả thuyết theo giai đoạn

- **V0, Reactive RL:** reactive policy có thể được train và đánh giá có thể tái
  lập trên scenario đầu tiên đã validate.
- **V1, Oracle Forecast:** thông tin traffic tương lai hoàn hảo giúp cô lập giá
  trị của quyết định có dự báo.
- **V2, Learned Forecast:** lợi ích hữu ích vẫn còn khi thay Oracle Forecast
  bằng forecast model có sai số.
- **V3, Policy Benchmark:** AI policy có thể được so sánh công bằng với policy
  vận hành viễn thông truyền thống.
- **V4, Vận hành bền vững:** AI có thể đồng thời cân nhắc QoS, energy,
  renewable, carbon và cost.

## Ranh giới bằng chứng hiện tại

Repository hiện đã cung cấp bằng chứng cho pipeline V0 và M9.2 (không chỉ một calibration run).
Chưa có bằng chứng rằng Reactive PPO vượt static baseline, forecast cải thiện
vận hành hoặc kết quả tổng quát hóa qua nhiều scenario.
