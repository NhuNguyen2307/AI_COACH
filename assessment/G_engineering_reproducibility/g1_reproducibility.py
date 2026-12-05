"""G1 — Tính tái lập: (a) chạy lại 2 lần trong CÙNG tiến trình, (b) chạy lại trong TIẾN TRÌNH MỚI, (c) lặp lại trích pose (nếu có model),
(d) so với điểm đã xuất bởi tools/report/run_system_scores.py (output/validity/system_scores.json) hoặc file --compare-json,
(e) ghi manifest môi trường (phiên bản thư viện, md5 trọng số model + YAML, git, GPU).
Tiêu chí: chênh lệch tuyệt đối lớn nhất <= ngưỡng (mặc định 1e-6) cho (a),(b); (d) <= 0.5 điểm.
"""
from __future__ import annotations

import glob
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, report, scoring      # noqa: E402
from assess_lib.dispatch import load_runs                    # noqa: E402

env.setup()
TITLE = "G1: Tính tái lập + manifest môi trường"
CHILD = r'''
import sys, json
sys.path.insert(0, r"{root}"); sys.path.insert(0, r"{assess}")
from assess_lib import env, clips as C, scoring
env.setup()
want = set(json.loads(sys.argv[1]))
out = {{}}
for c in C.discover("coach"):
    if c.stem in want:
        out[c.stem] = scoring.run_clip(c, use_cache=False, allow_extract=False).overall
print("@@" + json.dumps(out))
'''


def manifest():
    m = {"git": env.git_info(), "versions": env.lib_versions(), "yaml_sport_md5": env.md5_of(env.SPORT_YAML),
         "yaml_sport_header": env.yaml_version_header(env.SPORT_YAML, 3), "yaml_system_md5": env.md5_of(env.SYSTEM_YAML), "weights": {}}
    for p in sorted(glob.glob(str(env.PROJECT_ROOT / "weights" / "*"))):
        pp = Path(p)
        if pp.is_file() and pp.stat().st_size < 600 * 1024 * 1024:
            m["weights"][pp.name] = {"md5": env.md5_of(pp), "mb": round(pp.stat().st_size / 2 ** 20, 1)}
    try:
        m["gpu"] = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"], capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:  # noqa: BLE001
        m["gpu"] = None
    m["data_counts"] = {"pose_cache": len(glob.glob(str(env.PROJECT_ROOT / "data/pose_cache/*.json"))),
                        "phases": len(glob.glob(str(env.PROJECT_ROOT / "data/phases/*.phases.json"))),
                        "reference_models_json": len(glob.glob(str(env.PROJECT_ROOT / "data/reference_models/*.json")))}
    return m


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--compare-json", type=Path, default=None)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "g1_reproducibility")
    tol = float(env.cfg_get(cfg, "g1.max_abs_diff", 1e-6))
    n = int(env.cfg_get(cfg, "g1.n_clips", 3))
    cl, runs, pipe = load_runs(args, "coach")
    if not cl:
        return report.no_data("G1", out, "không có clip.", "Cần clip HLV có pose cache + phases.")
    sub = cl[:n]
    env.write_json(out / "reproducibility_manifest.json", manifest())
    # (a) cùng tiến trình
    a = {c.stem: scoring.run_clip(c, pipe, use_cache=False, allow_extract=not args.no_extract).overall for c in sub}
    b = {c.stem: scoring.run_clip(c, pipe, use_cache=False, allow_extract=not args.no_extract).overall for c in sub}
    d_same = max(abs(a[s] - b[s]) for s in a if np.isfinite(a[s]) and np.isfinite(b[s]))
    # (b) tiến trình mới
    code = CHILD.format(root=str(env.PROJECT_ROOT), assess=str(env.ASSESS_DIR))
    r = subprocess.run([sys.executable, "-c", code, json.dumps([c.stem for c in sub])], capture_output=True, text=True, cwd=env.PROJECT_ROOT, timeout=1800)
    child = {}
    for line in r.stdout.splitlines():
        if line.startswith("@@"):
            child = json.loads(line[2:])
    d_proc = max([abs(a[s] - child[s]) for s in a if s in child and np.isfinite(a[s]) and np.isfinite(child[s])] or [np.nan])
    if not child:
        print("  [!] tiến trình con lỗi:", r.stderr[-400:])
    # (c) lặp lại trích pose: đo phân bố độ lệch từng frame (không chỉ max, vì 1 frame tracker nhảy người làm max rất lớn)
    d_pose_p99, d_pose_max, d_pose_score, frac_bad = np.nan, np.nan, np.nan, np.nan
    if scoring._can_extract() and not args.no_extract:
        per_frame, score_diffs = [], []
        for c in sub:
            if c.video_path is None:
                continue
            fps, w, h = pipe._read_video_meta(str(c.video_path))
            s1, s2 = pipe._extract_tracked(str(c.video_path), w, h), pipe._extract_tracked(str(c.video_path), w, h)
            if len(s1) != len(s2):
                print(f"  [!] {c.stem}: số frame khác nhau giữa 2 lần trích ({len(s1)} vs {len(s2)})")
                continue
            for p, q in zip(s1, s2):
                dd = np.abs(p.xy - q.xy).max(axis=1)           # độ lệch lớn nhất theo từng khớp của frame này
                dd = dd[np.isfinite(dd)]
                if len(dd):
                    per_frame.append(float(dd.max()))
            r1 = scoring.run_clip(c, pipe, seq=s1, fps=fps, use_cache=False).overall
            r2 = scoring.run_clip(c, pipe, seq=s2, fps=fps, use_cache=False).overall
            if np.isfinite(r1) and np.isfinite(r2):
                score_diffs.append(abs(r1 - r2))
        if per_frame:
            pf = np.array(per_frame)
            d_pose_p99, d_pose_max, frac_bad = float(np.percentile(pf, 99)), float(pf.max()), float((pf > 2.0).mean())
        d_pose_score = max(score_diffs) if score_diffs else np.nan
    # (d) so với system_scores.json
    cmp_path = args.compare_json or env.PROJECT_ROOT / "output" / "validity" / "system_scores.json"
    d_json, n_cmp = np.nan, 0
    if cmp_path.exists():
        ref = json.loads(cmp_path.read_text(encoding="utf-8"))
        ref = ref.get("clips", ref) if isinstance(ref, dict) else {x.get("stem") or x.get("video_id"): x for x in ref}
        ds = [abs(runs[s].overall - float(v["overall"])) for s, v in ref.items() if s in runs and isinstance(v, dict) and v.get("overall") is not None and np.isfinite(runs[s].overall)]
        d_json, n_cmp = (max(ds) if ds else np.nan), len(ds)
    rows = [{"check": "cùng tiến trình (2 lần)", "max_abs_diff": d_same}, {"check": "tiến trình mới", "max_abs_diff": d_proc},
            {"check": "trích pose lặp lại: p99 độ lệch theo frame (px)", "max_abs_diff": d_pose_p99},
            {"check": "trích pose lặp lại: max độ lệch (px)", "max_abs_diff": d_pose_max},
            {"check": "trích pose lặp lại: tỉ lệ frame lệch > 2 px", "max_abs_diff": frac_bad},
            {"check": "trích pose lặp lại: chênh điểm tổng giữa 2 lần", "max_abs_diff": d_pose_score}, {"check": f"so với {cmp_path.name} (n={n_cmp})", "max_abs_diff": d_json}]
    tb = pd.DataFrame(rows)
    report.save_df(tb, out / "g1_checks.csv")
    crit = [report.criterion("Chênh lệch cùng tiến trình", float(d_same), "<=", tol), report.criterion("Chênh lệch tiến trình mới", float(d_proc), "<=", tol),
            report.criterion("Chênh điểm tổng giữa 2 lần trích pose (điểm)", float(d_pose_score), "<=", 1.0, "tiêu chí chính: điểm có bị ảnh hưởng không"),
            report.criterion("p99 độ lệch pose theo frame (px)", float(d_pose_p99), "<=", 3.0, "max có thể do 1 frame tracker nhảy người; xem tỉ lệ frame > 2 px"),
            report.criterion("Chênh lệch so với system_scores.json (điểm)", float(d_json), "<=", 0.5)]
    return report.finish("g1_reproducibility", out, {"manifest": str(out / "reproducibility_manifest.json")}, crit, args.seed, report.md_table(tb), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
