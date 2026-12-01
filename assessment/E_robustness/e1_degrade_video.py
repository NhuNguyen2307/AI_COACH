"""E1 — Hạ chất lượng THẬT bằng ffmpeg (độ phân giải x FPS), chạy lại TOÀN pipeline (pose model + chấm điểm) và đo chênh lệch.

Chọn n clip tốt nhất (>=1080p, >=59 FPS, độ tin cậy cao, điểm cao). Với mỗi tổ hợp (720/480/360p) x (60/30/25 FPS):
  - ffmpeg: scale=-2:H, fps=F, libx264 crf18, bỏ audio  -> assessment/_cache/degraded/
  - chạy Pipeline (cần pose model) với mốc pha ĐỔI THEO THỜI GIAN (frame*F/FPS gốc)
  - đo |Δ điểm tổng|, Δ từng chỉ số (độ), dịch mốc bật (ms), cờ chất lượng (low_resolution/low_fps), tỉ lệ frame mất keypoint
Đề xuất ngưỡng tối thiểu = cấu hình thấp nhất mà >= frac_ok clip có |Δ điểm| <= ngưỡng.
--dry-run: chỉ in lệnh ffmpeg. Cần: ffmpeg trong PATH, onnxruntime + weights/rtmpose-m.onnx.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, report, scoring, seqtools       # noqa: E402
from assess_lib.dispatch import load_runs                               # noqa: E402

env.setup()
TITLE = "E1: Hạ độ phân giải/FPS thật bằng ffmpeg"


def ffmpeg_cmd(src: Path, dst: Path, height: int, fps: float):
    return ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vf", f"scale=-2:{height},fps={fps}", "-c:v", "libx264",
            "-crf", "18", "-pix_fmt", "yuv420p", "-an", str(dst)]


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--n-clips", type=int, default=None)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "e1_degrade_video")
    n = args.n_clips or int(env.cfg_get(cfg, "e1.n_clips", 6))
    cl, runs, pipe = load_runs(args, "coach")
    cand = [c for c in cl if c.video_path and c.height >= 1000 and c.fps >= 59 and runs[c.stem].confidence in ("high", "medium")]
    cand.sort(key=lambda c: -runs[c.stem].overall)
    sel = cand[:n]
    if not sel:
        return report.no_data("E1", out, "không có clip >=1080p & >=59 FPS & tin cậy cao/trung bình.", "Cần video gốc chất lượng cao để làm mốc hạ chất lượng.")
    heights, fpss = env.cfg_get(cfg, "e1.heights", [720, 480, 360]), env.cfg_get(cfg, "e1.fps_list", [60, 30, 25])
    combos = [(h, f) for h in heights for f in fpss]
    if args.quick:
        combos = combos[:3]
    if shutil.which("ffmpeg") is None and not args.dry_run:
        return report.no_data("E1", out, "không tìm thấy ffmpeg trong PATH.", "Cài ffmpeg (https://ffmpeg.org) hoặc `winget install ffmpeg`, mở lại PowerShell.")
    rows = []
    for c in sel:
        base = runs[c.stem]
        for h, f in combos:
            dst = env.CACHE_DIR / "degraded" / f"{c.stem}__{h}p_{int(f)}fps.mp4"
            cmd = ffmpeg_cmd(c.video_path, dst, h, f)
            if args.dry_run:
                print(" ".join(cmd)); continue
            if not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                subprocess.run(cmd, check=True)
            ph = env.CACHE_DIR / "degraded" / f"{c.stem}__{h}p_{int(f)}fps.phases.json"
            try:
                fps2, w, hh = pipe._read_video_meta(str(dst))
                seq = pipe._extract_tracked(str(dst), w, hh)
                seqtools.scale_phases_file(c.phases_path, ph, c.fps, fps2, len(seq))
                c2 = C.ClipInfo(**{**c.__dict__, "stem": f"{c.stem}__{h}p_{int(f)}", "fps": fps2, "height": hh, "width": w})
                r = scoring.run_clip(c2, pipe, seq=seq, seq_source="ffmpeg_degraded", fps=fps2, phases_path=ph, use_cache=False)
            except Exception as e:  # noqa: BLE001
                print(f"  lỗi {c.stem} {h}p/{f}fps: {e}"); continue
            miss = float(np.mean([(not np.isfinite(pf.xy).all()) or pf.conf.mean() < 0.3 for pf in seq]))
            dv = [abs(v["value"] - base.features[p][k]["value"]) for p in C.PHASES for k, v in r.features.get(p, {}).items()
                  if k in base.features.get(p, {}) and not v["info"] and np.isfinite(v["value"]) and np.isfinite(base.features[p][k]["value"])]
            rows.append({"stem": c.stem, "height": h, "fps": f, "overall_base": base.overall, "overall": r.overall,
                         "abs_delta": abs(r.overall - base.overall), "mean_abs_feature_delta": float(np.mean(dv)) if dv else np.nan,
                         "launch_shift_ms": (r.launch.get("t_s", np.nan) - base.launch.get("t_s", np.nan)) * 1000 if r.launch and base.launch else np.nan,
                         "missing_frame_rate": miss, "flag_low_res": r.quality_flags.get("low_resolution", False),
                         "flag_low_fps": r.quality_flags.get("low_fps", False), "needs_review": r.needs_review, "confidence": r.confidence})
    if args.dry_run:
        return 0
    d = pd.DataFrame(rows)
    if d.empty:
        return report.no_data("E1", out, "không chạy được pipeline trên video hạ chất lượng.", "Kiểm tra pose model (weights/rtmpose-m.onnx, onnxruntime).")
    report.save_df(d, out / "e1_per_clip.csv")
    thr, fok = float(env.cfg_get(cfg, "e1.score_drift_max", 5.0)), float(env.cfg_get(cfg, "e1.frac_ok_min", .9))
    tab = d.groupby(["height", "fps"]).agg(n=("stem", "count"), mean_abs_delta=("abs_delta", "mean"), max_abs_delta=("abs_delta", "max"),
                                           frac_ok=("abs_delta", lambda x: float((x <= thr).mean())), mean_launch_shift_ms=("launch_shift_ms", lambda x: float(np.nanmean(np.abs(x)))),
                                           missing_rate=("missing_frame_rate", "mean"), flagged=("flag_low_res", "mean")).reset_index()
    tab["acceptable"] = tab.frac_ok >= fok
    report.save_df(tab, out / "e1_summary.csv")
    ok = tab[tab.acceptable].sort_values(["height", "fps"])
    rec = f"{int(ok.height.min())}p / {int(ok.fps.min())} FPS" if len(ok) else "không có cấu hình nào đạt"
    crit = [report.criterion("Cấu hình thấp nhất vẫn đạt (chiều cao px)", float(ok.height.min()) if len(ok) else np.nan, "<=", 480, "đề xuất ngưỡng tối thiểu của hệ thống")]
    return report.finish("e1_degrade_video", out, {"recommended_minimum": rec, "n_clips": len(sel)}, crit, args.seed, f"**Đề xuất tối thiểu:** {rec}\n\n" + report.md_table(tab), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
