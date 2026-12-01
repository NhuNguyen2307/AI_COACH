# -*- coding: utf-8 -*-
"""Do TRUC TIEP goc goi sau/truoc o pha static tu pose cache (khong qua phep thu nhieu loan).
Dung: python tools\\rear_knee_check.py [--hi 155] [--low-res-px 110]
Chan truoc: front_leg_override trong phases.json; neu khong co thi bo phieu hinh hoc (mat ca gan tam hong hon, ti le >= 1.15)."""
import json, sys, pathlib, argparse
import numpy as np
ap = argparse.ArgumentParser()
ap.add_argument("--pose-dir", default="data/pose_cache"); ap.add_argument("--phases-dir", default="data/phases")
ap.add_argument("--hi", type=float, default=155.0, help="can tren khoang chuan knee_back (static) de danh dau OUT")
ap.add_argument("--low-res-px", type=float, default=110.0); ap.add_argument("--min-conf", type=float, default=0.45)
a = ap.parse_args()
PD, PH = pathlib.Path(a.pose_dir), pathlib.Path(a.phases_dir)

def ang(a_, b_, c_):
    u, v = a_ - b_, c_ - b_; n = np.linalg.norm(u) * np.linalg.norm(v)
    return float(np.degrees(np.arccos(np.clip(np.dot(u, v) / n, -1, 1)))) if n > 1e-9 else np.nan

rows = []
for f in sorted(PD.glob("coach_*.json")):
    st = f.stem
    try:
        fr = json.loads(f.read_text(encoding="utf-8")); fr = fr if isinstance(fr, list) else fr["frames"]
        d = json.loads((PH / f"{st}.phases.json").read_text(encoding="utf-8-sig")); body = d.get("phases", d)
        v = body["static"]; s = v.get("start_frame", v.get("start")); e = v.get("end_frame", v.get("end"))
        S = [p for p in fr if int(s) <= int(p["frame_idx"]) <= int(e)]
        ov = d.get("front_leg_override"); src = "override"
        if ov not in ("left", "right"):
            votes = {"left": 0, "right": 0}
            for p in S:
                jn = p["joint_names"]; xy = np.array(p["xy"], float); g = lambda n: xy[jn.index(n)]
                hc = (g("left_hip") + g("right_hip")) / 2; dl, dr = np.linalg.norm(g("left_ankle") - hc), np.linalg.norm(g("right_ankle") - hc)
                if dl > 0 and dr > 0 and max(dl, dr) / min(dl, dr) >= 1.15: votes["left" if dl < dr else "right"] += 1
            if sum(votes.values()) == 0: rows.append((st, "?", "khong ro", len(S), np.nan, np.nan, np.nan, np.nan, np.nan)); continue
            ov = max(votes, key=votes.get); src = "hinh hoc"
        rear = "right" if ov == "left" else "left"
        kr, kf, B = [], [], []
        for p in S:
            jn = p["joint_names"]; xy = np.array(p["xy"], float); cf = np.array(p["conf"], float)
            P = lambda n: xy[jn.index(n)]; C = lambda n: cf[jn.index(n)]
            if min(C(f"{rear}_hip"), C(f"{rear}_knee"), C(f"{rear}_ankle")) >= a.min_conf: kr.append(ang(P(f"{rear}_hip"), P(f"{rear}_knee"), P(f"{rear}_ankle")))
            if min(C(f"{ov}_hip"), C(f"{ov}_knee"), C(f"{ov}_ankle")) >= a.min_conf: kf.append(ang(P(f"{ov}_hip"), P(f"{ov}_knee"), P(f"{ov}_ankle")))
            if min(C("left_shoulder"), C("right_shoulder"), C("left_hip"), C("right_hip")) >= a.min_conf:
                B.append(np.linalg.norm((P("left_shoulder") + P("right_shoulder")) / 2 - (P("left_hip") + P("right_hip")) / 2))
        q = lambda x, p: float(np.nanpercentile(x, p)) if len(x) else np.nan
        rows.append((st, ov, src, len(S), q(kr, 50), q(kr, 10), q(kr, 90), q(kf, 50), float(np.median(B)) if B else np.nan))
    except Exception as ex:
        rows.append((st, "?", f"loi {type(ex).__name__}", 0, np.nan, np.nan, np.nan, np.nan, np.nan))

rows.sort(key=lambda r: -(r[4] if np.isfinite(r[4]) else -1))
print(f"{'clip':28s}{'chan_truoc':>11s}{'nguon':>10s}{'n':>5s}{'goi_sau_trungvi':>16s}{'P10-P90':>13s}{'goi_truoc':>10s}{'than_px':>8s}  ghi_chu")
for st, ov, src, n, m, p10, p90, mf, B in rows:
    lowres = np.isfinite(B) and B < a.low_res_px
    note = ("LOW-RES " if lowres else "") + (f"OUT(>{a.hi:g})" if np.isfinite(m) and m > a.hi else "")
    print(f"{st[:28]:28s}{ov:>11s}{src:>10s}{n:>5d}{m:>16.1f}{f'{p10:.0f}-{p90:.0f}':>13s}{mf:>10.1f}{B:>8.1f}  {note}")
v = [(r[4], np.isfinite(r[8]) and r[8] < a.low_res_px) for r in rows if np.isfinite(r[4])]
for name, sel in (("low-res (than<%.0f px)" % a.low_res_px, [m for m, lr in v if lr]), ("binh thuong", [m for m, lr in v if not lr])):
    if sel: print(f"{name:24s} n={len(sel):2d}  goi sau trung vi: min {min(sel):.0f} / trung vi {np.median(sel):.0f} / max {max(sel):.0f}  | so clip > {a.hi:g}: {sum(x > a.hi for x in sel)}")
