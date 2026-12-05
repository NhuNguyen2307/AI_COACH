# Hướng dẫn chấm độc lập — xuất phát thấp (không bàn đạp)

Phiên bản: 1 · Bộ video: 11 clip đã ẩn danh · Thời gian dự kiến: 25–35 phút

## Mục đích
Phiếu này thu thập đánh giá chuyên môn độc lập để đối chiếu với điểm của hệ thống. Không có đáp án chấm sẵn cho từng video; hãy chấm theo nhận định chuyên môn của thầy/cô.

## Nguyên tắc chấm
1. Chấm độc lập; không trao đổi điểm/nhận xét với người chấm khác trước khi nộp.
2. Không xem kết quả, điểm số hoặc phản hồi của AI.
3. Video đã được đổi mã thành V001–V011. Chấm theo động tác quan sát được; không giả định người tập đúng hay sai vì họ thuộc nhóm học viên.
4. Có thể xem lại, tua hoặc xem chậm.
5. Điểm tổng là nhận định tổng thể, không bắt buộc bằng trung bình ba pha.
6. Khoảng thời gian ba pha nằm trong `PHASE_TIMESTAMPS.csv`, tính bằng giây. Đây là các mốc đã được dự án rà soát để mọi người chấm cùng đoạn; nếu mốc có vẻ cắt lệch động tác, vui lòng ghi mã video và thời điểm trong `notes`. Hãy chấm đúng đoạn tương ứng. Pha chạy lao không chấm vì người tập có thể ra khỏi khung. Nếu một pha không thể đánh giá, để trống điểm pha đó và ghi mã video cùng lý do trong `notes`.

## Thang điểm 0–100
- 90–100: Rất tốt — gần chuẩn mực, không có lỗi đáng kể.
- 75–89: Tốt — đúng kỹ thuật, chỉ có lỗi nhỏ.
- 60–74: Đạt — đúng ý chính, có lỗi cần chỉnh.
- 40–59: Yếu — nhiều lỗi hoặc có lỗi lớn ảnh hưởng hiệu quả.
- 0–39: Kém — sai cơ bản về kỹ thuật.

Dùng số nguyên 0–100. Chỉ để trống khi thực sự không đánh giá được; ghi lý do trong `notes`.

## Tiêu chí theo pha
### Vào chỗ (`vao_cho`)
- Vị trí gối chân trước và chân sau hợp lý.
- Hai tay chống rộng khoảng bằng vai; khuỷu tay thẳng.
- Thân và đùi trước tạo góc phù hợp.
- Đầu ở vị trí tự nhiên so với thân.

### Sẵn sàng (`static`)
- Góc gối hai chân phù hợp.
- Hông nâng cao hơn vai ở mức phù hợp.
- Tay chống thẳng, chắc; tư thế ổn định.

### Bộc phát (`sprint_start`)
- Thân lao về trước với độ nghiêng phù hợp.
- Chân trước duỗi khi đạp; chân sau rời vị trí trước chân trước.
- Tay đánh đối diện chân sau.
- Góc chân–mặt đất và thời điểm bước đầu hợp lý.

## Điền phiếu CSV
Mỗi dòng ứng với video có cùng mã trong `Danh_sach_Video`. Điền `overall_score`, ba cột điểm pha, `error_tags` và `notes`; không sửa cột `code`. Nếu không có lỗi đáng kể, để `error_tags` trống.

Chọn lỗi trong `error_vocab.csv`. Nếu ghi nhiều mã lỗi, ngăn cách bằng dấu `|`. Lỗi ngoài danh sách: ghi `other` và mô tả ngắn trong `notes`. Lưu phiếu dưới tên ban đầu (`HLV_A.csv` hoặc `HLV_B.csv`) ở định dạng CSV UTF-8 rồi gửi lại người tổ chức.
