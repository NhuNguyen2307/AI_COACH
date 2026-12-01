"""C2 — Sai số GÓC KHỚP (độ) so với nhãn tay, cho đúng các chỉ số dùng chấm điểm (PCK KHÔNG thay thế được mục này).

Góc 'thật' = tính từ keypoint gán tay bằng CÙNG hàm của pipeline (Normalizer); góc 'đo' = từ keypoint model.
Báo cáo: bias, MAE, RMSE, Bland-Altman, % trong ±5°/±10° theo pha và độ phân giải; so SD sai số với dung sai YAML.
Front/back dùng front_leg_override của clip (nếu có) để cả 2 phía dùng CÙNG phân loại chân trước/sau.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import calib, clips as C, env, posegt, report, scoring, stats as S      # noqa: E402

env.setup()
TITLE = "C2: Sai số góc khớp (độ) so với nhãn tay"
ANGLES = ["knee_front", "knee_back", "elbow_left", "elbow_right", "trunk", "trunk_thigh_angle"]
RATIOS = ["hip_above_shoulder", "wrist_width"]


def to_pose(xy, fi, template):
    from core.pose_schema import PoseFrame
    return PoseFrame(frame_idx=fi, timestamp_s=template.timestamp_s, xy=np.nan_to_num(np.asarray(xy, np.float32)),
                     conf=np.ones(17, np.float32), joint_names=posegt.COCO17)


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--gt", type=Path, default=None)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "c2_joint_angle_error")
    df = posegt.load_gt(args.gt)
    if df is None:
        return report.no_data("C2", out, "chưa có nhãn tay assessment/data/pose_gt.csv (dùng chung với C1).",
                              "Chạy C1 --make-template, gán nhãn, lưu pose_gt.csv. Với góc cần gán đủ 17 khớp ở các frame đã chọn.")
    from stage3_features.normalizer import Normalizer
    nz = Normalizer()
    by = C.by_stem(C.discover("coach"))
    rows = []
    for stem in sorted(set(df.stem)):
        if stem not in by:
            continue
        clip = by[stem]
        seq, _ = scoring.ensure_tracked(clip, allow_extract=not args.no_extract)
        pred = {pf.frame_idx: pf for pf in seq}
        for fi, g in posegt.gt_frames(df, stem).items():
            if fi not in pred or not g.visible.all():
                continue
            try:
                a_gt = nz.normalize_frame(to_pose(g.xy, fi, pred[fi]), clip.front_leg_override)
                a_pr = nz.normalize_frame(pred[fi], clip.front_leg_override)
            except Exception:  # noqa: BLE001
                continue
            ph = posegt.phase_of_frame(clip.phases_path, fi)
            for k in ANGLES + RATIOS:
                src = a_gt.angles if k in ANGLES else a_gt.ratios
                srp = a_pr.angles if k in ANGLES else a_pr.ratios
                if k in src and k in srp and np.isfinite(src[k]) and np.isfinite(srp[k]):
                    rows.append({"stem": stem, "frame": fi, "phase": ph, "band": clip.band, "feature": k,
                                 "gt": src[k], "pred": srp[k], "err": srp[k] - src[k], "unit": "deg" if k in ANGLES else "ratio"})
    d = pd.DataFrame(rows)
    if d.empty:
        return report.no_data("C2", out, "không có frame nào đủ 17 khớp để tính góc.", "Gán đủ 17 khớp ở các frame chọn.")
    report.save_df(d, out / "c2_angle_errors.csv")
    within = env.cfg_get(cfg, "c2.within_deg", [5, 10])
    tab = []
    for strat in ("feature", "phase", "band"):
        for name, g in d.groupby(strat):
            for feat, gf in (g.groupby("feature") if strat != "feature" else [(name, g)]):
                if gf.unit.iloc[0] != "deg":
                    continue
                e = gf.err.to_numpy()
                est, lo, hi = S.bootstrap_ci(lambda i: np.abs(e[i]).mean(), len(e), 300 if args.quick else 2000, seed=args.seed, groups=gf.stem.to_numpy())
                tol = calib.tolerance_of({"knee_front": "knee_front_angle", "knee_back": "knee_back_angle", "trunk": "at_trunk_angle_vertical"}.get(feat, feat))
                tab.append({"stratum": strat, "value": name if strat != "feature" else "all", "feature": feat, "n": len(e),
                            "bias": e.mean(), "mae": est, "mae_lo": lo, "mae_hi": hi, "rmse": float(np.sqrt((e ** 2).mean())),
                            "sd": e.std(ddof=1) if len(e) > 1 else np.nan, **{f"within_{w}deg": float((np.abs(e) <= w).mean()) for w in within},
                            "tolerance_yaml": tol, "sd_over_tol": (e.std(ddof=1) / tol) if len(e) > 1 and np.isfinite(tol) else np.nan})
    tb = pd.DataFrame(tab)
    report.save_df(tb, out / "c2_angle_error_summary.csv")
    main = tb[(tb.stratum == "feature") & tb.feature.isin(["knee_front", "knee_back", "trunk"])]
    crit = [report.criterion("MAE góc lớn nhất (knee_front/knee_back/trunk)", float(main.mae.max()), "<=", env.cfg_get(cfg, "c2.mae_max_deg", 8.0))]
    return report.finish("c2_joint_angle_error", out, {"n_obs": len(d)}, crit, args.seed, report.md_table(tb), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
