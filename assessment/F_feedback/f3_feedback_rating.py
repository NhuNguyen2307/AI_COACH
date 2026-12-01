"""F3 — HLV đánh giá chất lượng câu gợi ý (đúng / hữu ích / an toàn, thang 1–5).

B1: tạo phiếu:   python .../f3_feedback_rating.py --make-sheet [--n-clips 15]   -> output/f3_feedback_rating/rating_sheet.csv
B2: HLV điền các cột correct/helpful/safe (1-5) cho TỪNG câu, lưu mỗi người một file vào assessment/data/feedback_ratings/<tên>.csv
B3: chạy lại để tổng hợp: trung bình, % >= 4, ICC giữa người chấm, theo tag.
Câu gợi ý lấy từ feedback_advice của YAML ứng với tag lỗi hệ thống nêu (đúng chuỗi người dùng nhìn thấy khi không có số liệu thêm).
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
TITLE = "F3: HLV đánh giá câu gợi ý"
RATINGS = env.ASSESS_DIR / "data" / "feedback_ratings"
DIMS = ["correct", "helpful", "safe"]


def advice_for(plugin, phase, feature, direction):
    try:
        d = plugin.feedback_advice_overrides(phase) or {}
    except Exception:  # noqa: BLE001
        d = {}
    return d.get(f"{feature}:{direction}", "")


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--make-sheet", action="store_true")
    ap.add_argument("--n-clips", type=int, default=15)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "f3_feedback_rating")
    files = sorted(RATINGS.glob("*.csv")) if RATINGS.exists() else []
    if args.make_sheet or not files:
        _, runs, pipe = load_runs(args, "all")
        rng = env.set_seed(args.seed)
        stems = sorted(rng.choice(list(runs), min(args.n_clips, len(runs)), replace=False).tolist())
        rows = []
        for s in stems:
            for ph in C.PHASES:
                for k, f in runs[s].features.get(ph, {}).items():
                    if f["info"] or not np.isfinite(f["score"]) or f["score"] >= 60 or f["error_class"] == "data_quality":
                        continue
                    d = "low" if f["value"] < f["ref_center"] else "high"
                    rows.append({"item_id": f"{s}|{ph}.{k}:{d}", "clip_code": f"CLIP{stems.index(s) + 1:02d}", "tag": f"{ph}.{k}:{d}",
                                 "measured": round(f["value"], 1), "reference_center": round(f["ref_center"], 1),
                                 "advice_text": advice_for(pipe.plugin, ph, k, d), "correct": "", "helpful": "", "safe": "", "comment": ""})
        sheet = pd.DataFrame(rows).sample(frac=1, random_state=args.seed)
        report.save_df(sheet, out / "rating_sheet.csv")
        report.save_df(sheet[["item_id", "clip_code"]], out / "rating_key_DO_NOT_SHARE.csv")
        print(f"Đã tạo {out / 'rating_sheet.csv'} ({len(sheet)} câu). Gửi file này (KHÔNG gửi rating_key) cho HLV.")
        if not files:
            return report.no_data("F3", out, "chưa có phiếu đã điền trong assessment/data/feedback_ratings/.",
                                  "Gửi rating_sheet.csv cho >=2 HLV; mỗi người điền correct/helpful/safe (1-5) và lưu <tên>.csv vào assessment/data/feedback_ratings/.")
        return 0
    long = []
    for f in files:
        df = pd.read_csv(f)
        for dim in DIMS:
            df[dim] = pd.to_numeric(df[dim], errors="coerce")
        df["rater"] = f.stem
        long.append(df)
    d = pd.concat(long)
    report.save_df(d, out / "f3_all_ratings.csv")
    rows = []
    for dim in DIMS:
        v = d[dim].dropna()
        est, lo, hi = S.bootstrap_ci(lambda i, a=v.to_numpy(): a[i].mean(), len(v), 300 if args.quick else 2000, seed=args.seed)
        piv = d.pivot_table(index="item_id", columns="rater", values=dim)
        piv = piv.dropna()
        rows.append({"dimension": dim, "n_ratings": len(v), "mean": est, "ci_lo": lo, "ci_hi": hi, "frac_ge_4": float((v >= 4).mean()),
                     "frac_le_2": float((v <= 2).mean()), "n_raters": d.rater.nunique(),
                     "icc2_k_raters": S.icc_matrix(piv.to_numpy(), "ICC2_1") if piv.shape[1] >= 2 and len(piv) >= 5 else np.nan})
    tab = pd.DataFrame(rows)
    report.save_df(tab, out / "f3_summary.csv")
    bytag = d.groupby("tag")[DIMS].mean().assign(n=d.groupby("tag").size()).reset_index().sort_values("correct")
    report.save_df(bytag, out / "f3_by_tag.csv")
    crit = [report.criterion(f"Điểm TB cận dưới CI — {r.dimension}", float(r.ci_lo), ">=", env.cfg_get(cfg, "f3.mean_min", 4.0)) for r in tab.itertuples()]
    return report.finish("f3_feedback_rating", out, {"n_items": int(d.item_id.nunique())}, crit, args.seed, report.md_table(tab) + "\n" + report.md_table(bytag), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
