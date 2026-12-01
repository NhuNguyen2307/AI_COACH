"""Điều phối nhóm E. Ví dụ:  python assessment/E_robustness/run_robustness.py --item e2 e3 e4 e5"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from assess_lib.dispatch import main_group  # noqa: E402

ITEMS = {"e1": "e1_degrade_video", "e2": "e2_resolution_trend", "e3": "e3_fps_sensitivity",
         "e4": "e4_robustness_ablation", "e5": "e5_camera_motion"}

if __name__ == "__main__":
    sys.exit(main_group(HERE, ITEMS, "Nhóm E — Độ bền (robustness)"))
