"""Điều phối nhóm F. Ví dụ:  python assessment/F_feedback/run_feedback.py --item f1 f2"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from assess_lib.dispatch import main_group  # noqa: E402

ITEMS = {"f1": "f1_perturbation_mde", "f2": "f2_feedback_precision", "f3": "f3_feedback_rating"}

if __name__ == "__main__":
    sys.exit(main_group(HERE, ITEMS, "Nhóm F — Phản hồi cho người dùng"))
