"""D4 — Ablation bộ phân đoạn pha: chạy tools/training/eval_oof.py với các biến thể cấu hình rồi so sánh theo ms và kiểm định ghép cặp.

Biến thể khai trong d4_variants bên dưới (hoặc --variant tên='tham số'). Mỗi biến thể ghi reports/oof_<tag>.json (đã có thì dùng lại,
--rerun để chạy lại). Baseline heuristic: đưa JSON có cùng định dạng qua --extra-json tag=đường_dẫn.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import env, oof, report, stats as S      # noqa: E402

env.setup()
TITLE = "D4: Ablation bộ phân đoạn (backend, torso-scale, time-features, decoder)"
VARIANTS = {
    "abl_baseline": [],
    "abl_logreg": ["--backend", "logreg"],
    "abl_no_torso_scale": ["--no-torso-scale"],
    "abl_time_features": ["--time-features"],
    "abl_no_skip_penalty": ["--skip-penalty", "0.0"],
    "abl_no_emission_scale": ["--emission-scale", "1.0"],
}


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--rerun", action="store_true")
    ap.add_argument("--variant", nargs="*", default=[], help="tên='--flag giá_trị ...'")
    ap.add_argument("--extra-json", nargs="*", default=[], help="tag=đường_dẫn_oof.json (vd heuristic)")
    ap.add_argument("--no-run", action="store_true", help="chỉ so sánh các JSON đã có")
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "d4_ablation")
    variants = dict(VARIANTS)
    for v in args.variant:
        name, _, flags = v.partition("=")
        variants[name] = flags.split()
    tool = env.PROJECT_ROOT / "tools" / "training" / "eval_oof.py"
    reports = {}
    for name, flags in variants.items():
        p = env.PROJECT_ROOT / "reports" / f"oof_{name}.json"
        if (args.rerun or not p.exists()) and not args.no_run:
            if not tool.exists():
                return report.no_data("D4", out, "không thấy tools/training/eval_oof.py.", "Cần tool huấn luyện/đánh giá pha của dự án.")
            cmd = [sys.executable, str(tool), "--tag", name, "--seed", str(args.seed), *flags]
            print(">>", " ".join(cmd))
            r = subprocess.run(cmd, cwd=env.PROJECT_ROOT)
            if r.returncode != 0:
                print(f"  [!] {name} lỗi (mã {r.returncode})")
        if p.exists():
            reports[name] = oof.load(p)
    for kv in args.extra_json:
        tag, _, path = kv.partition("=")
        if Path(path).exists():
            r = oof.load(Path(path)); r["_tag"] = tag; reports[tag] = r
    if len(reports) < 2:
        return report.no_data("D4", out, f"chỉ có {len(reports)} báo cáo OOF.", "Cần >= 2 biến thể (chạy không --no-run, cần đủ pose cache + nhãn pha).")
    head = float(env.cfg_get(cfg, "d.headline_ms", 200))
    clipsc, rows = {}, []
    base = "abl_baseline" if "abl_baseline" in reports else next(iter(reports))
    for tag, rep in reports.items():
        df = oof.long_table(rep)
        clipsc[tag] = oof.clip_scores(df, head)
        rows.append({"variant": tag, **oof.summarize(df, env.cfg_get(cfg, "d.tol_ms", [50, 100, 200])), "clip_hit_rate": clipsc[tag].mean()})
    tab = pd.DataFrame(rows)
    for i, r in tab.iterrows():
        if r.variant != base:
            common = clipsc[base].index.intersection(clipsc[r.variant].index)
            tab.loc[i, "diff_vs_base"] = float((clipsc[r.variant][common] - clipsc[base][common]).mean())
            tab.loc[i, "perm_p_vs_base"] = S.permutation_paired_p(clipsc[r.variant][common], clipsc[base][common], 5000 if args.quick else 20000, args.seed)
    report.save_df(tab, out / "d4_ablation.csv")
    crit = [report.criterion("Baseline có clip_hit_rate >= mọi biến thể bỏ thành phần (thành phần có ích)",
                             float(tab.loc[tab.variant == base, "clip_hit_rate"].iloc[0] - tab.loc[tab.variant != base, "clip_hit_rate"].max()), ">=", -0.02,
                             "giá trị = baseline − biến thể tốt nhất; >= -0.02 nghĩa là không có biến thể nào vượt baseline đáng kể")]
    return report.finish("d4_ablation", out, {"variants": list(reports)}, crit, args.seed, report.md_table(tab), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
