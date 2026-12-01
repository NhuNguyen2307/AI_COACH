"""E3 — Độ nhạy theo FPS (không cần video): lấy mẫu lại chuỗi keypoint theo thời gian (60->30->20, 30->15), đo dịch launch_frame (ms),
độ đổi đỉnh gia tốc, và độ đổi điểm. Đồng thời liệt kê thời lượng THẬT của các cửa sổ tính theo frame trong cấu hình (pre/post-event,
min_segment_len): cùng số frame ứng với số mili-giây khác nhau ở 30 và 60 FPS (rủi ro không đồng nhất giữa video).
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, report, scoring, seqtools      # noqa: E402
from assess_lib.dispatch import load_runs                              # noqa: E402

env.setup()
TITLE = "E3: Độ nhạy theo FPS (lấy mẫu lại keypoint)"


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "e3_fps_sensitivity")
    cl, runs, pipe = load_runs(args, "coach")
    from stage3_features.discrete_event_segmenter import DiscreteEventThresholds
    th = DiscreteEventThresholds()
    win = [{"param": k, "frames": v, **{f"ms@{f}fps": v / f * 1000 for f in (25, 30, 60)}} for k, v in
           (("pre_event_window_frames", th.pre_event_window_frames), ("post_event_window_frames", th.post_event_window_frames))]
    report.save_df(pd.DataFrame(win), out / "e3_window_duration_by_fps.csv")
    rows = []
    for c in cl:
        base = runs[c.stem]
        seq, src = scoring.ensure_tracked(c, pipe, allow_extract=not args.no_extract)
        for dst in env.cfg_get(cfg, "e3.fps_targets", [30, 20]) + [15]:
            if dst >= c.fps - 1e-6 or (c.fps / dst) < 1.2:
                continue
            seq2, _ = seqtools.resample_fps(seq, c.fps, float(dst))
            ph = env.CACHE_DIR / "fps" / f"{c.stem}_{int(dst)}.phases.json"
            seqtools.scale_phases_file(c.phases_path, ph, c.fps, float(dst), len(seq2))
            c2 = C.ClipInfo(**{**c.__dict__, "stem": f"{c.stem}__{int(dst)}fps", "fps": float(dst)})
            try:
                r = scoring.run_clip(c2, pipe, seq=seq2, seq_source=src + "+resampled", fps=float(dst), phases_path=ph, use_cache=False)
            except Exception as e:  # noqa: BLE001
                print("  lỗi", c.stem, dst, e); continue
            rows.append({"stem": c.stem, "src_fps": c.fps, "dst_fps": dst, "overall_base": base.overall, "overall": r.overall, "abs_delta": abs(r.overall - base.overall),
                         "launch_shift_ms": (r.launch.get("t_s", np.nan) - base.launch.get("t_s", np.nan)) * 1000 if r.launch and base.launch else np.nan,
                         "peak_acc_base": base.launch.get("peak_acc", np.nan) if base.launch else np.nan, "peak_acc": r.launch.get("peak_acc", np.nan) if r.launch else np.nan})
    d = pd.DataFrame(rows)
    if d.empty:
        return report.no_data("E3", out, "không có clip FPS đủ cao để hạ mẫu.", "Cần clip >= 30 FPS.")
    d["peak_acc_ratio"] = d.peak_acc / d.peak_acc_base
    report.save_df(d, out / "e3_per_clip.csv")
    tab = d.groupby(["src_fps", "dst_fps"]).agg(n=("stem", "count"), mean_abs_delta=("abs_delta", "mean"), max_abs_delta=("abs_delta", "max"),
                                                 mean_abs_launch_shift_ms=("launch_shift_ms", lambda x: float(np.nanmean(np.abs(x)))),
                                                 peak_acc_ratio_median=("peak_acc_ratio", "median")).reset_index()
    report.save_df(tab, out / "e3_summary.csv")
    crit = [report.criterion("Dịch launch trung bình (ms) tệ nhất", float(tab.mean_abs_launch_shift_ms.max()), "<=", env.cfg_get(cfg, "e3.launch_shift_ms_max", 50)),
            report.criterion("|Δ điểm| TB tệ nhất", float(tab.mean_abs_delta.max()), "<=", 5.0)]
    return report.finish("e3_fps_sensitivity", out, {"n": len(d)}, crit, args.seed, report.md_table(tab) + "\n**Thời lượng cửa sổ theo FPS**\n\n" + report.md_table(pd.DataFrame(win)), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
