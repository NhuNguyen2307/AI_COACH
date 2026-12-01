"""F1 — Khả năng BẮT LỖI của phản hồi: MDE (lệch nhỏ nhất bắt được >= 80% clip), false alarm, crosstalk, cùng CI bootstrap theo clip.

Dùng stage5_eval.synthetic_perturbation (làm lệch khớp có chủ đích ±10/20/30°, nested LOSO). Giới hạn đã nêu trong module gốc:
nhiễu loạn là xoay 2D điểm, không mô phỏng lỗi pose thật. Thử nghiệm cache trong assessment/_cache/perturbation (dùng chung với A5).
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
TITLE = "F1: MDE / false alarm / crosstalk của phản hồi"
FLAG = 60.0


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "f1_perturbation_mde")
    doses = [float(d) for d in env.cfg_get(cfg, "f1.doses", [-30, -20, -10, 0, 10, 20, 30])]
    trials, warns = perturb.ensure_trials(doses, use_cache=not args.no_cache)
    if trials is None or len(trials) == 0:
        return report.no_data("F1", out, "không chạy được thử nghiệm nhiễu loạn.", "Cần pose cache + phases (+front_leg_override) + data/raw_videos/COACH. " + "; ".join(warns[:3]))
    from stage5_eval.synthetic_perturbation import summarize
    sm = summarize(trials)
    report.save_df(trials, out / "f1_trials.csv"); report.save_df(sm, out / "f1_summary.csv")
    n_boot = 300 if args.quick else 1000
    ci_rows = []
    for (ph, k), g in trials.groupby(["phase", "feature_key"]):
        for dose, gd in g[(g.dose != 0) & g.effective].groupby("dose"):
            v = (gd.score.to_numpy() < FLAG).astype(float)
            est, lo, hi = S.bootstrap_ci(lambda i, v=v: v[i].mean(), len(v), n_boot, seed=args.seed)
            ci_rows.append({"phase": ph, "feature": k, "dose": dose, "n_clips": len(v), "detect_rate": est, "ci_lo": lo, "ci_hi": hi})
    ci = pd.DataFrame(ci_rows)
    report.save_df(ci, out / "f1_detection_ci.csv")
    mde = pd.concat([sm.get("MDE_up_deg"), sm.get("MDE_down_deg")]) if "MDE_up_deg" in sm else pd.Series(dtype=float)
    finite = mde[np.isfinite(mde)]
    n_undetect = int((~np.isfinite(mde)).sum())
    crit = [report.criterion("MDE lớn nhất trong các chỉ số bắt được (độ)", float(finite.max()) if len(finite) else np.nan, "<=", env.cfg_get(cfg, "f1.mde_max_deg", 20.0)),
            report.criterion("Số hướng/chỉ số KHÔNG bắt được ở liều tối đa", float(n_undetect), "<=", 0.0, "MDE = vô cực: hệ thống không phát hiện được lỗi loại này"),
            report.criterion("False alarm lớn nhất (clip HLV chưa làm lệch)", float(sm.false_alarm_rate.max()), "<=", env.cfg_get(cfg, "f1.false_alarm_max", .10)),
            report.criterion("Crosstalk lớn nhất (điểm các chỉ số khác tụt khi lệch 20°)", float(sm.crosstalk_drop_at_20.max()), "<=", env.cfg_get(cfg, "f1.crosstalk_max", 5.0))]
    return report.finish("f1_perturbation_mde", out, {"n_trials": len(trials), "undetectable_directions": n_undetect}, crit, args.seed, report.md_table(sm), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
