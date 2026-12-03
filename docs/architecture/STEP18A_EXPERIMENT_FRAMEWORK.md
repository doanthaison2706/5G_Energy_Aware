# Step18A · Thiết kế khung thí nghiệm Indoor Hotspot 5G

**Phạm vi.** Thiết kế mức vừa và pilot một episode. Core `energy5g_sim 0.2.0`, SRS 0.6.3, `configs/scenarios/indoor_train.json`. [Kiến trúc hiện hành](ARCHITECTURE.md) · [SRS hiện hành](../../3GPP/Hiện%20hành/SRS_Indoor.md)

## 1. Khảo sát hiện trạng

**[Quan sát]** Có **116 file trong `tests/`**, tổng **164.823.406 byte**, gồm 33 Python, 64 CSV, 6 NPZ và 13 cache bytecode. Năm script `diag_step*.py` đều ở `tests/simulator/integration/`. Riêng `_out/step13…17` có **53 CSV, 79.080.836 byte**. Kích thước là số byte theo `stat`. Trong bảng kiểm kê, step trước mũi tên tạo dữ liệu, các step sau mũi tên đọc trực tiếp theo mã. Step16 kiểm hash toàn bộ output step13–15 và step17 mở rộng tới step16.

| Đợt | File | Byte | Nguồn chính được dùng lại |
|---|---:|---:|---|
| 13 | 8 | 304.982 | Summary, gate step12, hash và drop (a) |
| 14 | 12 | 26.173.309 | KPI từng seed |
| 15 | 12 | 21.113.173 | KPI từng seed, gồm mốc pilot 18A |
| 16 | 11 | 30.979.647 | Kết cục cửa sổ T310 trong `cohorts.csv` |
| 17 | 10 | 509.725 | T1 đọc `baseline_check.csv` làm mốc T = ∞ |

<details>
<summary>Kiểm kê từng file trong tests/ · 116 dòng</summary>

| Đường dẫn từ gốc repo | Loại | Byte | Step hoặc nhóm test sử dụng |
|---|---|---:|---|
| `tests/architecture/__pycache__/test_architecture.cpython-312-pytest-9.0.3.pyc` | Cache Python | 6,093 | Cache của test_architecture.py |
| `tests/architecture/test_architecture.py` | Kiến trúc | 1,706 | T-ARCH-01, đã chạy ở 18A |
| `tests/simulator/conftest.py` | Fixture pytest | 1,227 | Các test simulator dùng Indoor/policy cục bộ |
| `tests/simulator/golden/__pycache__/test_connectivity_golden.cpython-312-pytest-9.0.3.pyc` | Cache Python | 21,343 | Cache của test_connectivity_golden.py |
| `tests/simulator/golden/__pycache__/test_design_golden.cpython-312-pytest-9.0.3.pyc` | Cache Python | 7,187 | Cache của test_design_golden.py |
| `tests/simulator/golden/__pycache__/test_link_golden.cpython-312-pytest-9.0.3.pyc` | Cache Python | 2,826 | Cache của test_link_golden.py |
| `tests/simulator/golden/__pycache__/test_scheduling_golden.cpython-312-pytest-9.0.3.pyc` | Cache Python | 4,536 | Cache của test_scheduling_golden.py |
| `tests/simulator/golden/test_connectivity_golden.py` | Golden pytest | 8,469 | Golden SRS trước freeze |
| `tests/simulator/golden/test_design_golden.py` | Golden pytest | 3,244 | Golden SRS trước freeze |
| `tests/simulator/golden/test_energy_golden.py` | Golden pytest | 3,946 | Golden SRS trước freeze |
| `tests/simulator/golden/test_link_golden.py` | Golden pytest | 1,786 | Golden SRS trước freeze |
| `tests/simulator/golden/test_mobility_golden.py` | Golden pytest | 1,373 | Golden SRS trước freeze |
| `tests/simulator/golden/test_scheduling_golden.py` | Golden pytest | 2,572 | Golden SRS trước freeze |
| `tests/simulator/integration/_out/step10/cells_b.csv` | Kết quả CSV | 9,973 | Step10 |
| `tests/simulator/integration/_out/step10/drops_a.csv` | Kết quả CSV | 491,544 | Step10 |
| `tests/simulator/integration/_out/step10/replay_c.csv` | Kết quả CSV | 193 | Step10 |
| `tests/simulator/integration/_out/step10/summary_b.csv` | Kết quả CSV | 3,126 | Step10 |
| `tests/simulator/integration/_out/step10/trace_C0_seed0.npz` | Trace NPZ | 14,105,286 | Step10 |
| `tests/simulator/integration/_out/step10/trace_C0_seed1.npz` | Trace NPZ | 14,065,308 | Step10 |
| `tests/simulator/integration/_out/step10/trace_C0_seed2.npz` | Trace NPZ | 14,032,916 | Step10 |
| `tests/simulator/integration/_out/step10/trace_C1_seed0.npz` | Trace NPZ | 14,034,419 | Step10 |
| `tests/simulator/integration/_out/step10/trace_C1_seed1.npz` | Trace NPZ | 14,005,155 | Step10 |
| `tests/simulator/integration/_out/step10/trace_C1_seed2.npz` | Trace NPZ | 13,985,209 | Step10 |
| `tests/simulator/integration/_out/step11/drops_a.csv` | Kết quả CSV | 550,929 | Step11 |
| `tests/simulator/integration/_out/step11/drops_b.csv` | Kết quả CSV | 1,012 | Step11 |
| `tests/simulator/integration/_out/step11/summary_b.csv` | Kết quả CSV | 6,258 | Step11 |
| `tests/simulator/integration/_out/step12/summary.csv` | Kết quả CSV | 397 | Step12 → 13, 14, 15 |
| `tests/simulator/integration/_out/step13/anomalies.csv` | Kết quả CSV | 5,620 | Step13 |
| `tests/simulator/integration/_out/step13/continuous.csv` | Kết quả CSV | 58,056 | Step13 |
| `tests/simulator/integration/_out/step13/drop_ratios.csv` | Kết quả CSV | 12,761 | Step13 |
| `tests/simulator/integration/_out/step13/drops_a.csv` | Kết quả CSV | 217,633 | Step13 → 14, 17 |
| `tests/simulator/integration/_out/step13/drops_b.csv` | Kết quả CSV | 633 | Step13 |
| `tests/simulator/integration/_out/step13/sha256.csv` | Kết quả CSV | 7,815 | Step13 → 14 |
| `tests/simulator/integration/_out/step13/step12_check.csv` | Kết quả CSV | 1,356 | Step13 → 14 |
| `tests/simulator/integration/_out/step13/summary.csv` | Kết quả CSV | 1,108 | Step13 → 14, 15 |
| `tests/simulator/integration/_out/step14/anomalies.csv` | Kết quả CSV | 41 | Step14 |
| `tests/simulator/integration/_out/step14/drop_a_metrics.csv` | Kết quả CSV | 3,930 | Step14 |
| `tests/simulator/integration/_out/step14/interference.csv` | Kết quả CSV | 18,628 | Step14 |
| `tests/simulator/integration/_out/step14/reset_design.csv` | Kết quả CSV | 16,772 | Step14 |
| `tests/simulator/integration/_out/step14/rlf_window_notes.csv` | Kết quả CSV | 344 | Step14 |
| `tests/simulator/integration/_out/step14/seed_variability.csv` | Kết quả CSV | 7,648 | Step14 |
| `tests/simulator/integration/_out/step14/seeds.csv` | Kết quả CSV | 14,089 | Step14 → 15, 17 |
| `tests/simulator/integration/_out/step14/sha256.csv` | Kết quả CSV | 7,815 | Step14 |
| `tests/simulator/integration/_out/step14/sinr_cdf.csv` | Kết quả CSV | 153,593 | Step14 |
| `tests/simulator/integration/_out/step14/step12_check.csv` | Kết quả CSV | 1,384 | Step14 |
| `tests/simulator/integration/_out/step14/summary.csv` | Kết quả CSV | 2,166 | Step14 |
| `tests/simulator/integration/_out/step14/weak_samples.csv` | Kết quả CSV | 25,946,899 | Step14 |
| `tests/simulator/integration/_out/step15/anomalies.csv` | Kết quả CSV | 48 | Step15 |
| `tests/simulator/integration/_out/step15/backlog.csv` | Kết quả CSV | 192,010 | Step15 |
| `tests/simulator/integration/_out/step15/baseline_check.csv` | Kết quả CSV | 15,336 | Step15 |
| `tests/simulator/integration/_out/step15/cdf.csv` | Kết quả CSV | 128,657 | Step15 |
| `tests/simulator/integration/_out/step15/energy_baselines.csv` | Kết quả CSV | 869 | Step15 |
| `tests/simulator/integration/_out/step15/prb.csv` | Kết quả CSV | 31,671 | Step15 |
| `tests/simulator/integration/_out/step15/seeds.csv` | Kết quả CSV | 41,033 | Step15 → 16, 17, 18A |
| `tests/simulator/integration/_out/step15/sha256.csv` | Kết quả CSV | 7,815 | Step15 |
| `tests/simulator/integration/_out/step15/summary.csv` | Kết quả CSV | 5,004 | Step15 |
| `tests/simulator/integration/_out/step15/time.csv` | Kết quả CSV | 103,161 | Step15 |
| `tests/simulator/integration/_out/step15/weak_samples.csv` | Kết quả CSV | 20,578,998 | Step15 |
| `tests/simulator/integration/_out/step15/weak_summary.csv` | Kết quả CSV | 8,571 | Step15 |
| `tests/simulator/integration/_out/step16/anomalies.csv` | Kết quả CSV | 75 | Step16 |
| `tests/simulator/integration/_out/step16/baseline_check.csv` | Kết quả CSV | 13,854 | Step16 |
| `tests/simulator/integration/_out/step16/cells_by_seed.csv` | Kết quả CSV | 13,610 | Step16 |
| `tests/simulator/integration/_out/step16/cells_summary.csv` | Kết quả CSV | 1,710 | Step16 |
| `tests/simulator/integration/_out/step16/cohorts.csv` | Kết quả CSV | 1,662 | Step16 → 17 |
| `tests/simulator/integration/_out/step16/sha256.csv` | Kết quả CSV | 13,903 | Step16 |
| `tests/simulator/integration/_out/step16/spearman.csv` | Kết quả CSV | 2,527 | Step16 |
| `tests/simulator/integration/_out/step16/t310_steps.csv` | Kết quả CSV | 18,692,845 | Step16 |
| `tests/simulator/integration/_out/step16/t310_summary.csv` | Kết quả CSV | 210,948 | Step16 |
| `tests/simulator/integration/_out/step16/t310_windows.csv` | Kết quả CSV | 3,612,598 | Step16 |
| `tests/simulator/integration/_out/step16/ttt_resets.csv` | Kết quả CSV | 8,415,915 | Step16 |
| `tests/simulator/integration/_out/step17/baseline_check.csv` | Kết quả CSV | 27,812 | Step17 → T1 |
| `tests/simulator/integration/_out/step17/design_and_demand.csv` | Kết quả CSV | 5,691 | Step17 |
| `tests/simulator/integration/_out/step17/drop_a_events.csv` | Kết quả CSV | 55,337 | Step17 |
| `tests/simulator/integration/_out/step17/drop_a_pairs.csv` | Kết quả CSV | 6,966 | Step17 |
| `tests/simulator/integration/_out/step17/drop_b_events.csv` | Kết quả CSV | 1,136 | Step17 |
| `tests/simulator/integration/_out/step17/drop_b_reconciliation.csv` | Kết quả CSV | 1,393 | Step17 |
| `tests/simulator/integration/_out/step17/interference.csv` | Kết quả CSV | 151,766 | Step17 |
| `tests/simulator/integration/_out/step17/offline_sinr.csv` | Kết quả CSV | 19,265 | Step17 |
| `tests/simulator/integration/_out/step17/prb_eta_backlog.csv` | Kết quả CSV | 224,351 | Step17 |
| `tests/simulator/integration/_out/step17/sha256.csv` | Kết quả CSV | 16,008 | Step17 |
| `tests/simulator/integration/_out/step9/episodes.csv` | Kết quả CSV | 16,167 | Step9 |
| `tests/simulator/integration/_out/step9/groups.csv` | Kết quả CSV | 8,894 | Step9 |
| `tests/simulator/integration/_out/step9/train_deltas.csv` | Kết quả CSV | 834 | Step9 |
| `tests/simulator/integration/diag_step13.py` | Script chẩn đoán | 22,596 | Step13 → 14–17 |
| `tests/simulator/integration/diag_step14.py` | Script chẩn đoán | 22,781 | Step14 → 15–17 |
| `tests/simulator/integration/diag_step15.py` | Script chẩn đoán | 23,079 | Step15 → 16–17 |
| `tests/simulator/integration/diag_step16.py` | Script chẩn đoán | 19,200 | Step16 → 17 |
| `tests/simulator/integration/diag_step17.py` | Script chẩn đoán | 20,196 | Step17 → T1 qua CSV |
| `tests/simulator/integration/test_indoor_diagnostics.py` | Chẩn đoán pytest opt-in | 11,412 | Chẩn đoán all_on trước step9 |
| `tests/simulator/integration/test_indoor_episode.py` | Tích hợp | 3,996 | T-INT-01, T-PERF-01, T-REP-01, T-RNG-02 |
| `tests/simulator/integration/test_indoor_release.py` | Phát hành | 1,488 | T-REL-01, đã chạy ở 18A |
| `tests/simulator/integration/test_indoor_rlf_sensitivity.py` | Chẩn đoán pytest opt-in | 7,293 | Độ nhạy RLF trước step9 |
| `tests/simulator/integration/test_indoor_step10.py` | Chẩn đoán pytest opt-in | 19,661 | Step10 và step12 |
| `tests/simulator/integration/test_indoor_step11.py` | Chẩn đoán pytest opt-in | 15,305 | Step11 |
| `tests/simulator/integration/test_indoor_step9.py` | Chẩn đoán pytest opt-in | 8,977 | Step9 |
| `tests/simulator/integration/test_indoor_sweep.py` | Tích hợp + quét opt-in | 7,213 | T-SCN-01, T-CVG-01 |
| `tests/simulator/invariants/test_indoor_invariants.py` | Bất biến | 7,063 | T-INV-01…09 |
| `tests/simulator/unit/__pycache__/test_config.cpython-312-pytest-9.0.3.pyc` | Cache Python | 34,365 | Cache của test_config.py |
| `tests/simulator/unit/__pycache__/test_connectivity.cpython-312-pytest-9.0.3.pyc` | Cache Python | 29,465 | Cache của test_connectivity.py |
| `tests/simulator/unit/__pycache__/test_fields.cpython-312-pytest-9.0.3.pyc` | Cache Python | 7,497 | Cache của test_fields.py |
| `tests/simulator/unit/__pycache__/test_link.cpython-312-pytest-9.0.3.pyc` | Cache Python | 7,212 | Cache của test_link.py |
| `tests/simulator/unit/__pycache__/test_propagation.cpython-312-pytest-9.0.3.pyc` | Cache Python | 10,362 | Cache của test_propagation.py |
| `tests/simulator/unit/__pycache__/test_rng.cpython-312-pytest-9.0.3.pyc` | Cache Python | 24,484 | Cache của test_rng.py |
| `tests/simulator/unit/__pycache__/test_scheduling.cpython-312-pytest-9.0.3.pyc` | Cache Python | 9,210 | Cache của test_scheduling.py |
| `tests/simulator/unit/__pycache__/test_state.cpython-312-pytest-9.0.3.pyc` | Cache Python | 3,769 | Cache của test_state.py |
| `tests/simulator/unit/test_config.py` | Unit pytest | 6,135 | Unit config trước freeze |
| `tests/simulator/unit/test_connectivity.py` | Unit pytest | 7,851 | Unit connectivity trước freeze |
| `tests/simulator/unit/test_core.py` | Unit pytest | 8,679 | Unit core trước freeze |
| `tests/simulator/unit/test_domains.py` | Unit pytest | 2,971 | Unit domains trước freeze |
| `tests/simulator/unit/test_fields.py` | Unit pytest | 2,793 | Unit fields trước freeze |
| `tests/simulator/unit/test_kpi.py` | Unit pytest | 2,341 | Unit kpi trước freeze |
| `tests/simulator/unit/test_link.py` | Unit pytest | 1,072 | Unit link trước freeze |
| `tests/simulator/unit/test_propagation.py` | Unit pytest | 2,777 | Unit propagation trước freeze |
| `tests/simulator/unit/test_rng.py` | Unit pytest | 3,938 | Unit rng trước freeze |
| `tests/simulator/unit/test_scheduling.py` | Unit pytest | 2,298 | Unit scheduling trước freeze |
| `tests/simulator/unit/test_state.py` | Unit pytest | 1,163 | Unit state trước freeze |

</details>

| Việc lặp lại [Quan sát] | Dùng chung [Đề xuất] |
|---|---|
| Chạy episode: `run_episode` ở step13–17 ép tải, reset seed, áp policy, chạy tới `truncated`. | Một runner với adapter policy, kiểm số bước, observer từ ngoài và cổng parity. |
| Đối chiếu baseline: step13 so step12, step14 đọc lại gate, step15 chạy gate, step16/17 đối chiếu KPI từng seed. | Comparator nhận fingerprint điều kiện, khóa tải/policy/hướng/seed/metric và quy tắc exact/tolerance. Báo dòng đầu tiên sai. |
| SHA-256: step13 có `hashes`, step16/17 mở rộng manifest, T1 băm riêng. | Một bộ băm trước/sau, dùng đường dẫn tương đối và hash byte, có hash cây nguồn khi thiếu Git. |
| Gộp seed: step13–15 gộp latency; step16 gộp cửa sổ/cell và Spearman; step17 cộng tử/mẫu. | Quy định mẫu số và phép gộp từng chỉ số. Tính P95 từ các mẫu thuộc tập gộp, ghép năng lượng theo tải và seed. |
| Ghi CSV: `write_csv` lặp ở năm script. | Một exporter với thứ tự cột và khóa hàng ổn định. Chẩn đoán đọc bảng chuẩn rồi tự xuất bảng chuyên biệt. |
| Observer: step13–15 đọc cuối physics step, step16 đọc trạng thái tạm kết nối, step17 lấy `ScheduleResult.n_prb`. | Một adapter chỉ đọc, ghim theo phiên bản Core. Sao chép state ở đúng pha, kiểm parity trước khi công bố trace. |

## 2. Cấu trúc đề xuất

**[Đề xuất]**

```text
experiments/
  pyproject.toml
  src/energy5g_exp/
    run.py
    trace.py
    diagnostics/
tests/experiments/
runs/<batch_id>/<run_id>/
  manifest.json
  episodes.parquet
  ue_steps.parquet
  cell_steps.parquet
  events.parquet
```

Runner, writer và phân tích thuộc package `energy5g_exp`. `diagnostics/` đọc trace chuẩn, các step không cần import lẫn nhau. Thêm đúng `/runs/` vào `.gitignore` khi triển khai. Batch giữ danh sách run ID, thứ tự seed và hash cấu hình quy trình. Có thể chỉ định data root ngoài repo. Ghi trong thư mục tạm của run, kiểm schema, checksum và khóa rồi công bố manifest `complete`. Reader chỉ lấy run hoàn tất. Duy trì `episode_*.json` và `summary.csv` như export tương thích R-8.8 cho đến khi có quyết định khác.

**[Quan sát]** Đã chạy trên cây hiện tại bằng lệnh dưới đây, tắt cache và bytecode.

```sh
PYTHONPATH=simulator/src python3.12 -B -m pytest -p no:cacheprovider -q -rs \
  tests/architecture/test_architecture.py \
  tests/simulator/integration/test_indoor_release.py
```

| Ca kiểm | Kết quả | Đối chiếu với cây đề xuất |
|---|---|---|
| T-ARCH-01 · AST và version | PASS | Test hiện quét import simulator và khớp changelog. Member mới chỉ import theo chiều `experiments → simulator`, phù hợp điều kiện đang kiểm. AST hiện tại chưa kiểm hết mọi chiều giữa các package tương lai. |
| T-ARCH-01 · CLI import-linter | SKIP | Thiếu `lint-imports`; pytest báo lý do. Đây là rào kiểm phải chạy thật trong môi trường dev của 18b. |
| T-REL-01 | PASS | Kiểm version 0.2.0, Python tối thiểu, changelog và đường dẫn hiện hữu. Test chỉ kiểm sự tồn tại đường dẫn test1, không đọc file. `experiments/`, `uv.lock` và các mục dự kiến được liệt kê là thiếu nhưng chưa phải assert bắt buộc của ca hiện tại. |

**2 PASS, 1 SKIP** là kết quả trên cây hiện tại. Tương thích với đề xuất là kết luận từ điều kiện test đã đọc; chạy lại trên cây thật ở 18b. PASS T-REL-01 hiện tại không chứng nhận freeze. [T-ARCH-01](../../tests/architecture/test_architecture.py) · [T-REL-01](../../tests/simulator/integration/test_indoor_release.py)

**[Quan sát]** `uv 0.13.9` chạy `uv workspace list --offline --no-cache` và thấy hai member `energy5g-workspace`, `energy5g-sim`. `uv help add` có `--package`. Simulator chỉ khai báo NumPy, phù hợp R-8.1. Workspace hỗ trợ metadata và dependency theo member, dùng một lockfile chung. [TOML gốc](../../pyproject.toml) · [Metadata simulator](../../simulator/pyproject.toml) · [Tài liệu workspace của uv](https://docs.astral.sh/uv/concepts/projects/workspaces/)

**[Đề xuất]** Đưa `experiments` vào `members`, khai báo `energy5g-sim` là workspace source của `energy5g-exp`, đặt `pyarrow` và `duckdb` Python chỉ ở member experiments theo ranh giới R-8.1 và R-8.11. Giữ Python ≥ 3.10 cho simulator và xét tương thích wheel khi khóa. Adapter dựa trên `sys.monitoring` yêu cầu CPython ≥ 3.12, kiểm tại CLI chẩn đoán. Không thu hẹp Python của toàn workspace chỉ vì adapter nếu dependency cho phép. Lockfile chung không chặn import lẫn; 18b cần kiểm contract, `uv tree --package energy5g-sim` và wheel/cài đặt simulator riêng. [Tài liệu workspace của uv](https://docs.astral.sh/uv/concepts/projects/workspaces/)

## 3. Schema và nguồn dữ liệu chuẩn

**[Đề xuất]** `schema_version = 1` cho manifest và cả bốn bảng, độc lập schema kịch bản 0.4.0. `trace_profile` là `full` hoặc `compact`, ghi trong manifest và metadata Parquet. Writer kiểm PK logic. `step=0` là reset để giữ hình học/serving ban đầu; phép gộp physics chỉ lấy step ≥ 1. ID UE/cell là index 0-based, giữ nguyên thứ tự cell trong list.

### Manifest JSON mỗi episode

| Trường | Kiểu / quy ước |
|---|---|
| `schema_version, run_id, batch_id` | int, SHA-256, chuỗi. Một run ID ứng với một episode/seed. |
| `cfg_hash, scenario_sha256` | Chuỗi hash config hiệu lực sau ép tải, SHA-256 byte JSON nguồn. |
| `core_version, srs_version, git_commit, git_dirty, source_tree_sha256` | Semver, chuỗi bản SRS, SHA Git hoặc null, bool hoặc null, SHA-256 cây mã. Snapshot không có Git ghi commit null và hash cây; run nghiệm thu yêu cầu commit xác định. |
| `seed, policy, policy_params, interference, load_ratio, experiment_params` | int, chuỗi, object, enum A/B, chuỗi thập phân canonical, object. Ghi cả biến thể scheduler và mọi tùy chọn ảnh hưởng kết quả. |
| `python_version, numpy_version, platform, pyarrow_version, duckdb_version, lock_sha256` | Chuỗi, SHA lock hoặc null ở pilot. |
| `inputs, outputs, trace_profile, started_at_utc, completed_at_utc, status` | Mapping đường dẫn → SHA trước/sau, mapping output → SHA/số hàng, profile, thời gian ISO UTC, enum trạng thái. |

Run ID băm JSON canonical của `cfg_hash, core_version, git_commit, source_tree_sha256, seed, policy, policy_params, interference, load_ratio, experiment_params`. Dùng UTF-8, khóa sắp xếp, tải dạng thập phân chuẩn hóa, không NaN. Timestamp và profile không đổi id episode. Hai profile của cùng episode có thể lưu dưới tên profile riêng. Định danh kết quả gồm run ID, schema/profile và hash output. Chỉ tái dùng khi cả fingerprint môi trường và metadata cần thiết khớp.

### Bốn bảng

`float` là float64 trong full, float32 cho số đo liên tục trong compact. KPI gốc và timestamp giữ float64. `list<T>[N]` theo số cell/thứ tự trong manifest. Cờ phân loại chụp trước khi làm tròn float32.

| Bảng · PK | Cột và kiểu phải lưu | Full và trường tính lại |
|---|---|---|
| `episodes` · `run_id` | `schema_version:u16, run_id:string, seed:i64, cfg_hash:string, policy:string, interference:enum, load_ratio:f64, n_physics_steps/n_control_steps/n_cells/n_ue:i32, physics_dt_s/control_dt_s:f64`; KPI `drop_a/b/c, ho_ok/ho_fail/ho_forced_ok, n_cpu_over/n_prb_over/n_clipped:i64`, `n_connected_mean, latency_mean_ms, latency_p95_ms, cpu_max_pct, u_max_ratio, energy_kwh, power_mean_w:f64`; `latency_samples, latency_cap_samples, ue_with_drop, eta_zero_samples:i64`. | Giữ KPI gốc để gate parity. Drop rate, bootstrap, năng lượng tiết kiệm ghép seed và summary CSV tính lại. |
| `ue_steps` · `run_id, step, ue_id` | `schema_version:u16, run_id:string, step/ue_id/serving_pre/serving:i32, x_m/y_m:float, rsrp_dbm:list<float>[N], los:list<bool>[N], sinr_serv_pre/sinr_db:float, ttt_updated/ttt_post:list<i32>[N], t310_pre/t310_post/n311_pre/n311_post/n310_post:i32, a3_enter/a3_leave:list<bool>[N], in_sync/out_of_sync:bool`; `eta, demand_bps, served_bps, prb_request, prb_alloc, backlog_bit, latency_ms:float`; `sinr_lt_m10, sinr_lt_m8, sinr_lt_m6, sinr_lt_0, sinr_pre_lt_m8, latency_at_cap, eta_zero, backlog_positive:bool`; `sinr_floor_db:i16`. | Full thêm `z_m, heading_rad, backlog_pre_bit:f64`, `loss_db/sinr_by_cell:list<f64>[N]`, `sinr_hist_db:list<f64>[W_out], hist_len:i32`. Tính lại TTT trước từ post step trước, SNR/SINR offline từ RSRP + `u_prev` + noise, Δ RSRP, LOS flips, khoảng cách và CDF. PL+SF ở cell on suy từ RSRP, tx và số RE. Full giữ loss cả khi RSRP vô hiệu. |
| `cell_steps` · `run_id, step, cell_id` | `schema_version:u16, run_id:string, step/cell_id:i32, x_m/y_m:float, mode:i8, tx_dbm/u_prev/u:float, n_ue:i32, cpu_pct/power_w/demand_ratio:float`; `demand_gt_1, u_ge_099, u_at_1, u_near_1, cpu_over, prb_over:bool`. Mode chụp tại pha radio, `u_prev` trước update, `u` sau cấp. | Full thêm `z_m:f64, wake_left_step:i32`. `D_c` tính lại từ `prb_request` và serving; giữ `D_c` cùng cờ gốc cho ngưỡng. Số UE, điện năng và phân bố PRB có thể gộp lại. |
| `events` · `run_id, step, ordinal` | `schema_version:u16, run_id:string, step/ordinal:i32, t_s:f64, kind:string, ue_id/cell_id:i32 nullable, payload_json:utf8`. Ordinal giữ thứ tự sự kiện cùng step. Payload giữ nguyên loại drop, `phase`, `from/to`, `ok`, `forced` và trường gốc khác. | Có thể tính `t_s` từ step và dt; giữ để kiểm log. Tái dựng drop và cửa sổ T310 theo event và thứ tự phase. |

Compact giữ cờ chính xác tại ngưỡng đã biết. Các phép tính lại dùng float32, như percentile, SINR offline hoặc khoảng cách gần mép 3 m, cần dung sai đã duyệt hoặc đối chiếu full. Ghi cờ exact bổ sung khi phép tái tạo cần phân loại tại ngưỡng mới. Không dùng serving sau HO để suy ra SINR trước quyết định HO trong cùng step.

### NaN có chủ đích

| Trường | Điều kiện vắng dữ liệu |
|---|---|
| `rsrp_dbm[u,c]`, `sinr_by_cell[u,c]` | NaN khi cell không on, giữ đúng vị trí cell trong list. |
| `sinr_db`, `sinr_serv_pre` | NaN khi không có serving đúng pha. Pre tại reset không áp dụng. |
| `latency_ms` | NaN nếu UE không được cell on phục vụ. Reset chưa có lịch, kể cả UE đã attach. UE được phục vụ nhưng throughput 0 dùng trần latency. |
| `cpu_pct` | NaN khi cell không on. `u/u_prev=0` khi không on theo quy ước R-3.7. `ttt/t310/serving=-1` có nghĩa riêng. |
| `sinr_hist_db`, KPI gộp | Chỉ `hist_len` vị trí mới hợp lệ; 0 khi NONE hoặc vừa đặt lại. KPI latency không có mẫu và CPU/PRB max không có cell on có thể là NaN. |
| Trường event không áp dụng | Arrow null hoặc JSON null. `sinr_floor_db=-32768` trong pilot chỉ là sentinel cho mẫu không hữu hạn. SQL dùng cờ hợp lệ hoặc `isfinite` cho phép tính, tránh đổi NaN thành 0. |

[Trạng thái và vòng đệm theo SRS R-3.7](../../3GPP/Hiện%20hành/SRS_Indoor.md)

## 4. Đo thử dung lượng

**[Quan sát]** Chạy đúng **một episode**, Core 0.2.0, SRS 0.6.3, Indoor train, seed 0, tải ép 1,0, hướng B, `all_on`, 600 s, physics step 0,04 s, `cfg_hash=6f0853e7555f47a1`. Máy `macOS-26.6.2-arm64-arm-64bit`, Python 3.12.1, NumPy 1.26.3, PyArrow 22.0.0, DuckDB v1.3.2 qua Node v26.13.0. Snapshot không có metadata Git. Observer tạm trong `scratch/` đọc pha kênh, kết nối và cuối physics step. Hai bộ Parquet lấy cùng mảng quan sát, ghi sau gate. Pilot chỉ nạp Indoor train.

**Gate step15:** khớp từng bit **14/14** giá trị cho cùng cấu hình: 120 UE, drop **32/4/0**, **28** UE có drop, **1.799.964** mẫu latency, TB **125,96980503691735 ms**, P95 **500 ms**, **392.583** mẫu chạm trần, **8.812** mẫu η = 0, **0,028796209851984063 kWh**, công suất TB **172,77725911186772 W**, **12.173** lượt quá ngưỡng CPU và **87.580** lượt quá ngưỡng PRB. [KPI tham chiếu step15](../../tests/simulator/integration/_out/step15/seeds.csv)

Cả hai profile dùng Zstandard mức 3, row group tối đa 250 physics step, tắt dictionary. Full giữ float64 và mảng đầy đủ của pilot. Compact đổi số đo liên tục sang float32 và bỏ heading, z, ma trận SINR, ma trận loss, vòng đệm raw, hist_len, backlog đầu step và wake countdown. Cả hai giữ RSRP, LOS, TTT, vị trí x/y, cờ quyết định, KPI gốc và payload event. Pilot một run/file dùng Parquet metadata `step18a-pilot-v1`, chưa lặp `run_id` và `schema_version` mỗi hàng như schema đề xuất.

| Bảng | Hàng mỗi profile | Full · byte | Full · giây ghi | Compact · byte | Compact · giây ghi |
|---|---:|---:|---:|---:|---:|
| `episodes` | 1 | 7,763 | 0.7142 | 7,763 | 0.0009 |
| `ue_steps` | 1,800,120 | 617,698,010 | 3.9963 | 130,599,527 | 1.9754 |
| `cell_steps` | 180,012 | 3,977,653 | 0.0740 | 1,994,151 | 0.0470 |
| `events` | 5,708 | 148,311 | 0.0060 | 148,311 | 0.0045 |
| **Tổng** | | **621,831,737** | **4.790** | **132,749,752** | **2.028** |

Đếm thời gian từ chuyển mảng sang Arrow tới đóng file, gồm nén và loại thời gian mô phỏng, băm, truy vấn. Ghi full trước compact. Khởi tạo Arrow lần đầu nằm trong thời gian bảng `episodes` của full. Compact giảm **78.65%** dung lượng trong pilot.

DuckDB dùng một connection in-memory, một thread, một lần đầu và năm lần tiếp theo, đo cả thời gian lấy kết quả. Parquet vừa ghi nên cache đĩa không bảo đảm lạnh. Cả hai profile trả 12 nhóm cell, **1.799.964** mẫu và **14.450** mẫu SINR < −8 dB theo cờ gốc.

```sql
SELECT s.serving, count(*), count_if(s.sinr_lt_m8), avg(s.sinr_db),
       quantile_cont(s.latency_ms, 0.95), avg(c.u)
FROM read_parquet('ue_steps.parquet') s
JOIN read_parquet('cell_steps.parquet') c
  ON s.step = c.step AND s.serving = c.cell_id
WHERE s.step > 0 AND s.serving >= 0
GROUP BY s.serving ORDER BY s.serving;
```

| Profile | Truy vấn lần đầu (s) | Trung vị năm lần sau (s) | Ngoại suy 40 episode (GB) | Ghi tuần tự 40 episode (s) | 40 truy vấn tuần tự theo trung vị (s) |
|---|---:|---:|---:|---:|---:|
| full | 0.153 | 0.108 | 24.87 | 191.6 | 4.31 |
| compact | 0.091 | 0.089 | 5.31 | 81.1 | 3.58 |

Ngoại suy là **10 seed × 4 tải (0,5 / 0,8 / 0,9 / 1,0)**, nhân 40 từ episode ở tải 1,0. GB theo hệ thập phân. Giả định cùng số UE, độ dài, phiên bản, codec, truy vấn. Mức nén và số event có thể thay đổi. Cột truy vấn là tổng tuần tự các lượt đọc từng episode, không phải đo một truy vấn xuyên 40 partition. Chưa gồm mô phỏng, bản sao lưu hoặc metadata bổ sung của schema đề xuất.

### SHA-256 trước và sau

Mỗi dòng có **cùng giá trị trước và sau**. Hash cây lấy các file sắp theo đường dẫn tương đối, nối đường dẫn UTF-8, NUL và 32 byte digest SHA-256 của nội dung mỗi file. Cây tests gồm test, output cũ và cache sẵn có.

| Đầu vào | SHA-256 trước = sau |
|---|---|
| `configs/scenarios/indoor_train.json` | `31d0668a923370b8367fc6af2dca1d482ba12f2fe2209f6f85df48af4c8c6672` |
| `3GPP/Hiện hành/SRS_Indoor.md` | `bbadca843e41493db28d74b88e5ab0319649c31293a14459c36ef9a0e5576323` |
| `tests/simulator/integration/_out/step15/seeds.csv` | `c868586e79932799945d984593d398bf9f2c1633aa050cbd8c62aad0389cc6e1` |
| `scratch/step18a.*/observer.py (pilot tạm)` | `6b5f1bd82172924769fb810d432f333ceeb4c0bf173bc0024e9d4e128d83b6b1` |
| `pyproject.toml` | `7cdd11aec7f4cfed43f2d142761c6d84d2c3926eafd5acf4758a6d0a6db92746` |
| `simulator/pyproject.toml` | `182cf7d1ce89f54c8df031828a6e0b75ced5cb1c84384d665b04eb15da1c9229` |
| `simulator/src/ (tree)` | `b35613cbf670a75b5c3b964c179f59a71cf096eab7d4b60eb3d53cf12e3e705f` |
| `tests/ (tree)` | `52e147f67b8e08f870c15737acb56953607142cbc5ab4f0d03f7911fe63cd2ed` |

## 5. Khóa truy cập test1

**[Đề xuất]** Dùng sổ JSONL append-only ở vùng audit bền vững, ngoài `runs/`. Khóa theo fingerprint của **cấu hình đã chốt** cho toàn lượt đánh giá, gồm Core/commit, ứng viên huấn luyện đã khóa, cấu hình và policy đánh giá, seed đã chốt, hash input đánh giá đã đăng ký. Canonical hóa thông tin và dùng hash biên bản đã duyệt. Đổi timestamp, output hoặc thứ tự khóa JSON không tạo quyền chạy mới.

| Trường JSONL | Kiểu |
|---|---|
| `ts_utc, status, invocation_id` | ISO UTC, enum `reserved/completed/failed/denied`, UUID |
| `cfg_hash, core_version, git_commit, command_argv` | Chuỗi, chuỗi, SHA Git, danh sách đối số đã bỏ bí mật |
| `locked_config_sha256, protocol_id, previous_invocation_id, result_manifest_sha256, reason` | SHA canonical, ID biên bản, UUID/null, SHA/null, chuỗi/null |

1. CLI kiểm biên bản được duyệt, metadata, Git và ledger trước khi mở test1. Thiếu hoặc sai thì từ chối.
2. Dưới file lock độc quyền, kiểm theo `locked_config_sha256`, append **reserved** rồi flush/fsync trước khi mở dữ liệu. Một reservation áp cho toàn bộ danh sách seed.
3. Lần hai cùng hash ghi **denied** và báo *Cấu hình chốt đã dùng test1, invocation <id>, thời điểm <UTC>*. Dừng trước khi đọc test1 hoặc gọi Core. Lượt lỗi hoặc process chết vẫn giữ reservation. Ghi **completed** hoặc **failed** khi biết kết quả.
4. Định nghĩa quyền chạy mới thuộc biên bản phê duyệt. Ledger chặn đường qua CLI, còn chạy ngoài CLI cần kiểm soát quyền truy cập dữ liệu riêng.

## 6. Quy ước và công cụ trước freeze

**[Quan sát]** Pytest dùng `testpaths=["tests"]` và import mode importlib. Test chẩn đoán lịch sử dùng biến môi trường opt-in. Ruff đang dùng py310, 100 cột, E/F/I/UP/B. Có hai contract import-linter cho simulator và tầng scenario/kernel. [TOML](../../pyproject.toml) · [Import-linter](../../.importlinter)

| Công cụ | [Đề xuất] |
|---|---|
| pytest | Đăng ký `unit`, `golden`, `diag`, `slow` với `--strict-markers`. Mặc định `-m "not diag"`. Chạy chẩn đoán khi chọn `-m diag`. CI nhanh có thể lọc cả slow. CLI chẩn đoán nằm ngoài pytest; test adapter/replay nhỏ giữ marker. |
| Ruff | Giữ py310, 100 cột, E/F/I/UP/B. Mở phạm vi sang experiments và test đã tuyển. Chạy `ruff check`, `ruff format --check`; loại runs/cache, tránh reformat lịch sử ngoài phạm vi. |
| pre-commit | Ghim revision hook Ruff, kiểm whitespace và file lớn; chặn trace Parquet thô vào Git. Để episode dài ở job riêng, kiểm lockfile trong CI. |
| import-linter | Giữ hai contract hiện tại, cấm thêm PyArrow/DuckDB từ `energy5g_sim`. Kiểm chiều `simulator ← ai ← experiments ← web/backend` khi gói tồn tại. Kiểm metadata/wheel riêng. Job trước freeze phải chạy được CLI thay vì skip. |

## 7. Kế hoạch chuyển dữ liệu

**[Đề xuất]** Niêm phong nguồn cũ bằng SHA-256, giữ reader tại chỗ đến khi gate qua. So từng khóa định danh và tử/mẫu số rồi mới gộp. Mỗi replay mang fingerprint điều kiện đầy đủ, gồm config gốc, override tải, policy/mask, hướng, seed, Core/SRS. Tái dùng episode giữa các bước chỉ khi các điều kiện đó khớp. Hồ sơ cũ thiếu raw thì replay sau khi duyệt. 18A thực hiện duy nhất pilot ở mục 4.

| Nguồn cũ · Core 0.2.0, SRS 0.6.3, Indoor train, hướng B | Phép thử tái tạo | Mốc cũ / cách đối chiếu |
|---|---|---|
| Step13 · all_on 1,0, seed 0–9, gate 0–2 với step12 | Tái dựng KPI từng seed, drop và cửa sổ T310, gắn lại, radio trước/sau. | 32 giá trị gate step12 và khóa sự kiện exact. Gộp 264/9/0, 233 UE có drop, P95 500 ms. |
| Step14 · all_on 0,2/0,5/0,8 seed 0–9, dòng 1,0 đọc step13 | Tái dựng KPI, CDF, cửa sổ 10 mẫu, nhiễu, reset và drop metrics. Giữ xuất xứ archive của dòng 1,0. | Mốc 0/0/0, 0/0/0, 13/2/0. Đếm bin và cờ ngưỡng exact. Hướng A trong hồ sơ step14 không có episode. |
| Step15 · all_on 0,9/1,0, hai mask ngủ và mốc all_on 0,2/0,5, seed 0–9 | Gộp PRB/backlog, run bão hòa, chuỗi 1 s, SINR ứng viên, drop đầu control và năng lượng ghép cặp. | Mốc all_on 81/5/0 và 264/9/0, 331 giá trị trong gate step15. P95 gộp bằng tập mẫu đúng điều kiện. |
| Step16 · all_on 0,9/1,0, seed 0–9 | Từ event và trace trước/sau, dựng T310/TTT và nguyên nhân reset. Từ reset tính nearest 2D và Spearman theo seed/cell. | Drop (a) 81/264, 0 in-sync tại cửa sổ expiry. Cohort drop (b) 4/8. So khóa, phase và n của Spearman. |
| Step17 · all_on 0,5/0,8/0,9/1,0, seed 0–9 | Tính `D_c`, η điều hòa, top-k nhiễu, SINR offline cùng serving, cặp cell và trung trực. | 320 giá trị KPI. Tải 1,0 có 264 sự kiện, 68 cặp, 85 trong dải 3 m tại start. So count bằng cờ hoặc full và giữ định nghĩa drop (b) toàn episode/cửa sổ. |

Bảng kiểm 18b gồm `reference_path, condition_hash, seed_or_group, metric, old, new, delta, tolerance, status`. Cờ, khóa event và counters phải exact. KPI gốc giữ float64. Số tính từ compact cần dung sai theo đơn vị; sai phân loại sát ngưỡng phải kiểm lại với full. Kích cỡ file và thời gian chạy không nằm trong gate KPI.

**File đề xuất lưu trữ**

- Năm `tests/simulator/integration/diag_step13.py` đến `diag_step17.py`, dưới dạng snapshot nguồn có SHA. Mục 1 liệt kê từng file.
- Đủ 53 CSV trong `tests/simulator/integration/_out/step13/` đến `step17/`, cộng `_out/step12/summary.csv`. Chỉ tuyển fixture mốc nhỏ sau khi gate qua. Giữ đường dẫn phân giải được của `step17/baseline_check.csv` vì T1 đang đọc.
- `_out/step9/`, `_out/step10/`, `_out/step11/` và test opt-in tương ứng là nhóm cân nhắc sau khi xác nhận coverage. Giữ các unit, bất biến, golden, ARCH, REL và test tích hợp thực. Cache bytecode nằm ngoài gói lưu trữ đề xuất.

## 8. Mục cần Claude 1 xem xét

| Mục SRS | Điểm cần chốt |
|---|---|
| R-8.8 | `summary.csv` và `episode_*.json` là export tương thích hay nguồn chuẩn; chốt version, phép gộp và mức exact cho manifest/Parquet. |
| R-8.9 | Cây `experiments/diagnostics`, `runs/`, `tests/experiments/`, vị trí output ngoài Git và cách lưu trữ. |
| R-8.11 | Khai báo PyArrow/DuckDB riêng member, lockfile, Python của adapter và kiểm cô lập khỏi Core. |
| R-8.3, R-8.5 | Rà ảnh hưởng nếu đổi format/đường dẫn log RLF/HO. Giữ payload, thứ tự và export legacy nếu được yêu cầu. |
| R-8.7 | Manifest tải ép và scheduler biến thể, fingerprint điều kiện và chỗ thực thi audit test1 ở lớp experiments. |
| R-8.12 | Chốt job import-linter và phạm vi T-ARCH-01 trước freeze; giữ nghiệm thu Core độc lập. |
| R-3.7, R-3.10 | Chỉ chạm nếu quyết định công bố hook observer thành API Core. Pilot dùng adapter ngoài và không cần sửa Core. |

**Điểm dừng 18A.** Tài liệu này và số đo của một episode là đầu ra. Những phần thiết kế vẫn ở trạng thái đề xuất.
