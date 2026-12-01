"""A5 — Đáp ứng liều: điểm giảm thế nào khi lệch khớp tăng 5/10/20/30 độ?

CẢNH BÁO (đúng như docstring synthetic_perturbation.py): điểm là hàm ĐÃ BIẾT của khoảng cách ra ngoài [min,max]
nên 'điểm giảm đơn điệu' hiển nhiên đúng, KHÔNG phải bằng chứng hợp lệ. Mục này vì vậy báo cáo thêm:
  - fidelity: lệch đặt d độ thì pipeline ĐO ra lệch bao nhiêu (độ dốc ~1)
  - d50 / d80: liều làm điểm trung bình xuống 50 / 80 (so với dung sai YAML)
  - tỉ lệ clip có đường cong không tăng (kiểm tra sanity, không phải bằng chứng)
Dữ liệu: dùng chung thử nghiệm nhiễu loạn với F1 (cache trong assessment/_cache/perturbation).
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import env, perturb, report, stats as S      # noqa: E402

env.setup()
TITLE = "A5: Đáp ứng liều khi lệch khớp (sanity + fidelity)"


def interp_dose(doses, means, level):
    d, m = np.asarray(doses, float), np.asarray(means, float)
    for i in range(1, len(d)):
        if m[i - 1] >= level > m[i]:
            return float(d[i - 1] + (m[i - 1] - level) / (m[i - 1] - m[i]) * (d[i] - d[i - 1]))
    return float("nan")


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "a5_monotonicity")
    doses = sorted({float(d) for d in env.cfg_get(cfg, "f1.doses", [-30, -20, -10, 0, 10, 20, 30])})
    trials, warns = perturb.ensure_trials(doses, use_cache=not args.no_cache)
    if trials is None or len(trials) == 0:
        return report.no_data("A5", out, "không chạy được thử nghiệm nhiễu loạn (thiếu pose cache/phases?).",
                              "Cần data/pose_cache, data/phases (+front_leg_override) và data/raw_videos/COACH/*.mp4; xem cảnh báo: " + "; ".join(warns[:3]))
    plt = report.plt()
    rows, mono = [], []
    tol_of = lambda k: np.nan
    try:
        from assess_lib import calib
        tol_of = calib.tolerance_of
    except Exception:  # noqa: BLE001
        pass
    for (phase, key), g in trials.groupby(["phase", "feature_key"]):
        for sign, label in ((1, "tăng góc"), (-1, "giảm góc")):
            sub = g[(np.sign(g.dose) == sign) | (g.dose == 0)]
            mean_by = sub.groupby(sub.dose.abs()).score.mean().sort_index()
            rho, _ = S.spearman(sub.dose.abs(), sub.score)
            per_clip_ok = []
            for _, gc in sub.groupby("clip_id"):
                s = gc.assign(_a=gc.dose.abs()).sort_values("_a").score.values
                per_clip_ok.append(bool(np.all(np.diff(s) <= 1e-6)))
            eff = g[(np.sign(g.dose) == sign) & g.effective]
            tol = tol_of(key)
            rows.append({"phase": phase, "feature": key, "direction": label, "tolerance_yaml": tol,
                         "spearman_absdose_vs_score": rho, "frac_clips_nonincreasing": float(np.mean(per_clip_ok)) if per_clip_ok else np.nan,
                         "d50_deg": interp_dose(mean_by.index, mean_by.values, 50), "d80_deg": interp_dose(mean_by.index, mean_by.values, 80),
                         "ref_d50_if_at_edge(1.177*tol)": 1.177 * tol if np.isfinite(tol) else np.nan,
                         "fidelity_slope": float(np.polyfit(eff.dose.abs(), eff.realized.abs(), 1)[0]) if len(eff) >= 3 else np.nan,
                         "effective_trials": f"{len(eff)}/{int(((np.sign(g.dose) == sign)).sum())}"})
            if plt is not None:
                mono.append((phase, key, label, mean_by))
    tab = pd.DataFrame(rows)
    report.save_df(tab, out / "a5_dose_response.csv")
    if plt is not None and mono:
        fig, ax = plt.subplots(figsize=(7, 4.5))
        for ph, k, lab, m in mono:
            ax.plot(m.index, m.values, marker="o", label=f"{ph}.{k} ({lab})")
        ax.axhline(60, color="r", ls="--", lw=1); ax.set(xlabel="|lệch| (độ)", ylabel="điểm TB"); ax.legend(fontsize=6)
        report.savefig(fig, out / "a5_dose_response.png")
    crit = [report.criterion("Fidelity trung vị (độ dốc đo/đặt)", float(tab.fidelity_slope.median()), ">=", 0.7, "kiểm tra chuỗi keypoint->góc->điểm"),
            report.criterion("Tỉ lệ clip không tăng (sanity)", float(tab.frac_clips_nonincreasing.mean()), ">=", 0.95, "đúng theo thiết kế, không phải bằng chứng")]
    return report.finish("a5_monotonicity", out, {"n_trials": len(trials), "warnings": warns[:10]}, crit, args.seed, report.md_table(tab), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
