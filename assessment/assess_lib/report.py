"""report.py — ghi kết quả (CSV/JSON/MD/PNG), đánh giá tiêu chí đạt/không đạt đã ĐĂNG KÝ TRƯỚC."""
from __future__ import annotations

import operator
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from . import env

_OPS = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt}


def criterion(name: str, value: float, op: str, threshold: float, note: str = "") -> Dict[str, Any]:
    ok = bool(np.isfinite(value) and _OPS[op](value, threshold))
    return {"name": name, "value": None if not np.isfinite(value) else float(value), "op": op,
            "threshold": threshold, "passed": ok, "note": note,
            "status": "PASS" if ok else ("N/A" if not np.isfinite(value) else "FAIL")}


def save_df(df, path: Path, index: bool = False) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=index, encoding="utf-8-sig")


def md_table(df, floatfmt: str = "{:.3f}", max_rows: int = 60) -> str:
    if df is None or len(df) == 0:
        return "_(không có dữ liệu)_\n"
    d = df.head(max_rows)
    cols = list(d.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for _, r in d.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            cells.append(floatfmt.format(v) if isinstance(v, (float, np.floating)) and np.isfinite(v)
                         else ("—" if isinstance(v, (float, np.floating)) else str(v)))
        out.append("| " + " | ".join(cells) + " |")
    if len(df) > max_rows:
        out.append(f"\n_(còn {len(df) - max_rows} dòng, xem CSV)_")
    return "\n".join(out) + "\n"


def criteria_md(criteria: Sequence[Dict[str, Any]]) -> str:
    if not criteria:
        return ""
    lines = ["| Tiêu chí (đăng ký trước) | Giá trị | Ngưỡng | Kết quả |", "|---|---|---|---|"]
    for c in criteria:
        v = "—" if c["value"] is None else f"{c['value']:.3f}"
        lines.append(f"| {c['name']} | {v} | {c['op']} {c['threshold']} | {c['status']} |")
    return "\n".join(lines) + "\n"


def plt():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as _plt
        return _plt
    except Exception:  # noqa: BLE001
        return None


def savefig(fig, path: Path, dpi: int = 150) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=dpi)
    plt().close(fig)


def finish(item: str, out: Path, summary: Dict[str, Any], criteria: Optional[List[Dict[str, Any]]] = None,
           seed: int = 42, md_body: str = "", extra_info: Optional[Dict[str, Any]] = None,
           title: Optional[str] = None) -> int:
    """Ghi summary.json + run_info.json + report.md; in kết quả tiêu chí; trả exit code."""
    criteria = criteria or []
    env.write_json(out / "summary.json", {**summary, "criteria": criteria})
    env.write_json(out / "run_info.json", env.run_info(item, seed, extra_info))
    md = [f"# {title or item}", "", criteria_md(criteria), md_body]
    (out / "report.md").write_text("\n".join(md), encoding="utf-8")
    print(f"\n=== {item} ===")
    for c in criteria:
        v = "n/a" if c["value"] is None else f"{c['value']:.3f}"
        print(f"  [{c['status']:^4}] {c['name']}: {v} (ngưỡng {c['op']} {c['threshold']})")
    print(f"Kết quả: {out}")
    if any(c["status"] == "FAIL" for c in criteria):
        return env.EXIT_FAIL_CRITERIA
    return env.EXIT_OK


def no_data(item: str, out: Path, reason: str, how_to: str) -> int:
    """Thiếu dữ liệu đầu vào: ghi hướng dẫn thu thập thay vì crash."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "NO_DATA.md").write_text(f"# {item}: CHƯA ĐỦ DỮ LIỆU\n\n**Lý do:** {reason}\n\n**Cần làm:**\n{how_to}\n",
                                    encoding="utf-8")
    print(f"\n[{item}] CHƯA ĐỦ DỮ LIỆU: {reason}\n{how_to}\n(đã ghi {out / 'NO_DATA.md'})")
    return env.EXIT_NO_DATA


def make_cli(description: str):
    import argparse

    class _AP(argparse.ArgumentParser):
        def parse_args(self, args=None, namespace=None):          # áp dụng --sport-yaml ngay khi parse
            ns = super().parse_args(args, namespace)
            env.apply_sport_yaml(getattr(ns, "sport_yaml", None))
            return ns

    ap = _AP(description=description)
    ap.add_argument("--sport-yaml", default=None,
                    help="đánh giá YAML khác (vd 'config/sport_configs/sprint_start (1).yaml' = V3.1) mà không sửa file gốc")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--no-cache", action="store_true", help="chạy lại pipeline, bỏ qua cache")
    ap.add_argument("--no-extract", action="store_true",
                    help="không chạy pose model; dùng data/pose_cache (đã smoothing) nếu thiếu cache tracked")
    ap.add_argument("--quick", action="store_true", help="giảm số lần lặp (kiểm tra nhanh, KHÔNG dùng để báo cáo)")
    return ap
