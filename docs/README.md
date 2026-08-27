# Hướng Dẫn Đọc Tài Liệu

## Thứ tự đọc chuẩn

1. `Project_Overview.md` - định vị, ba lớp và trạng thái hiện tại.
2. `Problem_Statement.md` - bài toán kỹ thuật và câu hỏi nghiên cứu.
3. `System_Architecture.md` - kiến trúc và quyền sở hữu giữa ba lớp.
4. `Telecom_Core_Boundary.md` - ranh giới Telecom Core với Gymnasium và AI.
5. `Telecom_Core_Fidelity_Contract.md` - chuẩn fidelity, nguồn/assumption,
   backlog domain và validation gate cho Telecom Core.
6. `Telecom_Core_Source_Registry.md` - provenance, assumption và validation
   theo core release.
7. `MDP_Formalization.md` - formal MDP/POMDP contract V0, reward và action timing.
7. `Simulator_Design.md` - hành vi Telecom Core hiện tại và giới hạn.
8. `Environment_spec.md` - contract Gymnasium V0 hiện tại.
9. `Indoor_Hotspot_Technical_Design.md` - scenario kiểm soát đầu tiên.
10. `viettel_simulator_analysis_updated.md` - reference behavior được
   reverse-engineer; không phải spec implementation Python hiện tại.
11. `V0_Implementation_Roadmap.md` - trạng thái milestone và cổng hoàn thành V0.
12. `M9_Completion_Summary.md` - trạng thái M9.1/M9.2, official checkpoint và
    điều kiện bàn giao M10.
13. `M10_Evaluation_Readiness.md` - phạm vi runner kiểm tra sẵn sàng cho M10.
14. `Roadmap.md` - lộ trình V0-V4.
15. `Future.md` - nghiên cứu sau V0.
16. `P1_Formula_Research_Checklist.md` - checklist formula, source và
    validation cho nâng cấp Telecom Core P1/P2.

`M9_Completion_Summary.md` là bản tóm tắt evidence và handoff của milestone đã
hoàn thành; tài liệu này không thay thế phạm vi và trạng thái project ở các tài
liệu cấp cao phía trên.

## Quy tắc claim trong tài liệu

- Dùng **Viettel-like** cho behavior được alignment qua reverse-engineering;
  không claim tương đương chính xác simulator Viettel.
- Xem project là reimplementation, không phải wrapper trực tiếp.
- Tách behavior đã triển khai khỏi target và kế hoạch nghiên cứu.
- Xem Indoor Hotspot là scenario kiểm soát đầu tiên.
- Không đồng nhất việc có file JSON scenario với multi-scenario đã được validate.
- Không gọi V0 hoàn thành trước khi đạt cổng hoàn thành M9.2 và M10.
- Không claim kết quả forecast policy trước khi V1/V2 được triển khai và đánh giá.

## Quy ước ngôn ngữ

Nội dung diễn giải và tiêu đề trong `docs/` dùng tiếng Việt. Các tên riêng,
thuật toán, API, class, field, metric, file, command, code snippet và thuật ngữ
kỹ thuật cần giữ semantics chính xác như `Gymnasium`, `PPO`, `serving_cell`,
`reward`, `action`, `Oracle Forecast` được giữ nguyên khi cần thiết.
