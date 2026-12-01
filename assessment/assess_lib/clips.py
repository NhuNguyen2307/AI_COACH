"""clips.py — liệt kê clip, đọc metadata video, nạp điểm HLV chấm (labels.jsonl)."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import numpy as np

from . import env

STEM_RE = re.compile(r"^(coach|trainee)_([A-Za-z0-9]+)_", re.IGNORECASE)
PHASES = ("vao_cho", "static", "sprint_start")          # 3 pha tính điểm tổng
ALL_PHASES = ("vao_cho", "static", "sprint_start", "drive_phase")


def res_band(height: Optional[float]) -> str:
    if height is None or not np.isfinite(height):
        return "unknown"
    return "360p" if height <= 400 else "480p" if height <= 560 else "720p" if height <= 800 else "1080p"


@dataclass
class ClipInfo:
    stem: str
    hlv_id: str
    group: str                      # coach | trainee
    fps: float = float("nan")
    width: int = 0
    height: int = 0
    video_path: Optional[Path] = None
    phases_path: Optional[Path] = None
    pose_cache_path: Optional[Path] = None
    front_leg_override: Optional[str] = None
    extra: Dict = field(default_factory=dict)

    @property
    def band(self) -> str:
        return res_band(self.height)


def _find_video(stem: str) -> Optional[Path]:
    hits = list((env.PROJECT_ROOT / "data" / "raw_videos").rglob(f"{stem}.mp4"))
    return hits[0] if hits else None


def video_meta(path: Optional[Path]) -> Dict[str, float]:
    """(width, height, fps) từ cv2, có cache JSON để khỏi mở lại video."""
    if path is None:
        return {}
    cache = env.CACHE_DIR / "video_meta.json"
    data = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    key = f"{path.name}:{path.stat().st_size}"
    if key in data:
        return data[key]
    try:
        import cv2
        cap = cv2.VideoCapture(str(path))
        meta = {"width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                "fps": float(cap.get(cv2.CAP_PROP_FPS)), "n_frames": int(cap.get(cv2.CAP_PROP_FRAME_COUNT))}
        cap.release()
    except Exception:  # noqa: BLE001
        return {}
    data[key] = meta
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(data, indent=1), encoding="utf-8")
    return meta


def discover(group: str = "coach", with_meta: bool = True) -> List[ClipInfo]:
    """Clip có ĐỦ pose cache + nhãn pha (điều kiện tối thiểu để chấm bằng đường manual-phases)."""
    root = env.PROJECT_ROOT
    phases = {p.name[:-len(".phases.json")]: p for p in (root / "data" / "phases").glob("*.phases.json")}
    cache_dir = root / "data" / "pose_cache"
    out: List[ClipInfo] = []
    for stem in sorted(phases):
        m = STEM_RE.match(stem)
        if not m or (group != "all" and m.group(1).lower() != group):
            continue
        pc = cache_dir / f"{stem}.json"
        vid = _find_video(stem)
        info = ClipInfo(stem=stem, hlv_id=m.group(2).upper(), group=m.group(1).lower(),
                        video_path=vid, phases_path=phases[stem], pose_cache_path=pc if pc.exists() else None)
        try:
            d = json.loads(phases[stem].read_text(encoding="utf-8-sig"))
            ov = d.get("front_leg_override")
            info.front_leg_override = ov if ov in ("left", "right") else None
            info.fps = float(d.get("fps", float("nan")))
        except Exception:  # noqa: BLE001
            pass
        if with_meta:
            meta = video_meta(vid)
            if meta:
                info.width, info.height = int(meta.get("width", 0)), int(meta.get("height", 0))
                if meta.get("fps"):
                    info.fps = float(meta["fps"])
        out.append(info)
    return out


def by_stem(clips: Sequence[ClipInfo]) -> Dict[str, ClipInfo]:
    return {c.stem: c for c in clips}


def calibration_ids(cfg: Dict) -> List[str]:
    return [str(x).upper() for x in env.cfg_get(cfg, "calibration.pool_hlv_ids", [])]


# --------------------------------------------------------------------------- #
# Điểm HLV chấm
# --------------------------------------------------------------------------- #
def load_expert_scores(annotators: Optional[Sequence[str]] = None, labels_path: Optional[Path] = None,
                       sport: str = "sprint_start") -> Dict[str, Dict[str, Dict]]:
    """{video_id: {annotator_id: {overall, phases{}, tags[], deliberate}}} từ data/labels.jsonl."""
    path = Path(labels_path) if labels_path else env.PROJECT_ROOT / "data" / "labels.jsonl"
    if not path.exists():
        return {}
    from stage1_data.data_labeling import LabelStore
    out: Dict[str, Dict[str, Dict]] = {}
    for an in LabelStore(str(path)).iter_all():
        if an.sport != sport or an.phase != "combined":
            continue
        if annotators and an.annotator_id not in annotators:
            continue
        out.setdefault(an.video_id, {})[an.annotator_id] = {
            "overall": float(an.overall_score), "phases": dict(an.phase_scores or {}),
            "tags": list(an.error_tags or []), "deliberate": bool(getattr(an, "is_deliberately_incorrect", False))}
    return out


def expert_matrix(scores: Dict[str, Dict[str, Dict]], annotators: Sequence[str], stems: Sequence[str]):
    """Trả (stems_dùng, ma trận n×k điểm tổng) chỉ cho clip được ĐỦ mọi người chấm."""
    keep, rows = [], []
    for s in stems:
        d = scores.get(s, {})
        if all(a in d for a in annotators):
            keep.append(s)
            rows.append([d[a]["overall"] for a in annotators])
    return keep, np.asarray(rows, dtype=float).reshape(len(keep), len(annotators))
