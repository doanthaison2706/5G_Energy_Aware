# M9.2 - Kế hoạch full training PPO

> **Lưu ý phạm vi:** M9.2 đánh giá chất lượng huấn luyện Reactive PPO trên V0
> path Indoor Hotspot có kiểm soát. Chỉ hoàn thành M9.2 chưa đủ để hoàn thành
> V0: vẫn cần M10 baseline comparison và tài liệu core limitation. M9.2 cũng
> không chứng minh multi-scenario support hoặc Viettel-like parity đầy đủ.

## 1. Mục tiêu

M9.2 tiếp tục pipeline PPO đã được kiểm tra trong M9.1 để train Reactive Agent
V0 trên máy train từ xa.

Mục tiêu của M9.2 là xác nhận:

```text
Pipeline M9.1
  -> Full training
  -> Đánh giá định kỳ trên seed riêng
  -> Tuning hyperparameter
  -> Train nhiều seed
  -> Chọn checkpoint tốt nhất
  -> Bàn giao model cho M10
```

M9.2 tập trung vào chất lượng và độ ổn định của quá trình training. So sánh
chính thức PPO với các static baseline của M8 thuộc M10.

---

## 2. Phạm vi M9.2

### Công việc thực hiện

- Tạo cấu hình full training riêng với tiny training của M9.1.
- Chạy training dài hạn trên máy train từ xa.
- Lưu checkpoint định kỳ trong quá trình train.
- Đánh giá checkpoint bằng tập seed riêng.
- Ghi metrics tổng hợp theo episode và lần đánh giá.
- Kiểm tra reward có cải thiện và training có ổn định.
- Kiểm tra policy collapse và reward hacking.
- Tuning một số hyperparameter PPO.
- Train cấu hình tốt nhất trên nhiều seed.
- Chọn model và trạng thái chuẩn hóa tốt nhất để bàn giao cho M10.

### Công việc chưa thực hiện

- Thay đổi observation hoặc action contract của V0.
- Thay đổi reward để làm kết quả training tốt hơn.
- Train trên máy cá nhân.
- Đánh giá chính thức PPO với các static baseline của M8.
- Kết luận Reactive Agent V0 đã vượt baseline.
- Thực hiện các nội dung thuộc V1 hoặc V2.

---

## 3. Phần kế thừa từ M9.1

M9.2 tiếp tục sử dụng các thành phần đã được kiểm tra trong M9.1:

- Môi trường Gymnasium V0 hiện tại.
- Stable-Baselines3 PPO với `MlpPolicy`.
- Discrete joint action gồm 33 action.
- Chuỗi episode seed khác nhau nhưng có thể tái lập.
- `VecNormalize` để chuẩn hóa observation.
- Reward không được chuẩn hóa.
- Metrics lấy từ `info` của môi trường.
- Mỗi run có thư mục artifact riêng.
- Model luôn được lưu cùng trạng thái `VecNormalize`.

Tiny pipeline của M9.1 vẫn được giữ để chạy smoke test trên máy cá nhân. Full
training của M9.2 dùng runner và cấu hình riêng.

---

## 4. Các quyết định chính

### 4.1 Tách seed training và seed đánh giá

Seed dùng để đánh giá không được xuất hiện trong training.

- Training seed dùng để sinh các episode trong quá trình học.
- Evaluation seed là một tập cố định dùng để so sánh các checkpoint.
- Các experiment phải dùng cùng tập evaluation seed để kết quả có thể so sánh.

### 4.2 Chọn checkpoint bằng đánh giá

Không chọn model dựa trên training reward.

Checkpoint tốt nhất được chọn dựa trên:

- Reward trung bình trên evaluation seed.
- QoS violation không tăng bất thường.
- Kết quả ổn định giữa các evaluation seed.
- Policy không collapse về một action không hợp lý.

### 4.3 Ghi metrics tổng hợp

M9.1 ghi metrics từng step để kiểm tra pipeline. Full training dài hạn không nên
ghi toàn bộ từng step vì artifact sẽ quá lớn.

M9.2 ghi metrics tổng hợp:

- Episode reward.
- Evaluation reward trung bình và độ lệch chuẩn.
- Energy consumption và energy saving.
- QoS violation.
- Latency và drop-call risk.
- Switching frequency.
- Action distribution.

### 4.4 Không tự động resume

Mỗi lần chạy mặc định tạo một run mới.

Resume training chỉ được thực hiện khi người chạy chỉ định rõ checkpoint và
trạng thái `VecNormalize` cần dùng.

---

## 5. Kiến trúc M9.2 đề xuất

```text
Cấu hình experiment
        |
        v
Các môi trường huấn luyện
  -> quản lý training seed
  -> Monitor
  -> VecNormalize
        |
        v
Stable-Baselines3 PPO
        |
        +--> Lưu checkpoint định kỳ
        |
        +--> Ghi training metrics
        |
        v
Các môi trường đánh giá
  -> dùng evaluation seed riêng
  -> không cập nhật VecNormalize
        |
        +--> Ghi evaluation metrics
        |
        v
Chọn checkpoint tốt nhất
```

Artifact đề xuất cho mỗi run:

```text
artifacts/m9_2/<experiment_id>/<run_id>/
  manifest.json
  train_metrics.csv
  eval_metrics.csv
  checkpoints/
  best_model.zip
  best_vec_normalize.pkl
  final_model.zip
  final_vec_normalize.pkl
```

---

## 6. Cấu hình experiment ban đầu

### Lần chạy calibration

Calibration run dùng để kiểm tra full training pipeline trước khi tuning:

```text
training seeds   = 1
evaluation seeds = 5
total timesteps  = 100000
eval interval    = 10000
n_envs           = 4
```

Calibration run cần xác nhận:

- Full training chạy hết.
- Checkpoint và metrics được tạo đúng.
- Evaluation reward có xu hướng hợp lý.
- Policy không bị collapse sớm.
- Thời gian chạy và dung lượng artifact phù hợp.

### Lần chạy tuning

Chỉ bắt đầu tuning sau khi calibration run hợp lệ.

Các hyperparameter có thể tuning:

- Learning rate.
- Rollout steps.
- Batch size.
- Gamma.
- GAE lambda.
- Clip range.
- Entropy coefficient.
- Số PPO epoch.

Không tuning reward weight trong M9.2.

Reward dùng QoS penalty cap cố định `5.0`. Latency outage khoảng `5000 ms` vẫn
được giữ trong metrics, nhưng không làm QoS penalty dùng trong reward tăng vượt
cap. Với `beta_qos_penalty = 2.0`, reward outage dự kiến nằm khoảng `-10` thay
vì tạo outlier hàng trăm đơn vị âm.

### Lần chạy đầy đủ trên nhiều seed

Cấu hình tốt nhất sau tuning được train trên nhiều seed:

```text
training seeds  = ít nhất 5
total timesteps = 500000 đến 1000000 mỗi seed
checkpoint      = mỗi 25000 đến 50000 timesteps
```

Các giá trị trên là cấu hình khởi đầu và có thể điều chỉnh sau calibration run.

---

## 7. Kế hoạch triển khai

### Bước 1 - Tạo cấu hình full training

- Tách cấu hình M9.2 khỏi tiny config của M9.1.
- Kiểm tra các giá trị PPO hợp lệ.
- Khai báo rõ training seed, evaluation seed và số environment.
- Ghi toàn bộ cấu hình vào manifest.

### Bước 2 - Tạo runner huấn luyện đầy đủ

- Tái sử dụng environment factory và seed wrapper từ M9.1.
- Hỗ trợ nhiều training environment.
- Khởi tạo PPO bằng cấu hình experiment.
- Không tự động load model cũ.

### Bước 3 - Thêm checkpoint và đánh giá

- Lưu model và `VecNormalize` định kỳ.
- Tạo evaluation environment riêng.
- Không cập nhật thống kê chuẩn hóa trong lúc evaluation.
- Ghi metrics tổng hợp cho mỗi lần evaluation.
- Chọn và lưu checkpoint tốt nhất.

### Bước 4 - Chạy hiệu chỉnh

- Chạy một experiment nhỏ trên máy train từ xa.
- Kiểm tra reward, QoS, action distribution và artifact.
- Xác nhận policy không chỉ học một action cố định không hợp lý.
- Chỉ tiếp tục tuning khi calibration run hợp lệ.

### Bước 5 - Tinh chỉnh hyperparameter

- Chạy một số cấu hình PPO có giới hạn.
- Dùng cùng evaluation seed cho mọi experiment.
- Loại cấu hình không ổn định hoặc có QoS xấu.
- Chọn cấu hình tốt nhất cho full multi-seed run.

### Bước 6 - Huấn luyện trên nhiều seed

- Train cấu hình đã chọn trên ít nhất 5 seed.
- Tổng hợp reward và metrics giữa các seed.
- Kiểm tra variance và các run bất thường.
- Chọn checkpoint chính thức để bàn giao cho M10.

### Bước 7 - Viết hướng dẫn sử dụng

- Thêm lệnh chạy calibration, tuning và full training.
- Ghi rõ full training phải chạy trên máy train từ xa.
- Ghi cách resume một run khi cần.
- Ghi cách load model và `VecNormalize` để đánh giá.

---

## 8. Cách kiểm tra M9.2

### Các kiểm tra tự động

- Cấu hình full training hợp lệ.
- Training seed và evaluation seed không trùng nhau.
- Checkpoint được lưu cùng `VecNormalize`.
- Checkpoint đã lưu load lại được.
- Evaluation không cập nhật trạng thái chuẩn hóa.
- Metrics và manifest được tạo đầy đủ.
- Resume chỉ chạy khi được chỉ định rõ.

Các test tự động chỉ dùng cấu hình nhỏ. Không chạy full training trong CI hoặc
trên máy cá nhân.

### Các kiểm tra từ experiment

- Reward evaluation không bị giảm liên tục.
- Không có observation, reward hoặc metrics bị NaN hay vô hạn.
- Kết quả không phụ thuộc vào một training seed duy nhất.
- Policy không collapse về một action không hợp lý.
- Reward tăng không đi kèm QoS xấu bất thường.
- Checkpoint tốt nhất hoạt động ổn định trên evaluation seed.

---

## 9. Rủi ro và cách xử lý

### Policy chỉ học một action cố định

Rủi ro: một static action có thể đã đủ tốt trong scenario hiện tại.

Cách xử lý: theo dõi action distribution và kiểm tra action của policy trên các
trạng thái traffic khác nhau trước khi tuning lớn.

### Reward tăng nhưng QoS xấu

Rủi ro: agent tối ưu energy saving nhưng gây QoS violation.

Cách xử lý: chọn checkpoint bằng cả reward và metrics QoS, không chỉ dùng reward
trung bình.

### Overfit vào training seed

Rủi ro: model hoạt động tốt trên episode đã thấy nhưng kém trên seed mới.

Cách xử lý: tách evaluation seed cố định và train cấu hình cuối trên nhiều seed.

### Artifact quá lớn

Rủi ro: ghi metrics từng step và lưu checkpoint quá thường xuyên làm đầy ổ đĩa.

Cách xử lý: ghi metrics tổng hợp và chỉ giữ các checkpoint cần thiết.

### Load model sai trạng thái chuẩn hóa

Rủi ro: model được load cùng một `VecNormalize` không đúng run hoặc checkpoint.

Cách xử lý: luôn lưu model và `VecNormalize` thành cặp, đồng thời ghi đường dẫn
và thông tin checkpoint trong manifest.

---

## 10. Điều kiện hoàn thành M9.2

M9.2 hoàn thành khi:

1. Full training runner chạy ổn định trên máy train từ xa.
2. Calibration run hoàn thành và không phát hiện lỗi pipeline.
3. Mỗi run sinh đủ checkpoint, metrics và manifest.
4. Checkpoint load lại được cùng trạng thái `VecNormalize`.
5. Evaluation dùng seed riêng và có thể tái lập.
6. Đã thực hiện tuning có giới hạn và chọn được cấu hình PPO phù hợp.
7. Cấu hình cuối được train trên ít nhất 5 seed.
8. Không có NaN, policy collapse hoặc reward hacking chưa được giải thích.
9. Chọn được checkpoint chính thức để bàn giao cho M10.
10. Toàn bộ test hiện tại và test M9.2 đều pass.

Hoàn thành M9.2 chứng minh Reactive PPO có thể được train ổn định và tạo ra một
model phù hợp để đánh giá. Việc kết luận model có vượt static baseline hay
không thuộc M10.
