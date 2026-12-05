# Đánh giá Sprint_start V3.2

Nguồn AI: reports/app_demo_11HV_20261205_124739_013619. Hai phiếu V3.2, pha đã duyệt, chân trước đã xác nhận.

| Pha | Số so được / 11 | MAE | Bias AI − TB HLV | Lệch ≤10 | AI đạt 100 / số AI có điểm |
|---|---:|---:|---:|---:|---:|
| vao_cho | 10/11 | 3.29 | +0.14 | 10 | 0/10 |
| static | 11/11 | 4.01 | -2.18 | 11 | 0/11 |
| sprint_start | 11/11 | 5.42 | +5.42 | 11 | 6/11 |
| overall | 10/11 | 1.74 | +0.76 | 10 | 0/11 |

Mục tiêu điểm tổng MAE ≤5 và ít nhất 9/11 clip lệch ≤10: ĐẠT.

## Phản hồi kỹ thuật
Đối chiếu 132/154 lượt có số đo và hai HLV thống nhất. Cảnh báo chất lượng được tách theo loại app_demo in ra.
Đúng chỉ số và hướng: 6. Số cảnh báo kỹ thuật: 6. Số lỗi HLV thống nhất: 21.
Precision: 100.0%.
Recall: 28.6%.
Cảnh báo đo lường trong các lượt đối chiếu: 15.

## Gợi ý chân trước trước khi người dùng sửa
- Huấn luyện viên: đúng 14/23 video có nhãn đa số (tổng 23).
- Học viên: đúng 11/11 video có nhãn đa số (tổng 11).

## Phụ lục khoảng chấm theo cấu hình của lần chạy
SHA-256 của sprint_start.yaml: 83172f28e1748622a2e337284d045eba30fbb36fea1680b4942dfc3c05d8b8cd

| Pha | Chỉ số | Cận dưới | Cận trên | Đơn vị |
|---|---|---:|---:|---|
| vao_cho | knee_front_angle | 40.0 | 55.0 | ° |
| vao_cho | knee_back_angle | 35.0 | 65.0 | ° |
| vao_cho | wrist_width_ratio | 0.6 | 1.0 | ratio |
| vao_cho | elbow_left | 160.0 | 180.0 | ° |
| vao_cho | elbow_right | 170.0 | 180.0 | ° |
| vao_cho | head_trunk_alignment | 105.0 | 160.0 | ° |
| static | knee_front_angle | 110.0 | 125.0 | ° |
| static | knee_back_angle | 110.0 | 130.0 | ° |
| static | hip_above_shoulder_norm | 0.3 | 0.45 | ratio |
| static | elbow_left | 160.0 | 180.0 | ° |
| static | elbow_right | 160.0 | 180.0 | ° |
| sprint_start | at_trunk_angle_vertical | 50.0 | 90.0 | ° |
| sprint_start | leg_ground_angle | 35.0 | 55.0 | ° |
| sprint_start | at_knee_front_angle | 130.0 | 180.0 | ° |
| drive_phase | step_length_trend | -1.0 | 1.0 | slope |
| drive_phase | cadence_trend | -1.0 | 1.0 | slope |
| drive_phase | contact_position_convergence | -1.0 | 1.0 | slope |
| drive_phase | trunk_angle_vertical_trend | -15.0 | 10.0 | deg/step |
