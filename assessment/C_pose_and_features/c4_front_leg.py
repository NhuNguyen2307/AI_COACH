"""C4 — Độ chính xác xác định CHÂN TRƯỚC: heuristic đa số phiếu (đường của app) vs nhãn tay front_leg_override.

PHẠM VI: front_leg_override là nhãn chân trước của TƯ THẾ XUẤT PHÁT (Vào chỗ / Sẵn sàng). Ở pha chạy (sprint_start, drive_phase)
hai chân đổi vai trò mỗi bước nên "chân trước" không còn một giá trị cố định: tiêu chí đạt/không đạt CHỈ tính ở vao_cho và static;
các pha còn lại vẫn xuất ra bảng để tham khảo. Thêm phần TÁC ĐỘNG LÊN ĐIỂM: chấm lại với chân trước = nhãn tay rồi so với điểm mặc định.

Đo theo từng pha: tỉ lệ frame đúng, tỉ lệ clip đúng (đa số phiếu trong cửa sổ pha), tỉ lệ đảo trái/phải giữa các frame
trong cùng pha (mất ổn định), độ tin cậy trung bình. CHÚ Ý: đường chấm của app (Pipeline) không truyền front_side_hint
nên dùng đúng heuristic này -> sai chân trước = sai knee_front/knee_back = sai điểm.
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, posegt, report, scoring, stats as S      # noqa: E402
from assess_lib.dispatch import load_runs                                         # noqa: E402

env.setup()
TITLE = "C4: Độ chính xác xác định chân trước theo pha"


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "c4_front_leg")
    from core.side_mapping import determine_front_leg_with_confidence, majority_front_leg
    cl = [c for c in C.discover("coach") if c.front_leg_override and c.pose_cache_path]
    if len(cl) < 3:
        return report.no_data("C4", out, f"chỉ {len(cl)} clip có front_leg_override trong phases.json.",
                              "Gán chân trước bằng tools/marking/mark_phases.py (trường front_leg_override) cho các clip.")
    rows_f, rows_c = [], []
    for c in cl:
        seq, _ = scoring.ensure_tracked(c, allow_extract=not args.no_extract)
        wins = posegt.phase_windows(c.phases_path)
        for ph, (s0, e0) in wins.items():
            sub = [pf for pf in seq if s0 <= pf.frame_idx <= e0]
            if len(sub) < 3:
                continue
            preds, confs = [], []
            for pf in sub:
                try:
                    side, conf = determine_front_leg_with_confidence(pf)
                except Exception:  # noqa: BLE001
                    side, conf = None, np.nan
                preds.append(side); confs.append(conf)
            valid = [p for p in preds if p in ("left", "right")]
            maj, vote = majority_front_leg(sub) if valid else (None, 0.0)
            flips = int(sum(1 for a, b in zip(valid[:-1], valid[1:]) if a != b))
            rows_c.append({"stem": c.stem, "phase": ph, "band": c.band, "truth": c.front_leg_override, "majority": maj,
                           "vote_ratio": vote, "abstained": maj is None, "clip_correct": maj == c.front_leg_override, "frame_acc": float(np.mean([p == c.front_leg_override for p in valid])) if valid else np.nan,
                           "n_frames": len(sub), "none_frac": 1 - len(valid) / len(sub), "flip_rate": flips / max(len(valid) - 1, 1),
                           "mean_conf": float(np.nanmean(confs)) if np.isfinite(confs).any() else np.nan})
    d = pd.DataFrame(rows_c)
    report.save_df(d, out / "c4_per_clip_phase.csv")
    tab = d.groupby("phase").agg(n_clips=("stem", "nunique"), clip_accuracy=("clip_correct", "mean"), abstain_rate=("abstained", "mean"), frame_accuracy=("frame_acc", "mean"),
                                 none_frac=("none_frac", "mean"), flip_rate=("flip_rate", "mean"), mean_conf=("mean_conf", "mean")).reset_index()
    wil = d.groupby("phase").clip_correct.agg(["sum", "count"])
    tab["clip_acc_wilson_lo"] = [S.wilson_ci(int(wil.loc[p, "sum"]), int(wil.loc[p, "count"]))[1] for p in tab.phase]
    report.save_df(tab, out / "c4_by_phase.csv")
    wrong = d[~d.clip_correct]
    report.save_df(wrong, out / "c4_errors.csv")
    SET_PHASES = ["vao_cho", "static"]
    scored = d[d.phase.isin(SET_PHASES)]
    decided = scored[~scored.abstained]
    crit = [report.criterion("Độ chính xác clip khi heuristic quyết định (vao_cho + static)",
                             float(decided.clip_correct.mean()) if len(decided) else float("nan"), ">=", env.cfg_get(cfg, "c4.accuracy_min", .95)),
            report.criterion("Tỉ lệ clip-pha heuristic bỏ phiếu trắng (vao_cho + static)", float(scored.abstained.mean()) if len(scored) else float("nan"), "<=", 0.10,
                             "bỏ phiếu trắng = app dùng mặc định/giữ nguyên bên trái-phải: rủi ro đảo knee_front/back")]
    # ---- Tác động lên điểm: chấm lại với chân trước = nhãn tay (vá Normalizer._majority_front_side trong phạm vi lệnh gọi) ----
    from stage3_features.normalizer import Normalizer
    _cl, runs, pipe = load_runs(args, "coach")
    orig = Normalizer.__dict__["_majority_front_side"]
    imp = []
    for c in cl:
        base = runs.get(c.stem)
        if base is None:
            continue
        seq, src = scoring.ensure_tracked(c, pipe, allow_extract=not args.no_extract)
        Normalizer._majority_front_side = staticmethod(lambda _seq, _o=c.front_leg_override: _o)
        try:
            r = scoring.run_clip(C.ClipInfo(**{**c.__dict__, "stem": c.stem + "__frontfix"}), pipe, seq=seq, seq_source=src, fps=c.fps, use_cache=False)
        finally:
            Normalizer._majority_front_side = orig
        row = {"stem": c.stem, "overall_default": base.overall, "overall_with_label": r.overall, "abs_delta": abs(r.overall - base.overall)}
        for ph in ("vao_cho", "static", "sprint_start"):
            row[f"d_{ph}"] = abs(r.phase_scores.get(ph, np.nan) - base.phase_scores.get(ph, np.nan))
        for ph, k in (("static", "knee_front_angle"), ("static", "knee_back_angle")):
            v0, v1 = base.features.get(ph, {}).get(k), r.features.get(ph, {}).get(k)
            row[f"{ph}.{k}_default"], row[f"{ph}.{k}_label"] = (v0 or {}).get("value", np.nan), (v1 or {}).get("value", np.nan)
        imp.append(row)
    ip = pd.DataFrame(imp)
    if len(ip):
        report.save_df(ip, out / "c4_score_impact.csv")
        crit.append(report.criterion("|Δ điểm tổng| trung bình khi dùng nhãn chân trước tay", float(ip.abs_delta.mean()), "<=", 2.0,
                                     "đây mới là tác động thật của lỗi chân trước lên điểm"))
        crit.append(report.criterion("|Δ điểm tổng| lớn nhất", float(ip.abs_delta.max()), "<=", 5.0))
    return report.finish("c4_front_leg", out, {"n_clips": len(cl), "n_wrong_clip_phase": len(wrong), "score_impact_mean_abs_delta": float(ip.abs_delta.mean()) if len(ip) else None}, crit, args.seed, report.md_table(tab) + "\n**Tác động lên điểm (nhãn tay vs heuristic):**\n" + report.md_table(ip.sort_values("abs_delta", ascending=False) if len(ip) else ip) + "\n**Sai:**\n" + report.md_table(wrong), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
