"""E4 — Độ bền theo góc quay, tỉ lệ (scale) và nhiễu Gauss (proxy cho ánh sáng/che khuất), đo trên ĐIỂM TỔNG của đường app.

Khác robustness_eval.py gốc: biến đổi áp lên chuỗi tracked rồi chạy Pipeline đầy đủ -> trả lời 'điểm tổng lệch bao nhiêu'.
Giới hạn: nhiễu Gauss chỉ là proxy cho ánh sáng; góc quay là phép co x theo cos (không phải render 3D).
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, report, scoring, seqtools      # noqa: E402
from assess_lib.dispatch import load_runs                              # noqa: E402

env.setup()
TITLE = "E4: Độ bền theo góc quay / scale / nhiễu Gauss"


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "e4_robustness_ablation")
    cl, runs, pipe = load_runs(args, "coach")
    if len(runs) < 3:
        return report.no_data("E4", out, "chưa đủ clip.", "Cần >= 3 clip HLV.")
    rng = env.set_seed(args.seed)
    conds = [("view_angle", a, lambda s, a=a: seqtools.view_angle(s, a)) for a in env.cfg_get(cfg, "e4.view_angles", [15, 30, 45]) if a]
    conds += [("scale", f, lambda s, f=f: seqtools.rescale(s, f)) for f in env.cfg_get(cfg, "e4.scales", [.7, 1.5]) if f != 1.0]
    n_seeds = 2 if args.quick else int(env.cfg_get(cfg, "e4.noise_seeds", 5))
    rows = []
    for c in cl:
        base = runs[c.stem]
        seq, src = scoring.ensure_tracked(c, pipe, allow_extract=not args.no_extract)
        todo = [(k, v, [fn]) for k, v, fn in conds]
        for sg in [x for x in env.cfg_get(cfg, "e4.noise_px", [2, 5, 10]) if x]:
            todo.append(("noise_px", sg, [lambda s, sg=sg, i=i: seqtools.add_noise(s, sg, np.random.default_rng(args.seed + i)) for i in range(n_seeds)]))
        for kind, val, fns in todo:
            for j, fn in enumerate(fns):
                try:
                    r = scoring.run_clip(C.ClipInfo(**{**c.__dict__, "stem": f"{c.stem}__{kind}{val}_{j}"}), pipe, seq=fn(seq), seq_source=src, fps=c.fps, phases_path=c.phases_path, use_cache=False)
                except Exception as e:  # noqa: BLE001
                    print("  lỗi", c.stem, kind, val, e); continue
                rows.append({"stem": c.stem, "kind": kind, "value": val, "rep": j, "overall_base": base.overall, "overall": r.overall,
                             "drift": r.overall - base.overall, "abs_drift": abs(r.overall - base.overall)})
    d = pd.DataFrame(rows)
    report.save_df(d, out / "e4_trials.csv")
    tab = d.groupby(["kind", "value"]).agg(n=("abs_drift", "count"), mean_drift=("drift", "mean"), mean_abs_drift=("abs_drift", "mean"),
                                           p90_abs_drift=("abs_drift", lambda x: float(np.nanpercentile(x, 90))), max_abs_drift=("abs_drift", "max")).reset_index()
    tol = float(env.cfg_get(cfg, "e4.drift_tolerance", 15.0))
    tab["frac_over_tolerance"] = [float((d[(d.kind == r.kind) & (d.value == r.value)].abs_drift > tol).mean()) for r in tab.itertuples()]
    report.save_df(tab, out / "e4_summary.csv")
    crit = [report.criterion(f"|Δ điểm| p90 tệ nhất (ngưỡng {tol})", float(tab.p90_abs_drift.max()), "<=", tol)]
    return report.finish("e4_robustness_ablation", out, {"n_trials": len(d)}, crit, args.seed, report.md_table(tab), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
