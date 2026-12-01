"""E2 — Xu hướng theo độ phân giải trên các clip SẴN CÓ (không cần dữ liệu mới): điểm, tỉ lệ cờ chất lượng, kích thước thân (px),
độ tin cậy keypoint, tỉ lệ chỉ số thiếu, độ lệch giá trị đặc trưng so với nhóm 1080p. Spearman + kiểm định hoán vị (chiều cao vs chỉ số).
Lưu ý: độ phân giải gắn với HLV/ngày quay nên là tương quan, không phải nhân quả (E1 mới là thí nghiệm có kiểm soát).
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
TITLE = "E2: Xu hướng theo độ phân giải (clip sẵn có)"


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "e2_resolution_trend")
    cl, runs, pipe = load_runs(args, "coach")
    rows = []
    for c in cl:
        r = runs[c.stem]
        seq, _ = scoring.ensure_tracked(c, pipe, allow_extract=not args.no_extract)
        torso = np.nanmedian([np.linalg.norm((pf.xy[5] + pf.xy[6]) / 2 - (pf.xy[11] + pf.xy[12]) / 2) for pf in seq[::max(len(seq) // 80, 1)]])
        nf = [f for ph in C.PHASES for f in r.features.get(ph, {}).values() if not f["info"]]
        rows.append({"stem": c.stem, "band": c.band, "height": c.height, "fps": c.fps, "overall": r.overall, "confidence": r.confidence,
                     "low_res_flag": r.low_res, "torso_px": float(torso), "mean_kp_conf": float(np.mean([pf.conf.mean() for pf in seq])),
                     "feature_nan_frac": float(np.mean([not np.isfinite(f["score"]) for f in nf])) if nf else np.nan,
                     "mean_feature_score": float(np.nanmean([f["score"] for f in nf])) if nf else np.nan,
                     **{f"score_{p}": r.phase_scores.get(p, np.nan) for p in C.PHASES}})
    d = pd.DataFrame(rows)
    report.save_df(d, out / "e2_per_clip.csv")
    tab = d.groupby("band").agg(n=("stem", "count"), mean_overall=("overall", "mean"), sd_overall=("overall", "std"), torso_px=("torso_px", "mean"),
                                kp_conf=("mean_kp_conf", "mean"), low_res_flag=("low_res_flag", "mean"), feature_nan=("feature_nan_frac", "mean")).reset_index()
    report.save_df(tab, out / "e2_by_band.csv")
    tr = []
    for col in ("overall", "mean_feature_score", "torso_px", "mean_kp_conf", "feature_nan_frac", "score_vao_cho", "score_static", "score_sprint_start"):
        rho, p = S.spearman(d.height, d[col])
        est, lo, hi = S.bootstrap_ci(lambda i, col=col: S.spearman(d.height.to_numpy()[i], d[col].to_numpy()[i])[0], len(d), 300 if args.quick else 2000, seed=args.seed)
        tr.append({"measure": col, "spearman_height": rho, "p": p, "ci_lo": lo, "ci_hi": hi})
    trd = pd.DataFrame(tr)
    report.save_df(trd, out / "e2_trend.csv")
    hi_d, lo_d = d[d.height >= 1000], d[d.height <= 480]
    gap = float(hi_d.overall.mean() - lo_d.overall.mean()) if len(hi_d) and len(lo_d) else np.nan
    crit = [report.criterion("Chênh điểm TB (>=1080p − <=480p)", gap, "<=", 10.0, "chênh lớn = độ phân giải ảnh hưởng điểm (kết hợp E1 để kết luận nhân quả)")]
    return report.finish("e2_resolution_trend", out, {"n": len(d)}, crit, args.seed, report.md_table(tab) + "\n" + report.md_table(trd), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
