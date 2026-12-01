"""Điều phối nhóm D. Ví dụ:  python assessment/D_phase_segmentation/run_phase_segmentation.py --item d1 d5"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from assess_lib.dispatch import main_group  # noqa: E402

ITEMS = {"d1": "d1_phase_boundary", "d2": "d2_launch_error", "d3": "d3_inter_annotator",
         "d4": "d4_ablation", "d5": "d5_phase_diagnostics"}

if __name__ == "__main__":
    sys.exit(main_group(HERE, ITEMS, "Nhóm D — Phân đoạn pha và thời điểm bật"))
