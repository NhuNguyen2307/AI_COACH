"""A2 — Known-groups validity: điểm hệ thống có phân biệt HLV với học viên / clip cố ý sai không?

Nhóm so sánh:
  expert  = clip coach_*;   novice = clip trainee_* và/hoặc clip gắn is_deliberately_incorrect trong labels.jsonl.
Chỉ số: Mann-Whitney U, AUC (CI bootstrap), Cliff's delta, ngưỡng Youden, độ nhạy/đặc hiệu tại ngưỡng cảnh báo.
--proxy : chế độ DỰ PHÒNG khi chưa có học viên thật — làm lệch khớp có chủ đích clip HLV (xoay 2D). Kết quả ghi
          nhãn PROXY, KHÔNG thay thế bằng chứng từ học viên thật; chỉ chứng minh hệ thống 'nhạy' với lỗi đã biết.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, report, scoring, stats as S      # noqa: E402
from assess_lib.dispatch import load_runs                                # noqa: E402

env.setup()
TITLE = "A2: Known-groups validity (HLV vs học viên / lỗi cố ý)"


def proxy_runs(cl, pipe, dose, allow_extract):
    from stage5_eval.synthetic_perturbation import dominant_front, perturb
    kinds = [("knee", "front"), ("knee", "back"), ("trunk", None)]
    out = {}
    for c in cl:
        seq, src = scoring.ensure_tracked(c, pipe, allow_extract=allow_extract)
        front = c.front_leg_override or dominant_front(seq, None)
        for kind, arg in kinds:
            if kind == "knee" and front is None:
                continue
            seq2 = perturb(seq, kind, arg, front or "left", dose)
            name = f"PROXY_{kind}{arg or ''}_{c.stem}"
            c2 = C.ClipInfo(**{**c.__dict__, "stem": name})
            try:
                r = scoring.run_clip(c2, pipe, seq=seq2, seq_source=src + "+perturbed", fps=c.fps,
                                     phases_path=c.phases_path, use_cache=False)
                r.group = "proxy_novice"
                out[name] = r
            except Exception as e:  # noqa: BLE001
                print("  proxy lỗi", name, e)
    return out


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--proxy", action="store_true")
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "a2_known_groups")
    cl, runs, pipe = load_runs(args, "all")
    deliberate = {s for s, d in C.load_expert_scores().items() if any(v["deliberate"] for v in d.values())}
    expert = {s: r for s, r in runs.items() if r.group == "coach" and s not in deliberate}
    novice = {s: r for s, r in runs.items() if r.group == "trainee" or s in deliberate}
    kind = "real"
    if len(novice) < 5:
        if not args.proxy:
            return report.no_data("A2", out, f"chỉ có {len(novice)} clip học viên/cố ý sai (cần >=10).",
                "Quay 10–15 clip người mới tập (hoặc nhờ bạn cố ý làm sai tư thế) đặt tên trainee_<ID>_running_vNNN.mp4,\n"
                "đánh dấu mốc pha (tools/marking/mark_phases.py) và chạy lại. Hoặc chạy với --proxy để kiểm tra nhạy với lỗi mô phỏng.")
        coach_cl = [c for c in cl if c.group == "coach"]
        novice = proxy_runs(coach_cl, pipe, float(env.cfg_get(cfg, "a2.proxy_dose_deg", 25)), not args.no_extract)
        kind = "PROXY"
    rows = [{"stem": s, "group": "expert", "overall": r.overall, **{f"score_{p}": r.phase_scores.get(p) for p in C.PHASES}}
            for s, r in expert.items()]
    rows += [{"stem": s, "group": "novice", "overall": r.overall, **{f"score_{p}": r.phase_scores.get(p) for p in C.PHASES}}
             for s, r in novice.items()]
    df = pd.DataFrame(rows)
    report.save_df(df, out / "a2_scores.csv")
    e, n = df[df.group == "expert"], df[df.group == "novice"]
    res = {"comparison_kind": kind, "n_expert": len(e), "n_novice": len(n)}
    tab = []
    for col in ["overall"] + [f"score_{p}" for p in C.PHASES]:
        a = S.mann_whitney_auc(e[col].dropna(), n[col].dropna())
        _, lo, hi = S.auc_boot_ci(e[col].dropna(), n[col].dropna(), 300 if args.quick else 2000, args.seed)
        tab.append({"measure": col, "mean_expert": e[col].mean(), "mean_novice": n[col].mean(), **a, "auc_lo": lo, "auc_hi": hi})
    tab = pd.DataFrame(tab)
    report.save_df(tab, out / "a2_auc.csv")
    t = float(env.cfg_get(cfg, "grades.warn", 60))
    y = np.r_[np.zeros(len(e)), np.ones(len(n))]
    sc = np.r_[e.overall.values, n.overall.values]
    res["youden"] = S.youden_threshold(y, -sc)
    res["at_warn_threshold"] = S.binary_confusion(y[np.isfinite(sc)], (sc[np.isfinite(sc)] < t).astype(int))
    plt = report.plt()
    if plt is not None:
        fig, ax = plt.subplots(figsize=(5, 4.5))
        ax.boxplot([e.overall.dropna(), n.overall.dropna()], showmeans=True); ax.set_xticks([1, 2]); ax.set_xticklabels(["HLV", f"Học viên ({kind})"])
        ax.axhline(t, color="r", ls="--", lw=1); ax.set_ylabel("Điểm tổng hệ thống")
        report.savefig(fig, out / "a2_boxplot.png")
    auc = float(tab.loc[tab.measure == "overall", "auc"].iloc[0])
    crit = [report.criterion(f"AUC điểm tổng ({kind})", auc, ">=", env.cfg_get(cfg, "a2.auc_min", 0.8),
                             "PROXY: không thay thế học viên thật" if kind == "PROXY" else "")]
    res["table"] = tab.to_dict("records")
    body = report.md_table(tab) + ("\n> **PROXY**: nhóm 'novice' là clip HLV bị làm lệch khớp 2D có chủ đích, không phải người mới tập.\n" if kind == "PROXY" else "")
    return report.finish("a2_known_groups", out, res, crit, args.seed, body, title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
