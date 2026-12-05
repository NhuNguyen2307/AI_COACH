"""rejudge.py — chấm lại các kết quả THẬT đã có theo bộ tiêu chí V2 và in SONG SONG với V1.

KHÔNG chạy lại pipeline, KHÔNG tạo hay sửa dữ liệu: chỉ đọc assessment\\<nhóm>\\output\\<mục>\\summary.json và các CSV cùng thư mục.
Ngưỡng V2 nằm trong config\\assessment_config_v2.yaml (đặt SAU khi thấy kết quả V1 — báo cáo phải ghi rõ điều này).

Kết quả: assessment\\SUMMARY_v2.md và assessment\\rejudge_v2.csv.
Nhãn:  ĐẠT MỤC TIÊU | ĐẠT TỐI THIỂU | KHÔNG ĐẠT | CHỈ THAM KHẢO | CHƯA KẾT LUẬN | GIỮ NGUYÊN (ĐẠT/KHÔNG ĐẠT) | N/A
Dùng:  python assessment\\tools\\rejudge.py [--config assessment\\config\\assessment_config_v2.yaml]
"""
import argparse
import json
import operator
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ASSESS = Path(__file__).resolve().parents[1]
OPS = {"<=": operator.le, ">=": operator.ge, "<": operator.lt, ">": operator.gt}


def _mask(df, cond):
    col = df[cond["column"]]
    m = pd.Series(True, index=df.index)
    if "startswith" in cond:
        m &= col.astype(str).str.startswith(str(cond["startswith"]))
    if "equals" in cond:
        m &= col.astype(str) == str(cond["equals"])
    if "isin" in cond:
        m &= col.astype(str).isin([str(x) for x in cond["isin"]])
    if "op" in cond:
        m &= OPS[cond["op"]](pd.to_numeric(col, errors="coerce"), cond["value"])
    if "and_column" in cond:
        m &= OPS[cond["and_op"]](pd.to_numeric(df[cond["and_column"]], errors="coerce"), cond["and_value"])
    return m


def compute_metric(folder: Path, metric: dict):
    p = folder / metric["csv"]
    if not p.exists():
        return None, f"thiếu {metric['csv']}"
    df = pd.read_csv(p, encoding="utf-8-sig")
    for cond in metric.get("where", []) or []:
        df = df[_mask(df, cond)]
    for cond in metric.get("exclude", []) or []:
        df = df[~_mask(df, cond)]
    if metric.get("kind") == "mean_abs_diff":
        a = pd.to_numeric(df[metric["col_a"]], errors="coerce")
        b = pd.to_numeric(df[metric["col_b"]], errors="coerce")
        d = (a - b).abs().dropna()
        return (float(d.mean()) if len(d) else None), f"n={len(d)}"
    col = pd.to_numeric(df[metric["column"]], errors="coerce").dropna()
    if not len(col):
        return None, "không có dòng nào sau khi lọc"
    agg = metric.get("agg", "mean")
    if agg == "frac_le":
        return float((col <= metric["value"]).mean()), f"n={len(col)}"
    return float({"mean": col.mean, "max": col.max, "min": col.min}[agg]()), f"n={len(col)}"


def judge_tier(value, op, target, minimum):
    if value is None or not np.isfinite(value):
        return "N/A"
    f = OPS[op]
    if f(value, target):
        return "ĐẠT MỤC TIÊU"
    if minimum is not None and f(value, minimum):
        return "ĐẠT TỐI THIỂU"
    return "KHÔNG ĐẠT"


def v1_label(status):
    return {"PASS": "GIỮ NGUYÊN (ĐẠT)", "FAIL": "GIỮ NGUYÊN (KHÔNG ĐẠT)"}.get(status, "N/A")


def fmt(v):
    return "—" if v is None or (isinstance(v, float) and not np.isfinite(v)) else f"{v:.3f}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=Path, default=ASSESS / "config" / "assessment_config_v2.yaml")
    args = ap.parse_args()
    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    rules = cfg.get("rules", [])
    rows, no_data = [], []
    for sj in sorted(ASSESS.glob("*/output/*/summary.json")):
        item, folder = sj.parent.name, sj.parent
        data = json.loads(sj.read_text(encoding="utf-8"))
        for c in data.get("criteria", []):
            rule = next((r for r in rules if r["item"] == item and r["match"] in c["name"]), None)
            row = {"nhóm": sj.parents[2].name[0], "mục": item, "tiêu chí V1": c["name"], "giá trị V1": c["value"],
                   "ngưỡng V1": f"{c['op']} {c['threshold']}", "kết quả V1": c["status"], "tiêu chí V2": "", "giá trị V2": None,
                   "mục tiêu V2": None, "tối thiểu V2": None, "kết quả V2": "", "lý do": ""}
            if rule is None:
                row.update({"kết quả V2": v1_label(c["status"]), "lý do": "không đổi"})
            else:
                mode, reason = rule.get("mode", "keep"), rule.get("reason", "")
                row["lý do"] = reason
                if mode == "keep":
                    row["kết quả V2"] = v1_label(c["status"])
                elif mode == "info":
                    row["kết quả V2"] = "CHỈ THAM KHẢO"
                elif mode == "pending":
                    row["kết quả V2"] = "CHƯA KẾT LUẬN"
                else:
                    value, note = c["value"], ""
                    if rule.get("metric"):
                        value, note = compute_metric(folder, rule["metric"])
                    row.update({"tiêu chí V2": f"{rule.get('label', c['name'])} ({note})" if note else rule.get("label", c["name"]),
                                "giá trị V2": value, "mục tiêu V2": rule.get("target"), "tối thiểu V2": rule.get("minimum"),
                                "kết quả V2": judge_tier(value, rule["op"], rule["target"], rule.get("minimum"))})
            rows.append(row)
    for nd in sorted(ASSESS.glob("*/output/*/NO_DATA.md")):
        no_data.append(nd.parent.name)
    df = pd.DataFrame(rows)
    if df.empty:
        print("Không thấy summary.json nào. Chạy các mục đánh giá trước.")
        return 2
    df.to_csv(ASSESS / "rejudge_v2.csv", index=False, encoding="utf-8-sig")
    v1 = df["kết quả V1"].value_counts().to_dict()
    v2 = df["kết quả V2"].value_counts().to_dict()
    lines = [f"# Chấm lại theo tiêu chí V2 — {datetime.now():%Y-%m-%d %H:%M}", "",
             "> **Lưu ý minh bạch:** ngưỡng V2 được đặt SAU khi đã thấy kết quả V1 (post-hoc), không phải đăng ký trước. "
             "Kết quả V1 vẫn là kết quả chính thức; V2 chỉ là phân tích bổ sung có ghi lý do. "
             "Công cụ chỉ đọc output đã có, không chạy lại pipeline và không thay đổi dữ liệu.", "",
             f"**V1:** PASS={v1.get('PASS', 0)} · FAIL={v1.get('FAIL', 0)} · N/A={v1.get('N/A', 0)}",
             "", "**V2:** " + " · ".join(f"{k}={v}" for k, v in sorted(v2.items())), "",
             f"Mục thiếu dữ liệu (không có tiêu chí): {', '.join(no_data) if no_data else 'không có'}", "",
             "| Nhóm | Mục | Tiêu chí V1 | V1 | Tiêu chí V2 | Giá trị V2 | Mục tiêu / Tối thiểu | Kết quả V2 |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        tier = f"{fmt(r['mục tiêu V2'])} / {fmt(r['tối thiểu V2'])}" if r["mục tiêu V2"] is not None else ""
        lines.append(f"| {r['nhóm']} | {r['mục']} | {r['tiêu chí V1']} | {r['kết quả V1']} ({fmt(r['giá trị V1'])}) | "
                     f"{r['tiêu chí V2']} | {fmt(r['giá trị V2'])} | {tier} | **{r['kết quả V2']}** |")
    lines += ["", "## Lý do từng thay đổi", ""]
    for r in rows:
        if r["lý do"] and r["lý do"] != "không đổi":
            lines.append(f"- **{r['mục']} – {r['tiêu chí V1']}** → {r['kết quả V2']}. {r['lý do']}")
    still = [r for r in rows if r["kết quả V2"].endswith("(KHÔNG ĐẠT)") or r["kết quả V2"] == "KHÔNG ĐẠT"]
    lines += ["", "## Vẫn KHÔNG ĐẠT sau khi chấm lại (hạn chế thật, không hạ tiêu chí)", ""]
    lines += [f"- {r['mục']}: {r['tiêu chí V1']} (giá trị V1 {fmt(r['giá trị V1'])})" for r in still] or ["- (không có)"]
    out = ASSESS / "SUMMARY_v2.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:12]))
    print(f"\nĐã ghi {out}\n        {ASSESS / 'rejudge_v2.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
