# -*- coding: utf-8 -*-
"""Ho tro xac nhan chan truoc: in so lieu + xuat anh co nhan L/R de nguoi xem quyet dinh.
Chay tu thu muc goc du an:  python tools\\front_leg_check.py HLV04 HLV06 ...
Cac ten co the la ma ngan (HLV04) hoac stem day du (coach_HLV04_running_v001)."""
import sys, json, argparse, pathlib
import numpy as np
import cv2

ap = argparse.ArgumentParser()
ap.add_argument("clips", nargs="*", help="HLV04 HLV06 ... (mac dinh: 8 clip bi loi)")
ap.add_argument("--pose-dir", default="data/pose_cache")
ap.add_argument("--phases-dir", default="data/phases")
ap.add_argument("--video-dir", default="data/raw_videos")
ap.add_argument("--out", default="output/front_leg_check")
ap.add_argument("--n-static", type=int, default=3, help="so anh pha static (rai deu theo thoi gian), mac dinh 3")
ap.add_argument("--min-ratio", type=float, default=1.15, help="_MIN_DIST_RATIO trong core/side_mapping.py")
a = ap.parse_args()

DEFAULT = ["HLV011", "HLV012", "HLV022", "HLV04", "HLV06", "HLV07", "HLV08", "HLV09"]
PHASES = ["vao_cho", "static", "sprint_start"]
out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)

def stem_of(c):
    return c if c.startswith(("coach_", "trainee_")) else f"coach_{c}_running_v001"

def load_poses(stem):
    d = json.loads(pathlib.Path(a.pose_dir, f"{stem}.json").read_text(encoding="utf-8"))
    fr = d if isinstance(d, list) else d["frames"]
    names = fr[0].get("joint_names") if isinstance(d, list) else d.get("joint_names")
    return fr, names

def load_ranges(stem):
    p = pathlib.Path(a.phases_dir, f"{stem}.phases.json")
    d = json.loads(p.read_text(encoding="utf-8-sig"))
    body = d.get("phases", d)
    r = {}
    for k, v in (body.items() if isinstance(body, dict) else []):
        if isinstance(v, dict):
            s, e = v.get("start_frame", v.get("start")), v.get("end_frame", v.get("end"))
        elif isinstance(v, (list, tuple)) and len(v) == 2:
            s, e = v
        else:
            continue
        if s is not None and e is not None:
            r[str(k).strip().lower()] = (int(s), int(e))
    return r, d.get("front_leg_override")

def kp(fr, names, n):
    i = names.index(n); x, y = fr["xy"][i]
    return np.array([x, y], float), float(fr["conf"][i])

def side_stats(frames, names):
    """Lap lai dung quy tac determine_front_leg: chan co mat ca GAN tam hong hon la chan truoc."""
    votes = {"left": 0, "right": 0}; ratios = []; usable = 0
    for fr in frames:
        try:
            lh, rh = kp(fr, names, "left_hip")[0], kp(fr, names, "right_hip")[0]
            la, ra = kp(fr, names, "left_ankle")[0], kp(fr, names, "right_ankle")[0]
        except Exception:
            continue
        if not np.all(np.isfinite([lh, rh, la, ra])): continue
        hc = (lh + rh) / 2; dl, dr = np.linalg.norm(la - hc), np.linalg.norm(ra - hc)
        if dl <= 0 or dr <= 0: continue
        usable += 1; ratios.append(dl / dr)
        if max(dl, dr) / min(dl, dr) >= a.min_ratio:
            votes["left" if dl < dr else "right"] += 1
    med = float(np.median(ratios)) if ratios else float("nan")
    return usable, votes, med

def find_video(stem):
    for ext in ("mp4", "MP4", "mov", "MOV"):
        hits = list(pathlib.Path(a.video_dir).rglob(f"{stem}.{ext}"))
        if hits: return hits[0]
    return None

LOW = [("left_hip", "left_knee"), ("left_knee", "left_ankle"), ("right_hip", "right_knee"), ("right_knee", "right_ankle"),
       ("left_shoulder", "left_hip"), ("right_shoulder", "right_hip"), ("left_shoulder", "right_shoulder"), ("left_hip", "right_hip")]

def draw(stem, fr, names, vid, tag):
    img = None
    if vid is not None:
        cap = cv2.VideoCapture(str(vid)); cap.set(cv2.CAP_PROP_POS_FRAMES, int(fr["frame_idx"]))
        ok, img = cap.read(); cap.release()
        if not ok: img = None
    pts = np.array(fr["xy"], float)
    if img is None:   # khong co video -> ve khung xuong tren nen trang
        lo, hi = np.nanmin(pts, 0), np.nanmax(pts, 0); span = max(hi - lo) + 1e-6
        W = 900; sc = 0.8 * W / span
        img = np.full((W, W, 3), 255, np.uint8)
        pts = (pts - lo) * sc + 0.1 * W
    BL, RD = (255, 0, 0), (0, 0, 255)
    col = lambda n: BL if n.startswith("left") else RD
    ok = lambda q: bool(np.all(np.isfinite(q)))
    for u, v in LOW:
        pu, pv = pts[names.index(u)], pts[names.index(v)]
        if not (ok(pu) and ok(pv)): continue
        cv2.line(img, tuple(int(c) for c in pu), tuple(int(c) for c in pv), col(u) if u.split("_")[0] == v.split("_")[0] else (0, 160, 0), 3)
    hc = (pts[names.index("left_hip")] + pts[names.index("right_hip")]) / 2
    if ok(hc): cv2.circle(img, (int(hc[0]), int(hc[1])), 7, (0, 0, 0), -1)
    for n in ("left_knee", "left_ankle", "right_knee", "right_ankle"):
        p = pts[names.index(n)]
        if not ok(p): continue
        lab = ("L" if n.startswith("left") else "R") + "-" + n.split("_")[1]
        cv2.circle(img, (int(p[0]), int(p[1])), 8, col(n), -1)
        cv2.putText(img, lab, (int(p[0]) + 10, int(p[1]) - 10), cv2.FONT_HERSHEY_SIMPLEX, 1.0, col(n), 3)
        if n.endswith("ankle") and ok(hc):
            cv2.putText(img, f"{np.linalg.norm(p - hc):.0f}px", (int(p[0]) + 10, int(p[1]) + 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, col(n), 2)
    cv2.putText(img, f"{stem} {tag} frame {fr['frame_idx']}  (L=xanh duong, R=do)", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    h, w = img.shape[:2]
    if max(h, w) > 1400:
        s = 1400 / max(h, w); img = cv2.resize(img, (int(w * s), int(h * s)))
    f = out / f"{stem}_{tag}_f{fr['frame_idx']}.png"
    cv2.imwrite(str(f), img); return f

for c in (a.clips or DEFAULT):
    stem = stem_of(c); print(f"\n=== {stem} ===")
    try:
        frames, names = load_poses(stem); rng, ov = load_ranges(stem)
    except Exception as e:
        print(f"  [LOI] {type(e).__name__}: {e}"); continue
    vid = find_video(stem)
    print(f"  video: {vid if vid else 'KHONG TIM THAY (se ve khung xuong tren nen trang)'} | override hien tai: {ov}")
    print(f"  {'pha':13s}{'frame':>12s}{'dung duoc':>10s}{'phieu L':>8s}{'phieu R':>8s}{'trung vi dL/dR':>16s}")
    for ph in PHASES:
        if ph not in rng: print(f"  {ph:13s} (khong co trong phases.json)"); continue
        s, e = rng[ph]; sub = [f for f in frames if s <= int(f["frame_idx"]) <= e]
        u, v, m = side_stats(sub, names)
        print(f"  {ph:13s}{f'{s}-{e}':>12s}{u:>10d}{v['left']:>8d}{v['right']:>8d}{m:>16.3f}")
    nst = max(1, a.n_static)
    for ph, fracs in (("static", tuple((i + 0.5) / nst for i in range(nst))), ("vao_cho", (0.5,))):
        if ph not in rng: continue
        s, e = rng[ph]; sub = [f for f in frames if s <= int(f["frame_idx"]) <= e]
        for q in fracs:
            if sub: print("  anh:", draw(stem, sub[min(len(sub) - 1, int(q * len(sub)))], names, vid, ph))
print("\nXong. Mo thu muc:", out.resolve())
