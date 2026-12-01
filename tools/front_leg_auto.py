# -*- coding: utf-8 -*-
"""Xac dinh chan truoc bang huong chay: chan truoc = mat ca nam xa hon theo huong chay (pha static)."""
import json, pathlib, numpy as np
POSE = pathlib.Path("data/pose_cache"); PH = pathlib.Path("data/phases")
MINC, MARGIN, FRAC, MINN = 0.45, 0.10, 0.80, 10
# Nhan pipeline cu, ro rang va nhat quan giua cac pha (doc tu log nested_v3)
REF = {"HLV013":"right","HLV014":"right","HLV015":"left","HLV017":"left","HLV018":"right","HLV019":"right",
       "HLV01":"right","HLV020":"right","HLV023":"right","HLV02":"left","HLV03":"left","HLV10":"left"}
TARGET = ["HLV011","HLV012","HLV022","HLV04","HLV06","HLV07","HLV08","HLV09","HLV016","HLV021","HLV05"]

def stem(c): return f"coach_{c}_running_v001"
def ranges(st):
    d = json.loads(PH.joinpath(f"{st}.phases.json").read_text(encoding="utf-8-sig"))
    body = d.get("phases", d); r = {}
    for k, v in body.items():
        if isinstance(v, dict): s, e = v.get("start_frame", v.get("start")), v.get("end_frame", v.get("end"))
        elif isinstance(v, (list, tuple)) and len(v) == 2: s, e = v
        else: continue
        if s is not None and e is not None: r[str(k).strip().lower()] = (int(s), int(e))
    return r
def pts(p):
    jn = p["joint_names"]; xy = np.array(p["xy"], float); cf = np.array(p["conf"], float)
    return lambda n: (xy[jn.index(n)], cf[jn.index(n)])
def hipx(fr):
    out = []
    for p in fr:
        g = pts(p); (a, ca), (b, cb) = g("left_hip"), g("right_hip")
        if min(ca, cb) >= MINC: out.append((a[0] + b[0]) / 2)
    return np.mean(out) if out else np.nan

def analyze(c):
    st = stem(c); fr = json.loads(POSE.joinpath(f"{st}.json").read_text(encoding="utf-8"))
    fr = fr if isinstance(fr, list) else fr["frames"]; r = ranges(st)
    sub = lambda k: [p for p in fr if r[k][0] <= int(p["frame_idx"]) <= r[k][1]] if k in r else []
    S, G = sub("static"), sub("sprint_start")
    if not S or not G: return None
    k = max(1, len(G) // 3); disp = hipx(G[-k:]) - hipx(S)
    if not np.isfinite(disp) or disp == 0: return None
    d = 1.0 if disp > 0 else -1.0
    L = R = 0; margins = []
    for p in S:
        g = pts(p); (la, c1), (ra, c2), (ls, c3), (rs, c4), (lh, c5), (rh, c6) = g("left_ankle"), g("right_ankle"), g("left_shoulder"), g("right_shoulder"), g("left_hip"), g("right_hip")
        if min(c1, c2, c3, c4, c5, c6) < MINC: continue
        torso = np.linalg.norm((ls + rs) / 2 - (lh + rh) / 2)
        if torso < 15: continue
        m = d * (la[0] - ra[0]) / torso; margins.append(m)
        if m >= MARGIN: L += 1
        elif m <= -MARGIN: R += 1
    n = L + R
    if n < MINN: return dict(c=c, dir=d, L=L, R=R, n=n, med=np.nan, lab="UNSURE", shift=abs(disp))
    lab = "left" if L / n >= FRAC else "right" if R / n >= FRAC else "UNSURE"
    return dict(c=c, dir=d, L=L, R=R, n=n, med=float(np.median(margins)), lab=lab, shift=abs(disp))

def show(title, names):
    print(f"\n=== {title} ===\n{'clip':8s}{'huong':>6s}{'L':>5s}{'R':>5s}{'dich_hong_px':>13s}{'trung_vi_margin':>16s}  {'nhan_moi':9s}")
    res = {}
    for c in names:
        try: a = analyze(c)
        except Exception as e: print(f"{c:8s} LOI {type(e).__name__}: {e}"); continue
        if a is None: print(f"{c:8s} khong tinh duoc"); continue
        res[c] = a; print(f"{c:8s}{a['dir']:>6.0f}{a['L']:>5d}{a['R']:>5d}{a['shift']:>13.1f}{a['med']:>16.3f}  {a['lab']:9s}")
    return res

ref = show("KIEM DINH tren clip pipeline cu da chac chan", list(REF))
dec = [(c, a) for c, a in ref.items() if a["lab"] != "UNSURE"]
ok = sum(a["lab"] == REF[c] for c, a in dec)
print(f"\nKHOP: {ok}/{len(dec)} clip co nhan (tren tong {len(REF)}; {len(REF)-len(dec)} clip UNSURE)")
tg = show("11 CLIP CAN QUYET DINH", TARGET)
print("\nDe xuat (chi clip co nhan, CHUA ghi vao phases.json):")
print(" ".join(f"{c}={a['lab']}" for c, a in tg.items() if a["lab"] != "UNSURE") or "(khong co)")
print("Can xem anh:", ", ".join(c for c in TARGET if c not in tg or tg[c]["lab"] == "UNSURE") or "(khong co)")
