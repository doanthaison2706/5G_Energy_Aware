# M10 - Khung Kiểm Tra Sẵn Sàng Đánh Giá

## Mục đích

M10 readiness framework kiểm tra liệu Indoor Hotspot Telecom Core và các
non-learning baseline đã đủ phân biệt để chuẩn bị cho so sánh Reactive PPO hay
chưa. Đây là bước chuẩn bị cho M10, không phải kết quả M10 chính thức.

Framework không train PPO, không chạy M9.2 và không claim PPO vượt baseline.

## Phạm vi đã triển khai

Runner `scripts/evaluate_m10.py` đánh giá trên tập seed cố định:

- Bốn baseline M8: Performance, Balanced, Green và rule-based.
- Toàn bộ 33 fixed action của action space V0.
- Reward, energy saving, latency, drop-call risk và action behavior.

Runner xuất:

- `m10_readiness.json`: kết luận readiness và metric tổng hợp.
- `m10_policy_metrics.csv`: metric theo policy/action.

JSON report cũng pin `scenario_id`, `simulation_config_version`,
`telecom_core_version`, dependency versions và source revision để không trộn
artifact giữa các core release. `source_dirty` phải là `false` khi dùng report
làm evidence chính thức.

## Các cổng readiness

### Giá trị của policy phản ứng theo trạng thái

Rule-based policy phải có thể tốt hơn fixed action tốt nhất trên protocol kiểm
tra. Kết quả này chỉ xác nhận environment có tín hiệu để một policy phản ứng
theo state khai thác; nó không chứng minh PPO sẽ học được behavior đó.

### Trade-off công suất và QoS

Thay đổi power level phải tạo thay đổi có thể quan sát trong QoS. Nếu mọi power
khác 0 cho QoS giống nhau, bài toán RL sẽ suy biến thành tối thiểu hóa energy.

### OperationMode dominance

Framework phát hiện khi một `OperationMode` thống trị mode khác mà không có
trade-off QoS. Đây là giới hạn hiện tại cần được báo cáo. `OperationMode` vẫn là
abstraction phục vụ RL, không phải native Viettel operation policy.

## Chạy readiness framework

```bash
python3 scripts/evaluate_m10.py
```

Có thể chỉ định seed và thư mục output:

```bash
python3 scripts/evaluate_m10.py --seeds 101 102 --output-dir artifacts/m10_readiness
```

## Điều kiện để gọi M10 hoàn thành

M10 chỉ hoàn thành khi:

1. Có checkpoint Reactive PPO được chấp nhận theo tiêu chí M9.2.
2. PPO và baseline được đánh giá trên independent seed cùng protocol.
3. Có phân tích reward, energy, QoS, switching và action distribution.
4. Kết luận nêu rõ giới hạn Indoor Hotspot và Telecom Core hiện tại.

Cho đến lúc đó, output của runner chỉ được gọi là **M10 readiness report**.
