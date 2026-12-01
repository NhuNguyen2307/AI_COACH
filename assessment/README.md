# assessment/ — Bộ đánh giá hệ thống AI Personal Sports Coach (sprint_start)

7 nhóm (A–G), 35 mục, mỗi mục là một module Python riêng trong thư mục nhóm. Dùng chung thư viện `assess_lib/`.
**Không sửa code gốc.** Điểm số được tạo bằng đúng đường của app (`Pipeline.process_sprint_start_sequence`), sau đó chấm lại
bằng chính `Scorer` của dự án khi cần đổi khoảng chuẩn / dung sai / trọng số.

## Cài và chạy nhanh
```powershell
cd C:\Users\FPTSHOP\Desktop\KLTN_AI_COACH
pip install -r assessment\requirements_assessment.txt
python assessment\run_all.py --quick --no-extract      # kiểm tra nhanh, KHÔNG dùng để báo cáo
python assessment\run_all.py --groups B --seed 42      # chạy chính thức một nhóm
python assessment\run_all.py --collect-only            # gom lại -> assessment\SUMMARY.md
```
Tuỳ chọn chung: `--quick` (giảm số lần lặp), `--no-extract` (không chạy pose model, dùng `data/pose_cache`),
`--no-cache`, `--seed`, `--sport-yaml "config/sport_configs/sprint_start (1).yaml"` (đánh giá YAML khác mà **không sửa/đè file gốc**).

## Trước khi chạy chính thức (bắt buộc)
1. **Chốt `config/assessment_config.yaml`** (ngưỡng đạt, nhóm hiệu chuẩn, seed) rồi `git commit` + tag. Ngưỡng đổi sau khi thấy kết quả sẽ bị coi là chỉnh theo kết quả.
2. **Tạo pose tracked chưa smoothing:** chạy không `--no-extract` ít nhất một lần (cần onnxruntime + `weights/rtmpose-m.onnx`) để tạo `assessment/_cache/tracked/`.
   `data/pose_cache` là chuỗi ĐÃ smoothing; nếu dùng nó, Pipeline smoothing lần 2 → điểm lệch nhẹ so với app (đo bằng C6 `double`, G1).
3. **Chạy G3 trước** để thấy sai khác tài liệu–YAML–code: `python assessment\G_engineering_reproducibility\run_engineering_reproducibility.py --item g3 --docx MAINDOCUMENT.docx`.

## Dữ liệu cần thu thập thêm
| Mục | Dữ liệu | Cách làm |
|---|---|---|
| A1, A3, F2 | ≥2 HLV chấm độc lập, mù điểm hệ thống, thứ tự xáo trộn | `tools/report/labels_tool.py sheet` / `import` (điền `error_tags` cho F2) |
| A2 | 10–15 clip học viên hoặc cố ý sai | tên `trainee_<ID>_running_vNNN.mp4`, đánh dấu pha; hoặc `--proxy` (mô phỏng, ghi nhãn PROXY) |
| C1, C2 | nhãn keypoint tay ≥3 frame/pha/clip | `c1_pck_oks.py --make-template --render-frames` → `assessment/data/pose_gt.csv` |
| C4 | `front_leg_override` trong phases.json | mark_phases.py |
| D2 | `assessment/data/launch_truth.csv` (khung bật do người xem video) | `d2_launch_error.py --make-template` |
| D3 | người gán pha thứ hai vào `data/phases_B` | `d3_inter_annotator.py --make-blind-set 12` |
| F3 | ≥2 HLV điền phiếu 1–5 | `f3_feedback_rating.py --make-sheet` |
| C3 | khai báo model khác trong `c3.models` | xem docstring `c3_model_comparison.py` |

## Những điều cần xác nhận khi đọc code (đã phát hiện trong quá trình viết bộ đánh giá)
1. **Hai phiên bản YAML.** `sprint_start.yaml` đang dùng là V3.0 (header: hiệu chuẩn trên 15 clip độ phân giải thường). `sprint_start (1).yaml` là V3.1 (hiệu chuẩn bằng 8 HLV, siết khoảng chuẩn). Mô tả trong tài liệu (8 HLV chuẩn) khớp V3.1. Nếu V3.1 là bản bạn báo cáo thì phải đưa nó vào đúng tên file trước khi chạy chính thức, hoặc chạy mọi mục với `--sport-yaml`.
2. **Đường chấm của app có vẻ bỏ qua `front_leg_override`.** Trong `core/pipeline.py` và `demo/app_demo.py` không thấy `front_side_hint` được truyền khi chấm; chỉ đường LOSO/nested dùng nhãn tay. Nếu đúng, điểm LOSO và điểm app có thể lệch ở knee_front/knee_back. C4 đo độ chính xác heuristic, G1 đo lệch giữa các đường. (Tôi chưa đọc `gui_app/`, cần bạn kiểm tra.)
3. **A5 vốn hiển nhiên:** điểm là hàm đã biết của khoảng cách ra ngoài khoảng đạt nên "giảm đơn điệu" không phải bằng chứng hợp lệ (đúng như docstring `synthetic_perturbation.py`). A5 báo cáo fidelity và d50 thay vì chỉ nêu tính đơn điệu.
4. **`eval_oof.py` đã chấm theo giây**, nên rủi ro "ngưỡng tính theo frame" chỉ còn ở các cửa sổ cấu hình của bộ trích đặc trưng (đo ở E3).

## Giới hạn cần nêu khi báo cáo
- Cỡ mẫu 23 HLV: luôn báo cáo khoảng tin cậy.
- Toàn bộ HLV được coi là đúng nên chưa có lớp âm cho đến khi có A2 (học viên thật).
- Nhiễu loạn (A5, F1) chỉ là xoay 2D; ánh sáng chỉ có proxy nhiễu Gauss; góc quay là phép co x theo cos.
- Nhóm hiệu chuẩn được chọn theo điểm của chính hệ thống: B1 đóng vòng lặp này, B2/B3 đo độ nhạy với việc chọn nhóm.
- Mốc "đạt" là mức tham khảo do trợ lý đề xuất.

## Kiểm thử của chính bộ đánh giá
`tests/make_synthetic_fixture.py` và `tests/make_synthetic_labels.py` tạo dữ liệu GIẢ để kiểm tra script chạy thông. **Không dùng để báo cáo.**
Toàn bộ 35 mục đã được chạy thông trên dữ liệu giả; chưa chạy trên video/nhãn thật của bạn.
