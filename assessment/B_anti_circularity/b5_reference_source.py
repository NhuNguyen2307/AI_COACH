"""B5 — Hệ thống phụ thuộc bao nhiêu vào MẪU thu thập? So các NGUỒN khoảng chuẩn:
  S1 YAML đang dùng (cố định) | S2 YAML thay thế (mặc định V3.1 'sprint_start (1).yaml', chỉ đổi khoảng chuẩn, giữ dung sai S1)
  S3 hiệu chuẩn từ nhóm chuẩn (in-sample) | S4 hiệu chuẩn lồng LOSO (không thấy chính HLV đó)
So với S1: Spearman, |Δ điểm|, số clip đổi xếp loại, tỉ lệ chỉ số nằm trong khoảng (pass-rate), và độ chồng lấn (IoU) từng khoảng chuẩn.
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
TITLE = "B5: Khoảng chuẩn cố định (YAML/giáo trình) vs thống kê (P10-P90)"


def alt_models(path: Path):
    from stage4_scoring.reference_model import ReferenceModelBuilder
    from stage5_eval import loso_cv_eval as L
    ysp = L.SportYaml(path)
    b = ReferenceModelBuilder()
    return {ph: b.build_fixed(env.SPORT, ph, ysp.fixed_specs(ph)) for ph in C.ALL_PHASES if ysp.fixed_specs(ph)}


def pass_rate(run, refs, plugin):
    _, _, reps = scoring.rescore(run, refs, plugin)
    v = [fs.is_in_range for ph in C.PHASES if ph in reps for fs in reps[ph].feature_scores
         if not fs.is_info_only and np.isfinite(fs.score_0_100)]
    return float(np.mean(v)) if v else float("nan")


def iou(a, b):
    lo, hi = max(a[0], b[0]), min(a[1], b[1])
    u = max(a[1], b[1]) - min(a[0], b[0])
    return max(0.0, hi - lo) / u if u > 0 else float("nan")


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--alt-yaml", default=None)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "b5_reference_source")
    _, runs, pipe = load_runs(args, "coach")
    R = list(runs.values())
    if len(R) < 5:
        return report.no_data("B5", out, "chưa đủ clip.", "Cần >= 5 clip HLV.")
    plugin, base = pipe.plugin, scoring.default_refs(pipe)
    pct = tuple(env.cfg_get(cfg, "calibration.percentiles", [10, 90]))
    min_n = int(env.cfg_get(cfg, "calibration.min_n", 6))
    pool = [r for r in R if r.hlv_id in set(C.calibration_ids(cfg))] or R
    sources = {"S1_yaml_active": base}
    alt_path = env.PROJECT_ROOT / (args.alt_yaml or env.cfg_get(cfg, "b5.textbook_yaml", ""))
    alt_note = ""
    if alt_path.is_file() and alt_path.resolve() != env.SPORT_YAML.resolve():
        try:
            sources["S2_yaml_alt"] = scoring.default_refs(pipe) | alt_models(alt_path)
            alt_note = f"{alt_path.name}: {env.yaml_version_header(alt_path, 3)}"
        except Exception as e:  # noqa: BLE001
            alt_note = f"không nạp được {alt_path.name}: {e}"
    else:
        alt_note = f"không tìm thấy YAML thay thế ({alt_path.name}) hoặc trùng bản đang dùng"
    m3 = calib.nested_refs(calib.calibrate_models(pool, pct, min(min_n, max(3, len(pool) - 1))), base)
    sources["S3_calibrated_pool"] = m3
    scores = {k: {r.stem: scoring.rescore(r, m, plugin)[0] for r in R} for k, m in sources.items()}
    s4 = {}
    for h in sorted({r.hlv_id for r in R}):
        m = calib.nested_refs(calib.calibrate_models([r for r in R if r.hlv_id != h], pct, min_n), base)
        for r in R:
            if r.hlv_id == h:
                s4[r.stem] = scoring.rescore(r, m, plugin)[0]
    scores["S4_nested_loso"] = s4
    good, warn = env.cfg_get(cfg, "grades.good", 85), env.cfg_get(cfg, "grades.warn", 60)
    df = pd.DataFrame(scores).assign(stem=[r.stem for r in R])
    report.save_df(df, out / "b5_scores_by_source.csv")
    rows = []
    for k, sc in scores.items():
        a, b = [scores["S1_yaml_active"][r.stem] for r in R], [sc[r.stem] for r in R]
        ra = S.rank_agreement(a, b)
        ch, n = S.grade_change_rate(a, b, good, warn)
        refs = sources.get(k)
        pr = float(np.nanmean([pass_rate(r, refs, plugin) for r in R])) if refs else float("nan")
        rows.append({"source": k, "mean_score": float(np.nanmean(b)), **{x: ra[x] for x in ("spearman", "mean_abs_delta", "mean_delta")},
                     "grade_changes": ch, "feature_pass_rate": pr})
    tab = pd.DataFrame(rows)
    report.save_df(tab, out / "b5_source_comparison.csv")
    rng_rows = []
    cmp = {"S1": base, "S3": m3, **({"S2": sources["S2_yaml_alt"]} if "S2_yaml_alt" in sources else {})}
    tbl = {k: {(r["phase"], r["feature_key"]): (r["lo"], r["hi"]) for r in calib.model_bounds(m)} for k, m in cmp.items()}
    for key in sorted(tbl["S1"]):
        row = {"phase": key[0], "feature": key[1]}
        for k in tbl:
            if key in tbl[k]:
                row[f"{k}_lo"], row[f"{k}_hi"] = tbl[k][key]
        for k in ("S2", "S3"):
            if k in tbl and key in tbl[k]:
                row[f"IoU_S1_{k}"] = iou(tbl["S1"][key], tbl[k][key])
        rng_rows.append(row)
    rt = pd.DataFrame(rng_rows)
    report.save_df(rt, out / "b5_range_table.csv")
    worst = float(tab.loc[tab.source != "S1_yaml_active", "spearman"].min())
    crit = [report.criterion("Spearman thấp nhất giữa các nguồn so với S1", worst, ">=", 0.9, "đo độ phụ thuộc vào nguồn khoảng chuẩn")]
    body = f"**YAML thay thế:** {alt_note}\n\n" + report.md_table(tab) + "\n" + report.md_table(rt)
    return report.finish("b5_reference_source", out, {"alt_yaml": alt_note, "sources": list(scores)}, crit, args.seed, body, title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
