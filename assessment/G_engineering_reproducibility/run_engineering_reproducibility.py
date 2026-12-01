"""Điều phối nhóm G. Ví dụ:  python assessment/G_engineering_reproducibility/run_engineering_reproducibility.py --item g3 --docx MAINDOCUMENT.docx"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from assess_lib.dispatch import main_group  # noqa: E402

ITEMS = {"g1": "g1_reproducibility", "g2": "g2_runtime", "g3": "g3_consistency_audit"}

if __name__ == "__main__":
    sys.exit(main_group(HERE, ITEMS, "Nhóm G — Kỹ thuật và vận hành"))
