# Kiến trúc 5G Energy

## Cây thư mục đích

```text
5G Energy/
├── simulator/                         # Bước 0, sau đó bổ sung miền mô phỏng
│   └── src/energy5g_sim/
│       ├── kernel/                    # Bước 0: lỗi và RNG
│       └── scenario/                  # Bước 0: schema và loader Indoor
├── ai/                                # Sau khi có giao diện mô phỏng
├── experiments/                       # Khi có chính sách và luồng chạy nhiều seed
├── web/                               # Giai đoạn Web
│   └── backend/                       # Web Phase 2
├── configs/scenarios/
├── docs/
├── refs/
└── tests/
    ├── architecture/
    └── simulator/unit/
```

## Ba bounded context

1. **Mô phỏng** (`simulator`) sở hữu cấu hình kịch bản, trạng thái mô phỏng, năng lượng và KPI thô.
2. **Điều khiển** (`ai`) sở hữu adapter môi trường, đặc trưng quan sát, reward và policy.
3. **Thí nghiệm** (`experiments`) sở hữu cấu hình chạy, tập seed, kết quả và phép gộp KPI. Web là lớp trình bày và vận hành luồng thí nghiệm.

Hướng phụ thuộc là `simulator ← ai ← experiments ← web/backend`. Mũi tên trỏ đến gói được dùng. Trong `energy5g_sim`, `scenario` dùng được `kernel`. Gói simulator chỉ có NumPy là phụ thuộc runtime.

## API của Bước 0

- `load(path)` trả `ScenarioConfig` đã kiểm schema và đóng băng.
- `load_pair(train_path, test_path)` trả cặp cấu hình Indoor đã kiểm chênh lệch.
- `ScenarioConfig.cfg_hash` nhận diện JSON đã nạp bằng 16 ký tự hex.
- `ConfigError` báo lỗi cấu hình. `CoreInvariantError` dành cho vi phạm bất biến nội bộ.
- `__version__` công bố phiên bản simulator.

Các tên trên dùng trực tiếp từ `energy5g_sim`.

## Quy ước theo miền

Khi triển khai một miền có nhiều cách cài đặt, `contract.py` xác định giao diện của miền và `registry.py` ánh xạ tên đã khai báo tới implementation. Cấu hình JSON lưu tên qua khóa sẵn có, chẳng hạn `scheduler_policy`. Registry tra đúng tên và báo lỗi cấu hình nếu tên chưa được đăng ký.

Channel Contract: hoãn.

## Web

- **Phase 1** chỉ quan sát trạng thái mô phỏng qua snapshot công khai (`get_render_state`). Chưa chốt phát lại từ file hay chạy mô phỏng trực tiếp qua backend.
- **Phase 2** điều khiển Cell hoặc đổi tham số qua adapter/API và control contract công khai.
- `web/backend` là adapter mỏng, chỉ tạo khi cần. Web không truy cập trạng thái nội bộ của simulator.
