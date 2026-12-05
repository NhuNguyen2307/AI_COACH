# Báo cáo quy trình nhận diện người, bám theo vận động viên và trích xuất Pose

## Tóm tắt

Trong cấu hình hiện tại, AI Coach kết hợp **YOLO + ByteTrack** để phát hiện người và theo dõi người giữa các khung hình, sau đó đưa từng crop người vào **RTMPose-M ONNX** để ước lượng 17 khớp COCO. Chuỗi pose được chuẩn hóa theo thời gian, chọn một người chính, giữ nguyên chỉ số frame, nội suy một số khe khuyết ngắn và làm mượt trước khi trích đặc trưng động tác.

Vai trò được tách như sau: **YOLO tìm người; ByteTrack cấp/duy trì track ID; RTMPose-M dự đoán tọa độ khớp; tracker của dự án chọn một người cho pipeline; SignalSmoother xử lý tín hiệu pose theo thời gian.** Nội suy là hậu xử lý cho khớp có confidence thấp/mất ngắn, không phải cách RTMPose-M nhận diện khớp bị che. Các bước này tạo pose 2D từ video đơn camera, không dựng bộ xương 3D.

## 1. Cấu hình nhận diện đang dùng

Các giá trị dưới đây được đọc từ `config/system_config.yaml` và `stage2_pose/pose_extractor.py`:

| Thành phần | Cấu hình hiện tại | Nhiệm vụ |
|---|---|---|
| Backend pose | `rtmpose` | Chọn kiến trúc RTMPose-M ONNX kết hợp YOLO/ByteTrack. |
| Detector/tracker | `weights/yolo11n.pt` | Tạo hộp người và theo dõi đối tượng; file này là detector, không phải YOLO-Pose. |
| Ngưỡng detector | `yolo_conf: 0.6` | Ngưỡng confidence cho detection YOLO. |
| Kích thước YOLO | `yolo_imgsz: 640` | Kích thước inference detector theo cấu hình Ultralytics. |
| Tracker | `bytetrack.yaml`, `persist=True` | Duy trì track trong chuỗi frame/video và trả ID nếu có. |
| Pose estimator | `weights/rtmpose-m.onnx` | Ước lượng 17 khớp COCO cho từng crop người. |
| ONNX device | `cuda` | Dùng CUDAExecutionProvider trước, CPUExecutionProvider làm provider dự phòng. |
| Padding crop | `rtmpose_bbox_pad: 0.10` | Mở rộng hộp người 10% trước khi crop. |
| Ngưỡng confidence chung | `min_keypoint_confidence: 0.35` | Dùng ở bước SignalSmoother để quyết định khớp cần nội suy. |

## 2. Sơ đồ luồng xử lý

```mermaid
flowchart TD
    A[Video đầu vào] --> B[Giải mã tuần tự từng frame]
    B --> C[YOLO phát hiện hộp người]
    C --> D[ByteTrack gán track ID qua thời gian]
    D --> E[Mở rộng hộp 10%, crop từng người]
    E --> F[Resize 192 x 256, BGR sang RGB, chuẩn hóa]
    F --> G[RTMPose-M ONNX suy luận SimCC]
    G --> H[Giải mã 17 keypoint COCO về pixel frame gốc]
    H --> I[PoseFrame theo frame: xy, confidence, bbox, track ID]
    I --> J[Lọc người lớn nhất theo cấu hình]
    J --> K[ByteTrack-aware tracker chọn người chính]
    K --> L{Có pose ở frame?}
    L -- Có --> M[Giữ pose đã chọn]
    L -- Không --> N[Thêm placeholder NaN, conf = 0]
    M --> O[Nội suy khe mất ngắn theo confidence]
    N --> O
    O --> P[Làm mượt Savitzky-Golay theo từng khớp]
    P --> Q[Normalizer và quality checks]
    Q --> R[Đặc trưng, pha động tác, chấm điểm]
```

## 3. Các giai đoạn chi tiết

### 3.1. Đọc video và giữ định danh frame

`PoseExtractor.extract_video()` mở video bằng OpenCV rồi đọc lần lượt từng frame. Mỗi kết quả có `frame_idx` tăng tuần tự từ 0 và `timestamp_s = frame_idx / fps`. Nếu OpenCV không lấy được FPS trong extractor, giá trị dự phòng ở đây là 30 FPS; ở tầng pipeline, FPS được đọc riêng từ metadata và có `fallback_fps: 30.0` trong cấu hình.

Việc giữ `frame_idx` nguyên bản quan trọng vì file pha thủ công, thời điểm sự kiện và dự đoán pose cùng tham chiếu tới chỉ số frame. Tracker hiện tạo placeholder cho frame không phát hiện được người để không làm co/đổi chỉ số chuỗi.

### 3.2. Phát hiện người bằng YOLO

Với mỗi frame, RTMPose backend gọi `YOLO.track()` bằng ngưỡng `conf=0.6`, `imgsz=640`, thiết bị `cuda:0`, tracker `bytetrack.yaml` và `persist=True`. Nếu không có kết quả hoặc không có hộp người, frame đó trả danh sách detection rỗng.

Kết quả detector gồm các hộp `xyxy`, điểm detection và ID theo dõi nếu ByteTrack trả ID. YOLO trong bước này chỉ cấp vị trí hộp người; tọa độ keypoint cuối cùng được RTMPose-M dự đoán.

### 3.3. Bám người bằng ByteTrack và chọn người chính

ByteTrack được Ultralytics gọi bên trong `YOLO.track()` để gắn `track_id` giữa các frame. Các `track_id` được chuyển kèm từng detection sang đối tượng `PoseFrame`. `track_and_filter()` chọn chế độ ByteTrack nếu thấy ID trong tối đa 10 frame đầu; nếu không thấy ID ở đoạn kiểm tra này, code dùng CentroidTracker làm fallback cho cả chuỗi.

Sau đó pipeline dự án áp dụng bộ lọc `select_largest_person` (mặc định bật), giữ detection có hộp lớn nhất ở mỗi frame. Chuỗi còn lại đi vào `track_and_filter()`: nếu phát hiện được ByteTrack ID, `ByteTracker` ưu tiên ID chính đã chọn; khi ID đó vắng mặt, mã fallback sang heuristic `largest_and_central` (kết hợp kích thước hộp và độ gần tâm khung). ID chính có thể được đổi sau khi mất liên tục; mã có log cảnh báo khi mất quá 5 frame.

**Giới hạn cần hiểu đúng:** bộ lọc hộp lớn nhất chạy ở pipeline trước `track_and_filter()`. Vì vậy các detection nhỏ hơn bị bỏ trước khi tracker của dự án chọn ID; trong cảnh nhiều người, việc một người khác trở thành người lớn nhất có thể ảnh hưởng chuỗi detection đưa vào tracker. Cơ chế này nhằm chọn vận động viên chính theo kích thước trong ảnh, nhưng không phải bộ nhận dạng danh tính người. Nên xem lại overlay ở các cảnh có người nền hoặc giao cắt.

Nếu một frame không có pose được chọn, tracker tạo `PoseFrame` placeholder với tọa độ NaN, confidence 0, giữ `frame_idx`, timestamp và ID chính hiện có. Frame không bị xóa khỏi chuỗi; các bước sau có thể nhận diện đoạn thiếu và quality gate có thể loại dữ liệu không đủ. Nếu toàn bộ clip không tạo được chuỗi pose nào, `_extract_tracked()` phát sinh lỗi thay vì trả một chuỗi placeholder cho cả clip.

### 3.4. Crop người và chuẩn bị đầu vào RTMPose-M

Với mỗi hộp YOLO, code thêm 10% chiều rộng hộp ở mỗi cạnh ngang và 10% chiều cao ở mỗi cạnh dọc, giới hạn trong biên ảnh, rồi crop. Trước khi cắt, tổng kích thước hộp có thể tăng khoảng 20% mỗi chiều. Crop được resize thành **192 × 256**, đổi kênh màu từ BGR sang RGB, trừ mean `[123.675, 116.28, 103.53]`, chia std `[58.395, 57.12, 57.375]` và đổi trục tensor thành `(1, 3, 256, 192)` trước khi đưa vào ONNX Runtime.

Nếu crop rỗng, frame không tạo detection pose tương ứng. Lỗi suy luận cho một crop được bắt và bỏ qua detection đó; các crop khác của frame vẫn có thể tiếp tục.

### 3.5. Dự đoán và giải mã keypoint

RTMPose-M trả hai đầu ra SimCC theo trục X và Y. Với từng keypoint, code lấy bin có logit cao nhất ở mỗi trục và chuyển tọa độ từ crop về tọa độ pixel của frame gốc. Các keypoint được tổ chức theo COCO17:

`nose`, mắt/tai trái-phải, vai, khuỷu tay, cổ tay, hông, đầu gối và mắt cá chân trái-phải.

Mỗi kết quả `PoseFrame` giữ `xy` dạng `(17, 2)`, confidence `(17,)`, tên khớp, bbox, `frame_idx`, timestamp và `track_id`.

**Lưu ý về trường confidence:** trong RTMPose code hiện lấy giá trị logit cực đại trên hai đầu ra SimCC, không áp dụng sigmoid/softmax. Do đó không nên diễn giải confidence này như xác suất đã hiệu chuẩn 0–1 hoặc so trực tiếp trị số confidence giữa RTMPose, YOLO và MediaPipe nếu chưa hiệu chuẩn chung. Ngưỡng dự án `0.35` là ngưỡng vận hành trên giá trị được lưu trong pipeline, không tự động có nghĩa “35% xác suất đúng”.

## 4. Nội suy và làm mượt

`SignalSmoother` được tạo trong `Pipeline` với `conf_threshold=0.35`. Theo mặc định:

1. Với từng khớp, confidence thấp hơn ngưỡng được xem là thiếu và tọa độ được nội suy tuyến tính giữa các quan sát hợp lệ hai bên.
2. Khoảng mất dài hơn `max_gap=10` frame được đặt lại NaN. Không ngoại suy trước điểm hợp lệ đầu tiên hoặc sau điểm hợp lệ cuối cùng.
3. Tọa độ được làm mượt bằng Savitzky–Golay bậc 2 trên từng đoạn liên tục không-NaN. Cửa sổ được thích ứng theo FPS xấp xỉ 0,15 giây và giữ độ dài lẻ tối thiểu 5 frame.
4. Confidence gốc, `frame_idx`, bbox và `track_id` được giữ; chỉ chuỗi tọa độ `xy` được thay bằng tọa độ nội suy/làm mượt.

Vì vậy, nội suy có thể lấp một số khe thiếu ngắn nằm giữa các frame quan sát hợp lệ. Nó không phục hồi chắc chắn tư thế thật khi khớp bị che lâu, mất ở đầu/cuối video, hoặc detector/tracker đã chọn nhầm người. Các vị trí còn NaN tiếp tục được xử lý bởi chuẩn hóa và quality gate; hệ thống không được phép coi mọi tọa độ đã nội suy là quan sát trực tiếp.

## 5. Từ pose sang đặc trưng và điểm

Sau làm mượt, `Normalizer` chuyển tọa độ pixel thành góc và tỷ lệ theo kích thước cơ thể (thân người), để giảm ảnh hưởng của kích thước ảnh và khoảng cách camera. Góc và tỷ lệ chỉ được tính khi các khớp liên quan đủ confidence; `Normalizer` dùng ngưỡng tối thiểu mặc định 0,45, cao hơn ngưỡng 0,35 của bước nội suy.

Một frame không đủ nhóm khớp bắt buộc, hoặc thân quá nhỏ (mặc định body scale dưới 15 pixel), có thể thành frame không hợp lệ. Các bước tiếp theo có thể tính quality flags, trích đặc trưng theo pha, áp dụng quality gate rồi chấm điểm. Điểm cuối do đó phụ thuộc cả detector, tracker, pose, smoothing, chuẩn hóa, nhãn pha và cấu hình môn thể thao; không chỉ phụ thuộc vào RTMPose-M.

## 6. Xử lý che khuất: phần nào làm gì?

- **RTMPose-M:** dự đoán keypoint từ ảnh crop và cấu trúc tư thế đã học. Khi khớp bị che một phần, mô hình có thể vẫn ước lượng vị trí từ ngữ cảnh hình ảnh; code không có một nhánh “nội suy” riêng bên trong RTMPose để khôi phục khớp bị che.
- **ByteTrack:** duy trì ID hộp người qua thời gian; nó không dự đoán tọa độ khớp bị che và không tự tạo keypoint.
- **SignalSmoother:** nội suy tọa độ giữa các frame hợp lệ cho khe mất ngắn theo ngưỡng confidence. Đây là thao tác hậu kỳ trên chuỗi thời gian.
- **Quality gates:** giữ NaN/đánh dấu thiếu dữ liệu khi đoạn khuyết dài hoặc frame không đạt điều kiện; không nên ép mọi frame thành pose hợp lệ.

Vì vậy, phát biểu chính xác là **hệ thống có thể ước lượng keypoint khi hình ảnh còn đủ thông tin, duy trì theo dõi người giữa frame và nội suy một số khe mất ngắn sau suy luận**. Mức độ chịu che khuất của cả hệ thống cần đo bằng tập video có nhãn che khuất; chỉ cấu hình hoặc comment “robust với occlusion” chưa phải bằng chứng định lượng.

## 7. Điểm kiểm soát chất lượng khi vận hành

| Điểm kiểm soát | Cần quan sát | Ý nghĩa nếu không đạt |
|---|---|---|
| Decode/FPS | Video mở được; FPS/độ phân giải/frame count hợp lệ | Timestamp hoặc vận tốc có thể sai; frame có thể bị bỏ. |
| Detection | Số frame có bbox; confidence; kích thước bbox | Không có người/crop nhỏ làm mất khớp. |
| Tracking | `track_id`, số lần mất liên tục, chuyển ID | Có nguy cơ nhảy sang vận động viên/người nền khác. |
| Keypoint | Tọa độ hữu hạn, confidence từng khớp, visible ratio | Thiếu khớp bắt buộc làm góc/ratio thành NaN. |
| Nội suy | Độ dài gap, vị trí đầu/cuối chuỗi, confidence gốc | Gap dài không được lấp; cần giữ invalid và review. |
| Chất lượng hình học | body scale, tỷ lệ khớp hợp lệ, góc ngoài miền | Người quá nhỏ/che khuất/nhiễu có thể làm feature không tin cậy. |
| Kiểm tra trực quan | Overlay skeleton + bbox + ID trên video mẫu | Phát hiện bắt nhầm người, lệch khớp, trượt ID mà metric tổng không chỉ ra. |

Đối với đánh giá model, nên lưu đồng thời pose raw trước smoothing và pose sau smoothing; không trộn hai nguồn trong một phép đo. Mọi kết quả cần gắn với stem video, model/checkpoint, cấu hình, FPS, thiết bị và phiên bản thư viện.

## 8. Kết luận

Luồng hiện tại là **YOLO phát hiện hộp người → ByteTrack cấp ID → RTMPose-M ước lượng COCO17 trên crop → bộ lọc/tracker dự án chọn chuỗi một người → nội suy khe confidence thấp ngắn và làm mượt → chuẩn hóa/trích đặc trưng → quality gate/chấm điểm**.

Nội suy có tồn tại nhưng chỉ ở tầng xử lý tín hiệu sau mô hình, không phải cơ chế nhận diện khớp của RTMPose-M. Bộ tracker giữ ID và chọn người, không thay thế ước lượng keypoint. Khi báo cáo độ chính xác hoặc khả năng chịu che khuất, cần tách riêng các phần này và đánh giá bằng nhãn frame/keypoint độc lập.

## Mã nguồn đối chiếu

- `config/system_config.yaml`: lựa chọn backend và tham số chạy.
- `stage2_pose/pose_extractor.py`: YOLO/ByteTrack, crop/tiền xử lý, ONNX, SimCC và `PoseFrame`.
- `core/pipeline.py`: lọc người, gọi tracker, smoother và kết nối feature extractor.
- `stage2_pose/tracker.py`: ưu tiên ByteTrack ID, fallback centroid/heuristic, placeholder khi mất người.
- `stage2_pose/signal_smoother.py`: nội suy khớp thiếu, ngưỡng gap và Savitzky–Golay.
- `core/pose_schema.py`: schema COCO17 và dữ liệu mỗi frame.
- `stage3_features/normalizer.py`: ngưỡng confidence, kiểm tra khớp và chuẩn hóa hình học.
- `stage3_features/feature_extractor.py`: tổng hợp đặc trưng theo pha.
