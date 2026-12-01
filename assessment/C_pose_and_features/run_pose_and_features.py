"""Điều phối nhóm C. Ví dụ:  python assessment/C_pose_and_features/run_pose_and_features.py --item c4 c5 c6"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from assess_lib.dispatch import main_group  # noqa: E402

ITEMS = {"c1": "c1_pck_oks", "c2": "c2_joint_angle_error", "c3": "c3_model_comparison",
         "c4": "c4_front_leg", "c5": "c5_mirror_invariance", "c6": "c6_smoothing_ablation"}

if __name__ == "__main__":
    sys.exit(main_group(HERE, ITEMS, "Nhóm C — Pose và đặc trưng góc"))
