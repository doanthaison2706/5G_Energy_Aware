# Hướng Dẫn Đọc Tài Liệu

## Thứ tự đọc chuẩn

1. `Project_Overview.md` - định vị, ba lớp và trạng thái hiện tại.
2. `Problem_Statement.md` - bài toán kỹ thuật và câu hỏi nghiên cứu.
3. `System_Architecture.md` - kiến trúc và quyền sở hữu giữa ba lớp.
4. `Telecom_Core_Boundary.md` - ranh giới Telecom Core với Gymnasium và AI.
5. `Simulator_Design.md` - hành vi Telecom Core hiện tại và giới hạn.
6. `Environment_spec.md` - contract Gymnasium V0 hiện tại.
7. `Indoor_Hotspot_Technical_Design.md` - scenario kiểm soát đầu tiên.
8. `viettel_simulator_analysis_updated.md` - reference behavior được
   reverse-engineer; không phải spec implementation Python hiện tại.
9. `V0_Implementation_Roadmap.md` - trạng thái milestone và cổng hoàn thành V0.
10. `M10_Evaluation_Readiness.md` - phạm vi runner kiểm tra sẵn sàng cho M10.
11. `Roadmap.md` - lộ trình V0-V4.
12. `Future.md` - nghiên cứu sau V0.

Các tài liệu M9 là kế hoạch thực thi và báo cáo bằng chứng chi tiết. Chúng không
thay thế phạm vi và trạng thái project ở các tài liệu cấp cao phía trên.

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
