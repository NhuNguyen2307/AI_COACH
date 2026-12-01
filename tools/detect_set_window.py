# -*- coding: utf-8 -*-
"""SET_WINDOW_V1 — [POST HOC] tự tìm cửa sổ "Sẵn sàng" thật sự trong khoảng vao_cho..static.
KHÔNG sửa YAML, KHÔNG sửa file pha. Ghi ra thư mục mới (mặc định output/set_window).

Điều kiện một frame thuộc Sẵn sàng (cả hai phải đúng, sau khi làm mịn trung vị 5 frame):
  (1) hông cao hơn vai : hs = (shoulder_y - hip_y) / body_scale  > --hs-thr   (mặc định 0.05)
  (2) gối sau rời đất  : (ankle_y - knee_y) / body_scale của chân SAU > --rear-thr (mặc định 0.10)
      (gối chạm đất thì cổ chân nằm CAO hơn gối; Sẵn sàng thì gối cao hơn cổ chân)
Chọn đoạn liên tục dài nhất (cho phép hở <= --max-gap frame), tối thiểu --min-len frame.
Chân sau = chân còn lại của nhãn chân trước (override nếu có, không thì quy tắc mắt cá gần hông).

KIỂM TRA CHẤP NHẬN (đặt trước, đối chiếu với ảnh bạn đã gửi):
  HLV03: bắt đầu trong [1024, 1136]   HLV04: [806, 839]   HLV06: [416, 459]
Nếu một trong ba lệch ngoài khoảng -> đừng dùng kết quả, gửi lại để chỉnh ngưỡng.

Chạy từ thư mục gốc:  python tools\\detect_set_window.py"""
import json, argparse, pathlib
import numpy as np
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--pose-dir", default="data/pose_cache")
ap.add_argument("--phases-dir", default="data/phases")
ap.add_argument("--out", default="output/set_window")
ap.add_argument("--min-conf", type=float, default=0.3)
ap.add_argument("--lowres-px", type=float, default=110.0)
ap.add_argument("--hs-thr", type=float, default=0.05)
ap.add_argument("--rear-thr", type=float, default=0.10)
ap.add_argument("--min-len", type=int, default=8)
ap.add_argument("--max-gap", type=int, default=3)
a = ap.parse_args()

NEED = ["left_shoulder","right_shoulder","left_elbow","right_elbow","left_wrist","right_wrist",
        "left_hip","right_hip","left_knee","right_knee","left_ankle","right_ankle"]

def ang(p, q, r):
    v1, v2 = p - q, r - q
    n = np.linalg.norm(v1) * np.linalg.norm(v2)
    return float(np.degrees(np.arccos(np.clip(np.dot(v1, v2) / n, -1, 1)))) if n > 1e-9 else np.nan

def load(stem):
    d = json.loads(pathlib.Path(a.pose_dir, f"{stem}.json").read_text(encoding="utf-8"))
    fr = d if isinstance(d, list) else d["frames"]
    names = fr[0].get("joint_names") if isinstance(d, list) else d.get("joint_names")
    ph = json.loads(pathlib.Path(a.phases_dir, f"{stem}.phases.json").read_text(encoding="utf-8-sig"))
    body = ph.get("phases", ph); R = {}
    for k, v in body.items():
        if isinstance(v, (dict, list, tuple)):
            s, e = (v.get("start_frame", v.get("start")), v.get("end_frame", v.get("end"))) if isinstance(v, dict) else v
            if s is not None and e is not None: R[str(k).strip().lower()] = (int(s), int(e))
    ix = {n: i for i, n in enumerate(names)}; rows = []
    for pos, f in enumerate(fr):
        try:
            if min(float(f["conf"][ix[n]]) for n in NEED) < a.min_conf: continue
            P = lambda n: np.array(f["xy"][ix[n]], float)
            ls, rs, lh, rh = P("left_shoulder"), P("right_shoulder"), P("left_hip"), P("right_hip")
            ms, mh = (ls + rs) / 2, (lh + rh) / 2; bs = float(np.linalg.norm(ms - mh))
            if bs < 1e-6: continue
            rows.append(dict(idx=int(f.get("frame_idx", pos)), bs=bs, hs=(ms[1] - mh[1]) / bs,
                kl=ang(lh, P("left_knee"), P("left_ankle")), kr=ang(rh, P("right_knee"), P("right_ankle")),
                el=ang(ls, P("left_elbow"), P("left_wrist")), er=ang(rs, P("right_elbow"), P("right_wrist")),
                lift_l=(P("left_ankle")[1] - P("left_knee")[1]) / bs, lift_r=(P("right_ankle")[1] - P("right_knee")[1]) / bs,
                dl=float(np.linalg.norm(P("left_ankle") - mh)), dr=float(np.linalg.norm(P("right_ankle") - mh))))
        except Exception:
            continue
    return pd.DataFrame(rows), R, ph.get("front_leg_override")

def close_gaps(mask, max_gap):
    m = mask.copy(); n = len(m); i = 0
    while i < n:
        if not m[i]:
            j = i
            while j < n and not m[j]: j += 1
            if 0 < i and j < n and (j - i) <= max_gap: m[i:j] = True
            i = j
        else: i += 1
    return m

def longest_run(mask):
    best, cur_s = (0, -1, -1), None
    for i, v in enumerate(list(mask) + [False]):
        if v and cur_s is None: cur_s = i
        if (not v) and cur_s is not None:
            if i - cur_s > best[0]: best = (i - cur_s, cur_s, i - 1)
            cur_s = None
    return best

recs = []
for p in sorted(pathlib.Path(a.pose_dir).glob("coach_*.json")):
    stem = p.stem; clip = stem.replace("coach_", "").replace("_running_v001", "")
    try:
        df, R, ovr = load(stem)
        if "static" not in R: print("BO QUA", clip, "khong co pha static"); continue
        s0 = R["vao_cho"][0] if "vao_cho" in R else R["static"][0]; s1 = R["static"][1]
        span = df[(df.idx >= s0) & (df.idx <= s1)].set_index("idx")
        if len(span) < a.min_len: print("BO QUA", clip, "it frame"); continue
        front = ovr if ovr in ("left", "right") else ("left" if span.dl.median() <= span.dr.median() else "right")
        full = span.reindex(range(s0, s1 + 1))
        sm = full[["hs", "lift_l", "lift_r"]].rolling(5, center=True, min_periods=1).median()
        lift = sm["lift_r"] if front == "left" else sm["lift_l"]       # chân SAU
        mask = ((sm["hs"] > a.hs_thr) & (lift > a.rear_thr)).fillna(False).to_numpy()
        mask = close_gaps(mask, a.max_gap)
        n, i0, i1 = longest_run(mask)
        rec = dict(clip=clip, front=front, label_src="override" if ovr in ("left","right") else "heuristic",
                   static_start=R["static"][0], static_end=s1, body_scale=span.bs.median(),
                   lowres=int(span.bs.median() < a.lowres_px))
        if n < a.min_len:
            rec.update(status="KHONG_TIM_THAY", set_start=np.nan, set_end=np.nan, n_frames=0)
        else:
            f0, f1 = s0 + i0, s0 + i1
            w = span[(span.index >= f0) & (span.index <= f1)]
            kf, kb = (w.kl.median(), w.kr.median()) if front == "left" else (w.kr.median(), w.kl.median())
            rec.update(status="OK", set_start=f0, set_end=f1, n_frames=len(w), touches_static_end=int(f1 >= s1 - 3),
                       moved_from_static_start=f0 - R["static"][0], knee_front=kf, knee_back=kb,
                       elbow_left=w.el.median(), elbow_right=w.er.median(), hip_above_shoulder=w.hs.median())
        recs.append(rec)
    except Exception as ex:
        print("LOI", clip, ex)

T = pd.DataFrame(recs)
out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
T.to_csv(out / "per_clip.csv", index=False, encoding="utf-8")
cols = ["clip","status","static_start","set_start","set_end","n_frames","knee_front","knee_back","hip_above_shoulder","lowres"]
L = ["[POST HOC] Cua so San sang tu dong. YAML V3.0 KHONG bi sua (MD5 F943C337283286347EA0A81C6D8BDD56).", "",
     T[[c for c in cols if c in T.columns]].round(2).to_string(index=False), "", "KIEM TRA CHAP NHAN (dat truoc):"]
acc = {"HLV03": (1024, 1136), "HLV04": (806, 839), "HLV06": (416, 459)}
allok = True
for k, (lo, hi) in acc.items():
    r = T[T["clip"] == k]
    if r.empty or r.iloc[0].status != "OK": L.append(f"  {k}: KHONG co ket qua -> TRUOT"); allok = False; continue
    st = int(r.iloc[0].set_start); ok = lo <= st <= hi; allok &= ok
    L.append(f"  {k}: set_start={st}, khoang cho phep [{lo},{hi}] -> {'DAT' if ok else 'TRUOT'}")
L.append("  => " + ("CA BA DAT, co the xem bang chuan ben duoi." if allok else "CO MUC TRUOT: KHONG dung bang chuan ben duoi, gui lai de chinh nguong."))
N = T[(T.status == "OK") & (T.lowres == 0)]
V3 = {"knee_front": "106-133", "knee_back": "103-128", "hip_above_shoulder": "0.15-0.42", "elbow_left": "155-179", "elbow_right": "156-178"}
L += ["", f"Khoang chuan tren cua so Sẵn sàng (HLV do phan giai thuong, n={len(N)}):",
      f"{'chi so':20s} {'V3.0':>10s} | P10/50/90 -> lam tron ra ngoai (5 do; 0.05 voi ti le), n>=8"]
for f in V3:
    step = 0.05 if f == "hip_above_shoulder" else 5.0
    v = N[f].dropna() if f in N.columns else []
    if len(v) < 8: L.append(f"{f:20s} {V3[f]:>10s} | n<8"); continue
    p10, p50, p90 = np.percentile(v, [10, 50, 90]); lo, hi = np.floor(p10/step)*step, np.ceil(p90/step)*step
    fmt = "%.2f/%.2f/%.2f" if step < 1 else "%.0f/%.0f/%.0f"
    L.append(f"{f:20s} {V3[f]:>10s} | {fmt % (p10, p50, p90)} -> [{lo:g}, {hi:g}]")
L += ["", "Thay doi chon SAU khi xem du lieu (post hoc). Dung de de xuat, khong de noi 'da kiem chung'."]
txt = "\n".join(L); print(txt); (out / "report.txt").write_text(txt, encoding="utf-8"); print("\nDa ghi", out)
