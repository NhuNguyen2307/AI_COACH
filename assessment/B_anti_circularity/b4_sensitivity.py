"""B4 — Sensitivity: đổi TỪNG tham số một và đo điểm thay đổi bao nhiêu so với cấu hình gốc (YAML V3.0).

Họ tham số: trọng số pha | dung sai (toàn cục và từng chỉ số) | độ rộng khoảng chuẩn (±10%) | cặp phân vị hiệu chuẩn |
giả định body_scale (35/45/55 cm cho hip_above_shoulder). Đạt khi Spearman > 0.9 và < 10% clip đổi mức xếp loại.
Nếu có điểm HLV (labels.jsonl) thì ghi thêm ΔMAE so với HLV.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import calib, clips as C, env, report, scoring, stats as S      # noqa: E402
from assess_lib.dispatch import load_runs                                       # noqa: E402

env.setup()
TITLE = "B4: Sensitivity trọng số / dung sai / khoảng chuẩn / body_scale"


def scaled_model(phase, frac=0.0, override=None):
    from stage4_scoring.reference_model import FixedRangeSpec, ReferenceModelBuilder
    specs = []
    for sp in calib.yaml_templates(phase):
        lo, hi = sp.min_value, sp.max_value
        if override and sp.feature_key in override:
            lo, hi = override[sp.feature_key]
        c, h = (lo + hi) / 2, (hi - lo) / 2 * (1 + frac)
        specs.append(FixedRangeSpec(sp.feature_key, c - h, c + h, sp.unit, sp.source_note))
    return ReferenceModelBuilder().build_fixed(env.SPORT, phase, specs)


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "b4_sensitivity")
    cl, runs, pipe = load_runs(args, "coach")
    R = [r for r in runs.values() if np.isfinite(r.overall)]
    if len(R) < 5:
        return report.no_data("B4", out, "chưa đủ clip chấm được.", "Cần >= 5 clip HLV có pose cache + phases.")
    plugin, base = pipe.plugin, scoring.default_refs(pipe)
    w0 = scoring.phase_weights(plugin)
    base_sc = {r.stem: scoring.rescore(r, base, plugin)[0] for r in R}
    good, warn = env.cfg_get(cfg, "grades.good", 85), env.cfg_get(cfg, "grades.warn", 60)
    scores = C.load_expert_scores()
    exp_mean = {s: np.mean([v["overall"] for v in d.values()]) for s, d in scores.items()}
    variants = []   # (family, name, kwargs)

    def add(fam, name, **kw):
        variants.append((fam, name, kw))

    scored = [p for p in ("vao_cho", "static", "sprint_start") if w0.get(p, 0) > 0]
    d = float(env.cfg_get(cfg, "b4.weight_delta", .1))
    for p in scored:
        for sgn in (+1, -1):
            w = dict(w0); w[p] = max(0.0, w[p] + sgn * d)
            tot = sum(w[q] for q in scored)
            add("weights", f"w[{p}]{sgn * d:+.2f}", weights={q: (w[q] / tot if q in scored else w0.get(q, 0)) for q in w0})
    add("weights", "equal_3_phases", weights={**w0, **{p: 1 / len(scored) for p in scored}})
    for p in scored:
        add("weights", f"drop_{p}", weights={**w0, p: 0.0})
    for s in env.cfg_get(cfg, "b4.tol_scales", [.8, 1.2]):
        add("tolerance", f"tol x{s}", tol_scale=s)
    feats = sorted({k for r in R for ph in C.PHASES for k, f in r.features.get(ph, {}).items() if not f["info"]})
    for k in feats:
        t = calib.tolerance_of(k, plugin)
        if np.isfinite(t):
            for s in (.8, 1.2):
                add("tolerance_per_feature", f"tol[{k}] x{s}", tol_override={k: t * s})
    f = float(env.cfg_get(cfg, "b4.range_shift_frac", .1))
    for sgn in (+1, -1):
        add("range_width", f"range width {sgn * f:+.0%}", refs={**base, **{p: scaled_model(p, sgn * f) for p in C.PHASES}})
    for lo_hi in env.cfg_get(cfg, "b4.percentile_pairs", [[5, 95], [25, 75]]):
        pool = [r for r in R if r.hlv_id in set(C.calibration_ids(cfg))] or R
        m = calib.nested_refs(calib.calibrate_models(pool, tuple(lo_hi), min(int(env.cfg_get(cfg, "calibration.min_n", 6)), max(3, len(pool) - 1))), base)
        add("percentile", f"calibrated P{lo_hi[0]}-P{lo_hi[1]} (nhóm chuẩn)", refs=m)
    for b in env.cfg_get(cfg, "b4.body_cm", [35, 45, 55]):
        if b != 45:
            ov = {"hip_above_shoulder_norm": (10.0 / b, 20.0 / b)}
            add("body_scale_assumption", f"body_scale={b}cm", refs={**base, "static": scaled_model("static", 0.0, ov)})
    rows = []
    for fam, name, kw in variants:
        refs = kw.pop("refs", base)
        sc = {r.stem: scoring.rescore(r, refs, plugin, **kw)[0] for r in R}
        a, b = [base_sc[r.stem] for r in R], [sc[r.stem] for r in R]
        ra = S.rank_agreement(a, b)
        ch, n = S.grade_change_rate(a, b, good, warn)
        row = {"family": fam, "variant": name, **ra, "grade_changes": ch, "grade_change_frac": ch / max(n, 1)}
        ex = [(s, exp_mean[s]) for s in sc if s in exp_mean and np.isfinite(sc[s])]
        if len(ex) >= 5:
            row["mae_vs_expert_base"] = S.error_metrics([base_sc[s] for s, _ in ex], [e for _, e in ex])["mae"]
            row["mae_vs_expert_variant"] = S.error_metrics([sc[s] for s, _ in ex], [e for _, e in ex])["mae"]
        rows.append(row)
    tab = pd.DataFrame(rows)
    report.save_df(tab, out / "b4_sensitivity.csv")
    fam = tab.groupby("family").agg(min_spearman=("spearman", "min"), max_grade_change=("grade_change_frac", "max"),
                                   max_mean_abs_delta=("mean_abs_delta", "max")).reset_index()
    report.save_df(fam, out / "b4_by_family.csv")
    plt = report.plt()
    if plt is not None:
        t = tab.sort_values("mean_abs_delta").tail(25)
        fig, ax = plt.subplots(figsize=(8, 0.28 * len(t) + 1.5))
        ax.barh(t.variant, t.mean_abs_delta); ax.set(xlabel="|Δ điểm| trung bình so với gốc", title="Tornado")
        report.savefig(fig, out / "b4_tornado.png")
    crit = [report.criterion("Spearman thấp nhất qua mọi biến thể", float(tab.spearman.min()), ">=", env.cfg_get(cfg, "b4.spearman_min", .9)),
            report.criterion("Tỉ lệ clip đổi xếp loại cao nhất", float(tab.grade_change_frac.max()), "<=", env.cfg_get(cfg, "b4.grade_change_max", .1))]
    return report.finish("b4_sensitivity", out, {"n_clips": len(R), "n_variants": len(tab), "by_family": fam.to_dict("records")},
                         crit, args.seed, report.md_table(fam) + "\n" + report.md_table(tab.sort_values("mean_abs_delta", ascending=False)), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
