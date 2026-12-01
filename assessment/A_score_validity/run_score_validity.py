"""Điều phối nhóm A. Ví dụ:  python assessment/A_score_validity/run_score_validity.py --item a1 a4 --quick"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from assess_lib.dispatch import main_group  # noqa: E402

ITEMS = {"a1": "a1_agreement", "a2": "a2_known_groups", "a3": "a3_threshold_roc",
         "a4": "a4_score_distribution", "a5": "a5_monotonicity"}

if __name__ == "__main__":
    sys.exit(main_group(HERE, ITEMS, "Nhóm A — Tính hợp lệ của điểm số"))
