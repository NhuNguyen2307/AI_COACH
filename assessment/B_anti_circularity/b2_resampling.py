"""B2 — Resampling bộ HLV chuẩn: bốc ngẫu nhiên k/N clip, hiệu chuẩn lại P10-P90, chấm các clip còn lại, so với bộ gốc.

Hai câu hỏi:
  (1) Xếp hạng có ổn định không?  -> Spearman giữa điểm (bộ bốc) và điểm (bộ gốc) trên các clip ngoài bộ bốc.
  (2) Bộ gốc có 'điển hình' không? -> với mỗi clip ngoài bộ gốc, điểm theo bộ gốc có nằm trong khoảng 95% của
      phân bố điểm qua các lần bốc (clip không thuộc lần bốc) hay không (tỉ lệ bao phủ).
"""
from __future__ import annotations

import sys
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import calib, clips as C, env, report, scoring, stats as S      # noqa: E402
from assess_lib.dispatch import load_runs                                       # noqa: E402

env.setup()
TITLE = "B2: Resampling bộ HLV chuẩn"


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--n-draws", type=int, default=None)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "b2_resampling")
    _, runs, pipe = load_runs(args, "coach")
    R = list(runs.values())
    pool_ids = set(C.calibration_ids(cfg))
    orig = [r for r in R if r.hlv_id in pool_ids]
    k = int(env.cfg_get(cfg, "b2.k", 8))
    if len(orig) < 3 or len(R) <= k + 2:
        return report.no_data("B2", out, f"nhóm chuẩn khớp {len(orig)} clip, tổng {len(R)} clip (cần k+3).",
                              "Kiểm tra calibration.pool_hlv_ids trong config/assessment_config.yaml khớp tên HLV (HLV01...).")
    pct = tuple(env.cfg_get(cfg, "calibration.percentiles", [10, 90]))
    min_n = min(int(env.cfg_get(cfg, "calibration.min_n", 6)), len(orig) - 1)
    base = scoring.default_refs(pipe)
    m_orig = calib.nested_refs(calib.calibrate_models(orig, pct, min_n), base)
    s_orig = {r.stem: scoring.rescore(r, m_orig, pipe.plugin)[0] for r in R}
    s_yaml = {r.stem: r.overall for r in R}
    n_draws = args.n_draws or (60 if args.quick else int(env.cfg_get(cfg, "b2.n_draws", 1000)))
    rng = env.set_seed(args.seed)
    n = len(R)
    draws = set()
    while len(draws) < n_draws:
        draws.add(tuple(sorted(rng.choice(n, k, replace=False).tolist())))
    per_clip: dict = {r.stem: [] for r in R}
    rows = []
    for d in sorted(draws):
        ids = set(d)
        m = calib.nested_refs(calib.calibrate_models([R[i] for i in d], pct, min(min_n, k - 1)), base)
        test = [R[i] for i in range(n) if i not in ids]
        sc = {r.stem: scoring.rescore(r, m, pipe.plugin)[0] for r in test}
        for s, v in sc.items():
            per_clip[s].append(v)
        a = [s_orig[r.stem] for r in test]; b = [sc[r.stem] for r in test]
        ra = S.rank_agreement(a, b)
        rows.append({"draw": ",".join(R[i].hlv_id for i in d), "n_test": len(test), "spearman_vs_orig": ra["spearman"],
                     "mean_abs_delta": ra["mean_abs_delta"], "mean_score_test": float(np.nanmean(b)),
                     "overlap_with_orig": len(ids & {i for i, r in enumerate(R) if r.hlv_id in pool_ids})})
    dr = pd.DataFrame(rows)
    report.save_df(dr, out / "b2_draws.csv")
    cov_rows = []
    for r in R:
        v = np.array([x for x in per_clip[r.stem] if np.isfinite(x)])
        if len(v) < 20:
            continue
        lo, hi = np.percentile(v, [2.5, 97.5])
        cov_rows.append({"stem": r.stem, "in_orig_set": r.hlv_id in pool_ids, "score_orig": s_orig[r.stem],
                         "score_yaml": s_yaml[r.stem], "draw_mean": v.mean(), "draw_lo": lo, "draw_hi": hi,
                         "orig_inside_95": bool(lo <= s_orig[r.stem] <= hi), "n_draws_used": len(v)})
    cov = pd.DataFrame(cov_rows)
    report.save_df(cov, out / "b2_per_clip_coverage.csv")
    outside = cov[~cov.in_orig_set] if len(cov) else cov
    res = {"n_clips": n, "k": k, "n_draws": len(draws), "orig_set": [r.hlv_id for r in orig],
           "spearman_mean": float(dr.spearman_vs_orig.mean()), "spearman_p05": float(dr.spearman_vs_orig.quantile(.05)),
           "frac_draws_spearman_ge_0.9": float((dr.spearman_vs_orig >= .9).mean()),
           "mean_abs_delta_mean": float(dr.mean_abs_delta.mean()),
           "orig_set_coverage_outside": float(outside.orig_inside_95.mean()) if len(outside) else float("nan"),
           "yaml_vs_orig_spearman": S.spearman([s_yaml[r.stem] for r in R], [s_orig[r.stem] for r in R])[0]}
    plt = report.plt()
    if plt is not None:
        fig, ax = plt.subplots(1, 2, figsize=(10, 4))
        ax[0].hist(dr.spearman_vs_orig.dropna(), bins=20); ax[0].axvline(.9, color="r", ls="--"); ax[0].set(title="Spearman vs bộ gốc", xlabel="rho")
        ax[1].hist(dr.mean_score_test.dropna(), bins=20); ax[1].set(title="Điểm TB clip kiểm tra", xlabel="điểm")
        report.savefig(fig, out / "b2_distributions.png")
    crit = [report.criterion("Spearman trung bình (bộ bốc vs bộ gốc)", res["spearman_mean"], ">=", env.cfg_get(cfg, "b2.spearman_mean_min", .9)),
            report.criterion("Bộ gốc nằm trong khoảng 95% (tỉ lệ clip)", res["orig_set_coverage_outside"], ">=", env.cfg_get(cfg, "b2.original_in_interval", .95))]
    return report.finish("b2_resampling", out, res, crit, args.seed, report.md_table(cov), {"n_draws": len(draws)}, TITLE)


if __name__ == "__main__":
    sys.exit(run())
