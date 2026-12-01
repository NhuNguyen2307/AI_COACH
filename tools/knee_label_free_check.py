r"""
LABEL_FREE_V2
tools/knee_label_free_check.py
==============================
Kiểm tra giả thuyết "nhãn chân trước/sau bị trộn làm khoảng chuẩn gối sai".
KHÔNG phụ thuộc nhãn: mỗi clip lấy gối NHỎ HƠN và gối LỚN HƠN của 2 chân.

Đầu vào: CSV, mỗi dòng 1 clip, cột bắt buộc:
    clip, knee_left, knee_right      (trung vị góc gối trong đoạn static, độ)
Cột tùy chọn: knee_front, knee_back (theo nhãn hiện tại), lowres (0/1)

Chạy:  python tools\knee_label_free_check.py knee_by_clip.csv

Quy tắc kết luận (viết TRƯỚC khi chạy, không chỉnh sau):
  - GIẢ THUYẾT NHÃN được ủng hộ nếu trung vị gối nhỏ trong [80,100]
    VÀ trung vị gối lớn trong [120,140] (giáo trình đúng, nhãn mới trộn).
  - GIẢ THUYẾT NHÃN bị bác nếu 2 trung vị chênh nhau < 15°.
  - Còn lại: không kết luận.
Giả định: chân sau duỗi hơn chân trước ở tư thế sẵn sàng (theo giáo trình).
"""
import sys
import numpy as np
import pandas as pd


def summarize(df: pd.DataFrame, title: str) -> None:
    if len(df) == 0:
        print(f"\n== {title}: không có clip ==")
        return
    kmin = df[["knee_left", "knee_right"]].min(axis=1)
    kmax = df[["knee_left", "knee_right"]].max(axis=1)
    p = lambda s: tuple(np.nanpercentile(s, [10, 50, 90]))
    print(f"\n== {title} (n={len(df)}) ==")
    print("  gối NHỎ (P10/trung vị/P90): %.0f / %.0f / %.0f" % p(kmin))
    print("  gối LỚN (P10/trung vị/P90): %.0f / %.0f / %.0f" % p(kmax))
    print("  chênh lớn-nhỏ trung vị: %.0f° (giáo trình ~40°)" % np.nanmedian(kmax - kmin))
    if {"knee_front", "knee_back"} <= set(df.columns):
        print("  theo NHÃN hiện tại: front trung vị %.0f, back trung vị %.0f"
              % (np.nanmedian(df.knee_front), np.nanmedian(df.knee_back)))
        n_bad = int((df.knee_back < df.knee_front).sum())
        print(f"  số clip có gối sau < gối trước (ngược giáo trình): {n_bad}/{len(df)}")
        bad = df.loc[df.knee_back < df.knee_front, "clip"].tolist()
        if bad:
            print("   ->", ", ".join(map(str, bad)))
    lo, hi = np.nanmedian(kmin), np.nanmedian(kmax)
    if 80 <= lo <= 100 and 120 <= hi <= 140:
        print("  KẾT LUẬN: ỦNG HỘ giả thuyết nhãn (giáo trình khớp, nhãn trộn).")
    elif hi - lo < 15:
        print("  KẾT LUẬN: BÁC giả thuyết nhãn (2 gối vốn gần bằng nhau trong dữ liệu).")
    else:
        print("  KẾT LUẬN: không kết luận.")


if __name__ == "__main__":
    df = pd.read_csv(sys.argv[1])
    suffix = sys.argv[2] if len(sys.argv) > 2 else ""   # vd: _last -> dùng 1/3 cuối đoạn
    if suffix:
        df = df.rename(columns={"knee_left" + suffix: "knee_left", "knee_right" + suffix: "knee_right"})
    summarize(df, "TẤT CẢ clip")
    if "lowres" in df.columns:
        summarize(df[df.lowres == 0], "CHỈ clip độ phân giải thường")
