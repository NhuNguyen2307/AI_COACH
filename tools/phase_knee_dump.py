# -*- coding: utf-8 -*-
"""KNEE_DUMP_V1 — in góc gối số tại vài frame đều nhau của mỗi pha, để đối chiếu với ẢNH.
Chạy:  python tools\\phase_knee_dump.py HLV03 HLV04 HLV06
Đọc ảnh front_leg_check (có nhãn L/R) rồi so góc ghi trên ảnh với cột kl/kr dưới đây:
nếu ảnh cho ~90-110° mà số in ra ~47° thì lỗi nằm ở pose/code; nếu khớp ~47° thì tư thế
trong cửa sổ 'vao_cho' khác giáo trình."""
import sys, json, argparse, pathlib
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("clips", nargs="+")
ap.add_argument("--pose-dir", default="data/pose_cache")
ap.add_argument("--phases-dir", default="data/phases")
ap.add_argument("--n", type=int, default=5)
a = ap.parse_args()

def ang(p, q, r):
    v1, v2 = p - q, r - q
    n = np.linalg.norm(v1) * np.linalg.norm(v2)
    return float(np.degrees(np.arccos(np.clip(np.dot(v1, v2) / n, -1, 1)))) if n > 1e-9 else float("nan")

for c in a.clips:
    stem = c if c.startswith(("coach_", "trainee_")) else f"coach_{c}_running_v001"
    d = json.loads(pathlib.Path(a.pose_dir, f"{stem}.json").read_text(encoding="utf-8"))
    fr = d if isinstance(d, list) else d["frames"]
    names = fr[0].get("joint_names") if isinstance(d, list) else d.get("joint_names")
    ix = {n: i for i, n in enumerate(names)}
    ph = json.loads(pathlib.Path(a.phases_dir, f"{stem}.phases.json").read_text(encoding="utf-8-sig"))
    body = ph.get("phases", ph)
    print(f"\n##### {stem}   front_leg_override={ph.get('front_leg_override')}")
    for k, v in body.items():
        key = str(k).strip().lower()
        if key not in ("vao_cho", "static", "sprint_start"): continue
        s, e = (v.get("start_frame", v.get("start")), v.get("end_frame", v.get("end"))) if isinstance(v, dict) else v
        by_idx = {int(f.get("frame_idx", i)): f for i, f in enumerate(fr)}
        picks = np.linspace(int(s), int(e), a.n).astype(int)
        print(f"-- {key}: frame {s}..{e}")
        print("   frame    kl     kr   conf_min(hip,knee,ankle)")
        for fi in picks:
            f = by_idx.get(int(fi))
            if f is None: print(f"   {fi:5d}  (khong co frame)"); continue
            P = lambda n: np.array(f["xy"][ix[n]], float)
            C = lambda n: float(f["conf"][ix[n]])
            kl = ang(P("left_hip"), P("left_knee"), P("left_ankle"))
            kr = ang(P("right_hip"), P("right_knee"), P("right_ankle"))
            cm = min(C(n) for n in ("left_hip","left_knee","left_ankle","right_hip","right_knee","right_ankle"))
            print(f"   {fi:5d} {kl:6.1f} {kr:6.1f}   {cm:.2f}")
