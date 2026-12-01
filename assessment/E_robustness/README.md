# Độ bền (robustness)

Thư mục: `E_robustness`. **Không sửa code gốc của dự án**; chỉ đọc kết quả từ pipeline và ghi vào `output/<mã_mục>/`.

| Mã | File | Nội dung | Cần dữ liệu |
|---|---|---|---|
| `E1` | `e1_degrade_video.py` | Hạ chất lượng THẬT bằng ffmpeg (độ phân giải x FPS), chạy lại TOÀN pipeline (pose model + chấm điểm) và đo chênh lệch. | ffmpeg + pose model (GPU) |
| `E2` | `e2_resolution_trend.py` | Xu hướng theo độ phân giải trên các clip SẴN CÓ (không cần dữ liệu mới): điểm, tỉ lệ cờ chất lượng, kích thước thân (px), | không |
| `E3` | `e3_fps_sensitivity.py` | Độ nhạy theo FPS (không cần video): lấy mẫu lại chuỗi keypoint theo thời gian (60->30->20, 30->15), đo dịch launch_frame (ms), | không |
| `E4` | `e4_robustness_ablation.py` | Độ bền theo góc quay, tỉ lệ (scale) và nhiễu Gauss (proxy cho ánh sáng/che khuất), đo trên ĐIỂM TỔNG của đường app. | không |
| `E5` | `e5_camera_motion.py` | Camera rung / pan / zoom và ảnh hưởng tới launch_frame + điểm. Cộng chuyển động CAMERA GIẢ lên mọi keypoint: | không |

## Chạy
```powershell
python assessment\E_robustness\run_robustness.py --list                  # liệt kê mục
python assessment\E_robustness\run_robustness.py --item e1 --quick --no-extract    # thử nhanh
python assessment\E_robustness\run_robustness.py --item all --seed 42                                   # chạy đầy đủ để báo cáo
```
Mỗi mục ghi: `summary.json` (số liệu + tiêu chí PASS/FAIL), `report.md`, CSV, PNG, `run_info.json` (seed, md5 YAML, git, phiên bản thư viện).
Thiếu dữ liệu đầu vào thì mục ghi `NO_DATA.md` kèm hướng dẫn thu thập (mã thoát 3), không crash.

## Ghi chú thực hiện (điền khi chạy chính thức)
- Phiên bản code/git tag: _chưa điền_
- Ngưỡng đã chốt trước khi chạy (config/assessment_config.yaml, md5): _chưa điền_
- Giới hạn đã biết của nhóm này: _chưa điền_
