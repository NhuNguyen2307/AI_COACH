"""posegt.py — nhãn keypoint gán tay (pose ground truth) cho C1/C2: đọc/ghi CSV, tạo mẫu cần gán.

Định dạng assessment/data/pose_gt.csv (dạng dài, UTF-8):  stem,frame_idx,joint,x,y,visible
    joint = tên COCO17 (nose, left_shoulder, ...); x,y = pixel của FRAME GỐC; visible = 1 nếu thấy rõ, 0 nếu bị che.
Công cụ gán nhãn gợi ý: CVAT / labelme / Label Studio (xuất COCO keypoints rồi đổi sang CSV), hoặc tự ghi bằng tay.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from . import env

GT_PATH = env.ASSESS_DIR / "data" / "pose_gt.csv"
COCO17 = ["nose", "left_eye", "right_eye", "left_ear", "right_ear", "left_shoulder", "right_shoulder",
          "left_elbow", "right_elbow", "left_wrist", "right_wrist", "left_hip", "right_hip",
          "left_knee", "right_knee", "left_ankle", "right_ankle"]


def load_gt(path: Optional[Path] = None) -> Optional[pd.DataFrame]:
    p = Path(path) if path else GT_PATH
    if not p.exists():
        return None
    df = pd.read_csv(p)
    df = df.dropna(subset=["x", "y"])
    return df if len(df) else None


def gt_frames(df: pd.DataFrame, stem: str) -> Dict[int, "GroundTruthFrame"]:
    from stage5_eval.pose_accuracy_eval import GroundTruthFrame
    out = {}
    for fi, g in df[df.stem == stem].groupby("frame_idx"):
        xy = np.full((17, 2), np.nan, dtype=np.float64)
        vis = np.zeros(17, dtype=bool)
        for _, r in g.iterrows():
            if r.joint in COCO17:
                i = COCO17.index(r.joint)
                xy[i] = (r.x, r.y)
                vis[i] = bool(r.get("visible", 1))
        out[int(fi)] = GroundTruthFrame(frame_idx=int(fi), xy=xy, visible=vis)
    return out


def phase_windows(phases_path: Path, rep: int = 0) -> Dict[str, Tuple[int, int]]:
    """{pha: (start, end)} của lượt (rep) đầu tiên trong *.phases.json."""
    d = json.loads(Path(phases_path).read_text(encoding="utf-8-sig"))
    src = (d.get("reps") or [{}])[rep].get("phases") if d.get("reps") else d.get("phases")
    src = src or d.get("phases") or {}
    out = {}
    for name, w in src.items():
        if isinstance(w, dict) and w.get("start_frame") is not None and w.get("end_frame") is not None:
            out[name] = (int(w["start_frame"]), int(w["end_frame"]))
    return out


def phase_of_frame(phases_path: Path, frame: int) -> str:
    try:
        for name, (s, e) in phase_windows(phases_path).items():
            if s <= frame <= e:
                return name
    except Exception:  # noqa: BLE001
        pass
    return "other"


def make_template(clips, frames_per_phase: int, out_dir: Path, render: bool = False) -> Tuple[Path, Path]:
    """Chọn frame cần gán (phân tầng theo pha, cách đều) -> CSV danh sách + CSV khung rỗng; tuỳ chọn xuất JPG."""
    rows = []
    for c in clips:
        try:
            wins = phase_windows(c.phases_path)
        except Exception:  # noqa: BLE001
            continue
        for name in ("vao_cho", "static", "sprint_start", "drive_phase"):
            if name not in wins:
                continue
            s0, e0 = wins[name]
            for q in np.linspace(0.2, 0.8, frames_per_phase):
                rows.append({"stem": c.stem, "phase": name, "frame_idx": int(round(s0 + q * (e0 - s0)))})
    fr = pd.DataFrame(rows).drop_duplicates(["stem", "frame_idx"])
    out_dir.mkdir(parents=True, exist_ok=True)
    p1, p2 = out_dir / "pose_gt_frames_to_label.csv", out_dir / "pose_gt_template.csv"
    fr.to_csv(p1, index=False, encoding="utf-8-sig")
    skel = [{"stem": r.stem, "frame_idx": r.frame_idx, "joint": j, "x": "", "y": "", "visible": ""}
            for r in fr.itertuples() for j in COCO17]
    pd.DataFrame(skel).to_csv(p2, index=False, encoding="utf-8-sig")
    if render:
        import cv2
        by = {c.stem: c for c in clips}
        for stem, g in fr.groupby("stem"):
            vp = by[stem].video_path
            if vp is None:
                continue
            cap = cv2.VideoCapture(str(vp))
            for fi in g.frame_idx:
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(fi))
                ok, img = cap.read()
                if ok:
                    d = out_dir / "frames"; d.mkdir(exist_ok=True)
                    cv2.imwrite(str(d / f"{stem}__{fi}.jpg"), img)
            cap.release()
    return p1, p2
