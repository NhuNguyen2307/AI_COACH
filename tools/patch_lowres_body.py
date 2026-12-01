# -*- coding: utf-8 -*-
"""Doi tieu chi low_resolution: trung vi be rong vai (px) < 50  ->  trung vi do dai than body_scale (px) < LOW_RES_BODY_PX.
Chi sua stage3_features/feature_extractor.py::_build_quality_flags (ham duy nhat pipeline thuc su goi).
Dung:  python tools\\patch_lowres_body.py [--px 110]      Idempotent, khong ghi file neu khong khop dung 1 cho."""
import sys, pathlib
px = 110.0
if "--px" in sys.argv: px = float(sys.argv[sys.argv.index("--px") + 1])
P = pathlib.Path("stage3_features/feature_extractor.py")
raw = P.read_bytes().decode("utf-8"); crlf = "\r\n" in raw; s = raw.replace("\r\n", "\n")
OLD = '''        shoulder_widths = [
            nf.ratios.get("shoulder_width", float("nan")) * nf.body_scale
            for nf in normalized
        ]
        shoulder_arr = np.array(shoulder_widths, dtype=np.float64)
        shoulder_arr = shoulder_arr[~np.isnan(shoulder_arr)]
        if len(shoulder_arr):
            flags["low_resolution"] = bool(float(np.nanmedian(shoulder_arr)) < 50.0)
'''
NEW = f'''        # low_resolution: do dai than (vai->hong, px) du nho -> nguoi trong khung nho.
        # Khong dung be rong vai: quay ngang vai bi co lai (xem tools/diag_lowres.py).
        LOW_RES_BODY_PX = {px!r}
        body_arr = np.array([nf.body_scale for nf in normalized], dtype=np.float64)
        body_arr = body_arr[np.isfinite(body_arr)]
        if len(body_arr):
            flags["low_resolution"] = bool(float(np.median(body_arr)) < LOW_RES_BODY_PX)
'''
if "LOW_RES_BODY_PX" in s:
    print("[skip] da va (hay sua truc tiep gia tri LOW_RES_BODY_PX neu muon doi nguong)"); sys.exit(0)
n = s.count(OLD)
if n != 1: sys.exit(f"[LOI] tim thay {n} cho cua doan code cu (can dung 1). Khong ghi file. Gui toi 25 dong quanh _build_quality_flags.")
s = s.replace(OLD, NEW)
if crlf: s = s.replace("\n", "\r\n")
P.write_bytes(s.encode("utf-8")); print(f"[ok] low_resolution = trung vi body_scale < {px} px")
