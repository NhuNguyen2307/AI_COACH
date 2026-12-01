"""G2 — Thời gian xử lý và bộ nhớ theo clip và theo công đoạn: giải mã video | trích pose | chấm điểm (smoothing+đặc trưng+điểm).
Lặp lại N lần, báo trung bình/trung vị/p90, hệ số thời gian thực (độ dài clip / thời gian xử lý), RSS đỉnh (psutil nếu có).
--device cpu : ép RTMPose chạy CPU để biết hiệu năng khi không có GPU. Công đoạn pose bỏ qua nếu thiếu model/onnxruntime (ghi rõ).
"""
from __future__ import annotations

import copy
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, report, scoring      # noqa: E402

env.setup()
TITLE = "G2: Thời gian xử lý và bộ nhớ"


def rss_mb():
    try:
        import psutil
        return psutil.Process().memory_info().rss / 2 ** 20
    except Exception:  # noqa: BLE001
        return float("nan")


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--device", choices=["default", "cpu"], default="default")
    ap.add_argument("--max-clips", type=int, default=0)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "g2_runtime")
    reps = 1 if args.quick else int(env.cfg_get(cfg, "g2.repeats", 3))
    pipe = scoring.get_pipeline()
    if args.device == "cpu":
        pipe.config = copy.deepcopy(pipe.config)
        pipe.config.setdefault("pose_backend_kwargs", {})["rtmpose_device"] = "cpu"
        pipe._pose_extractor = None
    cl = C.discover("coach")
    if args.max_clips:
        cl = cl[:args.max_clips]
    if not cl:
        return report.no_data("G2", out, "không có clip.", "Cần clip HLV.")
    can_pose = scoring._can_extract() and not args.no_extract
    rows = []
    for c in cl:
        seq, src = scoring.ensure_tracked(c, pipe, allow_extract=can_pose)
        dur = len(seq) / max(c.fps, 1)
        for rep in range(reps):
            row = {"stem": c.stem, "rep": rep, "band": c.band, "fps": c.fps, "frames": len(seq), "duration_s": dur}
            if c.video_path is not None:
                import cv2
                t0 = time.perf_counter(); cap = cv2.VideoCapture(str(c.video_path)); k = 0
                while cap.grab():
                    k += 1
                cap.release(); row["t_decode_s"] = time.perf_counter() - t0
            if can_pose and c.video_path is not None:
                fps, w, h = pipe._read_video_meta(str(c.video_path))
                t0 = time.perf_counter(); r0 = rss_mb(); pipe._extract_tracked(str(c.video_path), w, h)
                row["t_pose_s"], row["rss_after_pose_mb"] = time.perf_counter() - t0, rss_mb()
            t0 = time.perf_counter()
            scoring.run_clip(c, pipe, seq=seq, seq_source=src, fps=c.fps, use_cache=False)
            row["t_score_s"] = time.perf_counter() - t0
            row["t_total_s"] = sum(row.get(k, 0) or 0 for k in ("t_decode_s", "t_pose_s", "t_score_s"))
            row["realtime_factor"] = dur / row["t_total_s"] if row["t_total_s"] > 0 else np.nan
            row["rss_mb"] = rss_mb()
            rows.append(row)
    d = pd.DataFrame(rows)
    report.save_df(d, out / "g2_runs.csv")
    num = [x for x in ("t_decode_s", "t_pose_s", "t_score_s", "t_total_s", "realtime_factor", "rss_mb") if x in d]
    tab = d.groupby("band")[num].mean().reset_index()
    tab.insert(1, "n_clips", d.groupby("band").stem.nunique().values)
    report.save_df(tab, out / "g2_by_resolution.csv")
    glob_tab = pd.DataFrame({m: {"mean": d[m].mean(), "median": d[m].median(), "p90": d[m].quantile(.9)} for m in num}).T.reset_index().rename(columns={"index": "metric"})
    report.save_df(glob_tab, out / "g2_summary.csv")
    note = "" if can_pose else "\n> Công đoạn trích pose KHÔNG đo được (thiếu model/onnxruntime hoặc --no-extract). Chỉ có giải mã + chấm điểm.\n"
    crit = [report.criterion("Thời gian chấm điểm trung vị (giây/clip, không gồm pose)", float(d.t_score_s.median()), "<=", 30.0, "tham khảo")]
    return report.finish("g2_runtime", out, {"device": args.device, "pose_measured": can_pose}, crit, args.seed, report.md_table(glob_tab) + note + report.md_table(tab), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
