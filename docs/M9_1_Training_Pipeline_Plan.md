# M9.1 - Kế hoạch xây dựng pipeline train PPO

> **Lưu ý phạm vi:** M9.1 validate pipeline PPO của Lớp 2 trên V0 path Indoor
> Hotspot có kiểm soát. M9.1 không chứng minh Viettel-like core parity cuối
> cùng, multi-scenario support, chất lượng model hoặc V0 đã hoàn thành.

## 1. Mục tiêu

M9.1 xây dựng và kiểm tra pipeline train PPO cho Reactive Agent V0.

Mục tiêu của M9.1 là xác nhận toàn bộ pipeline đã nối đúng:

```text
Cấu hình train
  -> Môi trường V0 Gymnasium
  -> Stable-Baselines3 PPO
  -> Log và metrics
  -> Lưu checkpoint
  -> Load checkpoint
  -> Agent dự đoán action
```

M9.1 chưa dùng để train ra model tốt. Kết quả tiny train cũng không được dùng để
kết luận agent đã học tốt hoặc reward đã tăng.

Trên máy cá nhân chỉ được chạy một tiny smoke-train rất nhỏ để kiểm tra pipeline.
Full training, tuning và các thử nghiệm nhiều seed thuộc M9.2 và phải chạy trên
máy train từ xa.

---

## 2. Phạm vi M9.1

### Công việc thực hiện

- Tạo cấu hình tiny train dành cho máy cá nhân.
- Xây dựng pipeline train PPO có thể tái sử dụng.
- Kết nối môi trường V0 hiện tại với Stable-Baselines3.
- Ghi lại cấu hình, log và metrics của mỗi lần chạy.
- Lưu model checkpoint.
- Load lại checkpoint và thử cho agent dự đoán action.
- Xử lý seed để các episode không bị lặp lại.
- Viết test cho training pipeline.
- Viết hướng dẫn chạy tiny smoke-train.

### Công việc chưa thực hiện

- Full training.
- Tuning hyperparameter.
- Train nhiều seed.
- Chọn model tốt nhất.
- Kết luận model train ổn định hoặc reward tăng.
- So sánh PPO với các static baseline của M8.
- Đánh giá model theo phạm vi M10.

---

## 3. Phân tích training pipeline cũ

Trong thư mục `src/legacy` có hai cách train khác nhau.

### 3.1 Quy trình dùng Stable-Baselines3

File `src/legacy/train.py` dùng Stable-Baselines3 PPO theo luồng:

```text
TelecomEnv
  -> PPO("MlpPolicy")
  -> Callback ghi log
  -> model.learn()
  -> model.save()
```

Đây là ý tưởng chính nên giữ lại cho M9.1:

- Dùng thư viện PPO đã hoàn thiện.
- Lấy metrics từ `info` của môi trường.
- Train không cần giao diện.
- Lưu model sau khi train.

Tuy nhiên, cách triển khai cũ cần được cải tiến để dễ kiểm tra và dễ tái lập kết
quả hơn.

### 3.2 Quy trình PPO tự viết

Các file `src/legacy/main.py` và `src/legacy/rl_agent.py` thử tự xây dựng PPO
bằng PyTorch.

Không dùng lại pipeline này trong M9.1 vì:

- Phần cập nhật PPO chưa được viết hoàn chỉnh.
- Chưa có phần tính GAE và cập nhật Actor/Critic.
- Agent bỏ qua reward do môi trường trả về.
- Solar power được random bên trong agent thay vì lấy từ môi trường.
- Action cũ là continuous action cho từng cell.
- V0 hiện tại dùng discrete joint action.
- Cấu trúc state cũ không còn khớp với V0 hiện tại.

M9.1 sẽ dùng Stable-Baselines3 PPO và môi trường V0 hiện tại.

---

## 4. Những điểm cần cải tiến so với legacy

### 4.1 Không tự động load model cũ

Legacy tự động load model nếu tìm thấy file model cũ. Việc này dễ làm một lần
train mới vô tình nối tiếp một experiment khác.

Trong M9.1:

- Mỗi lần chạy luôn tạo một run mới.
- Không tự động tìm và load model cũ.
- Chưa hỗ trợ resume training.

### 4.2 Mỗi run có thư mục artifact riêng

Legacy ghi dữ liệu của nhiều lần chạy vào chung một số file log.

M9.1 sẽ tách artifact của từng run:

```text
artifacts/m9_1/<run_id>/
  manifest.json
  metrics.csv
  model.zip
  vec_normalize.pkl
```

Trong đó:

- `manifest.json`: lưu thông tin và cấu hình của run.
- `metrics.csv`: lưu metrics trong lúc tiny train.
- `model.zip`: lưu PPO model.
- `vec_normalize.pkl`: lưu trạng thái chuẩn hóa observation.

Manifest nên chứa:

- Run ID và thời gian chạy.
- Scenario và seed.
- Hyperparameter của PPO.
- Kích thước observation.
- Kích thước và mapping của action space.
- Cấu hình simulator.
- Phiên bản các thư viện quan trọng.
- Git commit nếu lấy được.

### 4.3 Ghi metrics rõ ràng và gọn

Legacy mở file rồi ghi thêm dữ liệu ở mỗi step. Cách này khó quản lý khi có
nhiều run.

M9.1 sẽ dùng callback riêng để ghi metrics vào file của từng run.

Các metrics cần ghi:

- Timestep.
- Reward.
- Action index.
- Power level và operation mode.
- Energy consumption và energy saving.
- Latency và drop-call risk.
- QoS violation penalty.
- Switching penalty.

### 4.4 Xử lý seed giữa các episode

Simulator V0 hiện tại tạo episode từ seed đang được lưu. Khi Stable-Baselines3
tự reset môi trường mà không truyền seed mới, episode tiếp theo có thể lặp lại
episode trước.

Điều này nguy hiểm vì agent có thể học thuộc một trajectory.

M9.1 cần một cách quản lý seed dành riêng cho training:

- Một experiment seed sinh ra một chuỗi episode seed cố định.
- Các episode liên tiếp dùng seed khác nhau.
- Chạy lại cùng experiment seed sẽ sinh lại đúng chuỗi episode seed cũ.
- Không làm thay đổi tính deterministic của M7 và M8.
- Seed dùng cho training phải tách riêng với seed đánh giá sau này.

### 4.5 Chuẩn hóa observation

Observation V0 chứa nhiều giá trị có scale rất khác nhau:

- Các tỷ lệ trong khoảng `0-1`.
- RSRP là số âm.
- SINR, latency và solar power có thể lớn hơn nhiều.

M9.1 dự kiến dùng `VecNormalize` của Stable-Baselines3:

```text
Chuẩn hóa observation = bật
Chuẩn hóa reward      = tắt
```

Reward không được chuẩn hóa để giữ nguyên ý nghĩa của reward function V0.

Khi lưu model phải lưu cả trạng thái `VecNormalize`. Khi load model để dự đoán
cũng phải load lại trạng thái này.

---

## 5. Kiến trúc M9.1 đề xuất

```text
Cấu hình tiny train
        |
        v
Factory môi trường huấn luyện
  V0GymEnv
  -> quản lý episode seed
  -> Monitor
  -> VecNormalize
        |
        v
Stable-Baselines3 PPO
  MlpPolicy
  Discrete(33) actions
        |
        +--> Callback ghi metrics
        |
        v
Artifact riêng của run
        |
        v
Load lại model và VecNormalize
        |
        v
Kiểm tra agent dự đoán action
```

### Các quyết định chính

- Dùng Stable-Baselines3 PPO.
- Không tự viết lại thuật toán PPO.
- Dùng `V0GymEnv` hiện tại.
- Không dùng lại `TelecomEnv` của legacy.
- Giữ discrete joint action hiện tại.
- Dùng reward do môi trường V0 trả về.
- Không tính lại reward bên trong agent.
- Tiny train chỉ dùng một environment và CPU.
- Không tự động resume từ checkpoint cũ.
- M9.1 không tạo luồng chạy full training.

---

## 6. Cấu hình tiny smoke-train đề xuất

Tiny smoke-train chỉ dùng để kiểm tra pipeline. Đây không phải kết quả nghiên
cứu và không dùng để đánh giá chất lượng model.

Cấu hình ban đầu đề xuất:

```text
algorithm       = PPO
policy          = MlpPolicy
device          = cpu
n_envs          = 1
seed            = 42
total_timesteps = 128
n_steps         = 64
batch_size      = 32
learning_rate   = 0.0003
gamma           = 0.99
```

Phải giảm cả `total_timesteps` và `n_steps`.

Stable-Baselines3 cần thu thập đủ một rollout trước khi cập nhật PPO. Nếu chỉ
đặt `total_timesteps=128` nhưng vẫn giữ `n_steps=2048`, pipeline vẫn chạy ít
nhất 2048 step.

Tiny train phải:

- Thực hiện được ít nhất một lần cập nhật PPO.
- Sinh đủ artifact.
- Kết thúc nhanh trên máy cá nhân.

---

## 7. Kế hoạch triển khai

### Bước 1 - Tạo cấu hình training

- Tạo cấu hình tiny train rõ ràng.
- Kiểm tra `batch_size` phù hợp với rollout buffer.
- Tách cấu hình tiny khỏi cấu hình full train trong tương lai.
- Chỉ cho phép chạy tiny profile trong M9.1.

### Bước 2 - Tạo factory môi trường huấn luyện

- Tạo `V0GymEnv` bằng factory hiện tại.
- Thêm cách quản lý episode seed dành cho training.
- Bọc môi trường bằng `Monitor`.
- Bọc vectorized environment bằng `VecNormalize`.
- Không thay đổi observation và action contract hiện tại.

### Bước 3 - Tạo runner huấn luyện PPO

- Khởi tạo Stable-Baselines3 PPO từ cấu hình tiny.
- Truyền seed rõ ràng cho PPO.
- Chạy tiny learning loop.
- Lưu model và trạng thái chuẩn hóa observation.
- Không tìm hoặc load model cũ tự động.

### Bước 4 - Ghi metrics và manifest

- Tạo thư mục riêng cho mỗi run.
- Ghi metrics từ `info` của môi trường V0.
- Ghi manifest mô tả cấu hình và artifact.
- Không đưa log và artifact sinh ra vào Git.

### Bước 5 - Kiểm tra load checkpoint

- Tạo lại môi trường dùng cho inference.
- Load trạng thái `VecNormalize`.
- Load PPO model.
- Cho agent dự đoán ít nhất một action.
- Kiểm tra action thuộc action space V0.

### Bước 6 - Viết test

- Kiểm tra cấu hình tiny hợp lệ.
- Kiểm tra `n_steps` và `batch_size` phù hợp.
- Kiểm tra chuỗi episode seed có thể tái lập.
- Kiểm tra hai episode liên tiếp không dùng cùng seed.
- Kiểm tra tiny train sinh đủ artifact.
- Kiểm tra model và `VecNormalize` load lại được.
- Kiểm tra model dự đoán action hợp lệ.
- Đảm bảo toàn bộ test hiện tại vẫn pass.

### Bước 7 - Viết hướng dẫn sử dụng

- Thêm lệnh chạy tiny smoke-train vào README.
- Ghi rõ đây chỉ là bước kiểm tra pipeline M9.1.
- Ghi rõ kết quả tiny train không thể hiện chất lượng model.
- Không thêm lệnh chạy full training trong M9.1.

---

## 8. Cách kiểm tra M9.1

M9.1 kiểm tra pipeline đã hoạt động đúng. M9.1 chưa kiểm tra model có học tốt
hay không.

### Các kiểm tra bắt buộc

- Tạo môi trường thành công.
- PPO nhận được observation và action hợp lệ.
- PPO hoàn thành ít nhất một lần cập nhật.
- Không có observation, reward hoặc metrics bị NaN hay vô hạn.
- Sinh được model checkpoint.
- Sinh được trạng thái chuẩn hóa observation.
- Sinh được metrics và manifest.
- Load lại được model và trạng thái chuẩn hóa.
- Model đã load dự đoán được action hợp lệ.
- Tiny train luôn giữ kích thước rất nhỏ.

### Các kiểm tra để lại cho M9.2

- Train dài hạn có ổn định hay không.
- Reward có cải thiện theo thời gian hay không.
- Kết quả trên nhiều seed.
- Chọn checkpoint tốt nhất.
- Tuning hyperparameter.
- Kiểm tra policy collapse và reward hacking.

---

## 9. Rủi ro và cách xử lý

### Episode bị lặp lại

Rủi ro: PPO train nhiều lần trên cùng một trajectory.

Cách xử lý: tạo chuỗi episode seed có thể tái lập nhưng không lặp giữa các
episode liên tiếp.

### Vô tình chạy train lớn trên máy cá nhân

Rủi ro: chạy nhầm một job train dài trên máy cá nhân.

Cách xử lý: M9.1 chỉ cung cấp luồng tiny train với các giá trị nhỏ. Luồng full
training chỉ được xây dựng và chạy trong M9.2.

### Cấu hình tiny nhưng vẫn chạy nhiều step

Rủi ro: `total_timesteps` nhỏ nhưng `n_steps` vẫn lớn.

Cách xử lý: kiểm tra toàn bộ cấu hình tiny trước khi train, đặc biệt là
`total_timesteps`, `n_steps` và `batch_size`.

### Load model nhưng quên trạng thái chuẩn hóa

Rủi ro: model nhận observation khác scale so với lúc train.

Cách xử lý: luôn lưu `VecNormalize` cùng model và yêu cầu load cả hai khi
inference.

### Hiểu nhầm kết quả tiny train

Rủi ro: reward từ tiny train bị dùng để kết luận model đã học tốt.

Cách xử lý: ghi rõ mọi output của M9.1 chỉ là artifact kiểm tra pipeline. Việc
đánh giá chất lượng training thuộc M9.2.

---

## 10. Điều kiện hoàn thành M9.1

M9.1 hoàn thành khi:

1. Tiny PPO pipeline thực hiện được ít nhất một lần cập nhật PPO.
2. Tiny run kết thúc nhanh trên máy cá nhân.
3. Mỗi run sinh được model, trạng thái chuẩn hóa, metrics và manifest riêng.
4. Load lại được model và trạng thái chuẩn hóa.
5. Model đã load dự đoán được một action V0 hợp lệ.
6. Các episode training dùng seed khác nhau nhưng vẫn có thể tái lập.
7. Test M9.1 và toàn bộ test V0 hiện tại đều pass.
8. Không chạy full training hoặc experiment thuộc M9.2.

Hoàn thành M9.1 chỉ chứng minh pipeline train đã được nối đúng. Nó chưa chứng
minh Reactive PPO đã hội tụ hoặc tốt hơn các static baseline của M8.
