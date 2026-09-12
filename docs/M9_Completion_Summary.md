# M9 — Hoàn Thành PPO Pipeline và Bàn Giao M10 (Legacy pre-P0)

> **Phạm vi:** Artifact M9 trong tài liệu thuộc core immediate-action trước
> `p0-delay-v1`; chúng không đủ điều kiện cho M10 của core P0. M9 xác nhận
> pipeline và chất lượng training Reactive PPO trên V0 / Indoor Hotspot có
> kiểm soát. Tài liệu này không phải M10 và không kết
> luận PPO tốt hơn baseline, hiệu quả trên mạng thực, multi-scenario hay
> Viettel parity. Các artifact này được lưu tại `artifacts/legacy_pre_p0/` và
> chỉ dùng làm historical trace, không phải input cho AI/evaluation tiếp theo.

## Trạng thái

| Hạng mục | Kết quả |
|---|---|
| M9.1 | Hoàn thành — tiny PPO smoke pipeline xác nhận wiring, seed, logging và cặp model/`VecNormalize`; không dùng để đánh giá chất lượng model. |
| M9.2 calibration | Hoàn thành — full-training runner và artifact contract đã được xác nhận. |
| M9.2 tuning | Hoàn thành — 4 cấu hình dùng chung evaluation seed `10001–10005`; `tuning_rollout_1024` được chọn. |
| M9.2 final | Hoàn thành — cấu hình chọn được train trên 5 seed độc lập: `142, 242, 342, 442, 542`. |

M9.2 đạt acceptance: đủ artifact và cặp checkpoint, training/evaluation seed
tách biệt, không có NaN/∞, không có QoS hoặc action collapse chưa giải thích,
checkpoint load lại được và `pytest -q` pass 18 tests.

## Checkpoint legacy

Hai file sau chỉ phục vụ việc tái lập hoặc debug kết quả M9 lịch sử; M10/current
AI evaluation không được load chúng:

```text
artifacts/legacy_pre_p0/m9_2/20260806T061326Z_bb83e24c/official_model.zip
artifacts/legacy_pre_p0/m9_2/20260806T061326Z_bb83e24c/official_vec_normalize.pkl
```

Đây là bản sao byte-for-byte của checkpoint tốt nhất từ `final_seed_342`, tại
125,000 timestep:

| Metric evaluation | Giá trị |
|---|---:|
| Mean reward | 199.178 |
| Reward std | 19.009 |
| QoS violation steps | 5 / 1,500 |
| Top-action share | 41.4% |
| Unique actions | 12 |

SHA-256 của `official_model.zip` là
`dca7f1312820aadde696cca291a36cd048e17006948729eb9dc2237b1a4752a7`; của
`official_vec_normalize.pkl` là
`73d3ea271028a91f8fc6100d6b6822eafac5b3f0aef8a4dc87f35b416b88e9a3`.

Năm best checkpoint có mean reward `192.835 ± 5.334`. Mỗi checkpoint chọn đều
qua gate `QoS <= 5/1,500` và top-action share `<= 98%`; vì vậy seed 342 được
chọn theo highest eligible evaluation reward, không phải training reward.

## Tái lập và giới hạn

- Artifact dùng commit `0f4b4d0d7d3cfbc4dd34d433815b3ae660d656cc`.
- Runtime nguồn: NumPy `2.0.2`, Stable-Baselines3 `2.9.0`, Gymnasium `1.3.0`,
  Torch `2.11.0+cu128`.
- `VecNormalize` không deserialize được trong NumPy `1.26.x`; kiểm tra load và
  deterministic prediction đã pass khi dùng NumPy `2.0.2`.
- Artifact `colab_single_run_300k_seed42` không thuộc M9.2 study và không được
  dùng cho M10.

Sau khi Telecom Core được đóng băng, M10 mới dùng tập evaluation seed độc lập
mới để so sánh PPO được retrain với Performance, Balanced, Green và rule-based
baselines; báo cáo reward, energy, QoS, switching và action distribution.
