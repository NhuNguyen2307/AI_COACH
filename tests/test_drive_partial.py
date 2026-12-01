"""Chạy lao (pha tham khảo): khi chỉ đo được 1/4 chỉ số vẫn có ĐIỂM (is_partial), nhưng KHÔNG vào điểm tổng."""
import numpy as np

from core.phase_schema import PhaseSet, Rep, save_phases
from core.pipeline import Pipeline
from core.pose_schema import COCO17_NAMES, PoseFrame
from tests import test_sprint_start as T


def _clip():
    seq = list(T.launch_sequence); n0 = len(seq)
    L, R = COCO17_NAMES.index("left_ankle"), COCO17_NAMES.index("right_ankle")
    for j in range(60):
        fi = n0 + j; t = fi / T.FPS; b = T.build_set_position_frame(fi, t); xy = b.xy.copy(); xy[:, 0] += 5.0 * j
        m = (xy[L, 1] + xy[R, 1]) / 2
        xy[L, 1] = m - np.sin(2 * np.pi * 1.5 * t) * 30; xy[R, 1] = m - np.sin(2 * np.pi * 1.5 * t + np.pi) * 30
        seq.append(PoseFrame(frame_idx=fi, timestamp_s=t, xy=xy, conf=b.conf, joint_names=b.joint_names))
    return seq


def _run(tmp_path, nan_drive: bool):
    seq = _clip(); total = len(seq); bd = [0, 12, 26, 38, total]
    wins = {n: (bd[i], bd[i + 1] - 1) for i, n in enumerate(["vao_cho", "static", "sprint_start", "drive_phase"])}
    p = tmp_path / "p.json"
    save_phases(p, PhaseSet(video="s", fps=T.FPS, total_frames=total, reps=[Rep.from_windows(wins)], marked_by="manual"))
    pl = Pipeline.from_config("config/system_config.yaml", sport="sprint_start")
    if nan_drive:
        orig = pl._make_sub_bundle

        def wrapped(bundle, phase, summary):
            sb = orig(bundle, phase, summary)
            if phase == "drive_phase":
                fm = sb.static_summary.feature_mean
                for k in list(fm)[1:]:
                    fm[k] = float("nan")
            return sb
        pl._make_sub_bundle = wrapped
    return pl.process_sprint_start_sequence(seq, fps=T.FPS, video_id="s", phases_path=str(p))


def test_partial_drive_has_score_but_not_in_overall(tmp_path):
    full, part = _run(tmp_path, False), _run(tmp_path, True)
    sp = part.sub_phase_results["drive_phase"]
    assert sp.has_score() and sp.result.score_report.is_partial            # trước đây: BỎ QUA, điểm NaN
    assert "1/4" in " ".join(sp.result.score_report.notes)
    assert part.overall_score == full.overall_score and part.n_phases_scored == full.n_phases_scored == 3
    assert not full.sub_phase_results["drive_phase"].result.score_report.is_partial   # đủ chỉ số -> không phải điểm một phần
