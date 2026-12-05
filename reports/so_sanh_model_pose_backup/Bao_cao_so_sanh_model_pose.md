# Tổng hợp đánh giá hai mô hình pose từ dữ liệu backup

## Kết luận chính

Hai lượt đánh giá backup so sánh **YOLOv8m-Pose (COCO17)** với **MediaPipe Pose (33 landmark)** trên cùng từng video. Ở chỉ số tỷ lệ frame hợp lệ, YOLOv8m-Pose tốt hơn trong **32/33 video** (10/11 học viên và 22/22 HLV). Trung vị tỷ lệ frame hợp lệ của YOLO là **74,7%** ở nhóm học viên và **83,9%** ở nhóm HLV; MediaPipe lần lượt là **22,1%** và **6,3%**. Đây là bằng chứng thực nghiệm trong các backup ủng hộ lựa chọn YOLOv8m-Pose thay cho MediaPipe cho pipeline đo tư thế này.

**Giới hạn quan trọng:** các backup không chạy RTMPose-M. Vì vậy kết quả này không phải phép so sánh RTMPose-M với YOLO-Pose và không xác nhận RTMPose-M hiện tại là lựa chọn tốt nhất. Mã nguồn hiện tại sử dụng RTMPose-M ONNX cùng YOLO/ByteTrack; đó là kiến trúc khác với lượt đánh giá lịch sử YOLOv8m-Pose end-to-end.

## So sánh chỉ số chính

| Nhóm video | Số video | Model | Median detect người | Median frame hợp lệ | Video đạt frame hợp lệ ≥70% | Median thời gian xử lý/video | Median thông lượng ước tính |
|---|---:|---|---:|---:|---:|---:|---:|
| HLV | 22 | YOLOv8m-Pose | 100.0% (22/22 ≥85%) | 83.9% | 18/22 | 26.8 giây | 18.8 frame/giây |
| HLV | 22 | MediaPipe Pose | 100.0% (22/22 ≥85%) | 6.3% | 0/22 | 38.8 giây | 15.0 frame/giây |
| Học viên | 11 | YOLOv8m-Pose | 100.0% (10/11 ≥85%) | 74.7% | 7/11 | 39.8 giây | 18.9 frame/giây |
| Học viên | 11 | MediaPipe Pose | 99.6% (10/11 ≥85%) | 22.1% | 1/11 | 49.5 giây | 16.4 frame/giây |

## Đối chiếu cùng video

| Nhóm | YOLO frame hợp lệ cao hơn | Bằng nhau | MediaPipe cao hơn | Trung vị chênh lệch YOLO − MediaPipe |
|---|---:|---:|---:|---:|
| HLV | 22/22 | 0 | 0 | +67.6 điểm % |
| Học viên | 10/11 | 0 | 1 | +29.8 điểm % |

## Kết quả QC trên model chính YOLO

| Nhóm | ACCEPT | REVIEW | REJECT | Đạt GATE kỹ thuật |
|---|---:|---:|---:|---:|
| HLV | 4 | 13 | 5 | 18/22 |
| Học viên | 0 | 5 | 6 | 6/11 |

Biểu đồ quyết định phản ánh pipeline rule-based chạy với YOLO làm model chính. Số ACCEPT thấp không đồng nghĩa YOLO thua MediaPipe: các tiêu chí còn gồm cadence, đối xứng, cảnh báo nhiều người và ngưỡng kỹ thuật. Báo cáo gốc tự ghi các ngưỡng điểm kỹ thuật là giả định ban đầu cần HLV/giáo trình xác nhận.

## Cách đọc chỉ số và điều kiện chạy

- `pct_detected`: tỷ lệ frame có người/keypoint pose được detector trả về. Cả hai model có median xấp xỉ 99–100%; đây không phải chỉ số về độ đúng của từng khớp.
- `pct_valid`: tỷ lệ frame có đủ toàn bộ keypoint bắt buộc và thân người đủ lớn theo điều kiện trong pipeline. Đây là chỉ số phân biệt rõ nhất trong các báo cáo này; nó không đo sai số tọa độ so với nhãn tay.
- GATE kỹ thuật gồm `pct_detected ≥ 0,85`, `pct_valid ≥ 0,70`, đoạn mất detection dài nhất `≤ 1 giây`, và video dài `≥ 2 giây`. Các điều kiện áp dụng cho quyết định/QC, không phải benchmark chuẩn hóa độc lập.
- Manifest của cả hai lượt chạy ghi YOLO `yolov8m-pose.pt`, `imgsz=960`, `conf_threshold=0.5`; MediaPipe `model_complexity=2` và ngưỡng detect/track 0.5. Phiên bản được ghi: Ultralytics 8.4.174, MediaPipe 0.10.9, OpenCV 5.0.0.
- Số video HLV là 22 clip thuộc 15 HLV; phân bố không cân bằng (HLV01 có 6 clip; HLV07 và HLV012 có 2 clip; các HLV khác 1 clip). Nhóm học viên có 11 clip. Không nên diễn giải mỗi clip như một vận động viên độc lập.
- Thông lượng trong bảng chỉ là `số frame / processing_time_s` ghi trong manifest. Máy chạy, batching, GPU/CPU và mức song song không được kiểm soát/tường trình đầy đủ, nên không dùng để khẳng định model nào nhanh hơn một cách tổng quát.
- Bộ metric gắn cờ `ANKLE_APPROX` cho YOLO vì tính góc cổ chân bằng hướng cẳng chân; MediaPipe có foot-index để tính góc trực tiếp. Đây là đánh đổi khi chọn YOLO nếu đánh giá kỹ thuật cần góc cổ chân chính xác.

## Khuyến nghị đưa vào luận văn

Có thể kết luận: “Trong đánh giá ghép cặp trên 33 video (22 video HLV, 11 video học viên), YOLOv8m-Pose cho tỷ lệ frame hợp lệ cao hơn MediaPipe ở 32/33 video. Trung vị `pct_valid` của YOLO đạt 83,9% trên nhóm HLV và 74,7% trên nhóm học viên, so với 6,3% và 22,1% của MediaPipe. Kết quả hỗ trợ lựa chọn YOLOv8m-Pose trong lần đánh giá này. Do chưa có nhãn keypoint ground-truth và chưa chạy RTMPose-M trên cùng tập video, kết quả chỉ phản ánh độ sẵn sàng/độ phủ keypoint theo điều kiện hợp lệ của pipeline, chưa chứng minh sai số tọa độ thấp hơn hoặc ưu thế của RTMPose-M.”

Để nối kết luận lịch sử với hệ thống hiện tại, cần chạy RTMPose-M, YOLOv8m-Pose và MediaPipe trên cùng danh sách video, cùng cấu hình decode/resize, lưu lại môi trường thiết bị, rồi đánh giá thêm PCK/OKS hoặc sai số góc trên tập frame đã gán nhãn thủ công.

## Hình minh họa

### Trung vị tỷ lệ frame hợp lệ và detect

![So sánh median frame hợp lệ và detect](01_ty_le_hop_le_va_detect.png)

### So sánh ghép cặp theo từng video

![Tỷ lệ frame hợp lệ ghép cặp theo video](02_doi_chieu_ghep_cap.png)

### Kết quả QC theo model chính YOLO

![Kết quả QC theo YOLO](03_quyet_dinh_qc.png)

## Nguồn dữ liệu

- `test_posemodal/_aggregated/summary_video_level.csv`, `test_posemodal/_figures/evaluation_report.txt`, `test_posemodal/_figures/video_decision.csv`, `test_posemodal/_aggregated/run_manifest.json`.
- `test_posemodal_trainee/_aggregated/summary_video_level.csv`, `test_posemodal_trainee/_figures/evaluation_report.txt`, `test_posemodal_trainee/_figures/video_decision.csv`, `test_posemodal_trainee/_aggregated/run_manifest.json`.
- Định nghĩa validity/metric và điều kiện đánh giá được đối chiếu với `tools/extract_pose/extract_pose_dataset.py` và `stage1_data/visualize_dataset.py` trong bản dự án hiện tại.
