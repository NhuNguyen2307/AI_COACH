import numpy as np

from core.pipeline import Pipeline
from stage3_features.temporal_utils import StepEvent, compute_contact_positions


def test_contact_offsets_follow_contact_side_and_keep_missing():
    steps = [StepEvent(i, i, i + 1, 1, side)
             for i, side in enumerate(("left", "right", "unknown"))]
    offsets = compute_contact_positions(
        steps, np.array([10., 20., 30.]), 5.,
        ankle_x_left=np.array([10., 99., 99.]), ankle_x_right=np.array([99., 30., 99.]),
    )
    np.testing.assert_allclose(offsets, [0., 2., np.nan])


def test_sprint_fps_gate_uses_rubric():
    pipeline = Pipeline.from_config("config/system_config.yaml", sport="sprint_start")
    minimum = pipeline.plugin.quality_gates()["min_fps_for_temporal"]
    for fps in (minimum - 1, minimum, 59.94):
        flags = pipeline.extractor._build_quality_flags([], [], fps, {})
        assert flags["low_fps"] == (fps < minimum)
