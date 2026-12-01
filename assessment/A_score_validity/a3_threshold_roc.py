"""A3 — ROC-AUC, độ nhạy/đặc hiệu và bảng nhầm lẫn 2x2 tại ngưỡng cảnh báo (mặc định 60).

Chuẩn vàng: HLV (TB các người chấm) < ngưỡng  =>  'không đạt' (lớp dương). Hệ thống dự đoán 'không đạt' khi điểm < ngưỡng.
Báo cáo thêm: quét ngưỡng 40..80, ngưỡng Youden, từng pha. Nếu HLV không có clip nào < ngưỡng (một lớp) -> báo suy biến.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, report, stats as S      # noqa: E402
from assess_lib.dispatch import load_runs                       # noqa: E402

env.setup()
TITLE = "A3: ROC-AUC + sens/spec + bảng nhầm lẫn 2x2 tại ngưỡng cảnh báo"


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--annotators", nargs="*", default=None)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "a3_threshold_roc")
    ann = args.annotators or env.cfg_get(cfg, "a1.annotators") or None
    scores = C.load_expert_scores(ann)
    annotators = ann or sorted({a for d in scores.values() for a in d})
    if not scores:
        return report.no_data("A3", out, "chưa có điểm HLV trong data/labels.jsonl.",
                              "Dùng chung dữ liệu chấm của A1 (tools/report/labels_tool.py sheet/import).")
    _, runs, _ = load_runs(args, "all")
    stems = [s for s in runs if s in scores and all(a in scores[s] for a in annotators) and np.isfinite(runs[s].overall)]
    if len(stems) < 8:
        return report.no_data("A3", out, f"chỉ {len(stems)} clip có đủ điểm.", "Cần >= 8 (khuyến nghị >= 20) clip có điểm HLV.")
    coach = np.array([np.mean([scores[s][a]["overall"] for a in annotators]) for s in stems])
    syst = np.array([runs[s].overall for s in stems])
    thr = float(env.cfg_get(cfg, "a3.pass_threshold", 60))
    y = (coach < thr).astype(int)
    res = {"n": len(stems), "threshold": thr, "n_fail_by_coach": int(y.sum()), "n_pass_by_coach": int((1 - y).sum())}
    crit = []
    if y.sum() == 0 or y.sum() == len(y):
        res["degenerate"] = ("HLV không có clip nào " + ("< " if y.sum() == 0 else ">= ") + f"{thr:g}: một lớp duy nhất, "
                             "KHÔNG tính được ROC/độ đặc hiệu. Cần thêm clip học viên/lỗi cố ý (xem A2).")
        print("  [!]", res["degenerate"])
    else:
        a = S.mann_whitney_auc(syst[y == 0], syst[y == 1])           # AUC: điểm lớp 'đạt' > điểm lớp 'không đạt'
        _, lo, hi = S.auc_boot_ci(syst[y == 0], syst[y == 1], 300 if args.quick else 2000, args.seed)
        res["auc"] = {"auc": a["auc"], "ci_lo": lo, "ci_hi": hi}
        res["youden"] = S.youden_threshold(y, -syst)
        crit.append(report.criterion("ROC-AUC", a["auc"], ">=", env.cfg_get(cfg, "a3.auc_min", 0.85)))
        pts = S.roc_points(y, -syst)
        plt = report.plt()
        if plt is not None:
            fig, ax = plt.subplots(figsize=(4.8, 4.8)); ax.plot(pts[:, 2], pts[:, 1]); ax.plot([0, 1], [0, 1], "k--", lw=1)
            ax.set(xlabel="1 − đặc hiệu", ylabel="Độ nhạy", title=f"ROC (AUC={a['auc']:.2f})")
            report.savefig(fig, out / "a3_roc.png")
    res["at_threshold"] = S.binary_confusion(y, (syst < thr).astype(int))
    sweep = []
    for t in env.cfg_get(cfg, "a3.sweep", [60]):
        r = S.binary_confusion((coach < t).astype(int), (syst < t).astype(int))
        sweep.append({"threshold": t, **{k: r[k] for k in ("tp", "fp", "fn", "tn", "sensitivity", "specificity", "ppv", "npv", "kappa")}})
    sw = pd.DataFrame(sweep)
    report.save_df(sw, out / "a3_threshold_sweep.csv")
    cm = res["at_threshold"]
    cmdf = pd.DataFrame([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]], index=["HLV: đạt", "HLV: không đạt"],
                        columns=["HT: đạt", "HT: không đạt"])
    report.save_df(cmdf, out / "a3_confusion_2x2.csv", index=True)
    crit.append(report.criterion("Độ nhạy tại ngưỡng", cm["sensitivity"], ">=", 0.8, "tham khảo"))
    return report.finish("a3_threshold_roc", out, res, crit, args.seed,
                         "**Bảng nhầm lẫn 2x2**\n\n" + report.md_table(cmdf.reset_index()) + "\n**Quét ngưỡng**\n\n" + report.md_table(sw), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
