"""C5 — Bất biến gương: lật ngang video (đảo x, hoán đổi nhãn trái/phải) thì điểm phải gần như không đổi.

Mô phỏng ở mức keypoint: x' = 2c - x và hoán đổi cặp left_*/right_*. Nhãn front_leg_override và hướng chạy cũng đảo.
Đo |Δ| điểm tổng, theo pha, theo chỉ số. Chỉ số nào lệch = phụ thuộc hướng quay/bên trái-phải (lỗi thiết kế tiềm ẩn).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, report, scoring, stats as S      # noqa: E402
from assess_lib.dispatch import load_runs                                # noqa: E402

env.setup()
TITLE = "C5: Bất biến gương (lật ngang)"
SWAP = None


def mirror_sequence(seq):
    from core.pose_schema import PoseFrame
    names = list(seq[0].joint_names)
    perm = list(range(len(names)))
    for i, n in enumerate(names):
        if n.startswith("left_") and "right_" + n[5:] in names:
            perm[i] = names.index("right_" + n[5:])
        elif n.startswith("right_") and "left_" + n[6:] in names:
            perm[i] = names.index("left_" + n[6:])
    cx = float(np.nanmedian(np.concatenate([pf.xy[:, 0] for pf in seq])))
    out = []
    for pf in seq:
        xy = pf.xy.copy()
        xy[:, 0] = 2 * cx - xy[:, 0]
        out.append(PoseFrame(frame_idx=pf.frame_idx, timestamp_s=pf.timestamp_s, xy=xy[perm], conf=pf.conf[perm], joint_names=pf.joint_names))
    return out


def mirrored_phases(src: Path, dst: Path):
    d = json.loads(src.read_text(encoding="utf-8-sig"))
    ov = d.get("front_leg_override")
    if ov in ("left", "right"):
        d["front_leg_override"] = "right" if ov == "left" else "left"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(d), encoding="utf-8")


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "c5_mirror_invariance")
    cl, runs, pipe = load_runs(args, "coach")
    if len(runs) < 3:
        return report.no_data("C5", out, "chưa đủ clip.", "Cần >= 3 clip HLV.")
    rows, frows = [], []
    for c in cl:
        base = runs[c.stem]
        seq, src = scoring.ensure_tracked(c, pipe, allow_extract=not args.no_extract)
        pp = env.CACHE_DIR / "mirror" / f"{c.stem}.phases.json"
        mirrored_phases(c.phases_path, pp)
        r = scoring.run_clip(C.ClipInfo(**{**c.__dict__, "stem": c.stem + "__mirror"}), pipe, seq=mirror_sequence(seq),
                             seq_source=src + "+mirror", fps=c.fps, phases_path=pp, use_cache=False)
        rows.append({"stem": c.stem, "overall": base.overall, "overall_mirror": r.overall, "abs_delta": abs(r.overall - base.overall),
                     **{f"d_{p}": abs(r.phase_scores.get(p, np.nan) - base.phase_scores.get(p, np.nan)) for p in C.PHASES}})
        for ph in C.PHASES:
            for k, f in base.features.get(ph, {}).items():
                f2 = r.features.get(ph, {}).get(k)
                if f2:
                    frows.append({"stem": c.stem, "phase": ph, "feature": k, "value": f["value"], "value_mirror": f2["value"],
                                  "abs_value_delta": abs(f2["value"] - f["value"]), "abs_score_delta": abs(f2["score"] - f["score"])})
    d, ft = pd.DataFrame(rows), pd.DataFrame(frows)
    report.save_df(d, out / "c5_per_clip.csv")
    fs = ft.groupby(["phase", "feature"]).agg(mean_abs_value_delta=("abs_value_delta", "mean"), max_abs_value_delta=("abs_value_delta", "max"),
                                             mean_abs_score_delta=("abs_score_delta", "mean")).reset_index()
    report.save_df(fs, out / "c5_per_feature.csv")
    thr = float(env.cfg_get(cfg, "c5.abs_delta_max", 2.0))
    crit = [report.criterion("|Δ điểm tổng| lớn nhất", float(d.abs_delta.max()), "<=", thr),
            report.criterion("Tỉ lệ clip |Δ| <= ngưỡng", float((d.abs_delta <= thr).mean()), ">=", env.cfg_get(cfg, "c5.within_frac_min", .95))]
    return report.finish("c5_mirror_invariance", out, {"n": len(d)}, crit, args.seed, report.md_table(fs.sort_values("mean_abs_score_delta", ascending=False)), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
