"""Điều phối nhóm B. Ví dụ:  python assessment/B_anti_circularity/run_anti_circularity.py --item b1 b2 --quick"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from assess_lib.dispatch import main_group  # noqa: E402

ITEMS = {"b1": "b1_nested_with_selection", "b2": "b2_resampling", "b3": "b3_learning_curve",
         "b4": "b4_sensitivity", "b5": "b5_reference_source", "b6": "b6_static_weighting"}

if __name__ == "__main__":
    sys.exit(main_group(HERE, ITEMS, "Nhóm B — Chống vòng lặp và overfitting"))
