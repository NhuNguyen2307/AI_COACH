"""B1 — LOSO lồng CÓ BƯỚC CHỌN nhóm chuẩn bên trong fold (đóng vòng lặp 'chọn 8 HLV theo điểm của chính hệ thống').

Với mỗi HLV h bị giữ ra:
  (A) FROZEN : khoảng chuẩn YAML V3.0 nguyên vẹn (đã thấy h)                       -> mốc có leakage
  (B) NESTED : hiệu chuẩn P10-P90 chỉ từ các HLV còn lại (không chọn)               -> giống nested_loso
  (C) NESTED+SELECT : hiệu chuẩn lần 1 từ các HLV còn lại -> chấm họ -> chọn top-k theo QUY TẮC CỦA DỰ ÁN
      (độ tin cậy cao/trung bình, điểm cao nhất) -> hiệu chuẩn lần 2 chỉ từ k clip đó -> chấm h   -> không rò rỉ
  (D) GLOBAL-SELECT : chọn top-k MỘT LẦN theo điểm YAML trên cả 23 clip (thực tế hiện nay), bỏ h nếu có mặt -> chấm h
leakage_gap = trung bình(A) − trung bình(C). Đạt khi gap <= ngưỡng.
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
TITLE = "B1: Nested LOSO + bước chọn nhóm chuẩn trong fold"


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "b1_nested_with_selection")
    _, runs, pipe = load_runs(args, "coach")
    R = list(runs.values())
    if len({r.hlv_id for r in R}) < 6:
        return report.no_data("B1", out, "cần >= 6 HLV.", "Chạy lại khi đủ clip HLV có pose cache + phases.")
    pct = tuple(env.cfg_get(cfg, "calibration.percentiles", [10, 90]))
    min_n = int(env.cfg_get(cfg, "calibration.min_n", 6))
    k = int(env.cfg_get(cfg, "b1.select_k", 8))
    confs = env.cfg_get(cfg, "b1.select_confidences", ["high", "medium"])
    base = scoring.default_refs(pipe)
    frozen = {r.stem: r.overall for r in R}
    sel_global = calib.select_standard_group(R, frozen, k, confs)
    rows = []
    for h in sorted({r.hlv_id for r in R}):
        test = [r for r in R if r.hlv_id == h]
        train = [r for r in R if r.hlv_id != h]
        mB = calib.nested_refs(calib.calibrate_models(train, pct, min_n), base)
        s1 = {r.stem: scoring.rescore(r, mB, pipe.plugin)[0] for r in train}
        sel = calib.select_standard_group(train, s1, k, confs)
        by = {r.stem: r for r in train}
        mC = calib.nested_refs(calib.calibrate_models([by[s] for s in sel], pct, min(min_n, max(3, len(sel) - 1))), base)
        selD = [by[s] for s in sel_global if s in by]
        mD = calib.nested_refs(calib.calibrate_models(selD, pct, min(min_n, max(3, len(selD) - 1))), base)
        for r in test:
            rows.append({"stem": r.stem, "hlv": h, "A_frozen": frozen[r.stem],
                         "B_nested": scoring.rescore(r, mB, pipe.plugin)[0],
                         "C_nested_select": scoring.rescore(r, mC, pipe.plugin)[0],
                         "D_global_select": scoring.rescore(r, mD, pipe.plugin)[0],
                         "n_selected_C": len(sel), "selected_C": ";".join(sel)})
    df = pd.DataFrame(rows)
    report.save_df(df, out / "b1_per_clip.csv")
    means = {c: float(df[c].mean()) for c in ("A_frozen", "B_nested", "C_nested_select", "D_global_select")}
    gaps = {"A-B": means["A_frozen"] - means["B_nested"], "A-C": means["A_frozen"] - means["C_nested_select"],
            "A-D": means["A_frozen"] - means["D_global_select"]}
    agree = {f"spearman_A_vs_{c}": S.spearman(df.A_frozen, df[c])[0] for c in ("B_nested", "C_nested_select", "D_global_select")}
    in_sel = {h: sum(1 for s in sel_global if runs[s].hlv_id == h) for h in sorted({r.hlv_id for r in R})}
    res = {"n_clips": len(df), "select_k": k, "global_selection": sel_global, "means": means, "leakage_gaps": gaps, **agree,
           "n_valid": {c: int(df[c].notna().sum()) for c in means}}
    plt = report.plt()
    if plt is not None:
        fig, ax = plt.subplots(figsize=(5.5, 5))
        ax.scatter(df.A_frozen, df.C_nested_select); lim = [min(df.A_frozen.min(), df.C_nested_select.min()) - 3, 100]
        ax.plot(lim, lim, "k--", lw=1); ax.set(xlabel="FROZEN (YAML, có leakage)", ylabel="NESTED + SELECT", title="Leakage")
        report.savefig(fig, out / "b1_frozen_vs_nested_select.png")
    crit = [report.criterion("leakage_gap (FROZEN − NESTED+SELECT)", gaps["A-C"], "<=", env.cfg_get(cfg, "b1.leakage_gap_max", 10.0)),
            report.criterion("Spearman (FROZEN vs NESTED+SELECT)", agree["spearman_A_vs_C_nested_select"], ">=", 0.8, "tham khảo")]
    body = (report.md_table(pd.DataFrame([means])) + "\n" + report.md_table(pd.DataFrame([gaps])) +
            "\nNhóm chuẩn chọn toàn cục (D): " + ", ".join(sel_global) + "\n")
    return report.finish("b1_nested_with_selection", out, res, crit, args.seed, body, title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
