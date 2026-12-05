"""B6 — Trọng số mỗi video: gộp frame (pooled, như ReferenceModelBuilder.build_static) vs mỗi clip 1 giá trị (equal-weight).

Vấn đề: pooled làm clip 60 FPS / clip dài nặng hơn, và các frame cùng 1 clip tự tương quan nên n_samples bị thổi phồng.
Đo: lệch cận P10/P90 giữa 2 cách, hệ số thiết kế DEFF = 1+(m-1)*rho (rho = ICC trong-clip), tỉ trọng frame của clip 60 FPS vs tỉ trọng clip.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402

from assess_lib import calib, env, report                # noqa: E402
from assess_lib.dispatch import load_runs                # noqa: E402

env.setup()
TITLE = "B6: Pooled theo frame vs trọng số bằng nhau mỗi video"


def frame_values(run, phase, canon):
    from stage3_features import feature_extractor as FE
    cat = getattr(FE, "SUBPHASE_FEATURE_CATALOG", {}).get(phase, {})
    spec = cat.get(canon)
    internal = (spec or {}).get("internal") if isinstance(spec, dict) else None
    b = run.sub_bundles.get(phase)
    if b is None or internal is None or getattr(b, "static_summary", None) is None:
        return None
    df, ss = b.normalized_df, b.static_summary
    w = df[(df.frame_idx >= ss.segment_start_frame) & (df.frame_idx <= ss.segment_end_frame) & (df.is_valid)]
    for col in (f"angle_{internal}", f"ratio_{internal}", internal):
        if col in w.columns:
            return w[col].dropna().to_numpy(float)
    return None


def icc_oneway(groups):
    k = len(groups)
    n = np.array([len(g) for g in groups], float)
    N, grand = n.sum(), np.concatenate(groups).mean()
    ssb = sum(len(g) * (g.mean() - grand) ** 2 for g in groups)
    ssw = sum(((g - g.mean()) ** 2).sum() for g in groups)
    msb, msw = ssb / max(k - 1, 1), ssw / max(N - k, 1)
    n0 = (N - (n ** 2).sum() / N) / max(k - 1, 1)
    return float((msb - msw) / (msb + (n0 - 1) * msw)) if (msb + (n0 - 1) * msw) > 0 else float("nan")


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "b6_static_weighting")
    _, runs, pipe = load_runs(args, "coach")
    R = list(runs.values())
    fps60 = np.array([abs(r.fps - 60) < 2 for r in R])
    rows = []
    for ph in ("vao_cho", "static"):
        canon_keys = sorted({k for r in R for k in r.features.get(ph, {})})
        for k in canon_keys:
            data = [(r, frame_values(r, ph, k)) for r in R]
            data = [(r, v) for r, v in data if v is not None and len(v) >= 3]
            if len(data) < 5:
                continue
            groups = [v for _, v in data]
            pooled = np.concatenate(groups)
            clip_means = np.array([g.mean() for g in groups])
            m_bar = float(np.mean([len(g) for g in groups]))
            rho = icc_oneway(groups)
            is60 = np.array([abs(r.fps - 60) < 2 for r, _ in data])
            fr_share60 = float(sum(len(g) for g, f in zip(groups, is60) if f) / len(pooled))
            rows.append({"phase": ph, "feature": k, "n_clips": len(groups), "n_frames_pooled": len(pooled),
                         "pooled_p10": np.percentile(pooled, 10), "pooled_p90": np.percentile(pooled, 90),
                         "equal_p10": np.percentile(clip_means, 10), "equal_p90": np.percentile(clip_means, 90),
                         "shift_p10": np.percentile(pooled, 10) - np.percentile(clip_means, 10),
                         "shift_p90": np.percentile(pooled, 90) - np.percentile(clip_means, 90),
                         "tolerance": calib.tolerance_of(k, pipe.plugin), "mean_frames_per_clip": m_bar,
                         "rho_within_clip": rho, "DEFF": 1 + (m_bar - 1) * rho if np.isfinite(rho) else np.nan,
                         "effective_n": len(pooled) / (1 + (m_bar - 1) * rho) if np.isfinite(rho) and rho > 0 else np.nan,
                         "share_frames_60fps": fr_share60, "share_clips_60fps": float(is60.mean())})
    tab = pd.DataFrame(rows)
    if tab.empty:
        return report.no_data("B6", out, "không lấy được giá trị theo frame (thiếu SUBPHASE_FEATURE_CATALOG/normalized_df).",
                              "Kiểm tra feature_extractor.SUBPHASE_FEATURE_CATALOG có khóa 'internal' cho các chỉ số tĩnh.")
    report.save_df(tab, out / "b6_pooled_vs_equal.csv")
    tab["shift_over_tol"] = tab[["shift_p10", "shift_p90"]].abs().max(axis=1) / tab.tolerance
    # DEFF ~ số frame/clip khi các frame trong 1 pha giữ tư thế gần như trùng nhau: kết quả lớn là HIỂN NHIÊN, nên chỉ báo cáo,
    # không dùng làm tiêu chí đạt/không đạt. Tiêu chí chính: pooled so với equal-weight lệch cận bao nhiêu dung sai.
    crit = [report.criterion("Lệch cận pooled vs equal-weight / dung sai (lớn nhất)", float(tab.shift_over_tol.max()), "<=", 0.5)]
    print(f"  [info] DEFF lớn nhất = {tab.DEFF.max():.1f} (chỉ tham khảo; cỡ mẫu hiệu dụng xem cột effective_n)")
    return report.finish("b6_static_weighting", out, {"n_features": len(tab)}, crit, args.seed, report.md_table(tab), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
