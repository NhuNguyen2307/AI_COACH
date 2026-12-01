# -*- coding: utf-8 -*-
"""So sanh be rong vai THAT (px) voi gia tri pipeline cu (ratio*body_scale) tren pose cache."""
import json, sys, pathlib, numpy as np
CACHE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "data/pose_cache")
THR, MINC, MIN_B = 50.0, 0.45, 15.0
BODY_THR = float(sys.argv[2]) if len(sys.argv) > 2 else 110.0   # tieu chi moi: trung vi do dai than (px)   # MINC = MIN_JOINT_CONF, MIN_B = MIN_BODY_SCALE_PX (normalizer.py)
rows = []
for f in sorted(CACHE.glob("*.json")):
    if f.name == "video_meta.json" or not (f.stem.startswith("coach_") or f.stem.startswith("trainee_")):
        continue
    try:
        fr = json.loads(f.read_text(encoding="utf-8"))
        sw_t, sw_o, bs = [], [], []
        for p in fr:
            jn = p["joint_names"]; xy = np.array(p["xy"], float); cf = np.array(p["conf"], float)
            g = lambda n: (xy[jn.index(n)], cf[jn.index(n)])
            (ls, cl), (rs, cr), (lh, ch), (rh, ck) = g("left_shoulder"), g("right_shoulder"), g("left_hip"), g("right_hip")
            if min(cl, cr) < MINC: continue
            B = np.linalg.norm((ls + rs) / 2 - (lh + rh) / 2)
            if not np.isfinite(B) or B < MIN_B: continue   # frame khong hop le trong pipeline
            sw = np.linalg.norm(ls - rs); hw = np.linalg.norm(lh - rh)
            # Pipeline KHONG loc conf cho be rong hong (chi can huu han) -> dung hw truc tiep
            sh = max(sw, hw, 0.5 * B)
            sw_t.append(sw); sw_o.append(sw / sh * B); bs.append(B)
        t, o, b = (float(np.median(x)) if x else float("nan") for x in (sw_t, sw_o, bs))
        rows.append((f.stem, t, o, b))
    except Exception as e:
        rows.append((f.stem, float("nan"), float("nan"), float("nan")))
print(f"{'clip':38s} {'vai_that_px':>11s} {'cu(ratio*bs)':>12s} {'than_px':>8s} {'co_cu':>6s} {'co_vai':>6s} {'co_than':>7s}")
nc = nm = nb = 0
for s, t, o, b in rows:
    c, m, k = o < THR, t < THR, b < BODY_THR; nc += c; nm += m; nb += k
    print(f"{s:38s} {t:11.1f} {o:12.1f} {b:8.1f} {'LOW' if c else '-':>6s} {'LOW' if m else '-':>6s} {'LOW' if k else '-':>7s}")
print("\nGan low-res theo cong thuc CU :", ", ".join(s for s, t, o, b in rows if o < THR) or "-")
print("Gan low-res theo vai THAT     :", ", ".join(s for s, t, o, b in rows if t < THR) or "-")
print(f"Gan low-res theo THAN < {BODY_THR:.0f}px :", ", ".join(s for s, t, o, b in rows if b < BODY_THR) or "-")
print(f"\nTong clip: {len(rows)} | cu gan low-res: {nc} | vai that < {THR:.0f}px: {nm} | than < {BODY_THR:.0f}px: {nb}")
