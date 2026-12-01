# -*- coding: utf-8 -*-
"""Phan tich do nhay theo nhan chan truoc: dao nhan tung clip (override), chay lai nested_loso,
do muc dich chuyen cua can khoang chuan. LUON khoi phuc phases.json nguyen byte khi xong/loi."""
import csv, json, os, subprocess, sys, pathlib, shutil, datetime
PH = pathlib.Path("data/phases")
OUT = pathlib.Path("output/label_sensitivity")
CLIPS = ["HLV011", "HLV012", "HLV022", "HLV04", "HLV05", "HLV06", "HLV08", "HLV09"]
WATCH = [("static", "knee_front_angle"), ("static", "knee_back_angle"), ("sprint_start", "at_knee_front_angle"),
         ("vao_cho", "knee_front_angle"), ("vao_cho", "knee_back_angle")]
FLAG = 2.5
REF_CSV = pathlib.Path("output/nested_v6/calibration_stability.csv")
stem = lambda c: f"coach_{c}_running_v001"
path = lambda c: PH / f"{stem(c)}.phases.json"

def run(tag):
    d = OUT / tag
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-m", "stage5_eval.nested_loso", "--sport", "sprint_start", "--output-dir", str(d)],
                       env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    f = d / "calibration_stability.csv"
    if not f.exists():
        sys.exit(f"[LOI] {tag}: khong co calibration_stability.csv. returncode={r.returncode}\n{r.stderr[-800:]}")
    rows = {(x["phase"], x["feature_key"]): x for x in csv.DictReader(open(f, encoding="utf-8-sig"))}
    return {k: (float(rows[k]["lo_mean"]), float(rows[k]["hi_mean"])) for k in WATCH if k in rows}

orig = {}
for c in CLIPS:
    if not path(c).exists(): sys.exit(f"[LOI] khong thay {path(c)}")
    orig[c] = path(c).read_bytes()
    ov = json.loads(orig[c].decode("utf-8-sig")).get("front_leg_override")
    if ov not in ("left", "right"): sys.exit(f"[LOI] {c}: front_leg_override = {ov!r} (can left/right). Ghi override truoc.")
bk = pathlib.Path("_backup") / ("phases_before_sensitivity_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
bk.mkdir(parents=True, exist_ok=True)
for c in CLIPS: shutil.copy2(path(c), bk / path(c).name)
OUT.mkdir(parents=True, exist_ok=True)

res = {}
try:
    res["baseline"] = run("baseline")
    for c in CLIPS:
        d = json.loads(orig[c].decode("utf-8-sig")); cur = d["front_leg_override"]
        d["front_leg_override"] = "right" if cur == "left" else "left"
        path(c).write_bytes(json.dumps(d, ensure_ascii=False, indent=2).encode("utf-8"))
        try: res[c] = run(f"{c}_flip")
        finally: path(c).write_bytes(orig[c])
finally:
    for c in CLIPS: path(c).write_bytes(orig[c])
assert all(path(c).read_bytes() == orig[c] for c in CLIPS), "KHOI PHUC THAT BAI - dung _backup"
print("Da khoi phuc nguyen byte", len(CLIPS), "file phases.json. Backup:", bk)

base = res["baseline"]
if REF_CSV.exists():
    ref = {(x["phase"], x["feature_key"]): (float(x["lo_mean"]), float(x["hi_mean"])) for x in csv.DictReader(open(REF_CSV, encoding="utf-8-sig"))}
    same = all(abs(a - b) < 1e-6 for k in WATCH if k in base and k in ref for a, b in zip(base[k], ref[k]))
    print("Tai lap baseline so voi nested_v6:", "KHOP" if same else "KHAC (dung lai, kiem tra nguyen nhan)")
lines = []
print(f"\nDelta (do) so voi baseline, dang lo/hi; '*' = |delta| >= {FLAG}")
print(f"{'clip':8s}{'nhan':>6s}" + "".join(f"{(p[:6] + '/' + k[:10]):>19s}" for p, k in WATCH))
for c in CLIPS:
    cur = json.loads(orig[c].decode("utf-8-sig"))["front_leg_override"]; cells = []; hit = False
    for k in WATCH:
        if k not in base or k not in res[c]: cells.append(f"{'n/a':>19s}"); continue
        dl, dh = res[c][k][0] - base[k][0], res[c][k][1] - base[k][1]
        m = abs(dl) >= FLAG or abs(dh) >= FLAG; hit |= m
        cells.append(f"{dl:+7.1f}/{dh:+6.1f}{'*' if m else ' '}   ")
        lines.append([c, cur, k[0], k[1], round(dl, 3), round(dh, 3), int(m)])
    print(f"{c:8s}{cur:>6s}" + "".join(cells) + ("  <== NHAY" if hit else ""))
with open(OUT / "summary.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["clip", "nhan_hien_tai", "phase", "feature", "delta_lo", "delta_hi", "flag"]); w.writerows(lines)
print("\nChi tiet:", OUT / "summary.csv")
