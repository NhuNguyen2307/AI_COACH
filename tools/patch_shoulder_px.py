# -*- coding: utf-8 -*-
"""Sua bug shoulder_px = ratio_shoulder * body_scale (khong phai px that).
Chay tu thu muc goc du an. Idempotent: chay lai se bao 'da va'."""
import sys, pathlib
SKIP_FLAGS = "--skip-flags" in sys.argv   # chi va cho nguong su kien, GIU NGUYEN cong thuc co low_resolution

OLD = 'nf.ratios.get("shoulder_width", float("nan")) * nf.body_scale'

def patch(path, edits):
    p = pathlib.Path(path)
    raw = p.read_bytes().decode("utf-8")
    crlf = "\r\n" in raw
    s = raw.replace("\r\n", "\n")
    for label, old, new in edits:
        marker = new.replace(old, "", 1) if old in new else new
        if marker.strip() and marker in s:
            print(f"  [skip] {label}: da va"); continue
        n = s.count(old)
        if n != 1:
            sys.exit(f"  [LOI] {path}: '{label}' tim thay {n} cho (can dung 1). Dung lai, khong ghi file.")
        s = s.replace(old, new)
        print(f"  [ok]   {label}")
    if crlf: s = s.replace("\n", "\r\n")
    p.write_bytes(s.encode("utf-8"))

print("normalizer.py")
patch("stage3_features/normalizer.py", [
 ("them truong NormalizedFrame.shoulder_px",
  "    ankle_is_approx: float = 0.0\n",
  "    ankle_is_approx: float = 0.0\n"
  "    # Be rong vai THAT (pixel), khong chia scale. Dung cho quality flag va nguong su kien.\n"
  "    shoulder_px: float = float(\"nan\")\n"),
 ("tinh shoulder_px_val",
  '        both_shoulders = ("left_shoulder", "right_shoulder")\n',
  '        both_shoulders = ("left_shoulder", "right_shoulder")\n'
  '        shoulder_px_val = (\n'
  '            float(shoulder_width_px)\n'
  '            if np.isfinite(shoulder_width_px)\n'
  '            and _joints_confident(pose, both_shoulders, self.min_joint_conf)\n'
  '            else float("nan")\n'
  '        )\n'),
 ("truyen shoulder_px vao NormalizedFrame",
  "            ankle_is_approx=ankle_is_approx,\n",
  "            ankle_is_approx=ankle_is_approx,\n            shoulder_px=shoulder_px_val,\n"),
])

if not SKIP_FLAGS:
    print("anomaly_detector.py")
    patch("stage3_features/anomaly_detector.py", [
     ("compute_quality_flags dung shoulder_px", f"sw = {OLD}", "sw = nf.shoulder_px"),
    ])
else:
    print("anomaly_detector.py: BO QUA (--skip-flags)")

print("discrete_event_segmenter.py")
patch("stage3_features/discrete_event_segmenter.py", [
 ("_shoulder_px dung shoulder_px", f"sw = {OLD}", "sw = nf.shoulder_px"),
])

print("feature_extractor.py")
_fe = [("drive_phase shoulder_width_px", f"            sw = {OLD}", "            sw = nf.shoulder_px")]
if not SKIP_FLAGS:
    _fe.append(("_build_quality_flags", f"            {OLD}\n            for nf in normalized", "            nf.shoulder_px\n            for nf in normalized"))
else:
    print("  [bo qua] _build_quality_flags (--skip-flags)")
patch("stage3_features/feature_extractor.py", _fe)
print("XONG")
