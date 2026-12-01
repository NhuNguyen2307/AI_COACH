"""perturb.py — chạy (hoặc đọc cache) thử nghiệm nhiễu loạn tổng hợp của stage5_eval.synthetic_perturbation.

Dùng chung cho A5 (đơn điệu / đáp ứng liều) và F1 (MDE, false alarm, crosstalk) để chỉ chạy MỘT lần.
Nhiễu loạn là xoay điểm 2D (giới hạn đã nêu trong docstring của module gốc).
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import pandas as pd

from . import env


def ensure_trials(doses: Sequence[float], phases: Sequence[str] = ("vao_cho", "static", "sprint_start"),
                  use_cache: bool = True, extra_argv: Optional[List[str]] = None) -> Tuple[pd.DataFrame, List[str]]:
    env.setup()
    key = f"{env.md5_of(env.SPORT_YAML)}_{'_'.join(str(int(d)) for d in doses)}"[:60]
    cache = env.CACHE_DIR / "perturbation" / f"trials_{key}.csv"
    if use_cache and cache.exists():
        return pd.read_csv(cache), []
    import numpy as np
    from stage5_eval import loso_cv_eval as L
    from stage5_eval import synthetic_perturbation as SP
    p = L.build_arg_parser()
    p.add_argument("--doses", nargs="+", type=float, default=list(doses))
    argv = ["--phases", *phases, "--output-dir", str(cache.parent), "--no-plots"] + (extra_argv or [])
    args = p.parse_args(argv)
    args.doses = list(doses)
    trials, warns = SP.run(args)
    if len(trials):
        cache.parent.mkdir(parents=True, exist_ok=True)
        trials.to_csv(cache, index=False)
    return trials, warns
