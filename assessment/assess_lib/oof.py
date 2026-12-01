"""oof.py — đọc báo cáo OOF của tools/training/eval_oof.py (reports/oof_<tag>.json) và tính sai số biên theo mili-giây."""
from __future__ import annotations

import glob
import json
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from . import env


def find_reports(pattern: str = "reports/oof_*.json") -> List[Path]:
    return sorted(Path(p) for p in glob.glob(str(env.PROJECT_ROOT / pattern)))


def load(path: Path) -> dict:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    d["_path"] = str(path)
    d["_tag"] = Path(path).stem.replace("oof_", "")
    return d


def long_table(rep: dict) -> pd.DataFrame:
    """Mỗi dòng = 1 (clip, biên): diff_frames (dự đoán − nhãn tay), diff_ms, missed."""
    rows = []
    for r in rep["per_clip"]:
        for b, d in r["diffs"].items():
            rows.append({"tag": rep["_tag"], "stem": r["stem"], "person": r["person"], "fps": r["fps"], "boundary": b,
                         "missed": d is None, "diff_frames": np.nan if d is None else float(d),
                         "diff_ms": np.nan if d is None else float(d) / r["fps"] * 1000.0})
    return pd.DataFrame(rows)


def hit_rate(df: pd.DataFrame, tol_ms: float) -> float:
    """Biên bị bỏ sót tính là SAI (giống eval_oof)."""
    if len(df) == 0:
        return float("nan")
    return float(((df.diff_ms.abs() <= tol_ms) & ~df.missed).mean())


def clip_scores(df: pd.DataFrame, tol_ms: float) -> pd.Series:
    return df.groupby("stem").apply(lambda g: hit_rate(g, tol_ms), include_groups=False)


def summarize(df: pd.DataFrame, tols_ms) -> Dict[str, float]:
    ok = df[~df.missed]
    out = {"n_boundaries": len(df), "n_missed": int(df.missed.sum()), "bias_ms": float(ok.diff_ms.mean()) if len(ok) else np.nan,
           "mae_ms": float(ok.diff_ms.abs().mean()) if len(ok) else np.nan,
           "median_abs_ms": float(ok.diff_ms.abs().median()) if len(ok) else np.nan,
           "p90_abs_ms": float(ok.diff_ms.abs().quantile(.9)) if len(ok) else np.nan}
    for t in tols_ms:
        out[f"within_{int(t)}ms"] = hit_rate(df, t)
    return out
