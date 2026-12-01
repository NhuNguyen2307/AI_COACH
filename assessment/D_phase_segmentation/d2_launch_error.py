"""D2 — Sai số thời điểm bật (launch_frame) tính bằng ms so với nhãn tay, theo FPS/độ phân giải.

Nhãn chuẩn PHẢI độc lập với mốc pha: file assessment/data/launch_truth.csv (stem,launch_frame) do người xem video đánh dấu
khung hình chân sau/trước rời bàn. Nếu chỉ lấy start_frame của pha sprint_start làm chuẩn thì phép so sánh là vòng tròn.
So sánh: app_launch (launch_frame mà pipeline xác định trong cửa sổ sprint_start) vs window_start (mốc đầu cửa sổ).
Tạo mẫu điền sẵn mốc đầu cửa sổ:  --make-template
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, posegt, report, stats as S      # noqa: E402
from assess_lib.dispatch import load_runs                               # noqa: E402

env.setup()
TITLE = "D2: Sai số launch_frame (ms)"
TRUTH = env.ASSESS_DIR / "data" / "launch_truth.csv"


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--make-template", action="store_true")
    ap.add_argument("--truth", type=Path, default=TRUTH)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "d2_launch_error")
    cl, runs, _ = load_runs(args, "coach")
    if args.make_template or not args.truth.exists():
        rows = [{"stem": c.stem, "launch_frame": "", "window_start_hint": posegt.phase_windows(c.phases_path).get("sprint_start", (None,))[0],
                 "fps": c.fps} for c in cl]
        report.save_df(pd.DataFrame(rows), out / "launch_truth_template.csv")
        if args.make_template:
            print("Đã tạo", out / "launch_truth_template.csv", "-> điền launch_frame (xem video), lưu thành", TRUTH)
            return 0
        return report.no_data("D2", out, f"chưa có nhãn bật độc lập ({TRUTH}).",
                              f"Điền cột launch_frame trong {out / 'launch_truth_template.csv'} (cột window_start_hint chỉ để tham khảo) rồi lưu thành {TRUTH}.")
    gt = pd.read_csv(args.truth).dropna(subset=["launch_frame"])
    rows = []
    for _, g in gt.iterrows():
        r, c = runs.get(g.stem), C.by_stem(cl).get(g.stem)
        if r is None or c is None:
            continue
        ws = posegt.phase_windows(c.phases_path).get("sprint_start", (np.nan,))[0]
        for method, fr in (("app_launch", r.launch.get("frame", np.nan)), ("window_start", ws)):
            if np.isfinite(fr):
                rows.append({"stem": g.stem, "method": method, "fps": r.fps, "band": c.band, "err_frames": fr - g.launch_frame,
                             "err_ms": (fr - g.launch_frame) / r.fps * 1000, "confidence": r.launch.get("confidence")})
    d = pd.DataFrame(rows)
    if d.empty:
        return report.no_data("D2", out, "không ghép được nhãn với kết quả.", "Kiểm tra stem trong launch_truth.csv.")
    report.save_df(d, out / "d2_errors.csv")
    within = env.cfg_get(cfg, "d2.within_ms", [50, 100])
    tab = []
    for (m, grp), g in [((m, "all"), x) for m, x in d.groupby("method")] + [(k, x) for k, x in d.groupby(["method", "fps"])] + [(k, x) for k, x in d.groupby(["method", "band"])]:
        e = g.err_ms.to_numpy()
        est, lo, hi = S.bootstrap_ci(lambda i, e=e: np.abs(e[i]).mean(), len(e), 300 if args.quick else 2000, seed=args.seed)
        tab.append({"method": m, "stratum": grp, "n": len(e), "bias_ms": e.mean(), "mae_ms": est, "mae_lo": lo, "mae_hi": hi,
                    "median_abs_ms": np.median(np.abs(e)), "p90_abs_ms": np.percentile(np.abs(e), 90),
                    **{f"within_{w}ms": float((np.abs(e) <= w).mean()) for w in within}})
    tb = pd.DataFrame(tab)
    report.save_df(tb, out / "d2_summary.csv")
    app = tb[(tb.method == "app_launch") & (tb.stratum == "all")]
    crit = [report.criterion("Trung vị |sai số| của app_launch (ms)", float(app.median_abs_ms.iloc[0]) if len(app) else np.nan, "<=", env.cfg_get(cfg, "d2.median_abs_ms_max", 100))]
    return report.finish("d2_launch_error", out, {"n_clips": int(gt.shape[0])}, crit, args.seed, report.md_table(tb), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
