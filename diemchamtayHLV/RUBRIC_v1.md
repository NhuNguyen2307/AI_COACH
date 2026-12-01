# RUBRIC_v1 — Hướng dẫn chấm điểm kỹ thuật xuất phát thấp (không bàn đạp)

Phiên bản: v1 · Dành cho: HLV chấm độc lập · Thời gian dự kiến: 45–60 phút / 23 video

## 1. Mục đích
Nghiên cứu so sánh điểm của hệ thống AI với đánh giá của HLV. Điểm của thầy/cô là
**chuẩn tham chiếu** nên rất cần chấm theo **đánh giá chuyên môn thực tế** của mình.
Không có đáp án "đúng" cho riêng bộ này; hãy chấm như khi đang huấn luyện.

## 2. Nguyên tắc để kết quả khách quan
1. **Chấm ĐỘC LẬP.** Không trao đổi điểm hay nhận xét với HLV khác cho tới khi nộp phiếu.
2. **Không đoán** video của ai, VĐV nào hay HLV nào quay. Video đã được ẩn danh.
3. Có thể xem lại, tua, bật chậm bao nhiêu lần cũng được.
4. Không cần tính điểm theo công thức: `overall_score` là **đánh giá tổng thể của thầy/cô**,
   không bắt buộc bằng trung bình của 3 pha.
5. Điều kiện quay: **không có bàn đạp**. Hãy đánh giá tư thế theo điều kiện thực tế này.

## 3. Thang điểm 0–100 (dùng chung cho mọi pha)
| Điểm | Mức | Ý nghĩa |
|---|---|---|
| 90–100 | Rất tốt | Gần như chuẩn mực, không có lỗi đáng kể |
| 75–89  | Tốt | Đúng kỹ thuật, có lỗi nhỏ không ảnh hưởng hiệu quả |
| 60–74  | Đạt | Đúng ý chính, có 1–2 lỗi rõ cần chỉnh |
| 40–59  | Yếu | Nhiều lỗi hoặc 1 lỗi lớn ảnh hưởng hiệu quả |
| 0–39   | Kém | Sai cơ bản kỹ thuật |

Chỉ dùng số nguyên. Bỏ trống ô nếu **thực sự không đánh giá được** (ví dụ pha bị che khuất) và ghi lý do vào `notes`.

## 4. Tiêu chí từng pha
Khoảng thời gian của từng pha cho trong `PHASE_TIMESTAMPS.csv`. Hãy chấm **đúng đoạn đó**.

### 4.1 Vào chỗ (cột `vao_cho`)
- Gối chân trước và chân sau ở vị trí hợp lý
- Hai tay chống, **rộng khoảng bằng vai**
- Tay thẳng, không gập khuỷu
- Thân – đùi trước tạo góc phù hợp
- Đầu ở vị trí tự nhiên so với thân (không cúi/ngẩng quá)

### 4.2 Sẵn sàng (cột `static`) — pha quan trọng nhất
- Góc gối chân trước và chân sau đúng tư thế sẵn sàng
- **Hông nâng cao hơn vai** ở mức phù hợp
- Tay thẳng, chống chắc
- Tư thế **ổn định, giữ yên**, không dao động

### 4.3 Bộc phát (cột `sprint_start`)
- Thân lao về trước với độ nghiêng phù hợp ngay khi bật
- Chân trước duỗi gần hoàn toàn khi đạp
- Chân sau rời vị trí xuất phát trước chân trước
- Tay đánh đối diện chân sau
- Góc chân – mặt đất hợp lý khi kết thúc đạp
- Bước chân đầu tiên đúng thời điểm

> Pha "Chạy lao" (bước 4) **không chấm** do VĐV ra khỏi khung hình.

## 5. Cách điền phiếu (`HLV_A.csv` / `HLV_B.csv`)
- **Mỗi dòng trong phiếu ứng với video có cùng tên** (dòng C001 ↔ file C001.mp4).
- Mở bằng Excel; **không đổi tên cột, không xoá/thêm dòng, không đổi cột `code`**.
- Điền: `overall_score`, `vao_cho`, `static`, `sprint_start` (số nguyên 0–100).
- `error_tags`: dán mã lỗi từ `error_vocab.csv`, **nhiều mã cách nhau bằng dấu chấm phẩy `;`**.
  Ví dụ: `static.knee_front_angle:low;static.hip_above_shoulder_norm:low`
  Nếu video không có lỗi đáng kể thì để trống. Lỗi không có trong danh mục: dùng `other` và mô tả ở `notes`.
- `notes`: ghi chú tự do (tuỳ chọn). Tránh dùng dấu xuống dòng.
- Lưu lại **ở định dạng CSV (UTF-8)** với tên file cũ rồi gửi lại.

## 6. Liên hệ
Nếu có thắc mắc về thao tác kỹ thuật (mở file, video lỗi...), liên hệ người gửi.
**Thắc mắc về chuyên môn chấm điểm vui lòng tự quyết định theo kinh nghiệm**, ghi vào `notes`.
