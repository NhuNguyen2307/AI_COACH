# Kỹ thuật và vận hành

Thư mục: `G_engineering_reproducibility`. **Không sửa code gốc của dự án**; chỉ đọc kết quả từ pipeline và ghi vào `output/<mã_mục>/`.

| Mã | File | Nội dung | Cần dữ liệu |
|---|---|---|---|
| `G1` | `g1_reproducibility.py` | Tính tái lập: (a) chạy lại 2 lần trong CÙNG tiến trình, (b) chạy lại trong TIẾN TRÌNH MỚI, (c) lặp lại trích pose (nếu có model), | không (pose model nếu muốn đo lặp pose) |
| `G2` | `g2_runtime.py` | Thời gian xử lý và bộ nhớ theo clip và theo công đoạn: giải mã video | trích pose | chấm điểm (smoothing+đặc trưng+điểm). | không (pose model để đo pose) |
| `G3` | `g3_consistency_audit.py` | Rà soát NHẤT QUÁN giữa tài liệu, YAML và code (không chạy pose). Phát hiện sai khác mà hội đồng dễ bắt: | MAINDOCUMENT.docx (tuỳ chọn) |

## Chạy
```powershell
python assessment\G_engineering_reproducibility\run_engineering_reproducibility.py --list                  # liệt kê mục
python assessment\G_engineering_reproducibility\run_engineering_reproducibility.py --item g1 --quick --no-extract    # thử nhanh
python assessment\G_engineering_reproducibility\run_engineering_reproducibility.py --item all --seed 42                                   # chạy đầy đủ để báo cáo
```
Mỗi mục ghi: `summary.json` (số liệu + tiêu chí PASS/FAIL), `report.md`, CSV, PNG, `run_info.json` (seed, md5 YAML, git, phiên bản thư viện).
Thiếu dữ liệu đầu vào thì mục ghi `NO_DATA.md` kèm hướng dẫn thu thập (mã thoát 3), không crash.

## Ghi chú thực hiện (điền khi chạy chính thức)
- Phiên bản code/git tag: _chưa điền_
- Ngưỡng đã chốt trước khi chạy (config/assessment_config.yaml, md5): _chưa điền_
- Giới hạn đã biết của nhóm này: _chưa điền_
