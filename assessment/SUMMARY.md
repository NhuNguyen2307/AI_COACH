# Tổng hợp đánh giá — 2026-12-04 13:59

YAML hiện tại: `sprint_start.yaml` md5 `29353ca7` | git hiện tại: {'commit': 'e4fe58c', 'dirty': True, 'tag': 'assessment-v4'}



| Nhóm | Mục | Tiêu chí | Giá trị | Ngưỡng | Kết quả |
|---|---|---|---|---|---|
| A | a2_known_groups | AUC điểm tổng (real) | 0.807 | >= 0.8 | PASS |
| A | a4_score_distribution | SD điểm tổng (toàn bộ HLV) | 10.525 | >= 5.0 | PASS |
| A | a4_score_distribution | Tỉ lệ clip >= ngưỡng ceiling (toàn bộ HLV) | 0.348 | <= 0.9 | PASS |
| A | a5_monotonicity | Fidelity trung vị (độ dốc đo/đặt) | 0.998 | >= 0.7 | PASS |
| A | a5_monotonicity | Tỉ lệ clip không tăng (sanity) | 0.791 | >= 0.95 | FAIL |
| A | a1_agreement | THIẾU DỮ LIỆU — xem NO_DATA.md | — |  | NO_DATA |
| A | a3_threshold_roc | THIẾU DỮ LIỆU — xem NO_DATA.md | — |  | NO_DATA |
| B | b1_nested_with_selection | leakage_gap (FROZEN − NESTED+SELECT) | -3.105 | <= 10.0 | PASS |
| B | b1_nested_with_selection | Spearman (FROZEN vs NESTED+SELECT) | 0.612 | >= 0.8 | FAIL |
| B | b2_resampling | Spearman trung bình (bộ bốc vs bộ gốc) | 0.505 | >= 0.9 | FAIL |
| B | b2_resampling | Bộ gốc nằm trong khoảng 95% (tỉ lệ clip) | 0.867 | >= 0.95 | FAIL |
| B | b3_learning_curve | k* hội tụ (số HLV tối thiểu) | — | <= 10.0 | N/A |
| B | b4_sensitivity | Spearman thấp nhất qua mọi biến thể | 0.747 | >= 0.9 | FAIL |
| B | b4_sensitivity | Tỉ lệ clip đổi xếp loại cao nhất | 0.421 | <= 0.1 | FAIL |
| B | b5_reference_source | Spearman thấp nhất giữa các nguồn so với S1 | 0.343 | >= 0.9 | FAIL |
| B | b6_static_weighting | Lệch cận pooled vs equal-weight / dung sai (lớn nhất) | 5.462 | <= 0.5 | FAIL |
| C | c4_front_leg | Độ chính xác clip khi heuristic quyết định (vao_cho + static) | 0.444 | >= 0.95 | FAIL |
| C | c4_front_leg | Tỉ lệ clip-pha heuristic bỏ phiếu trắng (vao_cho + static) | 0.250 | <= 0.1 | FAIL |
| C | c4_front_leg | |Δ điểm tổng| trung bình khi dùng nhãn chân trước tay | 3.903 | <= 2.0 | FAIL |
| C | c4_front_leg | |Δ điểm tổng| lớn nhất | 10.583 | <= 5.0 | FAIL |
| C | c5_mirror_invariance | |Δ điểm tổng| lớn nhất | 2.855 | <= 2.0 | FAIL |
| C | c5_mirror_invariance | Tỉ lệ clip |Δ| <= ngưỡng | 0.870 | >= 0.95 | FAIL |
| C | c6_smoothing_ablation | |Δ điểm| TB khi smoothing 2 lần | 1.002 | <= 3.0 | PASS |
| C | c6_smoothing_ablation | |Δ điểm| TB khi bỏ smoothing | 1.709 | <= 3.0 | PASS |
| D | d1_phase_boundary | model: % biên trong ±200 ms | 0.609 | >= 0.8 | FAIL |
| D | d4_ablation | Baseline có clip_hit_rate >= mọi biến thể bỏ thành phần (thành phần có ích) | -0.035 | >= -0.02 | FAIL |
| D | d5_phase_diagnostics | Macro-F1 mức frame | 0.750 | >= 0.85 | FAIL |
| D | d5_phase_diagnostics | Tỉ lệ biên bị bỏ sót | 0.043 | <= 0.05 | PASS |
| E | e2_resolution_trend | Chênh điểm TB (>=1080p − <=480p) | 7.819 | <= 10.0 | PASS |
| E | e3_fps_sensitivity | Dịch launch trung bình (ms) tệ nhất | 258.333 | <= 50 | FAIL |
| E | e3_fps_sensitivity | |Δ điểm| TB tệ nhất | 6.942 | <= 5.0 | FAIL |
| E | e4_robustness_ablation | |Δ điểm| p90 tệ nhất (ngưỡng 15.0) | 16.048 | <= 15.0 | FAIL |
| E | e5_camera_motion | Dịch launch TB tệ nhất (ms) | 65.833 | <= 100 | PASS |
| F | f1_perturbation_mde | MDE lớn nhất trong các chỉ số bắt được (độ) | 30.000 | <= 20.0 | FAIL |
| F | f1_perturbation_mde | Số hướng/chỉ số KHÔNG bắt được ở liều tối đa | 7.000 | <= 0.0 | FAIL |
| F | f1_perturbation_mde | False alarm lớn nhất (clip HLV chưa làm lệch) | 0.304 | <= 0.1 | FAIL |
| F | f1_perturbation_mde | Crosstalk lớn nhất (điểm các chỉ số khác tụt khi lệch 20°) | 1.307 | <= 5.0 | PASS |
| G | g1_reproducibility | Chênh lệch cùng tiến trình | 0.000 | <= 1e-06 | PASS |
| G | g1_reproducibility | Chênh lệch tiến trình mới | 0.000 | <= 1e-06 | PASS |
| G | g1_reproducibility | Chênh điểm tổng giữa 2 lần trích pose (điểm) | 0.000 | <= 1.0 | PASS |
| G | g1_reproducibility | p99 độ lệch pose theo frame (px) | 1.301 | <= 3.0 | PASS |
| G | g1_reproducibility | Chênh lệch so với system_scores.json (điểm) | — | <= 0.5 | N/A |
| G | g2_runtime | Thời gian chấm điểm trung vị (giây/clip, không gồm pose) | 0.270 | <= 30.0 | PASS |
| G | g3_consistency_audit | Số phát hiện mức CAO (cần xử lý/giải thích trước khi bảo vệ) | 0.000 | <= 0.0 | PASS |

**Tổng:** PASS=17 · FAIL=23 · N/A=2 · THIẾU DỮ LIỆU=2

> FAIL không đồng nghĩa hệ thống sai: ngưỡng là mức tham khảo đã đăng ký trong config/assessment_config.yaml. Hãy đọc report.md của từng mục trước khi kết luận. Báo cáo cả kết quả FAIL — hội đồng đánh giá cao việc tự nêu giới hạn.