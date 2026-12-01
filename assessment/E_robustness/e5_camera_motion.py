"""E5 — Camera rung / pan / zoom và ảnh hưởng tới launch_frame + điểm. Cộng chuyển động CAMERA GIẢ lên mọi keypoint:
rung (biên độ px, ~4 Hz), pan (px/giây), zoom (tỉ lệ cuối/đầu). Gia tốc trọng tâm tính từ pixel nên camera chuyển động làm lệch mốc bật.
Đo: dịch launch (ms), tỉ lệ frame bị coi INVALID (nghi ngã) trong pha bật, |Δ điểm|.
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
TITLE = "E5: Camera rung/pan/zoom -> launch_frame"


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "e5_camera_motion")
    cl, runs, pipe = load_runs(args, "coach")
    if len(runs) < 3:
        return report.no_data("E5", out, "chưa đủ clip.", "Cần >= 3 clip HLV.")
    rng = env.set_seed(args.seed)
    rows = []
    for c in cl:
        base = runs[c.stem]
        seq, src = scoring.ensure_tracked(c, pipe, allow_extract=not args.no_extract)
        conds = [("shake_px", a, seqtools.camera_shake(seq, a, 4.0, c.fps, rng)) for a in env.cfg_get(cfg, "e5.shake_px", [2, 5, 10]) if a]
        conds += [("pan_px_per_s", v, seqtools.camera_pan(seq, v, c.fps)) for v in env.cfg_get(cfg, "e5.pan_px_per_s", [20, 50]) if v]
        conds += [("zoom_total", z, seqtools.camera_zoom(seq, z)) for z in env.cfg_get(cfg, "e5.zoom_total", [1.1, 1.2]) if z != 1.0]
        for kind, val, s2 in conds:
            try:
                r = scoring.run_clip(C.ClipInfo(**{**c.__dict__, "stem": f"{c.stem}__{kind}{val}"}), pipe, seq=s2, seq_source=src, fps=c.fps, phases_path=c.phases_path, use_cache=False)
            except Exception as e:  # noqa: BLE001
                print("  lỗi", c.stem, kind, val, e); continue
            rows.append({"stem": c.stem, "kind": kind, "value": val, "overall_base": base.overall, "overall": r.overall, "abs_delta": abs(r.overall - base.overall),
                         "launch_shift_ms": (r.launch.get("t_s", np.nan) - base.launch.get("t_s", np.nan)) * 1000 if r.launch and base.launch else np.nan,
                         "launch_conf": r.launch.get("confidence") if r.launch else None, "needs_review": r.needs_review})
    d = pd.DataFrame(rows)
    report.save_df(d, out / "e5_trials.csv")
    tab = d.groupby(["kind", "value"]).agg(n=("stem", "count"), mean_abs_delta=("abs_delta", "mean"), mean_abs_launch_shift_ms=("launch_shift_ms", lambda x: float(np.nanmean(np.abs(x)))),
                                           p90_abs_launch_shift_ms=("launch_shift_ms", lambda x: float(np.nanpercentile(np.abs(x), 90))), needs_review_frac=("needs_review", "mean")).reset_index()
    report.save_df(tab, out / "e5_summary.csv")
    crit = [report.criterion("Dịch launch TB tệ nhất (ms)", float(tab.mean_abs_launch_shift_ms.max()), "<=", env.cfg_get(cfg, "e5.launch_shift_ms_max", 100),
                             "vượt = cần cảnh báo/loại clip có camera chuyển động")]
    return report.finish("e5_camera_motion", out, {"n": len(d)}, crit, args.seed, report.md_table(tab), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
