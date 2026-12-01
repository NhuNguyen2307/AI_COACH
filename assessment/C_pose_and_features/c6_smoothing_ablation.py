"""C6 — Ảnh hưởng của làm mượt tín hiệu: có/không SignalSmoother (và biến thể) lên điểm và độ rung góc.

Biến thể: baseline (smoother của app) | none (bỏ smoother) | double (smoothing 2 lần — đúng tình huống dùng data/pose_cache).
Đo |Δ điểm|, độ rung (SD sai phân bậc 1) của góc gối trước trong pha static, và độ dịch launch_frame (ms).
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, report, scoring, stats as S      # noqa: E402
from assess_lib.dispatch import load_runs                                # noqa: E402

env.setup()
TITLE = "C6: Ảnh hưởng của làm mượt tín hiệu (smoothing)"


class _Identity:
    def process(self, seq):
        return list(seq)


class _Twice:
    def __init__(self, inner):
        self.inner = inner

    def process(self, seq):
        return self.inner.process(self.inner.process(seq))


def jitter(run, key="knee_front"):
    b = run.sub_bundles.get("static")
    if b is None:
        return np.nan
    df = b.normalized_df
    col = f"angle_{key}"
    ss = b.static_summary
    if col not in df.columns or ss is None:
        return np.nan
    v = df[(df.frame_idx >= ss.segment_start_frame) & (df.frame_idx <= ss.segment_end_frame)][col].dropna().to_numpy()
    return float(np.std(np.diff(v))) if len(v) > 3 else np.nan


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "c6_smoothing_ablation")
    cl, runs, pipe = load_runs(args, "coach")
    if len(runs) < 3:
        return report.no_data("C6", out, "chưa đủ clip.", "Cần >= 3 clip HLV.")
    orig = pipe.smoother
    rows = []
    try:
        for name, sm in (("none", _Identity()), ("double", _Twice(orig))):
            pipe.smoother = sm
            for c in cl:
                seq, src = scoring.ensure_tracked(c, pipe, allow_extract=not args.no_extract)
                r = scoring.run_clip(C.ClipInfo(**{**c.__dict__, "stem": f"{c.stem}__{name}"}), pipe, seq=seq, seq_source=src, fps=c.fps, use_cache=False)
                b = runs[c.stem]
                rows.append({"variant": name, "stem": c.stem, "overall_base": b.overall, "overall_var": r.overall,
                             "abs_delta": abs(r.overall - b.overall), "jitter_base": jitter(b), "jitter_var": jitter(r),
                             "launch_shift_ms": (r.launch.get("t_s", np.nan) - b.launch.get("t_s", np.nan)) * 1000 if r.launch and b.launch else np.nan})
    finally:
        pipe.smoother = orig
    d = pd.DataFrame(rows)
    report.save_df(d, out / "c6_per_clip.csv")
    tab = d.groupby("variant").agg(n=("stem", "count"), mean_abs_delta=("abs_delta", "mean"), max_abs_delta=("abs_delta", "max"),
                                   jitter_base=("jitter_base", "mean"), jitter_var=("jitter_var", "mean"),
                                   mean_abs_launch_shift_ms=("launch_shift_ms", lambda x: float(np.nanmean(np.abs(x))))).reset_index()
    tab["spearman"] = [S.spearman(d[d.variant == v].overall_base, d[d.variant == v].overall_var)[0] for v in tab.variant]
    report.save_df(tab, out / "c6_summary.csv")
    thr = float(env.cfg_get(cfg, "c6.abs_delta_max", 3.0))
    crit = [report.criterion(f"|Δ điểm| TB khi smoothing 2 lần", float(tab.loc[tab.variant == "double", "mean_abs_delta"].iloc[0]), "<=", thr,
                             "đo rủi ro khi dùng data/pose_cache (đã smoothing) thay cho pose tracked"),
            report.criterion(f"|Δ điểm| TB khi bỏ smoothing", float(tab.loc[tab.variant == "none", "mean_abs_delta"].iloc[0]), "<=", thr)]
    return report.finish("c6_smoothing_ablation", out, {"n": len(runs)}, crit, args.seed, report.md_table(tab), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
