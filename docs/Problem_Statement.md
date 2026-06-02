# Problem Statement

## Background 

Hiện nay, các hệ thống quản lý năng lượng của các trạm phát sóng BTS trong mạng viễn thông chủ yếu hoạt động theo cơ chế phản ứng. Điều này có nghĩa là các BTS thường duy trì hoạt động ở công suất cao ngay cả khi lưu lượng mạng thấp, dẫn đến lãng phí năng lượng. Ngược lại, khi xuất hiện các đợt tăng tải đột ngột như giờ cao điểm hoặc sự kiện đông người, các BTS có thể không phản ứng kịp thời để đảm bảo chất lượng dịch vụ.

## Problem Statement

Nếu trạm BTS luôn hoạt động với mức công suất cao năng lượng sẽ bị lãng phí trong các giai đoạn tải thấp. Ngược lại, nếu trạm BTS tiết kiệm năng lượng quá mức, nó có thể không đáp ứng được nhu cầu mạng khi có sự tăng tải đột ngột, dẫn đến suy giảm chất lượng dịch vụ.

## Research Question

Câu hỏi nghiên cứu chính của dự án là:

"Nếu một trạm BTS có khả năng dự báo nhu cầu mạng trong tương lai gần, liệu AI có thể vận hành hiệu quả hơn so với các phương pháp chỉ dựa trên trạng thái hiện tại hay không?"

## Research Hypothesis

Nếu Agent được cung cấp dự báo tải ngắn hạn và được huấn luyện trên action space rời rạc với reward tối giản, nó sẽ đạt cân bằng QoS và năng lượng tốt hơn so với Agent chỉ phản ứng theo trạng thái hiện tại.

## Goal 

Mục tiêu của dự án là thiết kế và đánh giá một hệ thống AI có khả năng quan sát trạng thái mạng hiện tại, dự báo biến động tải mạng ngắn hạn, đánh giá bối cảnh năng lượng và chủ động điều chỉnh chiến lược vận hành BTS để cân bằng giữa chất lượng dịch vụ và hiệu quả năng lượng. Trong giai đoạn đầu, hệ thống cần làm rõ tác động riêng của Forecast Module thay vì trộn quá nhiều ý tưởng tối ưu cùng lúc.

## Success Criteria 

Dự án sẽ được xem là thành công nếu hệ thống AI có thể:

- Cải thiện hiệu quả năng lượng của BTS trong các giai đoạn tải thấp.
- Duy trì hoặc cải thiện chất lượng dịch vụ trong các đợt tăng tải đột ngột.
- Ở V1, chứng minh thông tin dự báo có ích thông qua Oracle Forecast.
- Ở V2, đánh giá mô hình dự báo học được như LSTM/GRU.
- Có khả năng tích hợp thông tin dự báo tải mạng vào quá trình ra quyết định vận hành BTS.
- Có khả năng cân bằng giữa QoS và hiệu quả năng lượng một cách hiệu quả.
- Có thể tái lập kết quả qua nhiều seed và nhiều lần chạy trong cùng một môi trường Docker.

