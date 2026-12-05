"""scoring.py — chấm clip bằng ĐÚNG đường của app, lưu cache, và chấm lại với khoảng chuẩn khác.

Luồng:
    ClipRun  = kết quả Pipeline.process_sprint_start_sequence (điểm + sub-bundle từng pha)
    rescore  = dùng lại sub-bundle (đặc trưng KHÔNG đổi) nhưng đổi ReferenceModel / dung sai /
               trọng số pha -> trả điểm mới. Nhờ vậy sensitivity/resampling chạy trong vài giây
               mà không phải chạy lại pose.
"""
from __future__ import annotations

import json
import pickle
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from . import env
from .clips import ALL_PHASES, PHASES, ClipInfo

SEQ_TRACKED, SEQ_SMOOTHED_CACHE = "tracked", "pose_cache(smoothed)"


@dataclass
class ClipRun:
    stem: str
    hlv_id: str
    group: str
    fps: float
    width: int
    height: int
    overall: float
    confidence: str
    n_phases_scored: int
    phase_source: str
    needs_review: bool
    phase_scores: Dict[str, float]
    gate_skipped: Dict[str, str]
    quality_flags: Dict[str, bool]
    features: Dict[str, Dict[str, Dict[str, Any]]]       # phase -> key -> {value, score, level, in_range, tol}
    launch: Dict[str, Any]
    sequence_source: str
    sub_bundles: Dict[str, Any] = field(default_factory=dict, repr=False)

    @property
    def low_res(self) -> bool:
        return bool(self.quality_flags.get("low_resolution", False))

    def values(self, phase: str) -> Dict[str, float]:
        return {k: v["value"] for k, v in self.features.get(phase, {}).items()}


# --------------------------------------------------------------------------- #
# Pipeline / chuỗi pose
# --------------------------------------------------------------------------- #
_PIPE = None


def get_pipeline(reload: bool = False):
    global _PIPE
    if _PIPE is None or reload:
        env.setup()
        from core.pipeline import Pipeline
        import yaml
        try:
            _PIPE = Pipeline.from_config(str(env.SYSTEM_YAML), env.SPORT)
        except yaml.YAMLError as exc:
            raise SystemExit(
                f"\n[LỖI CẤU HÌNH] Không đọc được YAML: {exc}\n"
                "Nếu thông báo có 'unacceptable character #x0090' thì file bị hỏng bảng mã tiếng Việt. Sửa bằng:\n"
                "    python assessment\\tools\\repair_yaml_encoding.py config\\system_config.yaml\n"
                "Không sửa được thì khôi phục: git log --oneline -- config\\system_config.yaml ; git checkout <commit> -- config\\system_config.yaml") from exc
    return _PIPE


def _tracked_path(stem: str, tag: str = "") -> Path:
    return env.CACHE_DIR / "tracked" / tag / f"{stem}.json"


def save_sequence(seq, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([pf.to_dict() for pf in seq]), encoding="utf-8")


def load_sequence_file(path: Path):
    from core.pose_schema import PoseFrame
    return [PoseFrame.from_dict(d) for d in json.loads(Path(path).read_text(encoding="utf-8"))]


def ensure_tracked(clip: ClipInfo, pipe=None, tag: str = "", video_path: Optional[Path] = None,
                   allow_extract: bool = True):
    """Chuỗi pose CHƯA smoothing (đúng đầu vào của process_sprint_start_sequence). Ưu tiên:
    1) cache của assessment  2) chạy Pipeline._extract_tracked trên video (cần GPU/ONNX)
    3) data/pose_cache (ĐÃ smoothing -> bị smoothing 2 lần, ghi cờ trong sequence_source)."""
    p = _tracked_path(clip.stem, tag)
    if p.exists():
        return load_sequence_file(p), SEQ_TRACKED
    vp = video_path or clip.video_path
    if allow_extract and vp is not None and Path(vp).exists() and _can_extract():
        pipe = pipe or get_pipeline()
        fps, w, h = pipe._read_video_meta(str(vp))
        seq = pipe._extract_tracked(str(vp), w, h)
        save_sequence(seq, p)
        return seq, SEQ_TRACKED
    if clip.pose_cache_path is not None:
        from stage3_features.phase_model.core.phase_dataset import read_pose_cache
        poses, _ = read_pose_cache(clip.pose_cache_path)
        return poses, SEQ_SMOOTHED_CACHE
    raise FileNotFoundError(f"Không có pose cho {clip.stem}")


def _can_extract() -> bool:
    try:
        import onnxruntime  # noqa: F401
        return (env.PROJECT_ROOT / "weights" / "rtmpose-m.onnx").exists()
    except Exception:  # noqa: BLE001
        return False


# --------------------------------------------------------------------------- #
# Chạy 1 clip
# --------------------------------------------------------------------------- #
def harvest(res, clip: ClipInfo, seq_source: str, fps: float) -> ClipRun:
    phase_scores, gate, feats, subs = {}, {}, {}, {}
    flags = {k: bool(v) for k, v in (res.quality_flags or {}).items()}
    launch: Dict[str, Any] = {}
    for ph, sp in res.sub_phase_results.items():
        if sp.result is None:
            gate[ph] = sp.skip_reason or "no_result"
            continue
        sr = sp.result.score_report
        subs[ph] = sp.result.bundle
        phase_scores[ph] = float(sr.overall_score) if sp.is_scored and np.isfinite(sr.overall_score) else float("nan")
        if not sp.is_scored:
            gate[ph] = sp.skip_reason or "not_scored"
        feats[ph] = {fs.feature_key: {"value": float(fs.student_value), "score": float(fs.score_0_100),
                                      "level": fs.level, "in_range": bool(fs.is_in_range),
                                      "ref_center": float(fs.reference_center), "tol": float(fs.tolerance),
                                      "info": bool(fs.is_info_only), "error_class": fs.error_class}
                     for fs in sr.feature_scores}
        ss = getattr(sp.result.bundle, "sprint_start_summary", None)
        if ph == "sprint_start" and ss is not None:
            launch = {"frame": int(ss.launch_frame_idx), "t_s": float(ss.launch_timestamp_s),
                      "method": ss.launch_detection_method, "confidence": ss.launch_confidence,
                      "peak_acc": float(ss.peak_acceleration)}
    for ph, sp in res.sub_phase_results.items():
        if sp.result is None and ph not in phase_scores:
            phase_scores[ph] = float("nan")
    return ClipRun(stem=clip.stem, hlv_id=clip.hlv_id, group=clip.group, fps=float(fps), width=clip.width,
                   height=clip.height, overall=float(res.overall_score), confidence=res.score_confidence,
                   n_phases_scored=int(res.n_phases_scored), phase_source=res.phase_source,
                   needs_review=bool(res.needs_review), phase_scores=phase_scores, gate_skipped=gate,
                   quality_flags=flags, features=feats, launch=launch, sequence_source=seq_source, sub_bundles=subs)


def run_clip(clip: ClipInfo, pipe=None, seq=None, seq_source: str = "", fps: Optional[float] = None,
             phases_path: Optional[Path] = None, use_cache: bool = True, cache_tag: str = "base",
             allow_extract: bool = True) -> ClipRun:
    pipe = pipe or get_pipeline()
    key = f"{env.md5_of(env.SPORT_YAML)}_{env.md5_of(env.SYSTEM_YAML)}"[:20]
    cp = env.CACHE_DIR / "runs" / cache_tag / key / f"{clip.stem}.pkl"
    if use_cache and seq is None and cp.exists():
        try:
            return pickle.loads(cp.read_bytes())
        except Exception:  # noqa: BLE001
            pass
    if seq is None:
        seq, seq_source = ensure_tracked(clip, pipe, allow_extract=allow_extract)
    use_fps = float(fps or clip.fps)
    if not np.isfinite(use_fps) or use_fps <= 0:
        use_fps = float(pipe.config.get("fallback_fps", 30.0))
    res = pipe.process_sprint_start_sequence(
        seq, fps=use_fps, video_id=clip.stem,
        phases_path=str(phases_path or clip.phases_path))
    run = harvest(res, clip, seq_source, use_fps)
    if use_cache and cp is not None:
        cp.parent.mkdir(parents=True, exist_ok=True)
        cp.write_bytes(pickle.dumps(run))
    return run


def run_all(clips: Sequence[ClipInfo], pipe=None, use_cache: bool = True, verbose: bool = True,
            allow_extract: bool = True) -> Dict[str, ClipRun]:
    out: Dict[str, ClipRun] = {}
    for i, c in enumerate(clips, 1):
        try:
            out[c.stem] = run_clip(c, pipe, use_cache=use_cache, allow_extract=allow_extract)
            if verbose:
                r = out[c.stem]
                print(f"[{i}/{len(clips)}] {c.stem}: overall={r.overall:.1f} conf={r.confidence} "
                      f"phases={ {k: round(v, 1) for k, v in r.phase_scores.items() if np.isfinite(v)} }")
        except Exception as exc:  # noqa: BLE001
            print(f"[{i}/{len(clips)}] LỖI {c.stem}: {type(exc).__name__}: {exc}")
    return out


# --------------------------------------------------------------------------- #
# Chấm lại với khoảng chuẩn / dung sai / trọng số khác
# --------------------------------------------------------------------------- #
_SCORERS: Dict[Tuple, Any] = {}


def _scorer(plugin, phase: str, fps: float, tol_scale: float, tol_override: Optional[Dict[str, float]] = None):
    from stage4_scoring.scorer_factory import build_scorer
    key = (id(plugin), phase, int(round(fps)), round(tol_scale, 4),
           tuple(sorted((tol_override or {}).items())))
    if key not in _SCORERS:
        sc = build_scorer(plugin, phase, int(round(fps)))
        sc.tolerance_map = {k: v * tol_scale for k, v in sc.tolerance_map.items()}
        if tol_override:
            sc.tolerance_map.update(tol_override)
        sc.default_tolerance *= tol_scale
        sc.default_ratio_tolerance *= tol_scale
        sc.default_slope_tolerance *= tol_scale
        _SCORERS[key] = sc
    return _SCORERS[key]


def phase_weights(plugin) -> Dict[str, float]:
    return dict(plugin.phase_weights()) if hasattr(plugin, "phase_weights") else {}


def aggregate(phase_scores: Dict[str, float], weights: Dict[str, float], min_phases: int = 2) -> float:
    """Giống Pipeline._aggregate_overall + quy tắc n_scored >= 2 (PL6)."""
    pairs = [(s, weights.get(p, 1.0)) for p, s in phase_scores.items()
             if np.isfinite(s) and weights.get(p, 1.0) > 0]
    if len(pairs) < min_phases:
        return float("nan")
    tw = sum(w for _, w in pairs)
    return float(sum(s * w for s, w in pairs) / tw) if tw > 0 else float("nan")


def rescore(run: ClipRun, refs: Dict[str, Any], plugin=None, tol_scale: float = 1.0,
            weights: Optional[Dict[str, float]] = None, tol_override: Optional[Dict[str, float]] = None,
            phases: Sequence[str] = ALL_PHASES) -> Tuple[float, Dict[str, float], Dict[str, Any]]:
    """Trả (overall, phase_scores, reports{phase: ScoreReport})."""
    plugin = plugin or get_pipeline().plugin
    w = weights if weights is not None else phase_weights(plugin)
    scores: Dict[str, float] = {}
    reports: Dict[str, Any] = {}
    for ph in phases:
        b = run.sub_bundles.get(ph)
        if b is None:           # pha bị quality gate loại -> không có sub-bundle
            scores[ph] = float("nan")
            continue
        ref = refs.get(ph)
        if ref is None:
            scores[ph] = float("nan")
            continue
        try:
            rep = _scorer(plugin, ph, run.fps, tol_scale, tol_override).score(b, ref)
            scores[ph] = float(rep.overall_score) if rep.is_scored and np.isfinite(rep.overall_score) else float("nan")
            reports[ph] = rep
        except Exception:  # noqa: BLE001
            scores[ph] = float("nan")
    return aggregate(scores, w), scores, reports


def default_refs(pipe=None) -> Dict[str, Any]:
    return dict((pipe or get_pipeline()).reference_models)


def overall_table(runs: Dict[str, ClipRun]):
    import pandas as pd
    rows = []
    for r in runs.values():
        row = {"stem": r.stem, "hlv": r.hlv_id, "group": r.group, "fps": r.fps, "height": r.height,
               "overall": r.overall, "confidence": r.confidence, "n_phases": r.n_phases_scored,
               "low_res": r.low_res, "seq_source": r.sequence_source}
        row.update({f"score_{p}": r.phase_scores.get(p, float("nan")) for p in ALL_PHASES})
        rows.append(row)
    return pd.DataFrame(rows)
