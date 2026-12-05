"""D5 — Chẩn đoán phân đoạn từ báo cáo OOF: ma trận nhầm lẫn theo pha (frame), recall/precision/F1 từng pha, macro-F1,
tỉ lệ BỎ SÓT biên, nhóm biên sai nhiều nhất.

GIỚI HẠN: order_violations, ECE, absent-accuracy cần xác suất/nhãn từng frame mà JSON OOF không lưu; các chỉ số đó có sẵn trong
stage3_features/phase_model/eval/phase_metrics.py và phase_confidence.py — chạy chúng khi có mảng dự đoán từng frame.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import env, oof, report      # noqa: E402

env.setup()
TITLE = "D5: Confusion matrix theo pha + bỏ sót biên"


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--oof", type=Path, default=None)
    args = ap.parse_args(argv)
    out = env.out_dir(HERE, "d5_phase_diagnostics")
    p = args.oof or (oof.find_reports() or [None])[0]
    if p is None or not Path(p).exists():
        return report.no_data("D5", out, "không có reports/oof_*.json.", "python tools/training/eval_oof.py --tag model")
    rep = oof.load(p)
    cm = np.array(rep["confusion"], dtype=float)
    classes = rep["classes"]
    cmd = pd.DataFrame(cm, index=[f"thật:{c}" for c in classes], columns=[f"đoán:{c}" for c in classes])
    report.save_df(cmd, out / "d5_confusion_counts.csv", index=True)
    row = cm.sum(1, keepdims=True)
    report.save_df(pd.DataFrame(cm / np.maximum(row, 1), index=cmd.index, columns=cmd.columns), out / "d5_confusion_rownorm.csv", index=True)
    rec = np.diag(cm) / np.maximum(cm.sum(1), 1)
    prec = np.diag(cm) / np.maximum(cm.sum(0), 1)
    f1 = 2 * prec * rec / np.maximum(prec + rec, 1e-12)
    pc = pd.DataFrame({"class": classes, "recall": rec, "precision": prec, "f1": f1, "support_frames": cm.sum(1)})
    report.save_df(pc, out / "d5_per_class.csv")
    df = oof.long_table(rep)
    miss = df.groupby("boundary").agg(n=("stem", "count"), missed=("missed", "sum"), mae_ms=("diff_ms", lambda x: np.nanmean(np.abs(x)))).reset_index()
    miss["miss_rate"] = miss.missed / miss.n
    report.save_df(miss, out / "d5_missed_boundaries.csv")
    crit = [report.criterion("Macro-F1 mức frame", float(np.nanmean(f1)), ">=", 0.85, "tham khảo"),
            report.criterion("Tỉ lệ biên bị bỏ sót", float(df.missed.mean()), "<=", 0.05)]
    return report.finish("d5_phase_diagnostics", out, {"report": str(p), "macro_f1": float(np.nanmean(f1))}, crit, args.seed,
                         report.md_table(pc) + "\n" + report.md_table(miss.sort_values("mae_ms", ascending=False)), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
