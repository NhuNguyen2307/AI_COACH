# -*- coding: utf-8 -*-
"""STATIC_LAST_THIRD_V1 — [POST HOC] tính lại khoảng chuẩn pha static theo 1/3 CUỐI đoạn.
KHÔNG sửa YAML, KHÔNG sửa pipeline. Ghi ra thư mục MỚI (mặc định output/static_last_third).
Mục đích: kiểm tra việc gộp Vào chỗ + Sẵn sàng trong cửa sổ static có làm cận gối bị rộng/lệch.

Cách làm (xấp xỉ cách V3.0, KHÔNG phải bản sao pipeline): mỗi clip HLV độ phân giải thường
(thân < 110 px bị loại) đóng 1 điểm = trung vị trong cửa sổ; P10-P90 trên các clip; làm tròn ra
ngoài về bội số 5° (0.05 với tỉ lệ); n < 8 thì bỏ. Chạy CẢ HAI cửa sổ để kiểm tra bản sao:
cột 'cả đoạn' phải gần số V3.0 (gối trước 106-133, gối sau 103-128, hông-vai 0.15-0.42).
Nếu lệch nhiều thì bản sao này chưa đáng tin, đừng dùng số 1/3 cuối.

Chạy từ thư mục gốc:  python tools\\recalibrate_static_last_third.py"""
import json, argparse, pathlib
import numpy as np
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--pose-dir", default="data/pose_cache")
ap.add_argument("--phases-dir", default="data/phases")
ap.add_argument("--out", default="output/static_last_third")
ap.add_argument("--min-conf", type=float, default=0.3)
ap.add_argument("--lowres-px", type=float, default=110.0)
a = ap.parse_args()

def ang(p, q, r):
    v1, v2 = p - q, r - q
    n = np.linalg.norm(v1) * np.linalg.norm(v2)
    return float(np.degrees(np.arccos(np.clip(np.dot(v1, v2) / n, -1, 1)))) if n > 1e-9 else np.nan

NEED = ["left_shoulder","right_shoulder","left_elbow","right_elbow","left_wrist","right_wrist",
        "left_hip","right_hip","left_knee","right_knee","left_ankle","right_ankle"]

def frames_of(stem):
    d = json.loads(pathlib.Path(a.pose_dir, f"{stem}.json").read_text(encoding="utf-8"))
    fr = d if isinstance(d, list) else d["frames"]
    names = fr[0].get("joint_names") if isinstance(d, list) else d.get("joint_names")
    ph = json.loads(pathlib.Path(a.phases_dir, f"{stem}.phases.json").read_text(encoding="utf-8-sig"))
    body = ph.get("phases", ph); rng = None
    for k, v in body.items():
        if str(k).strip().lower() == "static":
            s, e = (v.get("start_frame", v.get("start")), v.get("end_frame", v.get("end"))) if isinstance(v, dict) else v
            rng = (int(s), int(e))
    ix = {n: i for i, n in enumerate(names)}
    rows = []
    for pos, f in enumerate(fr):
        try:
            if min(float(f["conf"][ix[n]]) for n in NEED) < a.min_conf: continue
            P = lambda n: np.array(f["xy"][ix[n]], float)
            ls, rs, lh, rh = P("left_shoulder"), P("right_shoulder"), P("left_hip"), P("right_hip")
            ms, mh = (ls + rs) / 2, (lh + rh) / 2; bs = float(np.linalg.norm(ms - mh))
            rows.append(dict(idx=int(f.get("frame_idx", pos)),
                kl=ang(lh, P("left_knee"), P("left_ankle")), kr=ang(rh, P("right_knee"), P("right_ankle")),
                el=ang(ls, P("left_elbow"), P("left_wrist")), er=ang(rs, P("right_elbow"), P("right_wrist")),
                hs=(ms[1] - mh[1]) / bs if bs > 1e-6 else np.nan, bs=bs,
                dl=float(np.linalg.norm(P("left_ankle") - mh)), dr=float(np.linalg.norm(P("right_ankle") - mh))))
        except Exception:
            continue
    return pd.DataFrame(rows), rng, ph.get("front_leg_override")

def summarize(w):
    front = None
    kl, kr = w.kl.median(), w.kr.median()
    return kl, kr

recs = []
for p in sorted(pathlib.Path(a.pose_dir).glob("coach_*.json")):
    stem = p.stem
    try:
        df, rng, ovr = frames_of(stem)
        if rng is None: print("BO QUA", stem, "khong co pha static"); continue
        w = df[(df.idx >= rng[0]) & (df.idx <= rng[1])]
        if len(w) < 6: print("BO QUA", stem, "it frame"); continue
        front = ovr if ovr in ("left", "right") else ("left" if w.dl.median() <= w.dr.median() else "right")
        rec = dict(clip=stem.replace("coach_", "").replace("_running_v001", ""), front=front,
                   label_src="override" if ovr in ("left", "right") else "heuristic",
                   body_scale=w.bs.median(), lowres=int(w.bs.median() < a.lowres_px))
        for tag, ww in (("all", w), ("last", w.iloc[int(len(w) * 2 / 3):])):
            kf, kb = (ww.kl.median(), ww.kr.median()) if front == "left" else (ww.kr.median(), ww.kl.median())
            rec.update({f"knee_front_{tag}": kf, f"knee_back_{tag}": kb, f"elbow_left_{tag}": ww.el.median(),
                        f"elbow_right_{tag}": ww.er.median(), f"hip_above_shoulder_{tag}": ww.hs.median()})
        recs.append(rec)
    except Exception as ex:
        print("LOI", stem, ex)

R = pd.DataFrame(recs)
out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
R.to_csv(out / "per_clip.csv", index=False, encoding="utf-8")

V3 = {"knee_front": "106-133", "knee_back": "103-128", "hip_above_shoulder": "0.15-0.42", "elbow_left": "155-179", "elbow_right": "156-178"}
N = R[R.lowres == 0]
lines = [f"[POST HOC] Tinh lai khoang chuan static theo 1/3 cuoi. HLV do phan giai thuong: n={len(N)} (tong HLV {len(R)})",
         "YAML V3.0 KHONG bi sua (MD5 F943C337283286347EA0A81C6D8BDD56).", "",
         f"{'chi so':20s} {'V3.0 P10-P90':>14s} | {'ca doan P10/50/90':>20s} -> lam tron | {'1/3 cuoi P10/50/90':>20s} -> lam tron"]
for f in ["knee_front", "knee_back", "hip_above_shoulder", "elbow_left", "elbow_right"]:
    step = 0.05 if f == "hip_above_shoulder" else 5.0
    cells = []
    for tag in ("all", "last"):
        v = N[f"{f}_{tag}"].dropna()
        if len(v) < 8: cells.append("n<8"); continue
        p10, p50, p90 = np.percentile(v, [10, 50, 90])
        lo, hi = np.floor(p10 / step) * step, np.ceil(p90 / step) * step
        fmt = "%.2f/%.2f/%.2f" if step < 1 else "%.0f/%.0f/%.0f"
        cells.append((fmt % (p10, p50, p90)) + " -> [%g, %g]" % (lo, hi))
    lines.append(f"{f:20s} {V3[f]:>14s} | {cells[0]:>34s} | {cells[1]:>34s}")
lines += ["", "Kiem tra ban sao: cot 'ca doan' phai gan so V3.0. Neu lech > ~10 do thi KHONG dung cot 1/3 cuoi.",
          "Day la thay doi chon SAU khi xem du lieu (post hoc); khong dung de noi 'da kiem chung'."]
txt = "\n".join(lines); print(txt)
(out / "report.txt").write_text(txt, encoding="utf-8")
print("\nDa ghi", out)
