# Đánh giá Sprint_start V3.2

Nguồn AI: reports/app_demo_11HV_20261205_013955_034232. Hai phiếu V3.2, pha đã duyệt, chân trước đã xác nhận.

| Pha | Số so được / 11 | MAE | Bias AI − TB HLV | Lệch ≤10 | AI đạt 100 / số AI có điểm |
|---|---:|---:|---:|---:|---:|
| vao_cho | 10/11 | 3.29 | +0.14 | 10 | 0/10 |
| static | 11/11 | 4.01 | -2.18 | 11 | 0/11 |
| sprint_start | 11/11 | 5.42 | +5.42 | 11 | 6/11 |
| overall | 10/11 | 1.74 | +0.76 | 10 | 0/11 |

Mục tiêu điểm tổng MAE ≤5 và ít nhất 9/11 clip lệch ≤10: ĐẠT.

## Phản hồi kỹ thuật
Đối chiếu 132/154 lượt có số đo và hai HLV thống nhất. Cảnh báo chất lượng được tách theo loại app_demo in ra.
Đúng chỉ số và hướng: 3. Số cảnh báo kỹ thuật: 3. Số lỗi HLV thống nhất: 21.
Precision: 100.0%.
Recall: 14.3%.
Cảnh báo đo lường trong các lượt đối chiếu: 18.

## Gợi ý chân trước trước khi người dùng sửa
- Huấn luyện viên: đúng 14/23 video có nhãn đa số (tổng 23).
- Học viên: đúng 11/11 video có nhãn đa số (tổng 11).
