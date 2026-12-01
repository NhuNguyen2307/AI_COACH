# Chống vòng lặp và overfitting

Thư mục: `B_anti_circularity`. **Không sửa code gốc của dự án**; chỉ đọc kết quả từ pipeline và ghi vào `output/<mã_mục>/`.

| Mã | File | Nội dung | Cần dữ liệu |
|---|---|---|---|
| `B1` | `b1_nested_with_selection.py` | LOSO lồng CÓ BƯỚC CHỌN nhóm chuẩn bên trong fold (đóng vòng lặp 'chọn 8 HLV theo điểm của chính hệ thống'). | không |
| `B2` | `b2_resampling.py` | Resampling bộ HLV chuẩn: bốc ngẫu nhiên k/N clip, hiệu chuẩn lại P10-P90, chấm các clip còn lại, so với bộ gốc. | không |
| `B3` | `b3_learning_curve.py` | Learning curve của khoảng chuẩn: cần BAO NHIÊU HLV chuẩn (k) thì khoảng chuẩn và điểm hội tụ? | không |
| `B4` | `b4_sensitivity.py` | Sensitivity: đổi TỪNG tham số một và đo điểm thay đổi bao nhiêu so với cấu hình gốc (YAML V3.0). | không (ΔMAE nếu có điểm HLV) |
| `B5` | `b5_reference_source.py` | Hệ thống phụ thuộc bao nhiêu vào MẪU thu thập? So các NGUỒN khoảng chuẩn: | không |
| `B6` | `b6_static_weighting.py` | Trọng số mỗi video: gộp frame (pooled, như ReferenceModelBuilder.build_static) vs mỗi clip 1 giá trị (equal-weight). | không |

## Chạy
```powershell
python assessment\B_anti_circularity\run_anti_circularity.py --list                  # liệt kê mục
python assessment\B_anti_circularity\run_anti_circularity.py --item b1 --quick --no-extract    # thử nhanh
python assessment\B_anti_circularity\run_anti_circularity.py --item all --seed 42                                   # chạy đầy đủ để báo cáo
```
Mỗi mục ghi: `summary.json` (số liệu + tiêu chí PASS/FAIL), `report.md`, CSV, PNG, `run_info.json` (seed, md5 YAML, git, phiên bản thư viện).
Thiếu dữ liệu đầu vào thì mục ghi `NO_DATA.md` kèm hướng dẫn thu thập (mã thoát 3), không crash.

## Ghi chú thực hiện (điền khi chạy chính thức)
- Phiên bản code/git tag: _chưa điền_
- Ngưỡng đã chốt trước khi chạy (config/assessment_config.yaml, md5): _chưa điền_
- Giới hạn đã biết của nhóm này: _chưa điền_
