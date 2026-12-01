"""A1 — ICC, Lin's CCC (bootstrap CI), Bland-Altman: hệ thống vs điểm TB của >=2 người chấm.

Báo cáo theo LỚP (strata):  all | outside_calibration (bằng chứng chính) | calibration_only | normal_res.
Mốc trần = ICC giữa các người chấm. Đạt khi ICC(hệ thống+HLV) >= 90% ICC(giữa HLV) và cận dưới CI của CCC > ngưỡng.
Dữ liệu: data/labels.jsonl (nhập bằng tools/report/labels_tool.py — phiếu chấm ẩn danh, xáo thứ tự).
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, report, stats as S      # noqa: E402
from assess_lib.dispatch import load_runs                       # noqa: E402

env.setup()

TITLE = "A1: ICC / Lin's CCC / Bland-Altman (hệ thống vs >=2 người chấm)"


def strata_stems(runs, pool_ids):
    st = {"all": list(runs)}
    st["outside_calibration"] = [s for s, r in runs.items() if r.hlv_id not in pool_ids]
    st["calibration_only"] = [s for s, r in runs.items() if r.hlv_id in pool_ids]
    st["normal_res"] = [s for s, r in runs.items() if not r.low_res]
    return st


def analyze(stems, runs, scores, annotators, n_boot, seed):
    keep, coach = C.expert_matrix(scores, annotators, stems)
    keep2 = [(s, row) for s, row in zip(keep, coach) if np.isfinite(runs[s].overall)]
    if len(keep2) < 5:
        return None, keep
    keep = [s for s, _ in keep2]
    coach = np.array([r for _, r in keep2])
    syst = np.array([runs[s].overall for s in keep])
    cm = coach.mean(1)
    out = {"n": len(keep), "k_annotators": len(annotators),
           "coach_score_range": [float(cm.min()), float(cm.max())], "system_range": [float(syst.min()), float(syst.max())]}
    mat_s = np.column_stack([coach, syst])
    for kind in ("ICC2_1", "ICC3_1"):
        ic_c = S.icc_with_ci(coach, kind, n_boot, seed)
        ic_s = S.icc_with_ci(mat_s, kind, n_boot, seed)
        out[kind] = {"inter_coach": ic_c, "with_system": ic_s,
                     "ratio": ic_s["icc"] / ic_c["icc"] if ic_c["icc"] and ic_c["icc"] > 0 else float("nan")}
    est, lo, hi = S.bootstrap_ci(lambda i: S.lin_ccc(syst[i], cm[i]), len(keep), n_boot, seed=seed)
    out["ccc_system_vs_coach_mean"] = {"ccc": est, "ci_lo": lo, "ci_hi": hi}
    if coach.shape[1] >= 2:
        out["ccc_coach_vs_coach"] = S.lin_ccc(coach[:, 0], coach[:, 1])
    out["bland_altman"] = S.bland_altman(syst, cm)
    out["error"] = S.error_metrics(syst, cm)
    rho, p = S.spearman(syst, cm)
    est, lo, hi = S.bootstrap_ci(lambda i: S.spearman(syst[i], cm[i])[0], len(keep), n_boot, seed=seed)
    out["spearman"] = {"rho": rho, "p": p, "ci_lo": lo, "ci_hi": hi}
    # theo pha
    per = {}
    for ph in C.PHASES:
        xs, ys = [], []
        for s in keep:
            c = [scores[s][a]["phases"][ph] for a in annotators if ph in scores[s][a]["phases"]]
            sp = runs[s].phase_scores.get(ph, np.nan)
            if len(c) == len(annotators) and np.isfinite(sp):
                xs.append(np.mean(c)); ys.append(sp)
        if len(xs) >= 5:
            per[ph] = {"n": len(xs), **S.error_metrics(ys, xs), "spearman": S.spearman(ys, xs)[0],
                       "ccc": S.lin_ccc(ys, xs)}
    out["per_phase"] = per
    table = pd.DataFrame({"stem": keep, "system": syst, "coach_mean": cm,
                          **{f"coach_{a}": coach[:, i] for i, a in enumerate(annotators)}})
    return (out, table), keep


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--annotators", nargs="*", default=None)
    ap.add_argument("--labels", type=Path, default=None)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "a1_agreement")
    scores_all = C.load_expert_scores(None, args.labels)
    ann = args.annotators or env.cfg_get(cfg, "a1.annotators") or sorted({a for d in scores_all.values() for a in d})
    scores = C.load_expert_scores(ann, args.labels)
    if len(ann) < 2 or not scores:
        return report.no_data("A1", out, f"cần >=2 người chấm trong data/labels.jsonl (hiện: {ann or 'không có'}).",
            "1) python tools/report/labels_tool.py sheet --clips-file <stems.txt> --annotators HLV_A HLV_B\n"
            "2) Hai HLV chấm ĐỘC LẬP, mù điểm hệ thống, không xem điểm của nhau (thứ tự clip đã xáo).\n"
            "3) python tools/report/labels_tool.py import --sheet data/label_sheets/HLV_A.csv --annotator HLV_A\n"
            "4) Chạy lại mục này. Khuyến nghị chấm cả 23 clip (báo cáo 2 lớp: ngoài nhóm chuẩn / toàn bộ).")
    pool = set(C.calibration_ids(cfg))
    _, runs, _ = load_runs(args)
    n_boot = 300 if args.quick else int(env.cfg_get(cfg, "a1.n_boot", 2000))
    res, rows = {}, []
    for name, stems in strata_stems(runs, pool).items():
        r, _ = analyze(stems, runs, scores, ann, n_boot, args.seed)
        if r is None:
            res[name] = {"n": len(stems), "note": "không đủ clip có đủ người chấm (<5)"}
            continue
        r, table = r
        res[name] = r
        table.assign(stratum=name).to_csv(out / f"a1_per_clip_{name}.csv", index=False, encoding="utf-8-sig")
        e = r["ICC2_1"]
        rows.append({"stratum": name, "n": r["n"], "coach_range": f"{r['coach_score_range'][0]:.0f}-{r['coach_score_range'][1]:.0f}",
                     "ICC2_1 coach": e["inter_coach"]["icc"], "ICC2_1 +system": e["with_system"]["icc"],
                     "ratio": e["ratio"], "CCC": r["ccc_system_vs_coach_mean"]["ccc"],
                     "CCC lo": r["ccc_system_vs_coach_mean"]["ci_lo"], "MAE": r["error"]["mae"],
                     "bias": r["bland_altman"]["bias"], "spearman": r["spearman"]["rho"]})
    tab = pd.DataFrame(rows)
    report.save_df(tab, out / "a1_strata.csv")
    primary = res.get("outside_calibration") if isinstance(res.get("outside_calibration"), dict) and "ICC2_1" in res["outside_calibration"] else res.get("all")
    crit = []
    if primary and "ICC2_1" in primary:
        crit = [report.criterion("ICC2_1 ratio (hệ thống+HLV / giữa HLV)", primary["ICC2_1"]["ratio"], ">=", env.cfg_get(cfg, "a1.icc_ratio_min", 0.9)),
                report.criterion("CCC cận dưới CI95", primary["ccc_system_vs_coach_mean"]["ci_lo"], ">=", env.cfg_get(cfg, "a1.ccc_lower_ci_min", 0.75))]
        plt = report.plt()
        if plt is not None:
            t = pd.read_csv(out / f"a1_per_clip_{'outside_calibration' if 'outside_calibration' in res and 'ICC2_1' in res['outside_calibration'] else 'all'}.csv")
            fig, ax = plt.subplots(1, 2, figsize=(11, 4.5))
            ax[0].scatter(t.coach_mean, t.system); ax[0].plot([0, 100], [0, 100], "k--", lw=1)
            ax[0].set(xlabel="Điểm HLV (TB)", ylabel="Điểm hệ thống", xlim=(0, 100), ylim=(0, 100), title="Đồng thuận")
            m, d = (t.system + t.coach_mean) / 2, t.system - t.coach_mean
            ba = primary["bland_altman"]
            ax[1].scatter(m, d); ax[1].axhline(ba["bias"], color="r")
            for y in (ba["loa_lo"], ba["loa_hi"]): ax[1].axhline(y, color="gray", ls="--")
            ax[1].set(xlabel="Trung bình", ylabel="Hệ thống − HLV", title="Bland–Altman")
            report.savefig(fig, out / "a1_agreement.png")
    notes = ("\n**Lưu ý diễn giải:** ICC phụ thuộc phương sai giữa clip. Lớp `calibration_only` có điểm hệ thống gần "
             "hằng số (ceiling effect) nên ICC thấp không có nghĩa hệ thống sai. Bằng chứng chính = lớp "
             "`outside_calibration`. Với k=2 người chấm, ICC giữa người chấm kém ổn định; nêu rõ đây là giới hạn.\n")
    return report.finish("a1_agreement", out, res, crit, args.seed, report.md_table(tab) + notes, {"annotators": ann}, TITLE)


if __name__ == "__main__":
    sys.exit(run())
