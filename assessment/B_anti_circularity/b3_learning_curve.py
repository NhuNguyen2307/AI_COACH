"""B3 — Learning curve của khoảng chuẩn: cần BAO NHIÊU HLV chuẩn (k) thì khoảng chuẩn và điểm hội tụ?

Với mỗi k: bốc ngẫu nhiên k clip, hiệu chuẩn P10-P90, chấm các clip còn lại. Đo:
  - độ lệch chuẩn của cận min/max giữa các lần bốc, chia cho dung sai YAML (UNSTABLE nếu > ngưỡng, như nested_loso)
  - điểm TB trên clip kiểm tra và chênh so với hiệu chuẩn bằng TOÀN BỘ clip
k* = k nhỏ nhất mà mọi chỉ số ổn định và điểm TB thay đổi <= ngưỡng so với k lớn nhất.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import calib, env, report, scoring, stats as S      # noqa: E402
from assess_lib.dispatch import load_runs                           # noqa: E402

env.setup()
TITLE = "B3: Learning curve của khoảng chuẩn theo số HLV chuẩn"


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "b3_learning_curve")
    _, runs, pipe = load_runs(args, "coach")
    R = list(runs.values())
    ks = [k for k in env.cfg_get(cfg, "b3.k_values", [3, 5, 8, 12]) if k <= len(R) - 3]
    if len(ks) < 3:
        return report.no_data("B3", out, f"chỉ {len(R)} clip, không đủ để vẽ learning curve.", "Cần >= ~10 clip HLV.")
    pct = tuple(env.cfg_get(cfg, "calibration.percentiles", [10, 90]))
    n_draws = 20 if args.quick else int(env.cfg_get(cfg, "b3.n_draws", 200))
    rng = env.set_seed(args.seed)
    base = scoring.default_refs(pipe)
    full_log: list = []
    m_full = calib.nested_refs(calib.calibrate_models(R, pct, 3, log=full_log), base)
    s_full = {r.stem: scoring.rescore(r, m_full, pipe.plugin)[0] for r in R}
    rows, bound_rows = [], []
    for k in ks:
        log, mean_scores, deltas, rhos = [], [], [], []
        for d in range(n_draws):
            idx = rng.choice(len(R), k, replace=False)
            ids = set(idx.tolist())
            m = calib.nested_refs(calib.calibrate_models([R[i] for i in idx], pct, min(3, k), log=log, tag=str(d)), base)
            test = [R[i] for i in range(len(R)) if i not in ids]
            sc = [scoring.rescore(r, m, pipe.plugin)[0] for r in test]
            ref = [s_full[r.stem] for r in test]
            mean_scores.append(np.nanmean(sc)); deltas.append(np.nanmean(np.abs(np.array(sc) - np.array(ref))))
            rhos.append(S.spearman(sc, ref)[0])
        lg = pd.DataFrame(log)
        lg = lg[~lg.dropped] if len(lg) else lg
        worst = 0.0
        for (ph, key), g in (lg.groupby(["phase", "feature_key"]) if len(lg) else []):
            tol = calib.tolerance_of(key, pipe.plugin)
            ratio = max(g.lo.std(ddof=1), g.hi.std(ddof=1)) / tol if tol and len(g) > 2 else np.nan
            worst = np.nanmax([worst, ratio])
            bound_rows.append({"k": k, "phase": ph, "feature": key, "n_draws_ok": len(g), "lo_sd": g.lo.std(ddof=1), "hi_sd": g.hi.std(ddof=1), "tol": tol, "sd_over_tol": ratio})
        rows.append({"k": k, "mean_score_test": float(np.nanmean(mean_scores)), "sd_mean_score": float(np.nanstd(mean_scores, ddof=1)),
                     "mean_abs_delta_vs_full": float(np.nanmean(deltas)), "spearman_vs_full": float(np.nanmean(rhos)),
                     "worst_bound_sd_over_tol": worst})
    lc = pd.DataFrame(rows)
    report.save_df(lc, out / "b3_learning_curve.csv")
    report.save_df(pd.DataFrame(bound_rows), out / "b3_bound_stability.csv")
    thr_b, thr_m = env.cfg_get(cfg, "b3.bound_sd_over_tol_max", .5), env.cfg_get(cfg, "b3.mean_score_change_max", 1.0)
    final = lc.mean_score_test.iloc[-1]
    ok = lc[(lc.worst_bound_sd_over_tol <= thr_b) & ((lc.mean_score_test - final).abs() <= thr_m)]
    kstar = float(ok.k.iloc[0]) if len(ok) else float("nan")
    plt = report.plt()
    if plt is not None:
        fig, ax = plt.subplots(1, 2, figsize=(10, 4))
        ax[0].errorbar(lc.k, lc.mean_score_test, yerr=lc.sd_mean_score, marker="o"); ax[0].set(xlabel="k HLV chuẩn", ylabel="điểm TB clip kiểm tra")
        ax[1].plot(lc.k, lc.worst_bound_sd_over_tol, marker="o"); ax[1].axhline(thr_b, color="r", ls="--"); ax[1].set(xlabel="k", ylabel="SD cận / dung sai (xấu nhất)")
        report.savefig(fig, out / "b3_learning_curve.png")
    crit = [report.criterion("k* hội tụ (số HLV tối thiểu)", kstar, "<=", float(env.cfg_get(cfg, "calibration.min_n", 8)) + 4, "so với cỡ nhóm chuẩn hiện dùng")]
    return report.finish("b3_learning_curve", out, {"k_star": kstar, "n_draws": n_draws, "ks": ks}, crit, args.seed, report.md_table(lc), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
