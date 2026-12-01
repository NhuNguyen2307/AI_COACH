# -*- coding: utf-8 -*-
"""KNEE_CSV_V1 — tạo knee_by_clip.csv trực tiếp từ pose_cache + phases (không dùng pipeline).
Chạy từ thư mục gốc dự án:  python tools\\make_knee_csv.py
Mỗi clip: trung vị góc gối TRONG (hông-gối-mắt cá) của 2 chân trong pha static,
cho (a) cả đoạn, (b) 1/3 CUỐI đoạn (gần lúc bật nhất = tư thế Sẵn sàng).
knee_front/back theo front_leg_override trong phases.json, nếu không có thì theo quy tắc
mắt cá gần tâm hông (trung vị toàn đoạn). lowres = trung vị body_scale < 110 px."""
import sys, json, argparse, pathlib
import numpy as np
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--pose-dir", default="data/pose_cache")
ap.add_argument("--phases-dir", default="data/phases")
ap.add_argument("--out", default="output/knee_check/knee_by_clip.csv")
ap.add_argument("--phase", default="static")
ap.add_argument("--min-conf", type=float, default=0.3)
a = ap.parse_args()


def angle(p, q, r):
    v1, v2 = p - q, r - q
    n = np.linalg.norm(v1) * np.linalg.norm(v2)
    if n < 1e-9:
        return np.nan
    return float(np.degrees(np.arccos(np.clip(np.dot(v1, v2) / n, -1, 1))))


def load(stem):
    d = json.loads(pathlib.Path(a.pose_dir, f"{stem}.json").read_text(encoding="utf-8"))
    fr = d if isinstance(d, list) else d["frames"]
    names = fr[0].get("joint_names") if isinstance(d, list) else d.get("joint_names")
    p = json.loads(pathlib.Path(a.phases_dir, f"{stem}.phases.json").read_text(encoding="utf-8-sig"))
    body = p.get("phases", p)
    rng = None
    for k, v in body.items():
        if str(k).strip().lower() == a.phase and isinstance(v, (dict, list, tuple)):
            s, e = (v.get("start_frame", v.get("start")), v.get("end_frame", v.get("end"))) if isinstance(v, dict) else v
            rng = (int(s), int(e))
    return fr, names, rng, p.get("front_leg_override")


def per_frame(fr, names):
    ix = {n: i for i, n in enumerate(names)}
    xy = lambda f, n: np.array(f["xy"][ix[n]], float)
    cf = lambda f, n: float(f["conf"][ix[n]])
    rows = []
    for pos, f in enumerate(fr):
        try:
            need = ["left_hip", "left_knee", "left_ankle", "right_hip", "right_knee", "right_ankle",
                    "left_shoulder", "right_shoulder"]
            if min(cf(f, n) for n in need) < a.min_conf:
                continue
            lh, rh = xy(f, "left_hip"), xy(f, "right_hip")
            ls, rs = xy(f, "left_shoulder"), xy(f, "right_shoulder")
            hc = (lh + rh) / 2
            rows.append(dict(
                idx=int(f.get("frame_idx", pos)),
                kl=angle(lh, xy(f, "left_knee"), xy(f, "left_ankle")),
                kr=angle(rh, xy(f, "right_knee"), xy(f, "right_ankle")),
                dl=float(np.linalg.norm(xy(f, "left_ankle") - hc)),
                dr=float(np.linalg.norm(xy(f, "right_ankle") - hc)),
                bs=float(np.linalg.norm((ls + rs) / 2 - hc))))
        except Exception:
            continue
    return pd.DataFrame(rows)


out = []
for p in sorted(pathlib.Path(a.pose_dir).glob("*.json")):
    stem = p.stem
    try:
        fr, names, rng, ovr = load(stem)
        if rng is None:
            print("BO QUA", stem, "- khong co pha", a.phase); continue
        df = per_frame(fr, names)
        w = df[(df.idx >= rng[0]) & (df.idx <= rng[1])]
        if len(w) < 6:
            print("BO QUA", stem, "- it hon 6 frame hop le"); continue
        last = w.iloc[int(len(w) * 2 / 3):]
        front = ovr if ovr in ("left", "right") else ("left" if np.median(w.dl) <= np.median(w.dr) else "right")
        kl, kr = w.kl.median(), w.kr.median()
        out.append(dict(
            clip=stem.replace("coach_", "").replace("_running_v001", ""),
            knee_left=kl, knee_right=kr,
            knee_front=kl if front == "left" else kr, knee_back=kr if front == "left" else kl,
            knee_left_last=last.kl.median(), knee_right_last=last.kr.median(),
            front_side=front, label_src="override" if ovr in ("left", "right") else "heuristic",
            n_frames=len(w), body_scale_med=w.bs.median(), lowres=int(w.bs.median() < 110)))
    except Exception as ex:
        print("LOI", stem, ex)

res = pd.DataFrame(out)
pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
res.to_csv(a.out, index=False, encoding="utf-8")
print(res.round(1).to_string(index=False))
print("\nDa ghi", a.out, "-", len(res), "clip")
