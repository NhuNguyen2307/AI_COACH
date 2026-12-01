"""make_synthetic_fixture.py — tạo dữ liệu GIẢ để chạy thử (smoke test) các script đánh giá.

KHÔNG dùng để báo cáo kết quả. Chỉ kiểm tra script chạy thông, định dạng file đúng.

Tạo dưới --root (mặc định: gốc dự án):
    data/pose_cache/<stem>.json          pose giả (list-format, như step2_extract_pose)
    data/phases/<stem>.phases.json       nhãn pha + front_leg_override
    data/raw_videos/COACH/<stem>.mp4     video đen rất nhẹ (để đọc độ phân giải/fps)
Ví dụ:  python assessment/tests/make_synthetic_fixture.py --n 12 --root <thư mục_thử>
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from core.phase_schema import PhaseSet, Rep, save_phases        # noqa: E402
from core.pose_schema import COCO17_NAMES, PoseFrame            # noqa: E402


def rot(deg: float) -> np.ndarray:
    a = np.radians(deg)
    return np.array([np.sin(a), np.cos(a)])


def make_pose(i: int, t: float, hip: np.ndarray, trunk_deg: float, knee_front: float, knee_back: float,
              front_side: str, hands_down: bool, rng: np.random.Generator, noise: float = 1.0) -> PoseFrame:
    torso, sh_w, hip_w, thigh, shank = 150.0, 70.0, 50.0, 90.0, 90.0
    mid_hip = np.asarray(hip, float)
    mid_sh = mid_hip + torso * rot(90 - (90 - trunk_deg))        # hướng từ hông tới vai
    mid_sh = mid_hip + torso * np.array([np.sin(np.radians(trunk_deg)), np.cos(np.radians(trunk_deg))])
    # thân nghiêng về +x (chạy sang phải), vai thấp hơn hông (y ảnh lớn hơn)
    ls, rs = mid_sh + [-sh_w / 2, 0], mid_sh + [sh_w / 2, 0]
    lh, rh = mid_hip + [-hip_w / 2, 0], mid_hip + [hip_w / 2, 0]
    nose = mid_sh + [20.0, -20.0]

    def leg(hip_pt, knee_deg, a1):
        flex = 180.0 - knee_deg
        knee = hip_pt + thigh * rot(a1)
        ank = knee + shank * rot(a1 - flex)
        return knee, ank

    back_side = "left" if front_side == "right" else "right"
    hips = {"left": lh, "right": rh}
    kf, af = leg(hips[front_side], knee_front, 38.0)
    kb, ab = leg(hips[back_side], knee_back, -35.0)
    knee = {front_side: kf, back_side: kb}
    ank = {front_side: af, back_side: ab}
    ground = (af[1] + ab[1]) / 2.0
    if hands_down:
        lw, rw = np.array([ls[0], ground]), np.array([rs[0], ground])
    else:
        lw, rw = ls + [30, 60], rs + [30, 60]
    le, re = (ls + lw) / 2, (rs + rw) / 2
    co = {"nose": nose, "left_eye": nose, "right_eye": nose, "left_ear": nose, "right_ear": nose,
          "left_shoulder": ls, "right_shoulder": rs, "left_elbow": le, "right_elbow": re,
          "left_wrist": lw, "right_wrist": rw, "left_hip": lh, "right_hip": rh,
          "left_knee": knee["left"], "right_knee": knee["right"],
          "left_ankle": ank["left"], "right_ankle": ank["right"]}
    xy = np.stack([co[n] for n in COCO17_NAMES]).astype(np.float32)
    xy += rng.normal(0, noise, xy.shape).astype(np.float32)
    conf = np.full(len(COCO17_NAMES), 0.92, dtype=np.float32)
    return PoseFrame(frame_idx=i, timestamp_s=t, xy=xy, conf=conf, joint_names=COCO17_NAMES)


def make_clip(rng: np.random.Generator, fps: float, scale: float, quality: float):
    """quality in [0,1]: 1 = tư thế gần chuẩn, thấp hơn = lệch chuẩn hơn."""
    n_pre, n_vao, n_static, n_go, n_drive = int(1.0 * fps), int(1.0 * fps), int(2.0 * fps), int(0.7 * fps), int(1.3 * fps)
    total = n_pre + n_vao + n_static + n_go + n_drive
    front = str(rng.choice(["left", "right"]))
    dev = (1 - quality) * 25.0
    kf_s, kb_s = 112 + rng.normal(0, 4) + dev, 113 + rng.normal(0, 4) - dev
    kf_v, kb_v = 50 + rng.normal(0, 5), 52 + rng.normal(0, 5)
    hip0 = np.array([400.0, 500.0])
    frames, idx = [], 0
    s = lambda v: v * scale
    for k in range(total):
        t = k / fps
        if k < n_pre:
            ph, kf, kb, tr, hd, hip = "pre", 170, 170, 12, False, hip0
        elif k < n_pre + n_vao:
            ph, kf, kb, tr, hd, hip = "vao", kf_v, kb_v, 80, True, hip0 + [0, 40]
        elif k < n_pre + n_vao + n_static:
            ph, kf, kb, tr, hd, hip = "static", kf_s, kb_s, 72 - dev / 3, True, hip0
        elif k < n_pre + n_vao + n_static + n_go:
            u = (k - (n_pre + n_vao + n_static)) / max(n_go - 1, 1)
            ph, kf, kb = "go", kf_s + 50 * u, kb_s + 30 * u
            tr, hd = 72 - 30 * u - dev / 3, u < 0.3
            hip = hip0 + [220.0 * u ** 2 * scale, -30 * u]
        else:
            u = (k - (n_pre + n_vao + n_static + n_go)) / max(n_drive - 1, 1)
            ph, kf, kb = "drive", 140 + 25 * np.sin(2 * np.pi * 3 * u), 140 - 25 * np.sin(2 * np.pi * 3 * u)
            tr, hd = 45 + 20 * u, False
            hip = hip0 + [220.0 * scale + 700.0 * u * scale, -30 - 20 * u]
        pf = make_pose(k, t, hip * np.array([1, 1]), tr, kf, kb, front, hd, rng)
        pf.xy[:] = pf.xy * np.float32(scale) if scale != 1.0 else pf.xy
        frames.append(pf)
    bounds = {"vao_cho": (n_pre, n_pre + n_vao - 1),
              "static": (n_pre + n_vao, n_pre + n_vao + n_static - 1),
              "sprint_start": (n_pre + n_vao + n_static, n_pre + n_vao + n_static + n_go - 1),
              "drive_phase": (n_pre + n_vao + n_static + n_go, total - 1)}
    return frames, bounds, front, total


def write_pose_cache(path: Path, frames):
    import json
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([pf.to_dict() for pf in frames]), encoding="utf-8")


def write_video(path: Path, w: int, h: int, fps: float, n: int):
    import cv2
    path.parent.mkdir(parents=True, exist_ok=True)
    vw = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    img = np.zeros((h, w, 3), dtype=np.uint8)
    for _ in range(n):
        vw.write(img)
    vw.release()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--with-trainee", type=int, default=0, help="số clip trainee giả (chất lượng thấp)")
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    specs = [(1920, 1080, 60.0, 1.0), (1280, 720, 30.0, 1.0), (640, 360, 30.0, 0.5), (854, 480, 30.0, 0.75)]
    rows = []
    for i in range(a.n):
        w, h, fps, scale = specs[i % len(specs)] if i % 3 else specs[0]
        q = float(np.clip(rng.normal(0.9, 0.08), 0.5, 1.0))
        hid = f"HLV{i + 1:02d}"
        stem = f"coach_{hid}_running_v001"
        frames, bounds, front, total = make_clip(rng, fps, scale, q)
        write_pose_cache(a.root / "data/pose_cache" / f"{stem}.json", frames)
        ps = PhaseSet(video=f"{stem}.mp4", fps=fps, total_frames=total, reps=[Rep.from_windows(bounds)],
                      marked_by="manual", annotator_id="fixture", extra={"front_leg_override": front})
        save_phases(a.root / "data/phases" / f"{stem}.phases.json", ps)
        write_video(a.root / "data/raw_videos/COACH" / f"{stem}.mp4", w, h, fps, 6)
        rows.append((stem, w, h, fps, round(q, 2), front))
    for j in range(a.with_trainee):
        w, h, fps, scale = specs[0]
        frames, bounds, front, total = make_clip(rng, fps, scale, float(rng.uniform(0.2, 0.5)))
        stem = f"trainee_TR{j + 1:02d}_running_v001"
        write_pose_cache(a.root / "data/pose_cache" / f"{stem}.json", frames)
        ps = PhaseSet(video=f"{stem}.mp4", fps=fps, total_frames=total, reps=[Rep.from_windows(bounds)],
                      marked_by="manual", annotator_id="fixture", extra={"front_leg_override": front})
        save_phases(a.root / "data/phases" / f"{stem}.phases.json", ps)
        write_video(a.root / "data/raw_videos/TRAINEE" / f"{stem}.mp4", w, h, fps, 6)
        rows.append((stem, w, h, fps, "trainee", front))
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
