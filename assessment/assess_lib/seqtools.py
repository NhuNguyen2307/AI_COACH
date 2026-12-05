"""seqtools.py — biến đổi chuỗi PoseFrame ở mức keypoint (E3/E4/E5) và ánh xạ mốc pha khi đổi FPS."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import numpy as np


def clone(pf, xy=None, frame_idx=None, ts=None, conf=None):
    from core.pose_schema import PoseFrame
    return PoseFrame(frame_idx=pf.frame_idx if frame_idx is None else frame_idx,
                     timestamp_s=pf.timestamp_s if ts is None else ts,
                     xy=pf.xy.copy() if xy is None else xy, conf=pf.conf.copy() if conf is None else conf,
                     joint_names=pf.joint_names)


def resample_fps(seq, src_fps: float, dst_fps: float):
    """Lấy mẫu lại theo THỜI GIAN (frame gần nhất) rồi đánh số lại frame_idx 0..M-1. Trả (chuỗi mới, map_cũ->mới)."""
    n = len(seq)
    t_end = (n - 1) / src_fps
    m = int(np.floor(t_end * dst_fps)) + 1
    out, mapping = [], {}
    for j in range(m):
        src_i = int(round(j / dst_fps * src_fps))
        src_i = min(src_i, n - 1)
        out.append(clone(seq[src_i], frame_idx=j, ts=j / dst_fps))
        mapping.setdefault(src_i, j)
    return out, mapping


def scale_phases_file(src: Path, dst: Path, src_fps: float, dst_fps: float, new_total: int) -> None:
    """Đổi mốc pha theo THỜI GIAN. Dùng biên nửa mở [start, end+1) rồi mới làm tròn để các pha liền kề
    (start_sau = end_trước + 1) vẫn liền kề sau khi đổi FPS (làm tròn độc lập start/end sẽ làm 2 pha chồng 1 frame)."""
    d = json.loads(Path(src).read_text(encoding="utf-8-sig"))
    k = dst_fps / src_fps

    def conv(w):
        if isinstance(w, dict) and "start_frame" in w and "end_frame" in w:
            s0 = int(round(w["start_frame"] * k))
            e0 = int(round((w["end_frame"] + 1) * k)) - 1
            w["start_frame"], w["end_frame"] = s0, max(e0, s0)
        return w
    for ph in (d.get("phases") or {}).values():
        conv(ph)
    for rep in d.get("reps", []):
        for ph in (rep.get("phases") or {}).values():
            conv(ph)
    d["fps"], d["total_frames"] = dst_fps, new_total
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    Path(dst).write_text(json.dumps(d), encoding="utf-8")


def add_noise(seq, sigma_px: float, rng):
    return [clone(pf, xy=pf.xy + rng.normal(0, sigma_px, pf.xy.shape).astype(pf.xy.dtype)) for pf in seq]


def rescale(seq, factor: float):
    cx = np.nanmean(np.concatenate([pf.xy for pf in seq]), axis=0)
    return [clone(pf, xy=(pf.xy - cx) * factor + cx) for pf in seq]


def view_angle(seq, deg: float):
    """Quay camera quanh trục dọc (chiếu 2D): x co theo cos(deg) quanh trục thân — mô phỏng quay chéo."""
    c = np.cos(np.radians(deg))
    cx = np.nanmean(np.concatenate([pf.xy[:, 0] for pf in seq]))
    out = []
    for pf in seq:
        xy = pf.xy.copy(); xy[:, 0] = (xy[:, 0] - cx) * c + cx
        out.append(clone(pf, xy=xy))
    return out


def camera_shake(seq, amp_px: float, hz: float, fps: float, rng):
    out = []
    ph = rng.uniform(0, 2 * np.pi, 2)
    for i, pf in enumerate(seq):
        t = i / fps
        off = amp_px * np.array([np.sin(2 * np.pi * hz * t + ph[0]), np.sin(2 * np.pi * hz * 1.3 * t + ph[1])])
        out.append(clone(pf, xy=pf.xy + off.astype(pf.xy.dtype)))
    return out


def camera_pan(seq, px_per_s: float, fps: float):
    return [clone(pf, xy=pf.xy + np.array([px_per_s * i / fps, 0], dtype=pf.xy.dtype)) for i, pf in enumerate(seq)]


def camera_zoom(seq, total: float):
    n = len(seq)
    cx = np.nanmean(np.concatenate([pf.xy for pf in seq]), axis=0)
    return [clone(pf, xy=(pf.xy - cx) * (1 + (total - 1) * i / max(n - 1, 1)) + cx) for i, pf in enumerate(seq)]
