# Handover cho session sau (Claude, project "5G Energy")

> 2026-11-22. Đọc file này đầu tiên. Việc đang làm: **làm SRS cho core Indoor đủ chặt để Codex code mà không phải đoán**.

## 1. Đang ở đâu

- Dự án: AI agent tiết kiệm năng lượng BTS 5G, 8 kịch bản, làm từng kịch bản riêng lẻ. Rebuild 100%; core Python trước, AI sau, viewer sau cùng.
- **Đã xong hôm nay:** KB 2 (Dense urban) đóng; Indoor (KB 1) đóng ở schema 0.4.0; các ⚠️ của kênh InH-Office đã đối chiếu bản gốc (khớp); P20, spot-check Table 7.2-1 xong; công thức điện sửa trong `common_params.md`.
- **Đang làm:** `SRS_Indoor.md` bản 0.2 (tạm chốt). Sơn thấy còn **sơ sài**, và mình đồng ý: nó là khung (kiến trúc, thứ tự, công thức), chưa đủ chi tiết để code khỏi đoán. Việc đầu tiên của session này là bồi nó lên bản 0.3 (mục 3 bên dưới).
- Sơn đang gấp deadline. Ưu tiên: SRS → Claude 3 và Codex dựng core. Tham số KB 3 đến 8 tạm dừng.

## 2. Đã chốt, đừng mở lại

1. Làm **mức A** (hình học 3D trong core, kênh thống kê 3GPP InH-Office). Mức B (tường, sàn, vật cản) để sau, cắm qua `ChannelModel`; ghi ở `Idea_Bin.md`.
2. Demo web 3D đã bị bỏ (Sơn thấy xấu, không dùng được). **Viewer tạm dừng** đến khi core Python xong; SRS chỉ giữ `get_render_state()`.
3. Xây từng kịch bản riêng lẻ, chưa ghép hành lang Bắc–Nam.
4. Bảy quyết định QĐ-1 đến QĐ-7 trong SRS: Sơn chấp nhận mặc định, chốt tạm, quét độ nhạy sau khi có core (QĐ-2 đã đóng).
5. Một cây việc duyệt theo nhánh; ý mới thì ghi vào `Idea_Bin.md`, không làm lan khỏi nhánh đang duyệt.
6. Số của gói thi Viettel chỉ để đối chiếu hành vi; tài liệu đó riêng tư, không đưa vào repo công khai, không đưa cho công cụ khác.

## 3. Việc đầu tiên: SRS 0.3 (backlog lỗ hổng của 0.2)

| # | Thiếu | Cần bổ sung |
|---|---|---|
| G1 | Kiểu và hình dạng dữ liệu | Với mọi mảng trạng thái/observation/`KpiRaw`: shape, dtype, đơn vị |
| G2 | Giả mã từng module | Theo đúng thứ tự R-4.3, vào/ra rõ ràng |
| G3 | Máy trạng thái UE | Bảng: trạng thái, sự kiện, điều kiện, hành động, trạng thái mới (chưa kết nối, đã kết nối, T310 chạy, TTT chạy, handover, drop) |
| G4 | Gộp KPI trong control step | Trung bình, tối đa hay tích lũy qua 25 physics step; định nghĩa latency trung bình theo UE và P95 |
| G5 | Thủ tục cụ thể cho QĐ-1 (tính `η_h`) và QĐ-3 (trường LOS và SF tương quan) | Kích thước lưới, nội suy, seed, cách bốc |
| G6 | Scheduler | Đơn vị (bit, bit/s, Mbps), lúc cộng nhu cầu và backlog, thuật toán water-filling, xử lý khi UE hết kết nối |
| G7 | Ví dụ tính tay | 1 đến 2 cell, 2 đến 3 UE, vài physics step, kèm số đầu ra (golden test) |
| G8 | Truy vết yêu cầu → test | Mỗi `R-x.y` có test: đầu vào, kỳ vọng, dung sai |
| G9 | Lỗi và ngoại lệ | Phân loại, cái nào `raise`, cái nào cờ |
| G10 | Log và cấu hình thí nghiệm | Schema log sự kiện; cờ hướng A/B, số seed, đầu ra thí nghiệm |
| G11 | Trường hợp biên | UE đúng biên phòng; cell `waking` bị lệnh ngủ; ngủ cả 12 cell; 0 UE; d3D ngoài [1, 150] |
| G12 | Phi chức năng thực chất | Cấu trúc thư mục repo, version, changelog, môi trường |

Kế hoạch đề xuất: 3 bước, sửa thẳng `SRS_Indoor.md` (không tạo file mới). (1) G1, G4, G6, G9, G11. (2) G2, G3, G5, G10, G12. (3) G7, G8 (cần tính số, có thể chạy Python để ra số golden).

## 4. File và phiên bản

- Đã cập nhật cục bộ ngày 2026-11-22 (bản trong context project có thể **cũ**, nhờ Sơn upload lại): `HSR_Scenario_Definition.md`, `common_params.md`, `indoor_params_notes.md`, `dense_urban_params_notes.md`.
- `SRS_Indoor.md` bản 0.2 **chưa** có trong context project; Sơn cần upload lên.
- Có sẵn trong context: hai JSON Indoor, hai JSON Dense urban, `Idea_Bin.md`, `Viettel_Package_Analysis.md` (chỉ để đối chiếu, riêng tư).
- `handover-claude3.md`: bản handover cho Claude 3 (giám sát viên, viết prompt cho Codex). Viết theo SRS 0.2; cập nhật khi SRS lên 0.3.

## 5. Cách làm việc với Sơn

- Tiếng Việt thân thiện, ngắn; Sơn không rành viễn thông nên giải thích đơn giản, có ví dụ.
- **Nói trước số bước và số file** sẽ sửa/tạo rồi mới làm. Ưu tiên sửa file có sẵn.
- Sửa file md trên máy Sơn: đưa **một prompt cho Codex** với từng chỗ sửa dạng old → new (chuỗi gốc phải khớp đúng một lần; không khớp thì dừng và báo).
- Mỗi công thức hoặc tham số có một nhãn nguồn: `3gpp`, `public_source (paper)`, `derived`, `project_assumption`. Không tự gán nhãn cho thứ chưa có nguồn; chỗ chưa kiểm thì ghi ⚠️.
- Đừng nói "theo trí nhớ" mà không đánh ⚠️. Hôm nay mình từng nhớ nhầm khoảng hiệu lực path loss NLOS (nhớ 86 m, bản gốc là 150 m).
- Sơn hay nảy ý và dễ cảm thấy hỗn loạn khi nhảy việc; giữ đúng nhánh đang duyệt, nhắc nếu việc mới nằm ngoài nhánh.

## 6. Cây việc (cập nhật 2026-11-22)

```
A. Core Indoor (Python)  ◀ đang duyệt
   A1 ✅ SRS 0.2   A2 ✅ ⚠️ kênh   A3 ✅ công thức điện   A4 ✅ đóng Indoor
   A1b ▶ SRS 0.3 (mục 3)
   A5 ⏳ giao Claude 3 → Codex → code core (theo handover-claude3.md)
   A6 ⏳ quét độ nhạy QĐ    A7 ⏳ đóng băng core
B. Tham số KB 3 đến 8  ⏸      C. Sổ sách (ghép tay, dọn dòng cũ, Idea_Bin, mốc ngày)
D. Mức B (tường, sàn)  ⏸      E. Viewer  ⏸      F. AI layer  ⏳ sau khi core đóng băng
Chưa quyết: demo cho thầy (đề xuất rẻ nhất: bảng/đồ thị kết quả từ core, chưa cần 3D)
```
