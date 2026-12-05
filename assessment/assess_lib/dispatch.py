"""dispatch.py — bộ điều phối cho từng nhóm (A..G) và hàm nạp kết quả chấm dùng chung."""
from __future__ import annotations

import importlib
import sys
import traceback
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from . import clips as C
from . import env, scoring


def load_runs(args, group: str = "coach", only_stems: Optional[Sequence[str]] = None
              ) -> Tuple[List[C.ClipInfo], Dict[str, scoring.ClipRun], object]:
    """Chấm (hoặc lấy từ cache) mọi clip của nhóm bằng ĐÚNG đường của app."""
    cl = C.discover(group)
    if only_stems:
        cl = [c for c in cl if c.stem in set(only_stems)]
    pipe = scoring.get_pipeline()
    runs = scoring.run_all(cl, pipe, use_cache=not getattr(args, "no_cache", False),
                           allow_extract=not getattr(args, "no_extract", False))
    seq_src = {r.sequence_source for r in runs.values()}
    if scoring.SEQ_SMOOTHED_CACHE in seq_src:
        print("\n[CẢNH BÁO] Một số clip dùng data/pose_cache (ĐÃ smoothing) -> bị smoothing 2 lần so với app.\n"
              "           Chạy `python assessment/G_engineering_reproducibility/run_engineering_reproducibility.py "
              "--item g1` để đo ảnh hưởng, hoặc bỏ --no-extract để tạo cache tracked bằng pose model.\n")
    return [c for c in cl if c.stem in runs], runs, pipe


def main_group(group_dir: Path, items: Dict[str, str], description: str, argv: Optional[Sequence[str]] = None) -> int:
    """items = {"a1": "a1_agreement", ...}. Cú pháp: --item a1 a3 | --item all"""
    import argparse
    env.setup()
    sys.path.insert(0, str(group_dir))
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--item", nargs="+", default=["all"], help=f"mã mục: {', '.join(items)} hoặc all")
    ap.add_argument("--list", action="store_true")
    args, rest = ap.parse_known_args(argv)
    if args.list:
        for k, m in items.items():
            mod = importlib.import_module(m)
            print(f"  {k}: {getattr(mod, 'TITLE', m)}")
        return 0
    todo = list(items) if "all" in args.item else [i.lower() for i in args.item]
    codes: Dict[str, int] = {}
    for code in todo:
        if code not in items:
            print(f"Mục '{code}' không tồn tại trong nhóm này ({', '.join(items)})")
            codes[code] = 2
            continue
        print(f"\n{'=' * 78}\n>>> {code.upper()}: chạy {items[code]}\n{'=' * 78}")
        try:
            mod = importlib.import_module(items[code])
            codes[code] = int(mod.run(rest))
        except SystemExit as e:
            if isinstance(e.code, str):          # thông báo lỗi thân thiện (vd YAML hỏng bảng mã): in ra, mã thoát 2
                print(e.code)
                codes[code] = 2
            else:
                codes[code] = int(e.code or 0)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            codes[code] = 2
    label = {0: "OK", 1: "KHÔNG ĐẠT TIÊU CHÍ", 2: "LỖI", 3: "THIẾU DỮ LIỆU"}
    print("\n--- Tổng kết nhóm ---")
    for k, v in codes.items():
        print(f"  {k}: {label.get(v, v)}")
    return max(codes.values()) if codes else 0
