"""C1 — PCK / OKS so với nhãn tay, PHÂN TẦNG theo pha, độ phân giải, chân gần/xa camera (+ CI bootstrap theo clip).

Cần nhãn tay: assessment/data/pose_gt.csv (xem assess_lib/posegt.py). Tạo mẫu cần gán:
    python assessment/C_pose_and_features/c1_pck_oks.py --make-template [--render-frames]
Chân 'gần camera' = bên (trái/phải) có độ tin cậy keypoint TB cao hơn trong clip (proxy; bên xa thường bị che).
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, posegt, report, scoring, stats as S      # noqa: E402

env.setup()
TITLE = "C1: PCK/OKS phân tầng (pha / độ phân giải / chân gần-xa)"
LEFT = [i for i, j in enumerate(posegt.COCO17) if j.startswith("left_")]
RIGHT = [i for i, j in enumerate(posegt.COCO17) if j.startswith("right_")]


def evaluate_clip(clip, gt, seq, alphas):
    from stage5_eval.pose_accuracy_eval import _torso_diagonal, compute_oks_frame, compute_pck_frame
    pred = {pf.frame_idx: pf for pf in seq}
    confL = np.mean([pf.conf[LEFT].mean() for pf in seq]); confR = np.mean([pf.conf[RIGHT].mean() for pf in seq])
    near = "left" if confL >= confR else "right"
    rows = []
    for fi, g in gt.items():
        if fi not in pred:
            continue
        pxy = np.asarray(pred[fi].xy, float)
        diag = _torso_diagonal(g.xy, posegt.COCO17)
        oks = compute_oks_frame(pxy, g, posegt.COCO17)
        for j, name in enumerate(posegt.COCO17):
            if not g.visible[j] or not np.all(np.isfinite(g.xy[j])) or not np.isfinite(diag) or diag <= 0:
                continue
            e = float(np.linalg.norm(pxy[j] - g.xy[j]))
            side = "midline" if not name.startswith(("left_", "right_")) else ("near" if name.startswith(near) else "far")
            rows.append({"stem": clip.stem, "frame": fi, "joint": name, "err_px": e, "err_norm": e / diag, "torso_px": diag,
                         "phase": posegt.phase_of_frame(clip.phases_path, fi), "band": clip.band, "side": side,
                         "oks_frame": oks, **{f"ok@{a}": e / diag < a for a in alphas}})
    return rows


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--make-template", action="store_true")
    ap.add_argument("--render-frames", action="store_true")
    ap.add_argument("--gt", type=Path, default=None)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "c1_pck_oks")
    alphas = env.cfg_get(cfg, "c1.pck_alpha", [0.1, 0.2])
    cl = C.discover("coach")
    if args.make_template:
        p1, p2 = posegt.make_template(cl, int(env.cfg_get(cfg, "c1.frames_per_phase", 3)), out, args.render_frames)
        print(f"Đã tạo: {p1}\n        {p2}\nĐiền x,y,visible vào pose_gt_template.csv rồi lưu thành assessment/data/pose_gt.csv")
        return 0
    df = posegt.load_gt(args.gt)
    if df is None:
        return report.no_data("C1", out, "chưa có nhãn tay assessment/data/pose_gt.csv.",
            "1) python assessment/C_pose_and_features/c1_pck_oks.py --make-template --render-frames\n"
            "2) Gán 17 keypoint trên các frame đã xuất (CVAT/labelme), ghi vào pose_gt.csv (stem,frame_idx,joint,x,y,visible)\n"
            "3) Nên có >= 3 frame/pha/clip cho >= 10 clip, phủ đủ các độ phân giải.")
    by = C.by_stem(cl)
    rows = []
    for stem in sorted(set(df.stem)):
        if stem not in by:
            continue
        seq, _ = scoring.ensure_tracked(by[stem], allow_extract=not args.no_extract)
        rows += evaluate_clip(by[stem], posegt.gt_frames(df, stem), seq, alphas)
    d = pd.DataFrame(rows)
    if d.empty:
        return report.no_data("C1", out, "không ghép được frame GT với dự đoán.", "Kiểm tra stem/frame_idx trong pose_gt.csv.")
    report.save_df(d, out / "c1_joint_errors.csv")
    n_boot = 300 if args.quick else 2000
    summ = []
    for strat in ("all", "phase", "band", "side", "joint"):
        groups = [("all", d)] if strat == "all" else list(d.groupby(strat))
        for name, g in groups:
            row = {"stratum": strat, "value": name, "n_joint_obs": len(g), "n_clips": g.stem.nunique(), "mean_err_norm": g.err_norm.mean()}
            for a in alphas:
                col = g[f"ok@{a}"].to_numpy(float)
                est, lo, hi = S.bootstrap_ci(lambda i, col=col: col[i].mean(), len(col), n_boot, seed=args.seed, groups=g.stem.to_numpy())
                row[f"PCK@{a}"], row[f"PCK@{a}_lo"], row[f"PCK@{a}_hi"] = est, lo, hi
            fr = g.drop_duplicates(["stem", "frame"])
            row["mean_OKS"] = fr.oks_frame.mean()
            summ.append(row)
    st = pd.DataFrame(summ)
    report.save_df(st, out / "c1_pck_oks_strata.csv")
    pk = float(st[(st.stratum == "all")][f"PCK@{alphas[-1]}"].iloc[0])
    crit = [report.criterion(f"PCK@{alphas[-1]} tổng", pk, ">=", env.cfg_get(cfg, "c1.pck_min", .9))]
    return report.finish("c1_pck_oks", out, {"n_frames": int(d.drop_duplicates(["stem", "frame"]).shape[0]), "n_clips": int(d.stem.nunique())},
                         crit, args.seed, report.md_table(st), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
