"""calib.py — hiệu chuẩn lại khoảng chuẩn từ một tập clip (dùng quy tắc tự động của nested_loso).

Quy tắc (giống nested_loso.calibrate_ranges, cũng là bản tự động hoá header YAML V3.0):
    mỗi clip đóng góp ĐÚNG 1 giá trị / chỉ số  ->  min/max = P(lo)–P(hi), làm tròn RA NGOÀI (5° hoặc 0.05)
    n < min_n  ->  bỏ chỉ số (không lùi về số của YAML để tránh leakage)
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from . import env
from .scoring import ClipRun

CALIB_PHASES = ("vao_cho", "static", "sprint_start")


def yaml_templates(phase: str):
    """Danh sách FixedRangeSpec của YAML (dùng làm DANH SÁCH chỉ số + đơn vị, không dùng min/max)."""
    env.setup()
    from stage5_eval import loso_cv_eval as L
    return L.SportYaml(env.SPORT_YAML).fixed_specs(phase)


def yaml_model(phase: str):
    from stage4_scoring.reference_model import ReferenceModelBuilder
    specs = yaml_templates(phase)
    return ReferenceModelBuilder(method="median_iqr").build_fixed(env.SPORT, phase, specs) if specs else None


_FV_CACHE: Dict[Tuple[str, str], Dict[str, float]] = {}


def feature_values(run: ClipRun, phase: str) -> Dict[str, float]:
    k = (run.stem, phase)
    if k not in _FV_CACHE:
        from stage5_eval.nested_loso import clip_feature_values
        b = run.sub_bundles.get(phase)
        _FV_CACHE[k] = clip_feature_values(b, phase) if b is not None else {}
    return _FV_CACHE[k]


def calibrate_models(runs: Sequence[ClipRun], pct: Tuple[float, float] = (10.0, 90.0), min_n: int = 5,
                     exclude_low_res: bool = False, phases: Sequence[str] = CALIB_PHASES,
                     log: Optional[List[Dict[str, Any]]] = None, tag: str = "",
                     templates: Optional[Dict[str, list]] = None) -> Dict[str, Any]:
    """Trả {phase: ReferenceModel}. Pha không đủ mẫu cho chỉ số nào -> chỉ số đó vắng (không chấm)."""
    from stage4_scoring.reference_model import ReferenceModelBuilder
    from stage5_eval.nested_loso import calibrate_ranges
    builder = ReferenceModelBuilder(method="median_iqr")
    models: Dict[str, Any] = {}
    for ph in phases:
        vals = [feature_values(r, ph) for r in runs
                if ph in r.sub_bundles and not (exclude_low_res and r.low_res)]
        tpl = (templates or {}).get(ph) or yaml_templates(ph)
        specs, info = calibrate_ranges(vals, tpl, pct, min_n)
        if log is not None:
            for k, rec in info.items():
                log.append({"tag": tag, "phase": ph, "feature_key": k, "n_clips": len(runs), **rec})
        if specs:
            models[ph] = builder.build_fixed(env.SPORT, ph, specs)
    return models


def fill_missing(models: Dict[str, Any], base: Dict[str, Any]) -> Dict[str, Any]:
    """Phase nào thiếu model thì lấy model mặc định (vd drive_phase giữ YAML)."""
    out = dict(base)
    out.update(models)
    return out


def model_bounds(models: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Bảng phẳng khoảng chuẩn (pha, chỉ số, lo, hi) để ghi CSV."""
    rows = []
    attr = {"vao_cho": "phase_ranges", "static": "static_ranges", "sprint_start": "sprint_start_ranges",
            "drive_phase": "drive_phase_ranges"}
    for ph, m in models.items():
        rngs = getattr(m, attr.get(ph, ""), None) or {}
        for k, r in rngs.items():
            rows.append({"phase": ph, "feature_key": k, "lo": r.min_value, "hi": r.max_value, "unit": r.unit})
    return rows


def tolerance_of(key: str, plugin=None) -> float:
    from .scoring import get_pipeline
    plugin = plugin or get_pipeline().plugin
    try:
        return float(plugin.tolerance_for(key))
    except Exception:  # noqa: BLE001
        return float("nan")


def select_standard_group(runs: Sequence[ClipRun], scores: Dict[str, float], k: int = 8,
                          confidences: Sequence[str] = ("high", "medium")) -> List[str]:
    """Quy tắc chọn nhóm chuẩn của dự án: độ tin cậy Cao/Trung bình, rồi lấy k clip điểm tổng cao nhất."""
    cand = [r for r in runs if r.confidence in confidences and np.isfinite(scores.get(r.stem, np.nan))]
    cand.sort(key=lambda r: -scores[r.stem])
    return [r.stem for r in cand[:k]]


def nested_refs(models: Dict[str, Any], base: Dict[str, Any]) -> Dict[str, Any]:
    """Chỉ bổ sung drive_phase (trọng số 0) từ mặc định; KHÔNG lùi các pha chấm điểm về YAML (tránh leakage)."""
    out = dict(models)
    if "drive_phase" in base:
        out["drive_phase"] = base["drive_phase"]
    return out
