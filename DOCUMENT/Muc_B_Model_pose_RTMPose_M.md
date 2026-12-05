# B. Mô hình được sử dụng và so sánh mô hình được chọn

## B.1. Mô hình được sử dụng

Hệ thống AI Coach sử dụng **RTMPose-M** để ước lượng tư thế người từ video. Mô hình được triển khai dưới dạng ONNX tại `weights/rtmpose-m.onnx` và được nạp bằng ONNX Runtime. Cấu hình mặc định trong `config/system_config.yaml` đặt `pose_backend: rtmpose`, đường dẫn mô hình là `weights/rtmpose-m.onnx`, thiết bị suy luận là CUDA (có thể chuyển sang CPU), và vùng hộp người được mở rộng thêm 10% trước khi cắt ảnh.

Trong triển khai, việc nhận diện tư thế được tách thành ba công đoạn:

1. **Phát hiện và theo dõi người:** YOLO với trọng số `weights/yolo11n.pt` phát hiện hộp bao quanh người; ByteTrack duy trì mã theo dõi giữa các khung hình. YOLO ở cấu hình này chỉ làm detector/tracker, không phải mô hình ước lượng keypoint.
2. **Ước lượng keypoint:** hộp người được nới rộng, cắt khỏi khung hình, đổi kích thước về 192 × 256, chuyển BGR sang RGB và chuẩn hóa theo mean/std được khai báo trong `stage2_pose/pose_extractor.py`. Crop sau đó được đưa vào RTMPose-M ONNX.
3. **Giải mã và đưa vào pipeline:** hai đầu ra SimCC theo trục X/Y được giải mã thành tọa độ và confidence của 17 keypoint COCO. Tọa độ được quy đổi trở lại hệ tọa độ khung hình gốc; các `PoseFrame` tiếp tục qua bước lọc track, làm mượt tín hiệu, trích đặc trưng và chấm điểm.

17 điểm COCO gồm mũi; mắt và tai trái/phải; vai, khuỷu tay, cổ tay, hông, đầu gối và mắt cá chân trái/phải. Đây là bộ điểm chung mà các bước trích đặc trưng và chấm động tác của dự án sử dụng. Confidence tối thiểu mặc định để một khớp được xem là nhìn thấy là 0,35.

## B.2. Lý do lựa chọn

RTMPose-M được chọn làm backend mặc định vì kiến trúc hiện tại phân công riêng việc tìm người và việc ước lượng khớp: YOLO/ByteTrack cung cấp crop ổn định theo người, còn RTMPose-M dự đoán bộ keypoint COCO17 trên crop đó. Cách tổ chức này phù hợp với pipeline phân tích động tác theo từng người và cho phép đổi backend qua cấu hình mà không phải thay đổi các bước đặc trưng, phân pha và chấm điểm.

Mã nguồn mô tả RTMPose-M là backend được khuyến nghị và nêu ưu điểm xử lý che khuất; đây là nhận định thiết kế trong dự án, chưa phải kết luận từ benchmark đối chứng được chạy trên bộ dữ liệu của khóa luận.

## B.3. So sánh với các lựa chọn có trong mã nguồn

| Mô hình/phương án | Vai trò trong dự án | Đầu ra và ưu điểm phù hợp | Hạn chế/đánh đổi |
|---|---|---|---|
| **RTMPose-M ONNX + YOLO/ByteTrack** (được chọn) | Backend mặc định | RTMPose-M trả 17 keypoint COCO cho crop từng người; ByteTrack giữ liên kết người qua thời gian; ONNX Runtime hỗ trợ suy luận GPU hoặc CPU. | Có hai thành phần suy luận nên cần cài ONNX Runtime và Ultralytics; thông lượng phụ thuộc thiết bị và số người trong khung hình. |
| **YOLO-Pose** | Backend thay thế/fallback | Một mô hình dự đoán hộp người và keypoint COCO17; tích hợp trực tiếp trong Ultralytics, thuận tiện khi cần cấu hình gọn. | Trong code dự án, phương án này được giữ để tương thích/fallback; pipeline hiện chọn RTMPose-M làm backend chính. Muốn kết luận độ chính xác hay tốc độ tương đối cần chạy đối chứng cùng dữ liệu. |
| **MediaPipe Pose (BlazePose)** | Backend thay thế | Trả 33 landmark, gồm thêm các điểm gót chân và đầu bàn chân so với COCO17; có thể hữu ích khi đặc trưng cần các điểm bàn chân chi tiết. | Code mô tả đây là phương án single-person; dữ liệu 33 điểm cần được ánh xạ/phối hợp với schema và đặc trưng đang dùng. So sánh công bằng cần thống nhất tập điểm và dữ liệu. |

Lưu ý: `weights/yolo11n.pt` trong cấu hình hiện tại là trọng số detector người, không phải YOLO-Pose. Không nên gộp hai vai trò này khi mô tả mô hình được sử dụng.

## B.4. Tình trạng so sánh định lượng và kết luận

Dự án đã có kịch bản `assessment/C_pose_and_features/c3_model_comparison.py` để so sánh mô hình gốc với ít nhất một mô hình khác trên cùng các video. Các chỉ số được thiết kế gồm tương quan Spearman giữa điểm tổng, chênh lệch tuyệt đối điểm (trung bình và phân vị 90), tỷ lệ đổi mức xếp loại, tỷ lệ khung hình mất người, thông lượng khung hình/giây và PCK@0.2 nếu có nhãn keypoint thủ công.

Tại thời điểm rà soát mã nguồn, `assessment/config/assessment_config.yaml` để `c3.models: {}` và kết quả `assessment/C_pose_and_features/output/c3_model_comparison/NO_DATA.md` xác nhận chưa khai báo mô hình đối chứng. Đồng thời, C1 cũng chưa có `assessment/data/pose_gt.csv`. Vì vậy, chưa có căn cứ để đưa ra con số so sánh định lượng hoặc khẳng định RTMPose-M chính xác/tốt hơn YOLO-Pose hay MediaPipe trên dữ liệu dự án.

**Kết luận:** mô hình pose đang được sử dụng là **RTMPose-M ONNX**, kết hợp **YOLO + ByteTrack** để phát hiện và theo dõi người. Đây là lựa chọn mặc định của pipeline hiện tại. Muốn hoàn thiện kết luận so sánh bằng thực nghiệm, cần khai báo tối thiểu một backend đối chứng trong `c3.models`, chạy C3 trên cùng tập video, và bổ sung nhãn keypoint thủ công nếu cần báo cáo PCK/OKS.

## Nguồn kiểm chứng trong mã nguồn

- `config/system_config.yaml`: backend mặc định và các tham số RTMPose/YOLO.
- `stage2_pose/pose_extractor.py`: tiền xử lý, chạy ONNX, giải mã SimCC, bộ keypoint và các backend thay thế.
- `core/pose_schema.py`: schema COCO17/POSE33 dùng chung.
- `assessment/C_pose_and_features/c3_model_comparison.py`: chỉ số và quy trình đối chiếu mô hình.
- `assessment/config/assessment_config.yaml` và `assessment/C_pose_and_features/output/c3_model_comparison/NO_DATA.md`: trạng thái chưa có cấu hình/kết quả so sánh.
