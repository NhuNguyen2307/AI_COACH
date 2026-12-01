# -*- coding: utf-8 -*-
"""Kiem tra nhan chan truoc: (1) huong chay doc lap tu VAI/CO TAY so voi HONG (khong dung dich chuyen hong),
(2) mot anh tong hop (contact sheet) 8 clip de nhin 1 lan. Chi DOC, khong ghi phases.json."""
import json, pathlib, numpy as np, cv2
POSE = pathlib.Path("data/pose_cache"); PH = pathlib.Path("data/phases")
IMG = pathlib.Path("output/front_leg_check"); OUT = pathlib.Path("output/label_verify"); OUT.mkdir(parents=True, exist_ok=True)
MINC, MARGIN, FRAC, MINN = 0.45, 0.10, 0.80, 10
CLIPS = ["HLV011", "HLV012", "HLV022", "HLV04", "HLV05", "HLV06", "HLV08", "HLV09"]
REF = {"HLV013": "right", "HLV014": "right", "HLV015": "left", "HLV017": "left", "HLV018": "right", "HLV019": "right",
       "HLV01": "right", "HLV020": "right", "HLV023": "right", "HLV02": "left", "HLV03": "left", "HLV10": "left"}
stem = lambda c: f"coach_{c}_running_v001"

def phases(st):
    d = json.loads(PH.joinpath(f"{st}.phases.json").read_text(encoding="utf-8-sig")); body = d.get("phases", d); r = {}
    for k, v in body.items():
        if isinstance(v, dict): s, e = v.get("start_frame", v.get("start")), v.get("end_frame", v.get("end"))
        elif isinstance(v, (list, tuple)) and len(v) == 2: s, e = v
        else: continue
        if s is not None and e is not None: r[str(k).strip().lower()] = (int(s), int(e))
    return r, d.get("front_leg_override")

def G(p):
    jn = p["joint_names"]; xy = np.array(p["xy"], float); cf = np.array(p["conf"], float)
    return lambda n: (xy[jn.index(n)], cf[jn.index(n)])

def mx(g, a, b):
    (pa, ca), (pb, cb) = g(a), g(b)
    return (pa[0] + pb[0]) / 2 if min(ca, cb) >= MINC else np.nan

def vote(S, d):
    L = R = 0
    for p in S:
        g = G(p); v = [g(n) for n in ("left_ankle", "right_ankle", "left_shoulder", "right_shoulder", "left_hip", "right_hip")]
        if min(c for _, c in v) < MINC: continue
        (la, _), (ra, _), (ls, _), (rs, _), (lh, _), (rh, _) = v
        t = np.linalg.norm((ls + rs) / 2 - (lh + rh) / 2)
        if t < 15: continue
        m = d * (la[0] - ra[0]) / t
        if m >= MARGIN: L += 1
        elif m <= -MARGIN: R += 1
    n = L + R
    if n < MINN: return "UNSURE", L, R
    return ("left" if L / n >= FRAC else "right" if R / n >= FRAC else "UNSURE"), L, R

def analyze(c):
    st = stem(c); fr = json.loads(POSE.joinpath(f"{st}.json").read_text(encoding="utf-8")); fr = fr if isinstance(fr, list) else fr["frames"]
    r, ov = phases(st); S = [p for p in fr if r["static"][0] <= int(p["frame_idx"]) <= r["static"][1]]
    ds, dw = [], []
    for p in S:
        g = G(p); h = mx(g, "left_hip", "right_hip")
        ds.append(mx(g, "left_shoulder", "right_shoulder") - h)
        try: dw.append(mx(g, "left_wrist", "right_wrist") - h)
        except ValueError: pass
    sg = lambda a: (1.0 if np.nanmean(a) > 0 else -1.0) if len(a) and np.isfinite(np.nanmean(a)) else np.nan
    d_sh, d_wr = sg(ds), sg(dw)
    lab_sh = vote(S, d_sh)[0] if np.isfinite(d_sh) else "NA"
    lab_wr = vote(S, d_wr)[0] if np.isfinite(d_wr) else "NA"
    return ov, d_sh, d_wr, lab_sh, lab_wr

def table(title, names, expect):
    print(f"\n=== {title} ===\n{'clip':8s}{'nhan_dang_dung':>15s}{'huong_vai':>10s}{'huong_tay':>10s}{'nhan_vai':>10s}{'nhan_tay':>10s}  ket_luan")
    ok = tot = 0
    for c in names:
        try: ov, a, b, ls, lw = analyze(c)
        except Exception as e: print(f"{c:8s} LOI {type(e).__name__}: {e}"); continue
        ref = expect.get(c, ov); votes = [x for x in (ls, lw) if x in ("left", "right")]
        agree = bool(votes) and all(x == ref for x in votes); tot += 1; ok += agree
        print(f"{c:8s}{str(ref):>15s}{a:>10.0f}{b:>10.0f}{ls:>10s}{lw:>10s}  {'KHOP' if agree else 'KHAC/UNSURE -> xem anh'}")
    print(f"=> {ok}/{tot} khop")

table("KIEM DINH quy tac vai/tay tren 12 clip tham chieu (nhan cu hinh hoc)", list(REF), REF)
table("8 CLIP HIEU CHUAN dung nhan override (so voi quy tac vai/tay)", CLIPS, {})

def fit(img, W=720, H=420):
    h, w = img.shape[:2]; s = min(W / w, H / h); im = cv2.resize(img, (int(w * s), int(h * s)))
    cv = np.full((H, W, 3), 128, np.uint8); y, x = (H - im.shape[0]) // 2, (W - im.shape[1]) // 2
    cv[y:y + im.shape[0], x:x + im.shape[1]] = im; return cv

panels = []
for c in CLIPS:
    try: ov = phases(stem(c))[1]
    except Exception: ov = "?"
    fs = sorted(IMG.glob(f"{stem(c)}_static_f*.png"), key=lambda f: int(f.stem.rsplit("_f", 1)[1]))
    img = cv2.imread(str(fs[len(fs) // 2])) if fs else None
    body = fit(img) if img is not None else np.full((420, 720, 3), 128, np.uint8)
    bar = np.zeros((40, 720, 3), np.uint8)
    col = (255, 160, 0) if ov == "left" else (80, 80, 255)
    cv2.putText(bar, f"{c}: override={ov} -> chan {'XANH' if ov == 'left' else 'DO'} phai o PHIA TRUOC", (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, col, 2)
    panels.append(np.vstack([bar, body]))
if len(panels) % 2: panels.append(np.zeros_like(panels[0]))
sheet = np.vstack([np.hstack(panels[i:i + 2]) for i in range(0, len(panels), 2)])
cv2.imwrite(str(OUT / "contact_sheet.png"), sheet); print("\nAnh tong hop:", (OUT / "contact_sheet.png").resolve())
