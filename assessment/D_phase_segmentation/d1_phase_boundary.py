"""D1 — Sai số biên pha (mili-giây) từ báo cáo OOF của eval_oof.py: bias/MAE/median/p90, % trong ±50/100/200 ms,
tỉ lệ bỏ sót, bootstrap CI theo clip, phân tầng theo FPS và độ phân giải, và kiểm định hoán vị GHÉP CẶP giữa các cấu hình.

Quy đổi frame -> ms để công bằng giữa clip 30 và 60 FPS (eval_oof đã chấm theo giây; mục này thêm bảng ms & CI).
Chạy trước:  python tools/training/eval_oof.py --tag model   (và --tag heuristic nếu có), rồi mục này.
"""
from __future__ import annotations

import sys
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, oof, report, stats as S      # noqa: E402

env.setup()
TITLE = "D1: Sai số biên pha (ms) + bootstrap CI + kiểm định ghép cặp"


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--oof", nargs="*", default=None, help="đường dẫn các reports/oof_*.json")
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "d1_phase_boundary")
    paths = [Path(p) for p in args.oof] if args.oof else oof.find_reports(env.cfg_get(cfg, "d.oof_glob", "reports/oof_*.json"))
    missing = [str(x) for x in paths if not Path(x).exists()]
    paths = [x for x in paths if Path(x).exists()]
    if not paths:
        return report.no_data("D1", out, "không tìm thấy reports/oof_*.json" + (f" (thiếu: {missing})" if missing else "") + ".",
                              "python tools/training/eval_oof.py --tag model   # (thêm --group coach); heuristic: tools/training/make_heuristic_baseline.py")
    tols = env.cfg_get(cfg, "d.tol_ms", [50, 100, 200])
    head = float(env.cfg_get(cfg, "d.headline_ms", 200))
    meta = C.by_stem(C.discover("all"))
    reps = [oof.load(p) for p in paths]
    n_boot = 300 if args.quick else 2000
    rows, strata, boundary_rows, clipsc = [], [], [], {}
    for rep in reps:
        df = oof.long_table(rep)
        df["band"] = [meta[s].band if s in meta else "unknown" for s in df.stem]
        df["fps_group"] = df.fps.round().astype(int).astype(str) + "fps"
        sc = oof.clip_scores(df, head)
        clipsc[rep["_tag"]] = sc
        est, lo, hi = S.bootstrap_ci(lambda i, v=sc.to_numpy(): v[i].mean(), len(sc), n_boot, seed=args.seed)
        rows.append({"tag": rep["_tag"], "n_clips": len(sc), **oof.summarize(df, tols), f"clip_hit_rate@{int(head)}ms": est, "ci_lo": lo, "ci_hi": hi})
        for col in ("fps_group", "band"):
            for v, g in df.groupby(col):
                strata.append({"tag": rep["_tag"], "stratum": col, "value": v, "n_clips": g.stem.nunique(), **oof.summarize(g, tols)})
        for b, g in df.groupby("boundary"):
            boundary_rows.append({"tag": rep["_tag"], "boundary": b, **oof.summarize(g, tols)})
    tab, st, bt = pd.DataFrame(rows), pd.DataFrame(strata), pd.DataFrame(boundary_rows)
    report.save_df(tab, out / "d1_summary_by_tag.csv"); report.save_df(st, out / "d1_strata.csv"); report.save_df(bt, out / "d1_by_boundary.csv")
    pairs = []
    for a, b in combinations(clipsc, 2):
        common = clipsc[a].index.intersection(clipsc[b].index)
        if len(common) >= 5:
            x, y = clipsc[a][common], clipsc[b][common]
            pairs.append({"A": a, "B": b, "n_clips": len(common), "mean_A": x.mean(), "mean_B": y.mean(),
                          "diff_A_minus_B": float((x - y).mean()), "perm_p": S.permutation_paired_p(x, y, 2000 if args.quick else 10000, args.seed)})
    pr = pd.DataFrame(pairs)
    report.save_df(pr, out / "d1_paired_tests.csv")
    key = f"within_{int(head)}ms"
    crit = [report.criterion(f"{tab.iloc[i].tag}: % biên trong ±{int(head)} ms", float(tab.iloc[i][key]), ">=", 0.8, "tham khảo") for i in range(len(tab))]
    body = report.md_table(tab) + "\n**Theo biên**\n\n" + report.md_table(bt) + "\n**Phân tầng**\n\n" + report.md_table(st) + "\n**Kiểm định ghép cặp**\n\n" + report.md_table(pr)
    return report.finish("d1_phase_boundary", out, {"reports": [str(p) for p in paths]}, crit, args.seed, body, title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
