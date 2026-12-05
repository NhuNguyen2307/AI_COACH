# Đánh giá chính cho xuất phát thấp V3.2

Từ thư mục gốc chạy `python assessment/run_all.py`. Mặc định đọc lần chấm app_demo_11HV_20261205_124739_013619, hai phiếu V3.2 và bảng chân trước 34 clip. Để chọn lần chạy khác cùng bộ video và rubric, dùng `python assessment/run_all.py --core --run-dir reports/TEN_LAN_CHAY`.

### Kết luận và phạm vi sử dụng ngày 05/12/2026

Sau khi duyệt pha và xác nhận chân trước, **điểm tổng đạt hai tiêu chí đồ án**. Trên 10 video đủ điểm đối chiếu, MAE so với trung bình hai HLV là 1,74/100, sai lệch có dấu trung bình +0,76. Cả 10 video lệch dưới 5 điểm khi so riêng với từng HLV. V006 thiếu điểm tham chiếu để so tổng. Kích thước mẫu và việc dùng lại bộ video giới hạn kết luận về học viên mới. [Bảng điểm, phản hồi và phụ lục khoảng chấm](ket_qua_chinh/app_demo_11HV_20261205_124739_013619/BAO_CAO.md)

| Vấn đề được nêu | Bằng chứng và quyết định sử dụng |
|---|---|
| A · Biên pha | Con số 40,9% trong metadata v5 là trung bình tỷ lệ biên đúng trong mỗi clip. Chạy lại với cấu hình đặc trưng v5, giữ riêng từng người khi kiểm thử trên 23 HLV, có 52/115 biên trong ±3 frame và 1/23 clip đúng cả năm biên. Theo thứ tự đầu Vào chỗ, Sẵn sàng, Bộc phát, Chạy lao và cuối clip, số lần đúng là 3, 13, 12, 14 và 10 trên 23. Các phiên bản chỉ so sánh được khi cùng người, cùng dung sai và cùng cách gộp. GUI cần giữ bước duyệt. [Dữ liệu từng clip](ket_qua_chinh/phase_v5/oof_v5_review.json) |
| B · Chuẩn HLV | Các khoảng chấm là tham chiếu cục bộ. Một số góc hoặc tỉ lệ chỉ có 6–8 HLV. Đánh giá lịch sử ghi Spearman 0,612 giữa xếp hạng dùng chuẩn cố định và chuẩn chọn lại trong từng vòng. Điểm cao của chính nhóm dựng chuẩn có giá trị mô tả. Bằng chứng về điểm học viên đến từ hai phiếu đối chiếu. Pha Bộc phát cần thận trọng riêng vì điểm AI cao hơn trung bình hai HLV ở cả 11 clip, trung bình +5,42 và 6/11 clip đạt 100. |
| C · Chân trước | Gợi ý đúng 14/23 clip HLV và 11/11 clip học viên so với nhãn đa số. Trong GUI, chân trước trái/phải theo cơ thể học viên được lưu cùng pha đã duyệt và được pipeline đọc lại. Chỉ dùng kết quả sau xác nhận khi báo cáo thỏa thuận điểm. |
| D · Phát hiện lỗi | Trên 132/154 cặp clip–chỉ số có phép đo và hai HLV đồng thuận, hệ thống đưa 6 cảnh báo kỹ thuật đúng chỉ số và hướng trên 21 lỗi. Còn 15 lỗi bị bỏ sót. Trong tập so sánh có 15 cảnh báo đo lường, thuộc một loại đầu ra riêng. MDE lớn nhất 30°, bảy hướng không phát hiện và tỷ lệ báo sai lớn nhất 30,4% thuộc phép gây nhiễu lịch sử. Dung sai dùng tính điểm và kích thước lỗi phát hiện được là hai đại lượng khác nhau. Lời khuyên dùng để xem lại đoạn video. Hiệu quả học tập sau khi nhận lời khuyên vẫn cần bằng chứng theo thời gian. |
| E · Điều kiện quay | Dùng video góc ngang, tối thiểu 30 FPS theo cấu hình. Ba frame tương ứng 100 ms ở 30 FPS và 50 ms ở 60 FPS. Phép xoay ảnh 2D và nhiễu Gauss chỉ là thử độ nhạy; chúng chưa xác lập giới hạn góc máy hoặc ánh sáng thực địa. |
| F · Chạy lao | Pha này có trọng số 0 vì ít clip có đủ bước. Đã sửa phép đo vị trí tiếp đất để dùng hoành độ mắt cá chân tiếp đất so với tâm thân; dữ liệu thiếu được giữ là thiếu. Xu hướng độ dài bước dựa trên dịch chuyển thân giữa các lần chạm đất, cần đối chiếu mốc bước thủ công trước khi dùng chấm chính thức. |
| G · Tiêu chí nghiệm thu | Giữ nguyên [bảng tiêu chí ban đầu và kết quả lịch sử](SUMMARY.md). [Đổi ngưỡng V2](SUMMARY_v2.md) là phân tích hậu nghiệm. MAE trên phiếu V3.2 là phép đối chiếu riêng. D3 cần người thứ hai đánh dấu độc lập trên clip cũ; C1/C2 cần tọa độ khớp tham chiếu; D2 cần mốc bật độc lập; F3 cần phiếu người sử dụng. Hai HLV chấm điểm cùng clip chưa cung cấp những nhãn đó. |
| H · Tái lập | Lệnh đánh giá chính dùng kết quả từng clip. Các lần chấm mới lưu cấu hình cùng đầu ra; phụ lục lấy cận trực tiếp từ YAML của lần chạy. Với lần 124739, bản cấu hình được lưu ngay sau khi chấm. Cache đặc trưng mới có thông tin nguồn khi bên gọi truyền mã video. Script dựng hình và báo cáo thử nghiệm trong .artifact_work có tính lịch sử. |

**Độ nhạy với việc chỉnh pha.** Dịch riêng ba biên nội bộ ±3 và ±5 frame trên 11 clip đã duyệt tạo 132 tình huống. Trong 121 tình huống giữ nguyên tập pha tính điểm, độ thay đổi tuyệt đối trung vị là 0,26 điểm, phân vị 90 là 2,52 điểm, lớn nhất là 16,90 điểm (V002, dịch đầu Chạy lao muộn 5 frame). 11 tình huống đổi tập pha tính điểm. Điểm gốc tính lại từ pose lưu của phiên lệch dưới 0,001 điểm so với lần chấm video mới. Đây là phép thử có kiểm soát; sai khác giữa hai người duyệt vẫn cần đo trực tiếp. [Dữ liệu 132 tình huống](ket_qua_chinh/app_demo_11HV_20261205_013955_034232/phase_sensitivity.csv)

Chạy lại phép thử biên bằng `python assessment/evaluate_boundary_sensitivity.py reports/app_demo_11HV_20261205_013955_034232`. Tái lập OOF bằng `python tools/training/eval_oof.py --group coach --time-features --long-scales 2 4 --tag v5_review --out-dir assessment/ket_qua_chinh/phase_v5`. Chấm lại từ video bằng `python tools/report/run_app_demo_11hv.py`, sau đó truyền thư mục mới cho `--core --run-dir`.

Kết quả ở ket_qua_chinh/<tên lần chạy>/BAO_CAO.md, diem.csv và phan_hoi.csv. Đơn vị phân tích là video cho điểm và chân trước, cặp video–chỉ số cho phản hồi. F2 chỉ tính thông báo được app phân loại là lỗi kỹ thuật, đúng chỉ số và hướng, trên các ô có số đo và hai người đồng thuận. C4 ở đây đo gợi ý ban đầu. Điểm tổng chỉ so khi hai phiếu đủ ba pha.

Các bài B1 (nhạy với nhóm chuẩn), D1 (biên pha) và G1 (tái lập) là kiểm tra bổ trợ chạy riêng theo nhóm. Các thư mục A–G và SUMMARY cũ lưu quy trình đánh giá trước. Bộ chính đọc kết quả AI đã xuất; độc lập của người chấm và khả năng tổng quát sang học viên mới cần xác nhận riêng.

## Tài liệu bộ kiểm thử lịch sử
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

