# Phân đoạn pha và thời điểm bật

Thư mục: `D_phase_segmentation`. **Không sửa code gốc của dự án**; chỉ đọc kết quả từ pipeline và ghi vào `output/<mã_mục>/`.

| Mã | File | Nội dung | Cần dữ liệu |
|---|---|---|---|
| `D1` | `d1_phase_boundary.py` | Sai số biên pha (mili-giây) từ báo cáo OOF của eval_oof.py: bias/MAE/median/p90, % trong ±50/100/200 ms, | reports/oof_*.json (eval_oof.py) |
| `D2` | `d2_launch_error.py` | Sai số thời điểm bật (launch_frame) tính bằng ms so với nhãn tay, theo FPS/độ phân giải. | launch_truth.csv (nhãn bật độc lập) |
| `D3` | `d3_inter_annotator.py` | Đồng thuận giữa HAI người gán nhãn pha: sai số biên (frame/ms), Cohen's kappa mức frame, ICC của vị trí biên. | người gán thứ hai (phases_B) |
| `D4` | `d4_ablation.py` | Ablation bộ phân đoạn pha: chạy tools/training/eval_oof.py với các biến thể cấu hình rồi so sánh theo ms và kiểm định ghép cặp. | chạy eval_oof nhiều biến thể |
| `D5` | `d5_phase_diagnostics.py` | Chẩn đoán phân đoạn từ báo cáo OOF: ma trận nhầm lẫn theo pha (frame), recall/precision/F1 từng pha, macro-F1, | reports/oof_*.json |

## Chạy
```powershell
python assessment\D_phase_segmentation\run_phase_segmentation.py --list                  # liệt kê mục
python assessment\D_phase_segmentation\run_phase_segmentation.py --item d1 --quick --no-extract    # thử nhanh
python assessment\D_phase_segmentation\run_phase_segmentation.py --item all --seed 42                                   # chạy đầy đủ để báo cáo
```
Mỗi mục ghi: `summary.json` (số liệu + tiêu chí PASS/FAIL), `report.md`, CSV, PNG, `run_info.json` (seed, md5 YAML, git, phiên bản thư viện).
Thiếu dữ liệu đầu vào thì mục ghi `NO_DATA.md` kèm hướng dẫn thu thập (mã thoát 3), không crash.

## Ghi chú thực hiện (điền khi chạy chính thức)
- Phiên bản code/git tag: _chưa điền_
- Ngưỡng đã chốt trước khi chạy (config/assessment_config.yaml, md5): _chưa điền_
- Giới hạn đã biết của nhóm này: _chưa điền_
