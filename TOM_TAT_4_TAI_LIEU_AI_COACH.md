# Ghi nhớ nội dung bốn tài liệu AI Coach

Tài liệu này tóm tắt bốn báo cáo được cung cấp để làm ngữ cảnh làm việc cho dự án. Khi trích dẫn số liệu, cần giữ nguyên nguồn, tập đánh giá và dung sai vì các báo cáo mô tả các lần chạy khác nhau.

## Mạch dự án

1. **Nhận diện pha xuất phát thấp:** từ video, lấy pose COCO-17 theo frame, tạo đặc trưng chuyển động, phân lớp pha và giải mã chuỗi theo thứ tự.
2. **Huấn luyện và đánh giá:** nhãn pha thủ công ghép với pose cache; đánh giá theo người/clip, theo từng biên, và quản lý phiên bản mô hình.
3. **Đề xuất trong ứng dụng:** mô hình gợi ý biên; người dùng xem video, sửa và xác nhận. Chỉ nhãn được duyệt mới dùng cho chấm điểm; phản hồi có thể hỗ trợ huấn luyện lại.
4. **Chấm điểm kỹ thuật:** số đo tư thế trong pha được so với khoảng mục tiêu, tổng hợp theo trọng số tiêu chí và trọng số pha; độ tin cậy và cờ chất lượng cần được đọc cùng nhau.

## Các pha và dữ liệu

Bốn pha theo thứ tự: **Vào chỗ** (`vao_cho`), **Sẵn sàng** (`static`), **Bộc phát** (`sprint_start`), **Chạy lao** (`drive_phase`). Nhãn dùng khoảng `start_frame`–`end_frame` bao gồm cả hai đầu. Có hai lớp ngoài pha (`outside_pre`, `outside_post`); pha vắng mặt cần được biểu diễn rõ, không tạo đoạn giả.

Bộ dữ liệu được mô tả có 30 clip: 23 HLV và 7 học viên, mỗi clip gắn với một người. Pose cache chứa keypoint COCO-17 và độ tin cậy; có thể có frame NaN/thiếu phát hiện. Audit được ghi nhận trong tài liệu cho biết 30 nhãn khớp 30 cache và không có lỗi schema tại thời điểm audit. Đây không chứng minh chất lượng pose hoặc độ đồng thuận người gán nhãn.

## Nhận diện pha và quy trình huấn luyện

Đặc trưng từ pose gồm hình học và động học (tư thế hông/vai, cổ tay so với mặt đất, trọng tâm, góc thân/khớp, tốc độ), chuẩn hóa theo cơ thể, làm mượt/nội suy ngắn và tổng hợp cửa sổ thời gian. Bộ phân lớp frame hỗ trợ LightGBM hoặc logistic regression. Bộ giải mã HSMM trái–phải áp đặt thứ tự pha, prior thời lượng và khả năng bỏ qua pha. Code hỗ trợ augmentation, tinh chỉnh decoder và calibration confidence, nhưng lịch sử các bản v1–v5 ghi augmentation tắt; v3–v5 cũng tắt tuning.

Đánh giá dùng leave-one-person-out (LOPO); do mỗi người hiện có một clip, tương đương bỏ một clip mỗi fold. Các metric quan trọng gồm tỷ lệ biên đúng trong dung sai, lỗi từng biên, F1 đoạn và F1 frame. Frame accuracy/F1 đoạn không thay thế độ chính xác định vị ranh giới.

## Kết quả và cách hiểu đúng

- Báo cáo quy trình (13/11/2026) mô tả OOF trên 23 clip HLV: cấu hình long-time đạt 0,678 / 0,661 / 0,687 ở dung sai ±0,2 giây theo seed 0/1/2; baseline tương ứng 0,626 / 0,609 / 0,609. Tín hiệu cải thiện seed 2 có CI ghép cặp không chứa 0; các seed không phải tập dữ liệu độc lập.
- Báo cáo quy trình cũng nêu artifact v5 được fit trên 23 clip HLV. Tuy nhiên, log `OOF clip accuracy` 0,409 không nêu rõ dung sai, vì vậy không được đồng nhất với điểm ±0,2 giây.
- Báo cáo kỹ thuật hội đồng (26/11/2026) đối chiếu artifact hiện có và ghi nhận LOPO nhóm HLV, ±3 frame: tỷ lệ biên tổng hợp 0,417, CI bootstrap 95% 0,313–0,522. Không có đánh giá học viên tương ứng được xác nhận.
- Tài liệu quy trình ghi v5 là 0,409 (CI 0,313–0,513), trong khi báo cáo hội đồng nêu 0,417 cho summary JSON và không thể xác nhận JSON gắn riêng với v4 hay v5. Giữ hai số theo nguồn; cần manifest phiên bản và metric rõ ràng trước khi chốt số liệu công bố.
- Điểm yếu lặp lại rõ nhất là biên đầu **Vào chỗ**: nhiều lần bỏ sót hoặc lệch lớn. Báo cáo hội đồng ghi chỉ 2/23 (8,7%) đúng ±3 frame trên toàn bộ ground truth ở biên này; báo cáo quy trình cũng cho thấy miss/outlier đáng kể ở phép đo ±0,2 giây.
- Các giới hạn chính: mẫu nhỏ; chưa đánh giá riêng học viên; chưa đo bất đồng nhãn; chưa có baseline heuristic so cùng fold; chưa hiệu chỉnh/đánh giá confidence đầy đủ; chưa chứng minh suy luận end-to-end trên video mới qua giao diện trong log được mô tả.

**Kết luận triển khai:** dùng mô hình như công cụ đề xuất có người duyệt. Chưa đủ bằng chứng để tự xác nhận biên hoặc tự động chốt điểm không giám sát.

## Chấm điểm kỹ thuật

Báo cáo chi tiết điểm (24/11/2026) nói rõ đây là tái tạo từ YAML V3.0 và 23 báo cáo app_demo, chưa đối chiếu mã nguồn. Phần công thức tái tạo được: điểm tiêu chí `100 × exp(−d²/(2×tol²))`, trong đó `d` là khoảng cách ra ngoài khoảng đạt; trong khoảng đạt thì 100. Điểm pha là trung bình có trọng số mức tiêu chí: PRIMARY=1, SECONDARY=0,5, INFO=0; chỉ số thiếu bị bỏ khỏi phép tính theo tái tạo. Điểm tổng là trung bình có trọng số pha; pha không chấm bị loại và trọng số còn lại chuẩn hóa lại. `drive_phase` có trọng số pha 0, chỉ tham khảo.

Tái tạo khớp trong 0,05 điểm ở 18/23 clip; 5 clip lệch tối đa 0,17. Nguồn đo góc, cách lấy đại diện trong pha, chọn chân trước, cắt pha, quy tắc confidence và xử lý PRIMARY thiếu dữ liệu vẫn cần kiểm chứng bằng mã. Confidence “cao” không đồng nghĩa video tốt; cần xem cùng cờ chất lượng.

## Việc cần ưu tiên theo tài liệu

1. Chuẩn hóa manifest phiên bản, metric, dung sai, seed và danh sách fold.
2. So baseline heuristic trên đúng các fold và điều kiện đánh giá.
3. Gán lặp/độc lập một phần clip để đo độ bất đồng, đặc biệt biên Vào chỗ.
4. Đánh giá riêng HLV và học viên; bổ sung test theo người độc lập.
5. Kiểm tra inference thật từ video qua review UI, lưu nhãn đã duyệt và xác minh resolver.
6. Duy trì duyệt thủ công cho đến khi đạt tiêu chí nghiệm thu; đối chiếu mã nguồn để hoàn tất công thức scoring còn suy luận.

## Bản gốc đã lưu trong thư mục dự án

- `Bao_cao_hoi_dong_nhan_dien_pha_xuat_phat_thap.docx`
- `Bao_cao_quy_trinh_phan_doan_pha_AI_Coach.docx`
- `Quy trình huấn luyện mô hình tự động nhận diện pha xuất phát thấp.docx`
- `AI_Coach – Báo cáo chi tiết cách tính điểm (Chạy nước rút, xuất phát thấp) (1).docx`
