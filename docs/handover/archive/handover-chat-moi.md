# Handover cho chat mới (project "5G Energy")

> 2026-11-22. Đọc file này đầu tiên. Chat này dành cho **việc khác**, trong lúc Claude 3 làm core Indoor.

## 1. Vừa xong ở chat trước

- `SRS_Indoor.md` lên **bản 0.3** (513 dòng): G1 đến G12 đủ; mục 7.7 có 11 ví dụ tính tay (số golden); mục 7.8 truy vết 101 mã `R-x.y` ↔ test.
- QĐ-8 đến QĐ-14 Sơn đã duyệt (QĐ-13 sửa thủ tục `η_h` của QĐ-1; QĐ-14: d_cor trường LOS 10 m, ⚠️ chưa có nguồn 3GPP).
- **Đã sửa lỗi công thức `R_design`** (trước đây chia `η_h` hai lần): đúng là `R_design = design_peak_prb_ratio · n_rb · 12 · SCS · η_h / design_ue_per_trxp` = 4 799 663 bit/s (≈ 4,80 Mbps); mỗi UE 20,475 PRB, 10 UE = 204,75 PRB. Có đẳng thức kiểm ở R-4.58.
- Sửa thứ tự R-4.3: ma trận SINR (M, N) tính **trước** máy trạng thái kết nối.
- `handover-claude3.md` đã cập nhật theo 0.3 và đã giao cho Claude 3.

## 2. Việc Sơn cần làm tay (chưa xác nhận xong)

1. Sửa `common_params.md`, hàng **S4** (mục 4): công thức Mbps mỗi UE đang chia cho trung bình điều hòa của η; phải **nhân** với `η_h`. (Công thức điện ở mục 1 Sơn đã sửa local.) Nếu chỗ nào khác chép công thức này thì sửa luôn.
2. Đưa `SRS_Indoor.md` (0.3), `handover-claude3.md` và `common_params.md` bản đã sửa vào repo `docs/` và upload lên project.

## 3. Chưa làm, ghi lại

- `HSR_Scenario_Definition.md`: chưa có dòng nhật ký cho ngày 2026-11-22 (SRS 0.3, QĐ-8 đến QĐ-14, sửa `R_design`, bàn giao Claude 3). Cần Sơn duyệt từng dòng trước khi thêm.
- Ngưỡng hội tụ `physics_step_s` ở T-CVG-01 (đề xuất 5%): Sơn chốt khi có số đầu tiên.
- Rủi ro cần canh khi core chạy (R-4.58): SINR thấp nhất ở điểm thiết kế ≈ −4,9 dB, sát ngưỡng RLF −6 dB; chính sách "tất cả bật" có thể không đạt drop < 1%. Nếu thấy vậy, báo Sơn, không tự đổi ngưỡng.

## 4. Cây việc (cập nhật 2026-11-22)

```
A. Core Indoor (Python)
   A1b ✅ SRS 0.3
   A5 ▶ Claude 3 → Codex → code core (theo handover-claude3.md)
   A6 ⏳ quét độ nhạy QĐ    A7 ⏳ đóng băng core
B. Tham số KB 3 đến 8  ⏸      C. Sổ sách (ghép tay, dọn dòng cũ, Idea_Bin, mốc ngày)
D. Mức B (tường, sàn)  ⏸      E. Viewer  ⏸      F. AI layer  ⏳ sau khi core đóng băng
```

## 5. Cách làm việc với Sơn

- Tiếng Việt thân thiện, ngắn; Sơn không rành viễn thông nên giải thích đơn giản, có ví dụ.
- Nói trước số bước và số file sẽ sửa/tạo rồi mới làm. Ưu tiên sửa file có sẵn.
- Mỗi công thức hoặc tham số có một nhãn nguồn (`3gpp`, `public_source (paper)`, `derived`, `project_assumption`); chỗ chưa kiểm ghi ⚠️, đừng nói "theo trí nhớ" mà không đánh ⚠️.
- Công thức viết vào tài liệu phải **kiểm bằng số** (ví dụ lỗi `R_design` bị bắt vì nhân ra 10 UE × PRB mỗi UE).
- Giữ đúng nhánh đang làm; việc mới nằm ngoài nhánh thì ghi vào `Idea_Bin.md`.
- Số của gói thi Viettel chỉ để đối chiếu hành vi; tài liệu riêng tư, không đưa vào repo công khai, không đưa cho công cụ khác.
