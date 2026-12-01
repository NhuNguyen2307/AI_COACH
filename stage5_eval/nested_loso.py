"""
stage5_eval/nested_loso.py
==========================
Mục đích : LOSO-CV "LỒNG" (nested). Khác loso_cv_eval.py gốc ở MỘT điểm cốt lõi:
           toàn bộ quy trình hiệu chuẩn khoảng chuẩn (percentile P10-P90, làm
           tròn ra ngoài, loại clip low-res, bỏ chỉ số thiếu mẫu) được TÍNH LẠI
           chỉ từ các HLV trong tập reference của từng fold. Không còn đọc min/max
           từ YAML V3.0 (vốn đã hiệu chuẩn trên cả 23 clip => leakage).

Vì sao cần : Trong loso_cv_eval.py gốc, pha sprint_start dùng YAML nguyên vẹn và
           các pha thống kê được bổ sung (supplement) khóa từ YAML. Với YAML V3.0
           điều đó làm leakage_gap bị đánh giá thấp. Module này loại bỏ cả hai.

Cách chạy (cùng tham số với loso_cv_eval, mặc định ghi vào output/loso_nested):
    python -m stage5_eval.nested_loso --sport sprint_start

Đầu ra    : Toàn bộ file của loso_cv_eval (per_hlv, comparison, summary, report)
            + calibration_log.csv     : khoảng chuẩn của MỌI lần hiệu chuẩn
            + calibration_stability.csv: độ ổn định cận min/max giữa các fold,
              đối chiếu với YAML V3.0 và với tolerance.

GIỚI HẠN (nêu rõ khi báo cáo):
    - calibrate_ranges() là phiên bản TỰ ĐỘNG của quy tắc ghi trong header YAML V3.0.
      Các quyết định thủ công (loại 3 clip "nghi gán mốc sớm", giữ cận trên theo
      giáo trình, hạ chỉ số xuống INFO) KHÔNG được mô phỏng. Cột delta_vs_yaml
      trong calibration_stability.csv cho thấy phần thủ công lớn cỡ nào.
    - Tolerance vẫn lấy từ YAML (chưa hiệu chuẩn lồng). Nên đo lại bằng nhãn tay.
    - Phụ thuộc API nội bộ: Scorer._sprint_student_values, bundle.quality_flags.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from stage4_scoring.reference_model import FixedRangeSpec
from stage4_scoring.scorer import Scorer
from stage5_eval import loso_cv_eval as L

CALIB_LOG: List[Dict[str, Any]] = []   # mỗi lần hiệu chuẩn (naive + từng fold) ghi vào đây


# ----------------------------------------------------------------------------
# Hàm thuần (không phụ thuộc pipeline) — dễ kiểm thử
# ----------------------------------------------------------------------------
def round_step_for_unit(unit: str) -> float:
    """Bước làm tròn theo đơn vị, đúng quy tắc header YAML: 5° hoặc 0.05."""
    u = (unit or "").strip().lower()
    if "°" in u or u in {"deg", "degree", "degrees"}:
        return 5.0
    if "ratio" in u:
        return 0.05
    return 0.0  # slope, frame...: không làm tròn


def _finite(x: Any) -> bool:
    try:
        return bool(np.isfinite(float(x)))
    except (TypeError, ValueError):
        return False


def calibrate_ranges(
    values_per_clip: Sequence[Dict[str, float]],
    templates: Sequence[FixedRangeSpec],
    pct: Tuple[float, float] = (10.0, 90.0),
    min_n: int = 8,
) -> Tuple[List[FixedRangeSpec], Dict[str, Dict[str, Any]]]:
    """Mỗi clip đóng góp ĐÚNG 1 giá trị / chỉ số. Trả về (specs, info).

    - Chỉ hiệu chuẩn các khóa có trong `templates` (danh sách chỉ số range của YAML).
    - n < min_n  -> bỏ chỉ số (không chấm), KHÔNG lùi về số của YAML (sẽ gây leakage).
    - min/max = P(pct) rồi làm tròn RA NGOÀI theo đơn vị.
    """
    specs: List[FixedRangeSpec] = []
    info: Dict[str, Dict[str, Any]] = {}
    for t in templates:
        v = np.array([d[t.feature_key] for d in values_per_clip
                      if t.feature_key in d and _finite(d[t.feature_key])], dtype=float)
        rec: Dict[str, Any] = {"n": int(len(v)), "yaml_lo": t.min_value, "yaml_hi": t.max_value}
        if len(v) < min_n:
            rec.update(dropped=True, lo=float("nan"), hi=float("nan"))
            info[t.feature_key] = rec
            continue
        lo, hi = (float(x) for x in np.percentile(v, pct))
        step = round_step_for_unit(t.unit)
        if step > 0:
            lo, hi = math.floor(lo / step) * step, math.ceil(hi / step) * step
        if hi - lo < 1e-9:                       # tránh khoảng rỗng
            hi = lo + (step if step > 0 else 1e-3)
        rec.update(dropped=False, lo=lo, hi=hi)
        info[t.feature_key] = rec
        specs.append(FixedRangeSpec(
            feature_key=t.feature_key, min_value=lo, max_value=hi, unit=t.unit,
            source_note=f"nested calibration P{pct[0]:g}-P{pct[1]:g}, n={len(v)}",
        ))
    return specs, info


def clip_feature_values(bundle: Any, eval_phase: str) -> Dict[str, float]:
    """Giá trị đặc trưng của 1 clip, lấy ĐÚNG cách Scorer lấy khi chấm."""
    if eval_phase == L.EVAL_SPRINT:
        raw = Scorer()._sprint_student_values(bundle)      # API nội bộ — xem GIỚI HẠN
    else:
        ss = getattr(bundle, "static_summary", None)
        raw = (getattr(ss, "feature_mean", None) or getattr(ss, "angle_mean", None) or {}) if ss else {}
    return {k: float(v) for k, v in raw.items() if _finite(v)}


# ----------------------------------------------------------------------------
# Evaluator lồng
# ----------------------------------------------------------------------------
class NestedLosoEvaluator(L.LosoCvEvaluator):
    pct: Tuple[float, float] = (10.0, 90.0)
    min_n: int = 8
    exclude_low_res: bool = True       # đúng quy tắc YAML: clip low-res không định nghĩa chuẩn

    def _build_reference_models(self, ref_clips):
        models: Dict[str, Optional[Any]] = {}
        flags: Dict[str, Dict[str, Any]] = {}
        for phase in self.score_phases:
            ref_phase = L.SCORER_PHASE[phase]
            templates = self.yaml.fixed_specs(phase)
            info: Dict[str, Any] = {"n_reference_clips": 0, "low_reference_sample": False,
                                    "reference_fallback": False, "fallback_reason": None,
                                    "source": None}
            values: List[Dict[str, float]] = []
            for c in ref_clips:
                b = c.bundles.get(phase)
                if b is None:
                    continue
                if self.exclude_low_res and (getattr(b, "quality_flags", None) or {}).get("low_resolution"):
                    continue
                values.append(clip_feature_values(b, phase))
            info["n_reference_clips"] = len(values)
            info["low_reference_sample"] = len(values) < L.LOW_REFERENCE_CLIPS

            specs, cinfo = calibrate_ranges(values, templates, self.pct, self.min_n)
            for key, rec in cinfo.items():
                CALIB_LOG.append({"phase": phase, "feature_key": key, "n_ref": len(ref_clips), **rec})

            if specs:
                models[phase] = self.builder.build_fixed(self.sport, ref_phase, specs)
                info["source"] = "nested_calibration"
            else:
                models[phase] = None
                info.update(source="unavailable", reference_fallback=True,
                            fallback_reason="không chỉ số nào đủ mẫu để hiệu chuẩn")
            flags[phase] = info
        return models, flags

    def _build_summary(self, *args, **kwargs):
        s = super()._build_summary(*args, **kwargs)
        s.setdefault("notes", {})
        s["notes"]["fixed_phase_leakage"] = (
            "NESTED: mọi pha (kể cả sprint_start) được hiệu chuẩn lại chỉ từ reference của từng "
            "fold; YAML V3.0 chỉ dùng làm danh sách chỉ số/đơn vị, không dùng min/max."
        )
        s["notes"]["calibration"] = f"P{self.pct[0]:g}-P{self.pct[1]:g}, min_n={self.min_n}, " \
                                    f"exclude_low_res={self.exclude_low_res}"
        return s


# ----------------------------------------------------------------------------
# Báo cáo độ ổn định của khoảng chuẩn
# ----------------------------------------------------------------------------
def stability_table(log: List[Dict[str, Any]], tolerance_of) -> pd.DataFrame:
    df = pd.DataFrame(log)
    if df.empty:
        return df
    df = df[~df["dropped"]]
    n_full = df["n_ref"].max()                    # lần naive = reference là toàn bộ clip
    full, folds = df[df["n_ref"] == n_full], df[df["n_ref"] < n_full]
    rows = []
    for (phase, key), g in folds.groupby(["phase", "feature_key"]):
        f = full[(full["phase"] == phase) & (full["feature_key"] == key)]
        tol = tolerance_of(key)
        lo_sd, hi_sd = g["lo"].std(ddof=1), g["hi"].std(ddof=1)
        full_lo = float(f["lo"].iloc[0]) if len(f) else float("nan")
        full_hi = float(f["hi"].iloc[0]) if len(f) else float("nan")
        yaml_lo, yaml_hi = float(g["yaml_lo"].iloc[0]), float(g["yaml_hi"].iloc[0])
        worst = max(lo_sd, hi_sd)
        rows.append({
            "phase": phase, "feature_key": key, "n_folds": len(g), "n_values_mean": g["n"].mean(),
            "lo_mean": g["lo"].mean(), "lo_sd": lo_sd, "lo_min": g["lo"].min(), "lo_max": g["lo"].max(),
            "hi_mean": g["hi"].mean(), "hi_sd": hi_sd, "hi_min": g["hi"].min(), "hi_max": g["hi"].max(),
            "full_lo": full_lo, "full_hi": full_hi, "yaml_lo": yaml_lo, "yaml_hi": yaml_hi,
            "delta_vs_yaml_lo": full_lo - yaml_lo, "delta_vs_yaml_hi": full_hi - yaml_hi,
            "tolerance": tol, "bound_sd_over_tol": worst / tol if tol else float("nan"),
            "verdict": "UNSTABLE" if tol and worst / tol > 0.5 else "stable",
        })
    return pd.DataFrame(rows).round(3)


def _write_reports(out_dir: Path, config_dir: str, sport: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(CALIB_LOG).round(3).to_csv(out_dir / "calibration_log.csv", index=False, encoding="utf-8")
    raw = L.SportYaml(Path(config_dir) / f"{sport}.yaml").raw
    tol_cfg = raw.get("tolerance") or {}
    overrides, default = tol_cfg.get("overrides") or {}, float(tol_cfg.get("default", 12.0))
    table = stability_table(CALIB_LOG, lambda k: float(overrides.get(k, default)))
    table.to_csv(out_dir / "calibration_stability.csv", index=False, encoding="utf-8")
    if table.empty:
        print("[nested] không có dữ liệu hiệu chuẩn để báo cáo độ ổn định")
        return
    cols = ["phase", "feature_key", "n_values_mean", "lo_mean", "lo_sd", "hi_mean", "hi_sd",
            "yaml_lo", "yaml_hi", "bound_sd_over_tol", "verdict"]
    print("\n=== Độ ổn định khoảng chuẩn qua các fold (UNSTABLE: SD cận > 0.5 x tolerance) ===")
    print(table[cols].to_string(index=False))
    print(f"\nChi tiết: {out_dir / 'calibration_stability.csv'}")


def main(argv: Optional[Sequence[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--include-low-res" in argv:                      # thí nghiệm: dùng cả clip low-res để hiệu chuẩn
        argv.remove("--include-low-res")
        NestedLosoEvaluator.exclude_low_res = False
    if "--output-dir" not in argv:
        argv += ["--output-dir", "output/loso_nested_all" if not NestedLosoEvaluator.exclude_low_res
                 else "output/loso_nested"]
    args = L.build_arg_parser().parse_args(argv)
    CALIB_LOG.clear()
    original = L.LosoCvEvaluator
    L.LosoCvEvaluator = NestedLosoEvaluator    # L.main() tra cứu tên này lúc chạy
    try:
        code = L.main(argv)
    finally:
        L.LosoCvEvaluator = original
    _write_reports(Path(args.output_dir), args.config_dir, args.sport)
    return code


if __name__ == "__main__":
    sys.exit(main())