"""F2 — Precision/recall của LỖI được nêu trong phản hồi so với lỗi do HLV gán (error_tags trong labels.jsonl).

Tag hệ thống = đúng quy tắc tools/report/run_system_scores.py: chỉ số tính điểm, điểm < ngưỡng, không phải data_quality,
dạng '<pha>.<chỉ_số>:<low|high>'. Tag chuẩn = đa số (>=50%) các người chấm. Báo cáo theo tag, micro/macro, tỉ lệ báo động nhầm ở clip
HLV KHÔNG gán lỗi, và quét ngưỡng 50/60/70. Cần labels.jsonl có error_tags (labels_tool.py: cột error_tags).
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, report, stats as S      # noqa: E402
from assess_lib.dispatch import load_runs                       # noqa: E402

env.setup()
TITLE = "F2: Precision/recall của lỗi được nêu"


def system_tags(run, thr):
    tags = set()
    for ph in C.PHASES:
        for k, f in run.features.get(ph, {}).items():
            if f["info"] or not np.isfinite(f["score"]) or f["score"] >= thr or f["error_class"] == "data_quality" or not np.isfinite(f["value"]):
                continue
            tags.add(f"{ph}.{k}:{'low' if f['value'] < f['ref_center'] else 'high'}")
    return tags


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else np.nan
    r = tp / (tp + fn) if tp + fn else np.nan
    return p, r, (2 * p * r / (p + r) if p and r and np.isfinite(p + r) else np.nan)


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--annotators", nargs="*", default=None)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "f2_feedback_precision")
    scores = C.load_expert_scores(args.annotators)
    _, runs, _ = load_runs(args, "all")
    stems = [s for s in runs if s in scores]
    if len(stems) < 8 or not any(v["tags"] for d in scores.values() for v in d.values()):
        return report.no_data("F2", out, f"{len(stems)} clip có nhãn HLV, hoặc chưa ai gán error_tags.",
                              "Khi chấm bằng labels_tool.py, điền cột error_tags (từ vựng tag theo pha). Cần >= 20 clip, ưu tiên có cả clip học viên/lỗi cố ý.")
    truth = {}
    for s in stems:
        n = len(scores[s]); cnt = Counter(t for v in scores[s].values() for t in set(v["tags"]))
        truth[s] = {t for t, c in cnt.items() if c / n >= 0.5}
    n_boot = 300 if args.quick else 1000
    sweep_rows, per_tag_main = [], None
    for thr in env.cfg_get(cfg, "f2.thresholds", [50, 60, 70]):
        pred = {s: system_tags(runs[s], thr) for s in stems}
        alltags = sorted(set().union(*truth.values(), *pred.values()))
        rows = []
        for t in alltags:
            tp = sum(t in truth[s] and t in pred[s] for s in stems); fp = sum(t not in truth[s] and t in pred[s] for s in stems)
            fn = sum(t in truth[s] and t not in pred[s] for s in stems)
            p, r, f = prf(tp, fp, fn)
            rows.append({"threshold": thr, "tag": t, "tp": tp, "fp": fp, "fn": fn, "precision": p, "recall": r, "f1": f, "support_truth": tp + fn})
        tdf = pd.DataFrame(rows)
        TP, FP, FN = tdf.tp.sum(), tdf.fp.sum(), tdf.fn.sum()
        mp, mr, mf = prf(TP, FP, FN)
        def micro_f1(i):
            ss = [stems[j] for j in i]
            a = sum(len(truth[s] & pred[s]) for s in ss); b = sum(len(pred[s] - truth[s]) for s in ss); c = sum(len(truth[s] - pred[s]) for s in ss)
            return prf(a, b, c)[2]
        est, lo, hi = S.bootstrap_ci(micro_f1, len(stems), n_boot, seed=args.seed)
        clean = [s for s in stems if not truth[s]]
        sweep_rows.append({"threshold": thr, "n_clips": len(stems), "micro_precision": mp, "micro_recall": mr, "micro_f1": mf, "f1_ci_lo": lo, "f1_ci_hi": hi,
                           "macro_f1": float(tdf.f1.mean()), "n_clean_clips": len(clean),
                           "false_alarm_clean_clips": float(np.mean([bool(pred[s]) for s in clean])) if clean else np.nan,
                           "mean_tags_per_clip_system": float(np.mean([len(pred[s]) for s in stems])), "mean_tags_per_clip_truth": float(np.mean([len(truth[s]) for s in stems]))})
        if thr == 60 or per_tag_main is None:
            per_tag_main = tdf
    sw = pd.DataFrame(sweep_rows)
    report.save_df(sw, out / "f2_threshold_sweep.csv"); report.save_df(per_tag_main, out / "f2_per_tag.csv")
    main = sw[sw.threshold == 60].iloc[0] if (sw.threshold == 60).any() else sw.iloc[0]
    crit = [report.criterion("Precision (micro) tại ngưỡng 60", float(main.micro_precision), ">=", env.cfg_get(cfg, "f2.precision_min", .7)),
            report.criterion("Recall (micro) tại ngưỡng 60", float(main.micro_recall), ">=", env.cfg_get(cfg, "f2.recall_min", .7))]
    return report.finish("f2_feedback_precision", out, {"n_clips": len(stems)}, crit, args.seed, report.md_table(sw) + "\n" + report.md_table(per_tag_main), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
