# M9 - Xác Nhận Và Phân Tích Kết Quả

> **Lưu ý phạm vi:** Báo cáo này là bằng chứng cho pipeline và một calibration
> run trên Indoor Hotspot. Báo cáo không chứng minh V0 đã hoàn thành, PPO vượt
> baseline, multi-scenario đã được hỗ trợ hoặc Telecom Core đã đạt Viettel-like
> parity đầy đủ.

## 1. Phạm vi xác nhận

Bao cao nay tong hop cac artifact M9 hien co tai ngay 2026-06-13:

- 3 tiny smoke run M9.1.
- 1 calibration run M9.2 hoan tat tren Colab.
- Khong chay lai full training pipeline.
- Cac phep kiem tra bo sung chi doc artifact, tong hop CSV, doc metadata model va
  chay test suite hien tai.

Du lieu tho:

- `artifacts/m9_1/<run_id>/metrics.csv`
- `artifacts/m9_2/calibration_colab/20260612T021042Z_6e5aa8c5/train_metrics.csv`
- `artifacts/m9_2/calibration_colab/20260612T021042Z_6e5aa8c5/eval_metrics.csv`
- `artifacts/m9_2/calibration_colab/20260612T021042Z_6e5aa8c5/manifest.json`

## 2. Kết luận điều hành

### M9.1

M9.1 dat muc tieu smoke validation:

- Ca 3 run deu train 128 timestep, ghi 128 dong metric va sinh du model cung
  `VecNormalize`.
- Model metadata xac nhan observation co 11 chieu va action space co 33 action.
- Ca 3 `metrics.csv` giong het nhau theo SHA-256, xac nhan tinh tai lap cua duong
  du lieu va seed cho smoke run.
- Hai run sau co policy weights giong het nhau; run dau dung git commit cu hon.

Ket qua M9.1 khong duoc dung de danh gia chat luong policy, dung voi pham vi tai
lieu M9.1.

### M9.2 calibration

Calibration run `20260612T021042Z_6e5aa8c5` hop le:

- Manifest co `status=completed`.
- Cau hinh muc tieu la 100,000 timestep; PPO hoan tat 106,496 timestep do rollout
  size la `4 x 2048 = 8192`.
- Co 10 lan evaluation, 4 cap checkpoint, best/final model va best/final
  `VecNormalize`.
- Best model duoc luu tai timestep 60,000 voi mean reward `244.554`.
- Khong co metric NaN hoac vo han.

Policy đã học rõ ràng:

- Evaluation reward tang tu `179.614` tai 10k len `244.554` tai best 60k:
  tang `36.16%`.
- Energy saving tang tu `286.984 W` len `358.786 W`: tang `25.02%`.
- Training reward trung binh theo cua so 10k tang tu `-67.347` len `208.459`.
- Training QoS violation giam tu `25.438` xuong `0.656` step moi episode.
- Khong con episode training am sau moc 20k-30k.

Calibration du dieu kien de xac nhan full-training runner va chuyen sang tuning.
Tuy nhien, ket qua hien co chua du de danh dau toan bo M9.2 hoan thanh, vi chua
co tuning run va full multi-seed run toi thieu 5 training seed.

## 3. Kiểm kê artifact

### M9.1

| Run ID | Git commit | Timesteps | Metric rows | Predicted action |
|---|---:|---:|---:|---:|
| `20260609T155101Z_fd2a4b35` | `44edea8` | 128 | 128 | 1 |
| `20260610T115847Z_a279c910` | `a49a0ea` | 128 | 128 | 1 |
| `20260610T120010Z_d6afebb5` | `a49a0ea` | 128 | 128 | 1 |

Moi run co:

- `manifest.json`
- `metrics.csv`
- `model.zip`
- `vec_normalize.pkl`

Ba file `metrics.csv` co cung SHA-256:

```text
8ef5b97283d41e9047a6b5dbd6a92cebc5fb235e29f1e544f7536d66ded8a3c0
```

### M9.2

Run: `calibration_colab/20260612T021042Z_6e5aa8c5`

| Thanh phan | Trang thai |
|---|---|
| Manifest | Completed |
| Train metrics | 352 completed episodes |
| Evaluation metrics | 10 evaluation moc, 5 episode moi moc |
| Checkpoints | 25k, 50k, 75k, 100k; moi model co `VecNormalize` |
| Best model | Timestep 60k |
| Final model | Timestep 106,496 |
| Artifact size | Khoang 1.3 MB |

## 4. Kết quả M9.1

Ba run co cung metric tong hop:

| Metric | Gia tri |
|---|---:|
| Steps | 128 |
| Mean reward | -15.751 |
| Min reward | -299.413 |
| Max reward | 0.965 |
| Negative reward steps | 7 |
| Mean consumption | 288.460 W |
| Mean energy saving | 311.540 W |
| Mean latency | 279.000 ms |
| Max latency | 4999.468 ms |
| QoS violation steps | 7 |
| Switching steps | 128 |
| Unique actions observed | 32 / 33 |

Reward M9.1 không thể so sánh trực tiếp với M9.2. Các M9.1 run trên commit cũ
chua co `qos_penalty_cap=5.0`, nen outage tao reward am rat lon. M9.2 chay sau
commit sua reward cliff va co cap QoS penalty dung theo environment spec.

M9.1 xac nhan pipeline noi dung, seed, logging, save/load va action contract;
khong xac nhan policy da hoc tot.

## 5. Cấu hình calibration M9.2

| Nhom | Gia tri |
|---|---|
| Scenario | `indoor_hotspot` |
| Training seed | 42 |
| Derived environment seeds | 3444837047, 3329053876, 955475868, 2541583436 |
| Evaluation seeds | 10001, 10002, 10003, 10004, 10005 |
| Environments | 4 |
| Requested timesteps | 100,000 |
| Actual timesteps | 106,496 |
| Evaluation interval | 10,000 |
| Checkpoint interval | 25,000 |
| Rollout steps | 2,048 |
| Batch size | 64 |
| Learning rate | 0.0003 |
| Gamma / GAE lambda | 0.99 / 0.95 |
| Clip range | 0.2 |
| Entropy coefficient | 0.0 |
| PPO epochs | 10 |

Training và evaluation seed được tách biệt đúng theo kế hoạch M9.2.

## 6. Toàn bộ kết quả evaluation M9.2

Moi moc gom 5 episode, tong 1,500 step. `Switch rate` la ty le step co switching
penalty. `Top share` la ty le cua action xuat hien nhieu nhat.

| Step | Mean reward | Std | Min | Max | Saving W | Avg latency ms | QoS steps | Switch rate | Top action/share |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10k | 179.614 | 7.197 | 173.138 | 192.880 | 286.984 | 6.076 | 1 | 71.67% | 15 / 10.00% |
| 20k | 221.136 | 3.242 | 217.646 | 226.282 | 342.672 | 6.076 | 1 | 70.40% | 14 / 21.33% |
| 30k | 233.457 | 4.757 | 227.789 | 241.334 | 347.448 | 6.076 | 1 | 48.53% | 14 / 26.80% |
| 40k | 243.795 | 3.807 | 237.438 | 248.302 | 353.214 | 6.076 | 1 | 31.80% | 14 / 56.93% |
| 50k | 233.846 | 4.746 | 225.820 | 240.341 | 350.162 | 6.076 | 1 | 51.60% | 14 / 24.27% |
| **60k** | **244.554** | 4.446 | 235.822 | 248.139 | 358.786 | 6.076 | 1 | 38.20% | 14 / 52.67% |
| 70k | 242.920 | 4.804 | 233.663 | 247.266 | 359.974 | 6.076 | 1 | 43.67% | 14 / 50.73% |
| 80k | 239.727 | 4.242 | 231.972 | 244.902 | 360.573 | 6.076 | 1 | 52.20% | 14 / 45.00% |
| 90k | 240.524 | 5.749 | 232.584 | 247.328 | 352.440 | 6.076 | 1 | 32.87% | 14 / 39.80% |
| 100k | 243.402 | **3.733** | 236.401 | 246.759 | **361.758** | 6.076 | 1 | 44.00% | 7 / 28.80% |

### Diễn giải evaluation

- Reward khong giam lien tuc; no tang nhanh den 40k, sau do dao dong trong vung
  `233.8-244.6`.
- Best reward tai 60k, nhung final 100k chi thap hon best `1.152` diem, tuong
  duong `0.47%`.
- Final model co energy saving cao nhat va reward std thap nhat.
- Best 60k co reward coefficient of variation khoang `1.82%`; final 100k khoang
  `1.53%`. Ket qua tren 5 evaluation seed kha on dinh.
- Correlation giua reward va energy saving tai 10 moc la `0.981`, cho thay reward
  cai thien chu yeu cung chieu voi energy saving.
- Correlation giua reward va switching steps la `-0.804`, cho thay switching
  penalty dang tac dong dung huong.
- QoS evaluation giu o 1 violation tren 1,500 step, tuong duong `0.067%`, tai ca
  10 moc. Max latency evaluation luon duoi `8.841 ms`.

### Reward theo từng evaluation seed

Thu tu episode trong artifact tuong ung voi seed `10001-10005`.

| Step | Seed 10001 | Seed 10002 | Seed 10003 | Seed 10004 | Seed 10005 |
|---:|---:|---:|---:|---:|---:|
| 10k | 176.201 | 173.138 | 192.880 | 181.366 | 174.485 |
| 20k | 217.646 | 226.282 | 223.223 | 218.140 | 220.388 |
| 30k | 233.286 | 235.342 | 229.533 | 241.334 | 227.789 |
| 40k | 243.184 | 242.980 | 248.302 | 237.438 | 247.069 |
| 50k | 240.341 | 232.803 | 225.820 | 234.240 | 236.028 |
| **60k** | **245.757** | **235.822** | **248.139** | **247.039** | **246.014** |
| 70k | 233.663 | 247.266 | 245.192 | 243.198 | 245.283 |
| 80k | 244.902 | 240.738 | 239.882 | 241.142 | 231.972 |
| 90k | 244.773 | 234.905 | 247.328 | 232.584 | 243.027 |
| 100k | 242.812 | 245.342 | 236.401 | 246.759 | 245.699 |

Khong co seed nao lien tuc cho reward thap o moi checkpoint. Seed 10002 la
episode thap nhat tai best 60k, nhung khoang cach voi mean chi khoang `8.732`
diem.

## 7. Diễn biến huấn luyện M9.2

`train_metrics.csv` chua 352 episode hoan tat, moi episode 300 step. Tong episode
step da log la 105,600. Phan con lai cua 106,496 timestep la cac episode dang do
khi training ket thuc, nen khong duoc ghi thanh episode row.

| Cua so | Episodes | Mean reward | Reward std | Saving W | Avg latency ms | QoS/episode | Switch/episode | Negative episodes |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0-10k | 32 | -67.347 | 62.623 | 305.791 | 411.918 | 25.438 | 291.375 | 27 |
| 10-20k | 32 | 31.715 | 44.915 | 300.339 | 246.978 | 15.219 | 291.156 | 10 |
| 20-30k | 36 | 108.361 | 35.510 | 301.697 | 130.493 | 7.722 | 290.000 | 0 |
| 30-40k | 32 | 141.155 | 24.158 | 304.568 | 77.899 | 4.688 | 290.406 | 0 |
| 40-50k | 32 | 172.271 | 14.549 | 308.476 | 35.180 | 1.906 | 289.094 | 0 |
| 50-60k | 36 | 185.099 | 7.997 | 312.100 | 20.441 | 0.917 | 288.222 | 0 |
| 60-70k | 32 | 195.018 | 7.452 | 318.936 | 14.410 | 0.500 | 285.750 | 0 |
| 70-80k | 32 | 196.050 | 9.446 | 325.685 | 16.045 | 0.906 | 284.094 | 0 |
| 80-90k | 36 | 203.457 | 9.788 | 331.388 | 16.248 | 0.639 | 284.028 | 0 |
| 90-100k | 32 | 208.459 | 9.795 | 337.449 | 14.383 | 0.656 | 281.312 | 0 |

### Diễn giải huấn luyện

- Reward training tang deu, variance giam manh va khong co collapse.
- Policy hoc tranh outage truoc, sau do tiep tuc toi uu energy saving.
- QoS violation giam khoang `97.4%` tu cua so dau den cua so 90-100k.
- Switching giam cham, tu khoang 291 xuong 281 step moi episode. Training policy
  van stochastic, nen switching training cao hon deterministic evaluation.
- Bon environment co mean reward tong the trong khoang `140.351-144.627`, khong
  co environment nao lech ro rang.

Thong ke toan training:

| Metric | Gia tri |
|---|---:|
| Mean episode reward | 142.600 |
| Reward std | 88.598 |
| Min / max episode reward | -199.537 / 225.496 |
| Negative episodes | 37 / 352 |
| Mean QoS violations | 5.472 / episode |
| Mean switching steps | 287.051 / episode |

Thong ke tong bi anh huong boi giai doan exploration dau run; cac cua so cuoi
phan anh policy sau khi da hoc ro hon.

## 8. Phân tích policy và action

Action index được giải mã bằng:

```text
power_level_index, mode_index = divmod(action_index, 3)
```

Trong do mode `0=Performance`, `1=Balanced`, `2=Green`.

### Xu hướng chính

- Tai 10k, deterministic evaluation dung 26 action va top action chi chiem 10%.
- Tai 60k, policy tap trung vao 7 action; action 14 chiem 52.67%.
- Action 14 la `power=0.4, Green`.
- Tai 100k, top action chuyen sang action 7: `power=0.2, Balanced`, chiem 28.8%.
- Average selected power giam tu `0.512` tai 10k xuong `0.284` tai 100k.

| Step | Avg power | Performance | Balanced | Green | Unique actions |
|---:|---:|---:|---:|---:|---:|
| 10k | 0.512 | 51.80% | 24.47% | 23.73% | 26 |
| 40k | 0.370 | 12.00% | 16.00% | 72.00% | 13 |
| 60k | 0.339 | 3.20% | 35.13% | 61.67% | 7 |
| 100k | 0.284 | 15.40% | 52.07% | 32.53% | 12 |

Policy không collapse hoàn toàn về một action duy nhất. Tuy nhiên, policy có
giai doan tap trung manh vao action 14. Dieu nay co the la hanh vi hop ly, nhung
van can doi chieu static action/baseline trong M10 de xac dinh Reactive PPO co
thuc su khai thac state hay chi tim duoc mot action gan-static tot.

## 9. Model tốt nhất và model cuối

### Model tốt nhất tại 60k

- Mean reward cao nhat: `244.554`.
- Energy saving: `358.786 W`.
- Switching rate: `38.20%`.
- Green mode: `61.67%`.
- Day la model duoc pipeline chon va luu thanh `best_model.zip`.

### Model cuối tại 106,496

- Evaluation gan nhat tai 100k co reward `243.402`, thap hon best `0.47%`.
- Energy saving cao hon best `2.971 W`.
- Reward std thap hon best.
- Switching rate cao hon best: `44.00%`.

### Checkpoint 40k

Checkpoint 40k khong duoc luu do checkpoint interval la 25k, nhung evaluation
40k co mot trade-off dang chu y:

- Reward `243.795`, chi thap hon best `0.31%`.
- Switching rate `31.80%`, thap hon best 6.4 diem phan tram.

Pipeline hien tai chon best model chi bang mean reward. Theo M9.2 plan, checkpoint
selection nen can nhac them QoS, variance va policy behavior. Voi artifact hien
co, best 60k la lua chon hop le theo implementation, nhung chua chac la lua
chon Pareto tot nhat neu switching la tieu chi quan trong.

## 10. QoS, reward hacking và giới hạn kết luận

### Dấu hiệu tích cực

- Reward tang khong di kem QoS xau hon.
- Evaluation QoS violation rat thap va on dinh.
- Training outage/QoS giam manh theo thoi gian.
- Policy khong collapse hoan toan ve mot action.
- Reward va energy saving cung tang, phu hop voi reward design.

### Điểm cần theo dõi

- Evaluation QoS metric gan nhu bat bien tai moi checkpoint. Tap 5 seed co the
  chua tao du stress de phan biet cac policy cong suat thap.
- Deterministic policy co xu huong gan-static tai mot so moc, dac biet 40k-80k.
- Switching rate deterministic van trong khoang `31.8%-52.2%`, con cao neu muc
  tieu van hanh yeu cau it thay doi action.
- Chi co mot training seed goc. Bon parallel environment la bon episode stream,
  khong thay the cho nhieu independent PPO training run.
- Chua co so sanh chinh thuc voi M8 static baseline; theo plan, viec nay thuoc
  M10.

Ket luan hop ly hien tai la: khong co bang chung ro rang ve reward hacking trong
calibration run, nhung chua du bang chung de loai tru policy gan-static hoac
overfit vao mot training run.

## 11. Đối chiếu điều kiện M9

### M9.1

| Dieu kien | Trang thai |
|---|---|
| Tiny PPO cap nhat va ket thuc | Dat |
| Sinh model, metrics, manifest, VecNormalize | Dat |
| Load model va du doan action hop le | Dat theo manifest/test pipeline |
| Seed va metrics tai lap | Dat |
| Khong chay full training trong M9.1 | Dat |

Ket luan: **M9.1 hoan thanh**.

### M9.2

| Dieu kien | Trang thai |
|---|---|
| Full-training runner chay on dinh | Dat voi calibration |
| Calibration run hoan thanh | Dat |
| Artifact/checkpoint/metrics day du | Dat |
| Evaluation seed rieng | Dat |
| Reward cai thien, khong NaN/collapse ro rang | Dat voi calibration |
| Tuning co gioi han | Chua co artifact |
| Train cau hinh cuoi tren it nhat 5 seed | Chua co artifact |
| Chon checkpoint chinh thuc ban giao M10 | Chua xac nhan |

Ket luan: **M9.2 calibration hoan thanh; toan bo M9.2 chua hoan thanh theo dieu
kien trong `M9_2_Full_Training_Plan.md`**.

## 12. Khả năng tái lập và bàn giao

- M9.2 artifact ghi dung git commit `bebecbc` va cac version:
  Stable-Baselines3 `2.8.0`, Gymnasium `1.2.3`, NumPy `2.0.2`, Torch
  `2.11.0+cu128`.
- Moi checkpoint co model va `VecNormalize` di kem.
- Metadata trong ZIP xac nhan best model o 60k, final model o 106,496 va cac
  checkpoint dung moc 25k/50k/75k/100k.
- M9.2 model khong load duoc trong local runtime NumPy `1.26.x` hien tai vi
  pickle tham chieu `numpy._core.numeric` cua NumPy 2.x. Day la van de tuong
  thich runtime, khong phai bang chung artifact bi hong.

Khi ban giao hoac danh gia M10, can dung environment khop manifest, dac biet
NumPy `2.0.2`, Stable-Baselines3 `2.8.0` va dung cap model/`VecNormalize`.

## 13. Xác nhận cuối

Ket qua hien co du de xac nhan:

1. Pipeline PPO M9.1 hoat dong, tai lap va sinh artifact dung.
2. Full-training calibration M9.2 hoat dong tren Colab.
3. Reactive PPO da hoc duoc policy co reward, energy saving va QoS tot dan theo
   training.
4. Best artifact hien tai la model tai 60k theo tieu chi mean evaluation reward.
5. Chua du co so de ket luan toan bo M9.2 hoan thanh hoac PPO vuot static
   baseline cho den khi co tuning, independent multi-seed run va danh gia M10.
