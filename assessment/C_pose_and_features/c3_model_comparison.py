"""C3 — So sánh >=2 model pose: không chỉ PCK mà cả ảnh hưởng tới ĐIỂM CUỐI (nội dung mục B của tài liệu).

Khai báo model trong config/assessment_config.yaml, khối c3.models, ví dụ:
    c3:
      models:
        rtmpose_m:  {pose_backend: rtmpose, pose_backend_kwargs: {rtmpose_onnx: weights/rtmpose-m.onnx, rtmpose_device: cuda}}
        rtmpose_s:  {pose_backend: rtmpose, pose_backend_kwargs: {rtmpose_onnx: weights/rtmpose-s.onnx, rtmpose_device: cuda}}
        yolo_pose:  {pose_backend: yolo,    pose_backend_kwargs: {}}
Mỗi model: trích pose trên video (cache theo tên model) -> chấm bằng đúng Pipeline (đổi duy nhất backend) ->
so với model gốc (system_config): Spearman, |Δ điểm|, tỉ lệ mất người, tốc độ (frame/s); nếu có pose_gt.csv thêm PCK.
"""
from __future__ import annotations

import copy
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import clips as C, env, posegt, report, scoring, stats as S      # noqa: E402

env.setup()
TITLE = "C3: So sánh các model pose (PCK + điểm cuối)"


def build_pipe(override):
    from core.pipeline import Pipeline
    pipe = Pipeline.from_config(str(env.SYSTEM_YAML), env.SPORT)
    pipe.config = copy.deepcopy(pipe.config)
    pipe.config.update({k: v for k, v in override.items()})
    pipe._pose_extractor = None
    return pipe


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--max-clips", type=int, default=0)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "c3_model_comparison")
    models = env.cfg_get(cfg, "c3.models", {}) or {}
    if len(models) < 1:
        return report.no_data("C3", out, "chưa khai báo model nào để so trong config (c3.models).",
            "Thêm >=1 model khác model gốc vào assessment/config/assessment_config.yaml (xem docstring c3_model_comparison.py).\n"
            "Model gốc (system_config.yaml) luôn được dùng làm mốc.")
    cl = [c for c in C.discover("coach") if c.video_path is not None]
    if args.max_clips:
        cl = cl[:args.max_clips]
    if not cl:
        return report.no_data("C3", out, "không có video trong data/raw_videos/COACH.", "Cần video gốc để trích pose bằng model khác.")
    base_runs = {c.stem: scoring.run_clip(c, allow_extract=not args.no_extract) for c in cl}
    rows, per_clip = [], []
    gt = posegt.load_gt()
    for name, ov in models.items():
        try:
            pipe = build_pipe(ov)
        except Exception as e:  # noqa: BLE001
            rows.append({"model": name, "status": f"không khởi tạo được: {e}"})
            continue
        sc, miss, fps_list, pck_ok = {}, [], [], []
        for c in cl:
            try:
                t0 = time.time()
                fps, w, h = pipe._read_video_meta(str(c.video_path))
                seq = pipe._extract_tracked(str(c.video_path), w, h)
                dt = time.time() - t0
                scoring.save_sequence(seq, scoring._tracked_path(c.stem, f"model_{name}"))
                r = scoring.run_clip(c, pipe, seq=seq, seq_source=f"model:{name}", fps=fps, use_cache=False)
                sc[c.stem] = r.overall
                miss.append(float(np.mean([not np.isfinite(pf.xy).all() or pf.conf.mean() < 0.3 for pf in seq])))
                fps_list.append(len(seq) / max(dt, 1e-6))
                per_clip.append({"model": name, "stem": c.stem, "overall": r.overall, "baseline": base_runs[c.stem].overall})
                if gt is not None and c.stem in set(gt.stem):
                    from stage5_eval.pose_accuracy_eval import PoseAccuracyEvaluator
                    rep = PoseAccuracyEvaluator(alpha=0.2).evaluate({pf.frame_idx: pf for pf in seq}, posegt.gt_frames(gt, c.stem))
                    pck_ok.append(rep.overall_pck)
            except Exception as e:  # noqa: BLE001
                print(f"  [{name}] lỗi {c.stem}: {e}")
        stems = [s for s in sc if np.isfinite(sc[s]) and np.isfinite(base_runs[s].overall)]
        a, b = [base_runs[s].overall for s in stems], [sc[s] for s in stems]
        ra = S.rank_agreement(a, b)
        rows.append({"model": name, "status": "ok", "n_clips": len(stems), **{k: ra[k] for k in ("spearman", "mean_abs_delta", "p90_abs_delta", "mean_delta")},
                     "grade_changes": S.grade_change_rate(a, b)[0], "missing_frame_rate": float(np.mean(miss)) if miss else np.nan,
                     "throughput_fps": float(np.mean(fps_list)) if fps_list else np.nan, "pck@0.2": float(np.mean(pck_ok)) if pck_ok else np.nan})
    tab = pd.DataFrame(rows)
    report.save_df(tab, out / "c3_model_comparison.csv")
    report.save_df(pd.DataFrame(per_clip), out / "c3_per_clip.csv")
    ok = tab[tab.status == "ok"] if "status" in tab else tab
    crit = [report.criterion("Spearman thấp nhất giữa model gốc và model khác", float(ok.spearman.min()) if len(ok) else np.nan, ">=", 0.9, "điểm cuối có phụ thuộc model pose không")]
    return report.finish("c3_model_comparison", out, {"models": list(models)}, crit, args.seed, report.md_table(tab), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
