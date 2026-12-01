# Pose và đặc trưng góc

Thư mục: `C_pose_and_features`. **Không sửa code gốc của dự án**; chỉ đọc kết quả từ pipeline và ghi vào `output/<mã_mục>/`.

| Mã | File | Nội dung | Cần dữ liệu |
|---|---|---|---|
| `C1` | `c1_pck_oks.py` | PCK / OKS so với nhãn tay, PHÂN TẦNG theo pha, độ phân giải, chân gần/xa camera (+ CI bootstrap theo clip). | nhãn keypoint tay (pose_gt.csv) |
| `C2` | `c2_joint_angle_error.py` | Sai số GÓC KHỚP (độ) so với nhãn tay, cho đúng các chỉ số dùng chấm điểm (PCK KHÔNG thay thế được mục này). | nhãn keypoint tay (dùng chung C1) |
| `C3` | `c3_model_comparison.py` | So sánh >=2 model pose: không chỉ PCK mà cả ảnh hưởng tới ĐIỂM CUỐI (nội dung mục B của tài liệu). | khai báo ≥1 model khác + video |
| `C4` | `c4_front_leg.py` | Độ chính xác xác định CHÂN TRƯỚC: heuristic đa số phiếu (đường của app) vs nhãn tay front_leg_override. | front_leg_override trong phases.json |
| `C5` | `c5_mirror_invariance.py` | Bất biến gương: lật ngang video (đảo x, hoán đổi nhãn trái/phải) thì điểm phải gần như không đổi. | không |
| `C6` | `c6_smoothing_ablation.py` | Ảnh hưởng của làm mượt tín hiệu: có/không SignalSmoother (và biến thể) lên điểm và độ rung góc. | không |

## Chạy
```powershell
python assessment\C_pose_and_features\run_pose_and_features.py --list                  # liệt kê mục
python assessment\C_pose_and_features\run_pose_and_features.py --item c1 --quick --no-extract    # thử nhanh
python assessment\C_pose_and_features\run_pose_and_features.py --item all --seed 42                                   # chạy đầy đủ để báo cáo
```
Mỗi mục ghi: `summary.json` (số liệu + tiêu chí PASS/FAIL), `report.md`, CSV, PNG, `run_info.json` (seed, md5 YAML, git, phiên bản thư viện).
Thiếu dữ liệu đầu vào thì mục ghi `NO_DATA.md` kèm hướng dẫn thu thập (mã thoát 3), không crash.

## Ghi chú thực hiện (điền khi chạy chính thức)
- Phiên bản code/git tag: _chưa điền_
- Ngưỡng đã chốt trước khi chạy (config/assessment_config.yaml, md5): _chưa điền_
- Giới hạn đã biết của nhóm này: _chưa điền_
