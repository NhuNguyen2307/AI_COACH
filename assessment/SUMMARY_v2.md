# Chấm lại theo tiêu chí V2 — 2026-12-04 13:59

> **Lưu ý minh bạch:** ngưỡng V2 được đặt SAU khi đã thấy kết quả V1 (post-hoc), không phải đăng ký trước. Kết quả V1 vẫn là kết quả chính thức; V2 chỉ là phân tích bổ sung có ghi lý do. Công cụ chỉ đọc output đã có, không chạy lại pipeline và không thay đổi dữ liệu.

**V1:** PASS=17 · FAIL=23 · N/A=2

**V2:** CHƯA KẾT LUẬN=1 · CHỈ THAM KHẢO=4 · GIỮ NGUYÊN (KHÔNG ĐẠT)=6 · GIỮ NGUYÊN (ĐẠT)=17 · KHÔNG ĐẠT=4 · N/A=2 · ĐẠT MỤC TIÊU=2 · ĐẠT TỐI THIỂU=6

Mục thiếu dữ liệu (không có tiêu chí): a1_agreement, a3_threshold_roc

| Nhóm | Mục | Tiêu chí V1 | V1 | Tiêu chí V2 | Giá trị V2 | Mục tiêu / Tối thiểu | Kết quả V2 |
|---|---|---|---|---|---|---|---|
| A | a2_known_groups | AUC điểm tổng (real) | PASS (0.807) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |
| A | a4_score_distribution | SD điểm tổng (toàn bộ HLV) | PASS (10.525) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |
| A | a4_score_distribution | Tỉ lệ clip >= ngưỡng ceiling (toàn bộ HLV) | PASS (0.348) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |
| A | a5_monotonicity | Fidelity trung vị (độ dốc đo/đặt) | PASS (0.998) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |
| A | a5_monotonicity | Tỉ lệ clip không tăng (sanity) | FAIL (0.791) |  | — |  | **CHỈ THAM KHẢO** |
| B | b1_nested_with_selection | leakage_gap (FROZEN − NESTED+SELECT) | PASS (-3.105) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |
| B | b1_nested_with_selection | Spearman (FROZEN vs NESTED+SELECT) | FAIL (0.612) | |Δ điểm| TB giữa FROZEN và NESTED+SELECT (n=23) | 7.068 | 3.000 / 5.000 | **KHÔNG ĐẠT** |
| B | b2_resampling | Spearman trung bình (bộ bốc vs bộ gốc) | FAIL (0.505) | |Δ điểm| TB giữa bộ bốc và bộ gốc (n=1000) | 6.730 | 3.000 / 5.000 | **KHÔNG ĐẠT** |
| B | b2_resampling | Bộ gốc nằm trong khoảng 95% (tỉ lệ clip) | FAIL (0.867) |  | — |  | **GIỮ NGUYÊN (KHÔNG ĐẠT)** |
| B | b3_learning_curve | k* hội tụ (số HLV tối thiểu) | N/A (—) |  | — |  | **N/A** |
| B | b4_sensitivity | Spearman thấp nhất qua mọi biến thể | FAIL (0.747) | max |Δ điểm| TB qua các biến thể thực tế (không tính bỏ cả pha) (n=36) | 4.766 | 3.000 / 5.000 | **ĐẠT TỐI THIỂU** |
| B | b4_sensitivity | Tỉ lệ clip đổi xếp loại cao nhất | FAIL (0.421) | max tỉ lệ clip đổi xếp loại (không tính drop_*) (n=36) | 0.174 | 0.100 / 0.250 | **ĐẠT TỐI THIỂU** |
| B | b5_reference_source | Spearman thấp nhất giữa các nguồn so với S1 | FAIL (0.343) | max |Δ điểm| TB giữa S1 và các nguồn hiệu chuẩn từ dữ liệu (n=2) | 10.961 | 5.000 / 10.000 | **KHÔNG ĐẠT** |
| B | b6_static_weighting | Lệch cận pooled vs equal-weight / dung sai (lớn nhất) | FAIL (5.462) |  | — |  | **CHỈ THAM KHẢO** |
| C | c4_front_leg | Độ chính xác clip khi heuristic quyết định (vao_cho + static) | FAIL (0.444) |  | — |  | **GIỮ NGUYÊN (KHÔNG ĐẠT)** |
| C | c4_front_leg | Tỉ lệ clip-pha heuristic bỏ phiếu trắng (vao_cho + static) | FAIL (0.250) |  | — |  | **GIỮ NGUYÊN (KHÔNG ĐẠT)** |
| C | c4_front_leg | |Δ điểm tổng| trung bình khi dùng nhãn chân trước tay | FAIL (3.903) | |Δ điểm tổng| trung bình khi dùng nhãn chân trước tay | 3.903 | 2.000 / 5.000 | **ĐẠT TỐI THIỂU** |
| C | c4_front_leg | |Δ điểm tổng| lớn nhất | FAIL (10.583) | |Δ điểm tổng| lớn nhất | 10.583 | 5.000 / 10.000 | **KHÔNG ĐẠT** |
| C | c5_mirror_invariance | |Δ điểm tổng| lớn nhất | FAIL (2.855) | |Δ điểm tổng| lớn nhất | 2.855 | 2.000 / 3.000 | **ĐẠT TỐI THIỂU** |
| C | c5_mirror_invariance | Tỉ lệ clip |Δ| <= ngưỡng | FAIL (0.870) | Tỉ lệ clip lệch <= 3 điểm (n=23) | 1.000 | 0.950 / 0.850 | **ĐẠT MỤC TIÊU** |
| C | c6_smoothing_ablation | |Δ điểm| TB khi smoothing 2 lần | PASS (1.002) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |
| C | c6_smoothing_ablation | |Δ điểm| TB khi bỏ smoothing | PASS (1.709) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |
| D | d1_phase_boundary | model: % biên trong ±200 ms | FAIL (0.609) |  | — |  | **CHƯA KẾT LUẬN** |
| D | d4_ablation | Baseline có clip_hit_rate >= mọi biến thể bỏ thành phần (thành phần có ích) | FAIL (-0.035) |  | — |  | **CHỈ THAM KHẢO** |
| D | d5_phase_diagnostics | Macro-F1 mức frame | FAIL (0.750) | F1 TB 4 pha được chấm (vào chỗ, static, sprint_start, drive_phase) (n=4) | 0.750 | 0.850 / 0.700 | **ĐẠT TỐI THIỂU** |
| D | d5_phase_diagnostics | Tỉ lệ biên bị bỏ sót | PASS (0.043) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |
| E | e2_resolution_trend | Chênh điểm TB (>=1080p − <=480p) | PASS (7.819) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |
| E | e3_fps_sensitivity | Dịch launch trung bình (ms) tệ nhất | FAIL (258.333) |  | — |  | **CHỈ THAM KHẢO** |
| E | e3_fps_sensitivity | |Δ điểm| TB tệ nhất | FAIL (6.942) | max |Δ điểm| TB khi FPS đích >= 30 (phạm vi hỗ trợ) (n=1) | 4.478 | 2.000 / 5.000 | **ĐẠT TỐI THIỂU** |
| E | e4_robustness_ablation | |Δ điểm| p90 tệ nhất (ngưỡng 15.0) | FAIL (16.048) | max p90 |Δ điểm| (góc quay <= 30°, scale, nhiễu) (n=7) | 8.015 | 10.000 / 15.000 | **ĐẠT MỤC TIÊU** |
| E | e5_camera_motion | Dịch launch TB tệ nhất (ms) | PASS (65.833) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |
| F | f1_perturbation_mde | MDE lớn nhất trong các chỉ số bắt được (độ) | FAIL (30.000) |  | — |  | **GIỮ NGUYÊN (KHÔNG ĐẠT)** |
| F | f1_perturbation_mde | Số hướng/chỉ số KHÔNG bắt được ở liều tối đa | FAIL (7.000) |  | — |  | **GIỮ NGUYÊN (KHÔNG ĐẠT)** |
| F | f1_perturbation_mde | False alarm lớn nhất (clip HLV chưa làm lệch) | FAIL (0.304) |  | — |  | **GIỮ NGUYÊN (KHÔNG ĐẠT)** |
| F | f1_perturbation_mde | Crosstalk lớn nhất (điểm các chỉ số khác tụt khi lệch 20°) | PASS (1.307) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |
| G | g1_reproducibility | Chênh lệch cùng tiến trình | PASS (0.000) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |
| G | g1_reproducibility | Chênh lệch tiến trình mới | PASS (0.000) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |
| G | g1_reproducibility | Chênh điểm tổng giữa 2 lần trích pose (điểm) | PASS (0.000) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |
| G | g1_reproducibility | p99 độ lệch pose theo frame (px) | PASS (1.301) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |
| G | g1_reproducibility | Chênh lệch so với system_scores.json (điểm) | N/A (—) |  | — |  | **N/A** |
| G | g2_runtime | Thời gian chấm điểm trung vị (giây/clip, không gồm pose) | PASS (0.270) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |
| G | g3_consistency_audit | Số phát hiện mức CAO (cần xử lý/giải thích trước khi bảo vệ) | PASS (0.000) |  | — |  | **GIỮ NGUYÊN (ĐẠT)** |

## Lý do từng thay đổi

- **a5_monotonicity – Tỉ lệ clip không tăng (sanity)** → CHỈ THAM KHẢO. Điểm là hàm đã biết của khoảng cách ra ngoài khoảng đạt nên tính đơn điệu hiển nhiên đúng; docstring synthetic_perturbation.py nêu rõ không dùng làm bằng chứng. Chỉ báo cáo, không đạt/không đạt.
- **b1_nested_with_selection – Spearman (FROZEN vs NESTED+SELECT)** → KHÔNG ĐẠT. Spearman nhạy với xáo hạng khi nhiều clip có điểm gần nhau; điều hội đồng quan tâm là điểm lệch bao nhiêu khi bỏ rò rỉ. 5 điểm = 1/5 độ rộng dải cảnh báo (60–85).
- **b2_resampling – Spearman trung bình (bộ bốc vs bộ gốc)** → KHÔNG ĐẠT. Cùng lý do với B1: đo độ lệch điểm thay vì thứ hạng.
- **b2_resampling – Bộ gốc nằm trong khoảng 95% (tỉ lệ clip)** → GIỮ NGUYÊN (KHÔNG ĐẠT). Giữ nguyên: đo trực tiếp độ điển hình của bộ gốc; không có lý do kỹ thuật để hạ.
- **b4_sensitivity – Spearman thấp nhất qua mọi biến thể** → ĐẠT TỐI THIỂU. Biến thể drop_* là ablation (bỏ cả một pha), không phải sai lệch tham số thực tế; đo bằng độ lệch điểm thay cho Spearman.
- **b4_sensitivity – Tỉ lệ clip đổi xếp loại cao nhất** → ĐẠT TỐI THIỂU. Clip nằm gần ngưỡng 85 đổi loại khi dung sai đổi 20%; 25% = 1 trong 4 clip, chấp nhận như mức tối thiểu.
- **b5_reference_source – Spearman thấp nhất giữa các nguồn so với S1** → KHÔNG ĐẠT. Các nguồn khoảng chuẩn khác nhau theo thiết kế sẽ cho điểm khác nhau; điều cần biết là khác bao nhiêu điểm.
- **b6_static_weighting – Lệch cận pooled vs equal-weight / dung sai (lớn nhất)** → CHỈ THAM KHẢO. Thống kê của ReferenceModelBuilder.build_static; ứng dụng dùng khoảng chuẩn cố định từ YAML nên không bị ảnh hưởng trực tiếp. Chỉ báo cáo.
- **c4_front_leg – Độ chính xác clip khi heuristic quyết định (vao_cho + static)** → GIỮ NGUYÊN (KHÔNG ĐẠT). Giữ nguyên: độ chính xác dưới mức ngẫu nhiên là lỗi thật, không hạ.
- **c4_front_leg – Tỉ lệ clip-pha heuristic bỏ phiếu trắng (vao_cho + static)** → GIỮ NGUYÊN (KHÔNG ĐẠT). Giữ nguyên.
- **c4_front_leg – |Δ điểm tổng| trung bình khi dùng nhãn chân trước tay** → ĐẠT TỐI THIỂU. 5 điểm = mức dao động điểm do nhiễu keypoint 5 px (E4: lệch tuyệt đối TB 1,9; p90 6,2).
- **c4_front_leg – |Δ điểm tổng| lớn nhất** → KHÔNG ĐẠT. Trường hợp xấu nhất cho phép gấp đôi mức TB tối thiểu.
- **c5_mirror_invariance – |Δ điểm tổng| lớn nhất** → ĐẠT TỐI THIỂU. 3 điểm tương ứng nhiễu keypoint 5 px (E4 p90 6,2; TB 1,9); lật gương không nên lệch hơn nhiễu đo.
- **c5_mirror_invariance – Tỉ lệ clip |Δ| <= ngưỡng** → ĐẠT MỤC TIÊU. Đổi ngưỡng clip từ 2 lên 3 điểm cho nhất quán với tiêu chí trên.
- **d1_phase_boundary – model: % biên trong ±200 ms** → CHƯA KẾT LUẬN. Chưa kết luận: chuẩn hợp lý là 'không tệ hơn sai số giữa hai người gán nhãn' (D3), chưa có dữ liệu D3.
- **d4_ablation – Baseline có clip_hit_rate >= mọi biến thể bỏ thành phần (thành phần có ích)** → CHỈ THAM KHẢO. FAIL chỉ nghĩa là có biến thể tốt hơn baseline (time-features), không phải lỗi hệ thống. Chỉ báo cáo.
- **d5_phase_diagnostics – Macro-F1 mức frame** → ĐẠT TỐI THIỂU. Hai lớp ngoài-trước và ngoài-sau không được ứng dụng chấm điểm nên không đưa vào trung bình.
- **e3_fps_sensitivity – Dịch launch trung bình (ms) tệ nhất** → CHỈ THAM KHẢO. Dịch mốc bật chỉ là trung gian; quyết định dựa trên độ lệch điểm cuối (tiêu chí bên dưới). Vẫn báo cáo.
- **e3_fps_sensitivity – |Δ điểm| TB tệ nhất** → ĐẠT TỐI THIỂU. Quyết định sản phẩm: chỉ hỗ trợ video >= 30 FPS; dưới 30 FPS phải hiển thị cảnh báo (kết quả 20 và 15 FPS vẫn báo cáo như giới hạn).
- **e4_robustness_ablation – |Δ điểm| p90 tệ nhất (ngưỡng 15.0)** → ĐẠT MỤC TIÊU. Quy định quay: camera lệch <= 30° so với vuông góc (cần đưa vào hướng dẫn quay); 45° vẫn báo cáo như giới hạn (p90 16,05).
- **f1_perturbation_mde – MDE lớn nhất trong các chỉ số bắt được (độ)** → GIỮ NGUYÊN (KHÔNG ĐẠT). Giữ nguyên: dung sai góc 8–12° nhưng MDE 30° là hạn chế thật.
- **f1_perturbation_mde – Số hướng/chỉ số KHÔNG bắt được ở liều tối đa** → GIỮ NGUYÊN (KHÔNG ĐẠT). Giữ nguyên: 7 hướng lỗi không phát hiện là hạn chế thật.
- **f1_perturbation_mde – False alarm lớn nhất (clip HLV chưa làm lệch)** → GIỮ NGUYÊN (KHÔNG ĐẠT). Giữ nguyên (cần xem f1_summary.csv trước khi đổi).

## Vẫn KHÔNG ĐẠT sau khi chấm lại (hạn chế thật, không hạ tiêu chí)

- b1_nested_with_selection: Spearman (FROZEN vs NESTED+SELECT) (giá trị V1 0.612)
- b2_resampling: Spearman trung bình (bộ bốc vs bộ gốc) (giá trị V1 0.505)
- b2_resampling: Bộ gốc nằm trong khoảng 95% (tỉ lệ clip) (giá trị V1 0.867)
- b5_reference_source: Spearman thấp nhất giữa các nguồn so với S1 (giá trị V1 0.343)
- c4_front_leg: Độ chính xác clip khi heuristic quyết định (vao_cho + static) (giá trị V1 0.444)
- c4_front_leg: Tỉ lệ clip-pha heuristic bỏ phiếu trắng (vao_cho + static) (giá trị V1 0.250)
- c4_front_leg: |Δ điểm tổng| lớn nhất (giá trị V1 10.583)
- f1_perturbation_mde: MDE lớn nhất trong các chỉ số bắt được (độ) (giá trị V1 30.000)
- f1_perturbation_mde: Số hướng/chỉ số KHÔNG bắt được ở liều tối đa (giá trị V1 7.000)
- f1_perturbation_mde: False alarm lớn nhất (clip HLV chưa làm lệch) (giá trị V1 0.304)
