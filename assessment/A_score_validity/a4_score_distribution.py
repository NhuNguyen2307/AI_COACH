"""A4 — Phân bố điểm, ceiling effect, khả năng phân biệt của từng pha/chỉ số.

Vì sao: điểm hệ thống gần hằng số (vd 99-100 ở 8 HLV chuẩn) => Spearman/ICC mất ý nghĩa và hội đồng nghi 'chấm trên dữ liệu đã hiệu chuẩn'.
Báo cáo: thống kê mô tả theo lớp (toàn bộ / ngoài nhóm chuẩn / trong nhóm chuẩn / độ phân giải), tỉ lệ >=95 điểm (ceiling),
tỉ lệ <60 (rớt), cờ CEILING/MASS_FAIL/MISSING theo từng chỉ số (cùng quy ước tools/report/summarize_app_demo.py).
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
TITLE = "A4: Phân bố điểm + ceiling effect"


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "a4_score_distribution")
    _, runs, _ = load_runs(args, "all")
    pool = set(C.calibration_ids(cfg))
    ceil, ceil_frac = float(env.cfg_get(cfg, "a4.ceiling_score", 95)), float(env.cfg_get(cfg, "a4.ceiling_fraction_max", .9))
    df = scoring.overall_table(runs)
    df["in_calibration"] = df.hlv.isin(pool)
    report.save_df(df, out / "a4_scores.csv")
    layers = {"all_coach": df[df.group == "coach"], "outside_calibration": df[(df.group == "coach") & ~df.in_calibration],
              "calibration": df[(df.group == "coach") & df.in_calibration], "normal_res": df[(df.group == "coach") & ~df.low_res],
              "low_res": df[(df.group == "coach") & df.low_res]}
    rows = []
    for ln, d in layers.items():
        for col in ["overall"] + [f"score_{p}" for p in C.ALL_PHASES]:
            v = d[col].dropna().values
            if len(v) == 0:
                continue
            rows.append({"layer": ln, "measure": col, **S.summarize(v), "frac_ge_ceiling": float((v >= ceil).mean()),
                         "frac_lt_warn": float((v < 60).mean())})
    dist = pd.DataFrame(rows)
    report.save_df(dist, out / "a4_distribution.csv")
    # cờ theo chỉ số
    frows = []
    for ph in C.ALL_PHASES:
        keys = sorted({k for r in runs.values() for k, f in r.features.get(ph, {}).items() if not f["info"]})
        for k in keys:
            sc = [r.features[ph][k]["score"] for r in runs.values() if r.group == "coach" and k in r.features.get(ph, {})]
            tot = sum(1 for r in runs.values() if r.group == "coach")
            v = np.array([x for x in sc if np.isfinite(x)])
            miss = (tot - len(v)) / max(tot, 1)
            fl = []
            if len(v) and (v >= ceil).mean() >= ceil_frac: fl.append("CEILING")
            if len(v) and (v < 60).mean() >= .5: fl.append("MASS_FAIL")
            if miss > .25: fl.append("MISSING")
            frows.append({"phase": ph, "feature": k, "n_valid": len(v), "miss_frac": miss, "mean": v.mean() if len(v) else np.nan,
                          "sd": v.std(ddof=1) if len(v) > 1 else np.nan, "frac_ge_ceiling": (v >= ceil).mean() if len(v) else np.nan,
                          "frac_lt60": (v < 60).mean() if len(v) else np.nan, "flag": ",".join(fl)})
    ft = pd.DataFrame(frows)
    report.save_df(ft, out / "a4_feature_flags.csv")
    plt = report.plt()
    if plt is not None:
        fig, ax = plt.subplots(1, 2, figsize=(11, 4))
        ax[0].hist(df[df.group == "coach"].overall.dropna(), bins=15); ax[0].set(title="Điểm tổng (HLV)", xlabel="điểm")
        cols = [f"score_{p}" for p in C.PHASES]
        ax[1].boxplot([df[c].dropna() for c in cols]); ax[1].set_xticks(range(1, len(cols) + 1)); ax[1].set_xticklabels(list(C.PHASES)); ax[1].set(title="Điểm theo pha")
        report.savefig(fig, out / "a4_distribution.png")
    ov = layers["all_coach"].overall.dropna()
    crit = [report.criterion("SD điểm tổng (toàn bộ HLV)", float(ov.std(ddof=1)) if len(ov) > 1 else np.nan, ">=", env.cfg_get(cfg, "a4.overall_sd_min", 5.0),
                             "SD quá nhỏ = ceiling effect: ICC/Spearman mất ý nghĩa"),
            report.criterion("Tỉ lệ clip >= ngưỡng ceiling (toàn bộ HLV)", float((ov >= ceil).mean()) if len(ov) else np.nan, "<=", ceil_frac)]
    body = report.md_table(dist[dist.measure == "overall"]) + "\n**Cờ theo chỉ số**\n\n" + report.md_table(ft)
    return report.finish("a4_score_distribution", out, {"layers": {k: len(v) for k, v in layers.items()}}, crit, args.seed, body, title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
