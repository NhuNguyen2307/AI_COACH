"""D3 — Đồng thuận giữa HAI người gán nhãn pha: sai số biên (frame/ms), Cohen's kappa mức frame, ICC của vị trí biên.

Tiêu chí: sai số hệ thống so với người A KHÔNG được lớn hơn sai số giữa người A và người B (trần của nhãn).
Chuẩn bị người B:  --make-blind-set N  (chọn N clip, ghi danh sách). Người B đánh dấu bằng tools/marking/mark_phases.py
vào thư mục riêng (vd data/phases_B) với annotator_id khác, KHÔNG xem nhãn của A.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, oof, posegt, report, stats as S      # noqa: E402

env.setup()
TITLE = "D3: Inter-annotator agreement của nhãn pha"
PH = ["vao_cho", "static", "sprint_start", "drive_phase"]


def frame_labels(wins, n):
    lab = np.array(["none"] * n, dtype=object)
    for p, (s, e) in wins.items():
        lab[max(s, 0):min(e, n - 1) + 1] = p
    return lab


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--dir-a", type=Path, default=env.PROJECT_ROOT / "data" / "phases")
    ap.add_argument("--dir-b", type=Path, default=env.PROJECT_ROOT / "data" / "phases_B")
    ap.add_argument("--make-blind-set", type=int, default=0)
    ap.add_argument("--oof", type=Path, default=None, help="reports/oof_<tag>.json để so với sai số hệ thống")
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "d3_inter_annotator")
    cl = C.discover("coach")
    if args.make_blind_set:
        rng = env.set_seed(args.seed)
        pick = sorted(rng.choice([c.stem for c in cl], min(args.make_blind_set, len(cl)), replace=False).tolist())
        (out / "annotator_B_clips.txt").write_text("\n".join(pick), encoding="utf-8")
        print("Danh sách clip cho người B:", out / "annotator_B_clips.txt")
        return 0
    stems = [c.stem for c in cl if (args.dir_b / f"{c.stem}.phases.json").exists() and (args.dir_a / f"{c.stem}.phases.json").exists()]
    if len(stems) < 5:
        return report.no_data("D3", out, f"chỉ {len(stems)} clip có nhãn của cả 2 người (cần 10–15).",
                              f"1) python assessment/D_phase_segmentation/d3_inter_annotator.py --make-blind-set 12\n2) Người B đánh dấu các clip đó vào {args.dir_b} (mark_phases.py, annotator_id khác, không xem nhãn A)\n3) Chạy lại.")
    tol = env.cfg_get(cfg, "d.tol_ms", [50, 100, 200])
    rows, la, lb = [], [], []
    by = C.by_stem(cl)
    for s in stems:
        wa, wb = posegt.phase_windows(args.dir_a / f"{s}.phases.json"), posegt.phase_windows(args.dir_b / f"{s}.phases.json")
        fps = by[s].fps
        n = int(max([e for _, e in wa.values()] + [e for _, e in wb.values()])) + 1
        la += frame_labels(wa, n).tolist(); lb += frame_labels(wb, n).tolist()
        for p in PH:
            for k, nm in ((0, "start"), (1, "end")):
                if p in wa and p in wb:
                    d = wb[p][k] - wa[p][k]
                    rows.append({"stem": s, "boundary": f"{p}.{nm}", "a": wa[p][k], "b": wb[p][k], "diff_frames": d, "diff_ms": d / fps * 1000, "fps": fps})
    d = pd.DataFrame(rows)
    report.save_df(d, out / "d3_boundary_diffs.csv")
    bt = []
    for b, g in d.groupby("boundary"):
        mat = g[["a", "b"]].to_numpy(float)
        bt.append({"boundary": b, "n": len(g), "mae_ms": g.diff_ms.abs().mean(), "median_abs_ms": g.diff_ms.abs().median(), "bias_ms": g.diff_ms.mean(),
                   **{f"within_{int(t)}ms": float((g.diff_ms.abs() <= t).mean()) for t in tol}, "icc2_1": S.icc_matrix(mat, "ICC2_1")})
    bt = pd.DataFrame(bt)
    report.save_df(bt, out / "d3_by_boundary.csv")
    kappa = S.cohen_kappa(la, lb)
    res = {"n_clips": len(stems), "kappa_frame_level": kappa, "human_mae_ms": float(d.diff_ms.abs().mean()), "human_median_abs_ms": float(d.diff_ms.abs().median()),
           "icc2_1_all_boundaries": S.icc_matrix(d[["a", "b"]].to_numpy(float), "ICC2_1")}
    crit = [report.criterion("Cohen's kappa (frame-level, 2 người)", kappa, ">=", env.cfg_get(cfg, "d3.kappa_min", .8))]
    if args.oof is None:
        c = oof.find_reports()
        args.oof = c[0] if c else None
    if args.oof and Path(args.oof).exists():
        sysd = oof.long_table(oof.load(args.oof))
        sysd = sysd[sysd.stem.isin(stems) & ~sysd.missed]
        res["system_vs_A_mae_ms"] = float(sysd.diff_ms.abs().mean()) if len(sysd) else np.nan
        res["system_oof_report"] = str(args.oof)
        crit.append(report.criterion("MAE hệ thống−A không lớn hơn MAE người−người (tỉ số <= 1)", res["system_vs_A_mae_ms"] / res["human_mae_ms"] if res["human_mae_ms"] else np.nan, "<=", 1.0,
                                     "sai số hệ thống nhỏ hơn sai số giữa 2 người = đã chạm trần của nhãn"))
    return report.finish("d3_inter_annotator", out, res, crit, args.seed, report.md_table(bt), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
