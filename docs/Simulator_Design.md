# Thiết Kế Bộ Mô Phỏng

## Mục đích và định vị

Bộ mô phỏng là bản tái triển khai bằng Python theo từng giai đoạn của Viettel-like
energy-saving challenge behavior. Đây là Telecom Core nằm dưới Gymnasium và các
lớp AI.

Bộ mô phỏng không phải wrapper trực tiếp của simulator Viettel. Implementation V0
hiện tại cũng chưa phải simulator RAN cuối cùng. V0 dùng Indoor Hotspot để
validate core behavior, reward, API và training trước khi mở rộng scenario.

## Luồng V0 hiện tại

```text
Cấu hình Indoor Hotspot
  -> traffic được sinh trước
  -> UE mobility
  -> đánh giá radio/KPI
  -> đánh giá energy
  -> reward
  -> observation và Gymnasium transition
```

## Hành vi lõi đã triển khai

### Kịch bản và traffic

- Scenario JSON được chuẩn hóa vào simulator contract.
- Toàn bộ traffic time series được sinh khi reset episode.
- Indoor Hotspot có traffic pattern riêng.
- Cấu hình ngoài Indoor hiện dùng generic fallback và chưa phải implementation
  multi-scenario đã validate.

### Di chuyển UE

- UE active dùng random-walk mobility trong boundary.
- Layout generator hiện dùng grid tổng quát.
- Mobility và topology riêng theo scenario chưa hoàn chỉnh.

### Radio và trạng thái kết nối

Radio model vectorized hiện tính RSRP, received power, SINR, equal bandwidth
sharing, capacity, PRB usage, latency và drop-call risk ở mức đơn giản hóa.

Mỗi step chọn serving cell theo received power mạnh nhất. Đây là phép tính tức
thời, chưa phải association lifecycle có trạng thái.

Capacity hiện được scale theo power level với một minimum-capacity factor có
cấu hình. Approximation có kiểm soát này giữ trade-off power/QoS cần thiết cho
V0; nó không phải scheduler model hoặc claim RAN realism.

### Năng lượng và reward

- Power consumption gồm base power và dynamic power phụ thuộc tải.
- Energy saving được đo so với mức vận hành Performance ở công suất tối đa.
- Reward bằng normalized energy saving trừ QoS penalty có cap và switching
  penalty.
- Solar, grid, cost và carbon hiện là context/logging metric; V0 chưa thiết lập
  kết quả vận hành bền vững.

### Abstraction action cho RL

Môi trường V0 cung cấp 33 action:

```text
11 PowerLevel x 3 OperationMode
```

Joint discrete action hỗ trợ thí nghiệm PPO ổn định. `OperationMode` điều chỉnh
energy model hiện tại; nó không thay thế power-control core hoặc thiết lập một
vendor operation-mode model.

### Semantics transition

Tại boundary Gymnasium, action index được giải mã thành `DecodedAction` và
chuyển thành `CoreControl` trước khi gọi simulator. Mỗi transition sau đó
tuân theo:

```text
s_t -> áp dụng pending a_(t-1) -> tính KPI, energy và r_t
    -> queue CoreControl a_t -> chuyển sang s_(t+1)
```

Observation trả về sau `step()` là decision state tiếp theo. Reward và `info`
thuộc state/action vừa được đánh giá. Request đầu episode cũng chỉ có hiệu lực
ở transition thứ hai. Semantics này tránh để agent ra quyết định tiếp theo trên
traffic state cũ.

## Backlog đồng bộ Telecom Core

Các target Viettel-like behavior cần được thêm và validate theo giai đoạn:

- Persistent serving-cell state.
- Association và re-association behavior.
- Disconnect và reconnect transition.
- Handover trigger, hysteresis, timing và penalty.
- Topology, traffic, mobility và radio behavior riêng theo scenario.

Các behavior này cần được ưu tiên trước claim RAN realism rộng. RAN realism nâng
cao như scheduler, propagation, beamforming và vendor-specific behavior nên đặt
sau khi V2/V3 ổn định, trừ khi cần để sửa một mismatch Viettel-like core đã biết.

### Khoảng cách chính giữa tham chiếu và implementation

| Hành vi tham chiếu của Viettel Challenge | Python V0 hiện tại |
|---|---|
| Continuous power ratio theo từng cell | Một global discrete power/mode action |
| Action ảnh hưởng behavior về sau theo timing reference | One-step pending-action delay: `CoreControl` request tại \(t\) có hiệu lực tại \(t+1\) |
| Persistent serving cell cùng reconnect/disconnect/handover | Chọn strongest-power tức thời |
| Challenge behavior riêng theo scenario | Indoor Hotspot path riêng và generic fallback |

Discrete interface V0 là lựa chọn có chủ đích để validate RL, nhưng alignment
sau này phải ghi rõ cách abstraction này giữ lại hoặc thay đổi bài toán
power-control reference.

## Trạng thái kịch bản

| Khả năng scenario | Trạng thái |
|---|---|
| Indoor Hotspot core path | Đã triển khai và dùng để validate V0 |
| Final evaluation Indoor Hotspot | Dự kiến trong V0 |
| Đọc thêm scenario JSON | Có, nhưng chưa đủ để claim support |
| Multi-scenario core đã validate | Dự kiến |
| Multi-scenario benchmark | Nghiên cứu/evaluation tương lai |

## Những điều chưa được claim

Bộ mô phỏng hiện tại không được mô tả là:

- Tương đương đầy đủ simulator Viettel.
- Simulator RAN cấp thương mại hoặc đầy đủ chuẩn.
- Đã validate trên mọi file scenario JSON.
- Hoàn chỉnh về handover hoặc connection lifecycle.
