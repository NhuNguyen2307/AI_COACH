# Phản hồi cho người dùng

Thư mục: `F_feedback`. **Không sửa code gốc của dự án**; chỉ đọc kết quả từ pipeline và ghi vào `output/<mã_mục>/`.

| Mã | File | Nội dung | Cần dữ liệu |
|---|---|---|---|
| `F1` | `f1_perturbation_mde.py` | Khả năng BẮT LỖI của phản hồi: MDE (lệch nhỏ nhất bắt được >= 80% clip), false alarm, crosstalk, cùng CI bootstrap theo clip. | không |
| `F2` | `f2_feedback_precision.py` | Precision/recall của LỖI được nêu trong phản hồi so với lỗi do HLV gán (error_tags trong labels.jsonl). | error_tags do HLV gán |
| `F3` | `f3_feedback_rating.py` | HLV đánh giá chất lượng câu gợi ý (đúng / hữu ích / an toàn, thang 1–5). | ≥2 HLV điền phiếu |

## Chạy
```powershell
python assessment\F_feedback\run_feedback.py --list                  # liệt kê mục
python assessment\F_feedback\run_feedback.py --item f1 --quick --no-extract    # thử nhanh
python assessment\F_feedback\run_feedback.py --item all --seed 42                                   # chạy đầy đủ để báo cáo
```
Mỗi mục ghi: `summary.json` (số liệu + tiêu chí PASS/FAIL), `report.md`, CSV, PNG, `run_info.json` (seed, md5 YAML, git, phiên bản thư viện).
Thiếu dữ liệu đầu vào thì mục ghi `NO_DATA.md` kèm hướng dẫn thu thập (mã thoát 3), không crash.

## Ghi chú thực hiện (điền khi chạy chính thức)
- Phiên bản code/git tag: _chưa điền_
- Ngưỡng đã chốt trước khi chạy (config/assessment_config.yaml, md5): _chưa điền_
- Giới hạn đã biết của nhóm này: _chưa điền_
