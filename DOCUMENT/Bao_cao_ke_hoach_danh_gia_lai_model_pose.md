# Báo cáo kế hoạch đánh giá lại mô hình Pose cho AI Coach

## 1. Mục đích và kết luận cần trả lời

Mục tiêu là xác định mô hình pose nào phù hợp nhất với pipeline AI Coach trên **bộ video hiện đang dùng**, sau khi tên và phần mở rộng của video đã thay đổi. Báo cáo phân biệt hai câu hỏi:

1. **Mô hình nào định vị các khớp chính xác và ổn định hơn?** Cần so dự đoán với nhãn keypoint do người gán.
2. **Mô hình nào tạo ra kết quả chấm động tác phù hợp hơn?** Cần đo tác động của pose lên đặc trưng, phân pha và điểm cuối, rồi đối chiếu với đánh giá HLV.

Không dùng riêng tỷ lệ phát hiện người, confidence của model, hay điểm cuối do chính pipeline tạo ra để kết luận “độ chính xác pose”. Các chỉ số này trả lời những câu hỏi khác nhau và cần được báo cáo riêng.

## 2. Trạng thái hệ thống và dữ liệu hiện tại

### 2.1 Model đang được chọn trong mã nguồn

`config/system_config.yaml` đặt `pose_backend: rtmpose`. Backend này dùng:

- **RTMPose-M ONNX** tại `weights/rtmpose-m.onnx` để dự đoán 17 khớp COCO trên crop người, kích thước đầu vào 192 × 256.
- **YOLO `weights/yolo11n.pt` + ByteTrack** để phát hiện và theo dõi người. Trong cấu hình này YOLO là detector/tracker, không phải mô hình pose.
- `rtmpose_device: cuda` và `yolo_device: cuda:0` theo cấu hình mặc định; có thể đổi thiết bị theo môi trường chạy.
- Mở rộng hộp người 10% trước khi crop.

Do đó tên chính xác của model đang thử nghiệm là **hệ thống RTMPose-M + YOLO/ByteTrack**, không phải YOLO-Pose.

### 2.2 Hai model từng được so sánh trong backup

Hai thư mục backup đã so sánh **YOLOv8m-Pose (COCO17)** với **MediaPipe Pose (33 landmark, complexity 2)** trên cùng video. Manifest ghi YOLO `imgsz=960`, ngưỡng confidence 0,5; MediaPipe dùng ngưỡng detection/tracking 0,5.

Kết quả cũ cho thấy YOLOv8m-Pose có median `pct_valid` cao hơn MediaPipe ở cả hai nhóm: HLV **83,9% so với 6,3%** trên 22 video; học viên **74,7% so với 22,1%** trên 11 video. YOLO cao hơn ở 32/33 video. Đây là căn cứ lịch sử ủng hộ YOLOv8m-Pose hơn MediaPipe về **tỷ lệ frame thỏa điều kiện keypoint hợp lệ**. Nó chưa chứng minh sai số tọa độ thấp hơn vì backup không có ground-truth keypoint; cũng không đánh giá RTMPose-M.

### 2.3 Kiểm kê và ảnh hưởng của việc đổi tên

Trong workspace hiện tại, `data/raw_videos/COACH` có **23 MP4** và `data/phases` có **23 file pha khớp tên chính xác** với nhóm video này. `data/raw_videos/TRAINEE` có **11 file MOV**, tên theo dạng `TRAINE010.MOV`, `TRAINE02.MOV`…; đây khác quy ước tên trong backup (`trainee_SV...`).

Hiện `assessment/assess_lib/clips.py` có ba giả định quan trọng:

- C3 gọi `discover("coach")`, nên chỉ đánh giá nhóm HLV.
- Clip được nhận diện qua tên file pha `data/phases/<stem>.phases.json`; stem phải khớp chính xác giữa video, file pha, pose cache và nhãn tay.
- Hàm tìm video chỉ tìm `<stem>.mp4`. Vì vậy video `.MOV` không được C3 tìm thấy dù OpenCV có thể đọc được.

Không đổi thứ tự danh sách file để nối tên cũ/mới. Tôi đã tạo [manifest kiểm kê video hiện tại](video_manifest_hien_tai.csv) với 34 dòng, stem mới, nhóm, đường dẫn, phần mở rộng, dung lượng, tình trạng file pha/pose cache và trạng thái C3 discovery. Cả 23 HLV đều có pha và hiện đủ điều kiện discovery C3; cả 11 học viên đều có file pha nhưng C3 không đưa chúng vào. Cột `previous_video_id` và `sha256` để trống có chủ đích: chỉ điền tên cũ khi đã xác nhận cùng người/cùng clip, và tính hash khi đóng băng bộ dữ liệu. Bổ sung FPS/độ phân giải/số frame trước khi chạy. Một `video_id` phải giữ nguyên ở mọi CSV/JSON đầu ra của cùng một lượt đánh giá.

## 3. Model cần đưa vào lượt đánh giá lại

| Mã model trong báo cáo | Thành phần cần chạy | Vai trò | Lý do đưa vào |
|---|---|---|---|
| **RTMPose-M + YOLO/ByteTrack** | `weights/rtmpose-m.onnx`; detector `weights/yolo11n.pt`; ByteTrack | Model đang dùng trong dự án; mốc chính | Cần xác nhận lựa chọn hiện tại trên bộ video đã đổi tên. |
| **YOLOv8m-Pose** | Checkpoint `yolov8m-pose.pt` đúng phiên bản đã dùng trong backup; theo dõi người bằng bộ lọc/tracker chung của pipeline | Đối chứng lịch sử | Cho phép tái lập kết quả trước đây và so trực tiếp với model hiện tại. Cần đặt đúng checkpoint tại máy chạy và lưu hash file. |
| **MediaPipe Pose** | MediaPipe Pose, complexity 2; quy đổi bộ landmark sang 17 khớp COCO chung | Đối chứng lịch sử | Là lựa chọn cũ có 33 landmark; cho biết lợi ích thêm điểm bàn chân có bù được tỷ lệ frame hợp lệ thấp hay không. |

Nên so cả ba mô hình trên **cùng danh sách clip, cùng frame gốc, cùng định nghĩa người mục tiêu, cùng pha, cùng ngưỡng confidence xử lý hậu kỳ và cùng tiêu chí loại frame**. Các backend không nhất thiết có ngưỡng confidence cùng thang đo; hãy lưu ngưỡng gốc từng model và xác định riêng ngưỡng quy đổi trước khi xem kết quả.

**Điều kiện checkpoint:** trong `weights` hiện có `rtmpose-m.onnx` và `yolo11n.pt`; chưa thấy `yolov8m-pose.pt`. Muốn tái lập candidate lịch sử, phải cung cấp đúng file checkpoint YOLOv8m-Pose và ghi SHA-256, phiên bản Ultralytics cùng cấu hình inference vào manifest. Không thay bằng `yolo11n.pt`: file đó trong hệ thống hiện tại là detector người, không tương đương YOLO-Pose.

## 4. Các loại đánh giá cần thực hiện

### E0. Kiểm tra dữ liệu và khả năng tái lập

**Mục tiêu:** xác nhận từng clip thật sự vào lượt đánh giá và ghép đúng dữ liệu phụ trợ trước khi tốn thời gian suy luận.

**Kiểm tra:** số clip theo nhóm; giải mã được hay không; codec/phần mở rộng; độ phân giải/FPS/thời lượng; frame hỏng; stem video–pha–nhãn; số lượt bị thiếu pha; tệp model, cấu hình và phiên bản thư viện.

**Đầu ra:** `video_manifest.csv` (một dòng/video), danh sách video được nhận/loại kèm lý do, manifest cấu hình và hash. Dùng `Path.stem` hiện tại làm ID ổn định cho lượt đánh giá. Với video đổi tên, lưu tên cũ riêng để truy vết, không dùng tên cũ làm khóa nối khi không còn file tương ứng.

### E1. Độ chính xác keypoint: PCK/OKS với nhãn tay

**Mục tiêu:** đo độ gần của vị trí khớp dự đoán so với vị trí người gán.

- **PCK@0.1 và PCK@0.2:** tỷ lệ khớp có sai lệch chuẩn hóa thấp hơn ngưỡng 0,1/0,2 lần đường chéo thân người. Báo cáo PCK theo khớp, pha, độ phân giải, nhóm người, bên gần/xa và tình trạng che khuất nếu có nhãn phù hợp.
- **OKS:** phép đo độ trùng khớp toàn tư thế đã chuẩn hóa theo kích thước người và độ quan trọng của khớp.
- Chỉ chấm trên khớp có ground-truth tọa độ và được nhìn thấy rõ. Nếu cần đánh giá **khớp bị che**, phải quy định quy tắc gán tọa độ khớp bị che và lưu riêng nhãn occlusion; không tính điểm cho khớp không có tọa độ ground-truth.
- Chọn frame gán nhãn trước khi chạy so sánh; lấy mẫu cân bằng giữa video, pha, khớp và chất lượng/độ phân giải. Giữ tập video/frame đánh giá tách khỏi dữ liệu đã dùng để tinh chỉnh ngưỡng hoặc sửa pipeline.

Trong cấu hình hiện tại, C1 đặt ngưỡng tham khảo `PCK@0.2 ≥ 0.90`; cần chốt và ghi hash `assessment/config/assessment_config.yaml` trước lượt chính thức. Báo cáo khoảng tin cậy bootstrap theo **clip/người**, không bootstrap từng khớp như các quan sát độc lập.

### E2. Sai số góc và đặc trưng dùng để chấm

**Mục tiêu:** xác nhận độ lệch pose có làm sai các phép đo mà AI Coach dùng hay không.

- Tính góc tham chiếu từ keypoint ground-truth và góc dự đoán từ từng model, bằng cùng một hàm hình học/chuẩn hóa.
- Báo cáo bias, MAE, RMSE, tỷ lệ nằm trong ±5°/±10°, khoảng tin cậy và kết quả theo pha/khớp/độ phân giải.
- Ưu tiên góc gối trước/sau, gối trái/phải, hông, thân và khuỷu tay đúng với đặc trưng của môn thể thao đang đánh giá.
- Báo cáo riêng góc cổ chân. MediaPipe có heel/foot-index; COCO17 của RTMPose-M và YOLOv8m-Pose không có các điểm này. Không coi phép xấp xỉ từ cẳng chân là đo trực tiếp ngang hàng với góc có điểm bàn chân.

`C2` hiện đặt ngưỡng tham khảo MAE góc tối đa 8°. Tuy nhiên C2 hiện lấy pose từ đường model mặc định/pose cache; nó **chưa phải bộ so sánh C2 đa model tự động**. Muốn dùng C2 cho kết luận giữa ba model, phải làm cho mỗi model xuất pose riêng rồi chấm cùng frame ground-truth, hoặc bổ sung model làm tham số cho evaluator. Không chạy C2 ba lần trên cùng cache mặc định rồi coi đó là ba kết quả khác nhau.

### E3. Tác động lên điểm AI Coach và thứ hạng clip

**Mục tiêu:** đo xem thay backend pose làm thay đổi kết quả thực tế của app như thế nào.

- Dùng cùng pha đã đánh dấu, cùng YAML môn thể thao, reference model, trọng số, quality gate, frame rate và rule chấm; chỉ đổi pose backend/model.
- Báo cáo số clip chấm được; tỷ lệ thiếu người/khớp và phase bị bỏ; Spearman giữa điểm từng candidate và điểm RTMPose-M; mean absolute delta, P90 absolute delta; tỷ lệ đổi mức xếp loại; score theo từng pha.
- Nếu có điểm HLV trên đúng video, so từng candidate với HLV bằng các chỉ số đồng thuận/ sai số phù hợp. Tương quan giữa candidate với RTMPose-M chỉ đo mức giống model mốc, **không chứng minh candidate đúng hơn**.

Script C3 đã có luồng so điểm downstream, chênh lệch điểm, đổi mức xếp loại, tỷ lệ frame pose thiếu, throughput và **PCK của candidate** nếu có `pose_gt.csv`. Nó mặc định dùng model đang cấu hình ở `system_config.yaml` làm mốc. Cấu hình hiện tại `c3.models: {}` nên chưa chạy model đối chứng. C3 không tạo hàng PCK cho baseline RTMPose; muốn so PCK ngang hàng phải tính baseline riêng hoặc mở rộng C3 để lưu metric PCK cho cả baseline lẫn candidate. C3 chỉ quét HLV và video MP4 có pha trùng stem.

Ngưỡng C3 hiện đặt Spearman ≥0,90 như một kiểm tra mức ổn định thứ hạng so với baseline. Đây không phải tiêu chí chọn độ chính xác. Cần định trước mức delta điểm có ý nghĩa sử dụng và cách xử lý clip `NaN`/không đủ pha; không chọn ngưỡng sau khi đã xem bảng kết quả.

### E4. Độ bền với che khuất và chất lượng video

**Mục tiêu:** kiểm tra model có suy giảm bất thường khi điều kiện quay thay đổi hay không.

- Tạo nhãn che khuất theo khớp hoặc theo frame (không che, che một phần, che nặng) và đo PCK/OKS, tỷ lệ có dự đoán, confidence và sai số góc ở từng mức.
- Phân tầng theo độ phân giải, FPS, góc quay, kích thước vận động viên trong ảnh và số người nền.
- Nếu dùng video suy giảm nhân tạo (resize/giảm FPS/che vùng), tạo biến thể từ **cùng clip nguồn**, lưu thông số biến đổi và seed; báo cáo riêng dữ liệu thật và dữ liệu tổng hợp.
- Đo riêng lỗi detector, lỗi ước lượng khớp, nhảy người/ID và bước làm mượt. Không quy mọi mất keypoint thành lỗi pose estimator.

### E5. Tốc độ và tài nguyên

Đo thời gian nạp model và thời gian suy luận ổn định; frame/giây, độ trễ p50/p95, VRAM/RAM đỉnh, thiết bị chạy, số người/khung và cấu hình batch. Chạy warm-up; đo từng model trên cùng phần cứng, cùng video và cùng chiến lược ghi/không ghi video. Báo cáo tốc độ như phép đo của cấu hình đó, không suy rộng sang mọi máy.

## 5. Quy trình dữ liệu và triển khai

```mermaid
flowchart LR
    A[Video gốc hiện tại] --> B[Manifest: stem, hash, FPS, độ phân giải, frame]
    B --> C[Chọn cùng clip/frame cho mọi model]
    C --> D1[RTMPose-M + YOLO/ByteTrack]
    C --> D2[YOLOv8m-Pose]
    C --> D3[MediaPipe Pose]
    D1 --> E[Pose raw: tọa độ, confidence, model, frame]
    D2 --> E
    D3 --> E
    E --> F1[PCK/OKS với nhãn keypoint]
    E --> F2[Sai số góc/đặc trưng]
    E --> F3[Chạy pipeline và so điểm]
    F1 --> G[Bảng tổng hợp, CI, biểu đồ, kết luận]
    F2 --> G
    F3 --> G
```

### Bước 1 — Đóng băng danh sách video

1. Dùng video gốc ở `data/raw_videos/COACH` và `data/raw_videos/TRAINEE`; không re-encode/resize video gốc khi lập baseline.
2. Tạo manifest 34 clip hiện có (23 HLV + 11 học viên), ghi stem mới, đường dẫn tương đối, hash, frame count, FPS, width/height, group/person, pha/nhãn đi kèm và tình trạng decode.
3. Kiểm tra mỗi file pha có đúng stem và các điểm đầu/cuối nằm trong frame range. Nếu video đã thay nội dung nhưng giữ stem, không tái sử dụng nhãn pha cũ nếu frame index không còn trỏ đúng sự kiện.
4. Lưu bản manifest bất biến cùng phiên bản báo cáo. Những video không đạt chuẩn vẫn ghi trong manifest với lý do loại, không lặng lẽ bỏ.

### Bước 2 — Chuẩn bị ba backend và cấu hình

Giữ cấu hình hệ thống hiện tại làm baseline RTMPose-M. Trong `assessment/config/assessment_config.yaml`, khai báo các đối chứng dưới `c3.models`. Ví dụ cấu hình theo interface thật của `YoloPoseModel` (`weights`, `conf_thres`, `device`) và `MediaPipePoseModel` (`model_complexity`, `min_det_conf`):

```yaml
c3:
  models:
    yolov8m_pose:
      pose_backend: yolo
      pose_backend_kwargs:
        weights: "weights/yolov8m-pose.pt"
        conf_thres: 0.50
        device: "cuda:0"
    mediapipe_pose_complexity2:
      pose_backend: mediapipe
      pose_backend_kwargs:
        model_complexity: 2
        min_det_conf: 0.50
```

RTMPose-M sẽ được dùng làm mốc từ `config/system_config.yaml`, vì vậy không cần khai báo lần nữa trong `c3.models`. Trước khi chạy cần xác nhận `weights/yolov8m-pose.pt` có thật, dùng đúng phiên bản checkpoint mong muốn và có thể nạp được. Ghi thiết bị, các ngưỡng, phiên bản package, Git commit và hash checkpoint.

### Bước 3 — Kiểm tra khả năng tìm clip trước khi suy luận

Trong bộ hiện tại, C3 phù hợp với 23 clip HLV MP4 vì stem pha/video khớp. C3 không bao gồm các file MOV học viên. Với lượt C3 chỉ dành cho HLV:

```powershell
python assessment\C_pose_and_features\run_pose_and_features.py --list
```

Sau khi cấu hình hai đối chứng và xác nhận danh sách HLV, chạy toàn bộ C3 (không dùng `--quick` cho kết quả luận văn):

```powershell
python assessment\C_pose_and_features\run_pose_and_features.py --item c3 --seed 42 --no-cache
```

`--no-cache` bỏ qua cache kết quả chấm nhưng không tự xóa các chuỗi pose đã lưu trong `assessment/_cache/tracked`. Trước khi chạy lại dữ liệu đổi stem hoặc thay video cùng stem, kiểm tra cache theo từng stem. Chỉ tái sử dụng cache nếu manifest xác nhận đúng hash video, model/checkpoint, cấu hình và phiên bản; nếu không, chạy trong cache sạch dành riêng cho lượt đánh giá hoặc loại bỏ đúng cache cũ của clip đã đổi.

### Bước 4 — Đánh giá pose trên HLV và học viên

Script trích xuất tổng hợp `tools/extract_pose/extract_pose_dataset.py` hỗ trợ MP4/MOV và tạo các bảng theo `video_id, model, frame`. Tuy nhiên bản hiện tại **chưa thể tạo một lượt so sánh ba model đúng cấu hình production chỉ bằng một lệnh**:

- Tham số `--yolo-weights` được dùng chung cho detector bên trong RTMPose và cho candidate YOLO-Pose.
- Mặc định `rtmpose` của utility đặt `yolo11n-pose.pt` và `yolo_conf=0.25`; cấu hình production trong `system_config.yaml` dùng detector `weights/yolo11n.pt` và `yolo_conf=0.6`.
- Vì vậy chạy utility với `--models rtmpose yolo mediapipe` có thể không tái tạo đúng baseline production, và dùng trọng số YOLOv8m-Pose để sửa candidate YOLO đồng thời cũng đổi detector của RTMPose.

Để tạo bảng frame-level dùng so sánh ba model trên toàn bộ video HLV + học viên, trước tiên cần chỉnh utility để khai báo độc lập `rtmpose_detector_weights`, `rtmpose_detector_conf`, `rtmpose_detector_imgsz` và `yolo_pose_weights`, `yolo_pose_conf`, `yolo_pose_imgsz`. Sau đó chạy cùng `--input data\\raw_videos --keyword ""` cho cả ba backend, xuất vào thư mục riêng của cùng một `run_id`, và ghép bằng khóa `(video_id, frame_idx, model)`. Một phương án hiện có cho phép đánh giá downstream trên 23 HLV là C3: nó khởi tạo baseline từ đúng `system_config.yaml` rồi áp override candidate cho mỗi model.

Không đưa kết quả chạy với detector RTMPose đã bị đổi trọng số/ngưỡng vào cùng bảng như baseline production mà không ghi rõ.

### Bước 5 — Tạo nhãn pose mới gắn với stem hiện tại

Nếu có điều kiện, gán nhãn ít nhất 3 frame mỗi pha mỗi video cho tối thiểu 10 video, gồm nhiều mức độ phân giải/che khuất. Phải cân bằng video và pha; không chỉ lấy frame dễ. File `pose_gt.csv` hiện dùng định dạng:

```text
stem,frame_idx,joint,x,y,visible
```

`stem` phải đúng tên video hiện tại không có phần mở rộng; `frame_idx` đếm từ frame 0 của đúng file hiện tại; tọa độ tính theo ảnh gốc; joint theo tên COCO17. Giữ lại ảnh frame và quy ước gán nhãn để người thứ hai có thể rà soát một phần mẫu. C1 hiện sinh template từ clip HLV; để gán học viên hoặc phân tầng occlusion cần bổ sung clip đó vào công cụ tạo template và evaluator, không được đổi stem ngầm.

### Bước 6 — Chạy đánh giá định lượng

| Mã | Đánh giá | Đầu vào bắt buộc | Kết quả chính |
|---|---|---|---|
| E1 / C1 | PCK@0.1, PCK@0.2, OKS | `pose_gt.csv`, đúng `stem` và `frame_idx` | Sai số pose theo clip/khớp/pha/độ phân giải; CI theo clip. |
| E2 / C2 mở rộng | MAE/Bias/RMSE góc và tỷ lệ trong ngưỡng | Nhãn keypoint; pose raw tách riêng cho từng model | Độ chính xác của đặc trưng góc dùng chấm. |
| E3 / C3 | Ảnh hưởng model tới điểm và quyết định app | Video HLV có pha khớp stem; baseline RTMPose; model đối chứng | Spearman, MAE/P90 chênh điểm, đổi mức, mất frame, throughput. |
| E4 | Robustness/occlusion/quality | Nhãn che khuất và/hoặc biến thể video cùng nguồn | Degradation theo điều kiện, không gộp với kết quả clean. |
| E5 | Runtime/tài nguyên | Phần cứng, warm-up, số frame, nhiều lượt chạy | FPS, latency p50/p95, RAM/VRAM. |

Trong code hiện có: C1/C2 chỉ mặc định gọi `discover("coach")`; C1/C2 dùng pose từ đường mặc định/cache chứ không nhận tên candidate như một tham số; C3 so candidate với baseline và chỉ ghi PCK candidate nếu nhãn tay ghép được, không ghi PCK baseline. Do đó, để hoàn thành E1/E2 theo kiểu so sánh ba model cần mở rộng evaluator hoặc tạo bảng dự đoán candidate độc lập cho từng model rồi truyền đúng chuỗi dự đoán vào phép tính. C3 một mình không thay được C1/C2.

## 6. Quy tắc chọn model và cách trình bày kết quả

### 6.1 Tiêu chí nên chốt trước khi chạy

Chốt trong cấu hình và ghi thời điểm trước lượt chạy chính thức:

1. **Cổng độ chính xác:** PCK/OKS và sai số góc tối thiểu chấp nhận được trên tập nhãn tay. Dùng các giá trị cấu hình hiện có làm ngưỡng sơ bộ (`PCK@0.2 ≥ 0,90`; MAE góc ≤8°), nhưng cần xác nhận bằng chất lượng nhãn và mục tiêu môn thể thao.
2. **Cổng độ phủ:** tỷ lệ frame/người hợp lệ và số pha đủ dữ liệu; báo cáo theo clip, không chỉ median gộp.
3. **Cổng downstream:** thay model không được làm thứ hạng/điểm lệch vượt mức sai số mà nhóm chuyên môn chấp nhận; đối chiếu điểm HLV nếu có.
4. **Cổng vận hành:** tốc độ, độ trễ và tài nguyên phải phù hợp thiết bị triển khai.
5. **Cổng đặc trưng:** nếu dùng góc cổ chân, đánh dấu rõ model nào có heel/foot-index và model nào chỉ xấp xỉ; có thể loại góc đó khỏi kết luận so sánh nếu không có cấu trúc điểm tương đồng.

Không nên cộng các metric thành một điểm tổng duy nhất tùy tiện. Chọn theo thứ tự: loại model không đạt cổng bắt buộc; trong số model đạt, ưu tiên sai số trên đặc trưng phục vụ ứng dụng, độ ổn định downstream, rồi mới đến runtime/tài nguyên.

### 6.2 Bảng báo cáo cuối nên có

Mỗi model một dòng: tên đầy đủ/checkpoint/hash; detector/tracker; schema điểm; ngưỡng confidence; phần cứng; số video/frame được; tỷ lệ decode/detect/valid; PCK/OKS và CI; MAE góc và CI; số pha chấm được; Spearman/độ lệch điểm/đổi mức; FPS/latency; điểm mạnh; lỗi/giới hạn; quyết định giữ/chọn.

Nêu riêng video bị loại và lý do. Báo cáo cả từng nhóm HLV/học viên, không trộn hai tập để che khác biệt. Với bootstrap, lấy đơn vị resampling là vận động viên/clip (tốt hơn là vận động viên nếu có nhiều clip/người), không phải mỗi frame.

## 7. Những sai lệch cần tránh trong lượt mới

- **Ghép nhầm video sau đổi tên:** C3 dùng stem để ghép pha/video/cache; `pose_gt.csv` cũng nối theo stem. Sai stem có thể biến thành mất dữ liệu hoặc ghép sai clip.
- **Cache cũ:** cache pose tracked và cache điểm có thể được nạp theo stem; `--no-cache` không đảm bảo bỏ qua cache chuỗi pose. Kiểm tra nội dung/hash trước khi dùng lại.
- **Khác phạm vi video:** C3 hiện chỉ dùng clip HLV, còn tool extraction có thể đọc cả HLV/học viên. Không so số liệu trên hai tập khác nhau.
- **Khác checkpoint hoặc cấu hình:** YOLOv8m-Pose cũ không giống YOLO11n detector hiện tại; ghi rõ model file và hash.
- **So confidence giữa model:** confidence của MediaPipe, YOLO và RTMPose có cách tính/thang đo khác nhau; không xếp hạng độ đúng chỉ bằng confidence mean.
- **Làm mượt che mất lỗi:** báo cáo pose raw và kết quả sau nội suy/làm mượt riêng. Nội suy/làm mượt là hậu xử lý; cần ablation để biết nó cải thiện kết quả hay chỉ làm tín hiệu trông êm.
- **Coi điểm do pipeline tạo là ground truth:** C3 đo ảnh hưởng và mức tương đồng với baseline. Muốn kết luận điểm phù hợp kỹ thuật phải có đối chiếu HLV độc lập.
- **Nhận định che khuất chưa được đo:** ghi “model chịu che khuất tốt” chỉ khi có tập che khuất được gán nhãn và metric theo mức che.

## 8. Kết luận báo cáo

Backup trước đây hỗ trợ lựa chọn **YOLOv8m-Pose thay cho MediaPipe** về tỷ lệ frame hợp lệ trên 33 video. Hệ thống hiện tại đã chuyển sang kiến trúc **RTMPose-M ONNX + YOLO/ByteTrack**, nên quyết định model hiện tại cần được xác nhận lại bằng phép so sánh ba nhánh: RTMPose-M production, YOLOv8m-Pose đối chứng lịch sử và MediaPipe Pose đối chứng 33 điểm.

Đợt đánh giá chính nên có hai phần độc lập: (1) đánh giá keypoint/góc với ground-truth trên cùng frame và (2) đánh giá tác động tới điểm AI Coach trên clip HLV có pha/điểm chuyên gia khớp stem. Tập video hiện tại có thể chạy C3 cho 23 clip HLV MP4 có pha đồng tên; muốn đưa 11 clip học viên MOV vào C3 hoặc C1/C2 cần mở rộng discovery/ánh xạ stem và kiểm tra lại file pha/nhãn. Chỉ sau khi hoàn thành hai phần này mới có căn cứ cập nhật kết luận model được chọn trong luận văn.

## 9. Tệp nguồn cần đối chiếu

- `config/system_config.yaml`: backend RTMPose-M đang cấu hình.
- `stage2_pose/pose_extractor.py`: detector, các backend, đầu vào và giải mã pose.
- `stage2_pose/signal_smoother.py`: nội suy khe hở ngắn và làm mượt hậu xử lý.
- `assessment/assess_lib/clips.py`: quy tắc stem, nhóm clip và tìm MP4.
- `assessment/C_pose_and_features/c3_model_comparison.py`: so điểm candidate với baseline.
- `assessment/C_pose_and_features/c1_pck_oks.py`, `c2_joint_angle_error.py`: đánh giá nhãn tay và hạn chế hiện tại.
- `tools/extract_pose/extract_pose_dataset.py`: batch extraction, hỗ trợ MOV, bảng CSV và manifest.
- `assessment/config/assessment_config.yaml`: ngưỡng hiện đăng ký trước và `c3.models`.
- `DOCUMENT/video_manifest_hien_tai.csv`: kiểm kê 23 video HLV MP4 và 11 video học viên MOV, tình trạng ghép file pha/cache.
- `reports/so_sanh_model_pose_backup/Bao_cao_so_sanh_model_pose.md`: số liệu định lượng từ hai thư mục backup.
