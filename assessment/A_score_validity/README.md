# Tính hợp lệ của điểm số

Thư mục: `A_score_validity`. **Không sửa code gốc của dự án**; chỉ đọc kết quả từ pipeline và ghi vào `output/<mã_mục>/`.

| Mã | File | Nội dung | Cần dữ liệu |
|---|---|---|---|
| `A1` | `a1_agreement.py` | ICC, Lin's CCC (bootstrap CI), Bland-Altman: hệ thống vs điểm TB của >=2 người chấm. | ≥2 người chấm (labels.jsonl) |
| `A2` | `a2_known_groups.py` | Known-groups validity: điểm hệ thống có phân biệt HLV với học viên / clip cố ý sai không? | clip học viên (hoặc --proxy) |
| `A3` | `a3_threshold_roc.py` | ROC-AUC, độ nhạy/đặc hiệu và bảng nhầm lẫn 2x2 tại ngưỡng cảnh báo (mặc định 60). | điểm HLV (dùng chung A1) |
| `A4` | `a4_score_distribution.py` | Phân bố điểm, ceiling effect, khả năng phân biệt của từng pha/chỉ số. | không |
| `A5` | `a5_monotonicity.py` | Đáp ứng liều: điểm giảm thế nào khi lệch khớp tăng 5/10/20/30 độ? | không |

## Chạy
```powershell
python assessment\A_score_validity\run_score_validity.py --list                  # liệt kê mục
python assessment\A_score_validity\run_score_validity.py --item a1 --quick --no-extract    # thử nhanh
python assessment\A_score_validity\run_score_validity.py --item all --seed 42                                   # chạy đầy đủ để báo cáo
```
Mỗi mục ghi: `summary.json` (số liệu + tiêu chí PASS/FAIL), `report.md`, CSV, PNG, `run_info.json` (seed, md5 YAML, git, phiên bản thư viện).
Thiếu dữ liệu đầu vào thì mục ghi `NO_DATA.md` kèm hướng dẫn thu thập (mã thoát 3), không crash.

## Ghi chú thực hiện (điền khi chạy chính thức)
- Phiên bản code/git tag: _chưa điền_
- Ngưỡng đã chốt trước khi chạy (config/assessment_config.yaml, md5): _chưa điền_
- Giới hạn đã biết của nhóm này: _chưa điền_
