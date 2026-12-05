"""run_all.py — chạy nhiều nhóm/mục đánh giá và tổng hợp kết quả vào assessment/SUMMARY.md.

Ví dụ:
    python assessment/run_all.py --quick --no-extract                     # kiểm tra nhanh toàn bộ (KHÔNG dùng để báo cáo)
    python assessment/run_all.py --groups A B --seed 42                   # chạy nhóm A, B ở chế độ đầy đủ
    python assessment/run_all.py --groups B --items b2 b4                 # chọn mục
    python assessment/run_all.py --collect-only                           # chỉ gom lại summary.json đã có
    python assessment/run_all.py --sport-yaml "config/sport_configs/sprint_start (1).yaml"   # đánh giá YAML V3.1
Mỗi mục chạy trong TIẾN TRÌNH RIÊNG nên một mục lỗi không làm hỏng mục khác. Mã thoát từng mục: 0 OK, 1 không đạt tiêu chí, 2 lỗi, 3 thiếu dữ liệu.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from assess_lib import env  # noqa: E402

GROUPS = {
    "A": ("A_score_validity", "run_score_validity.py", ["a1", "a2", "a3", "a4", "a5"]),
    "B": ("B_anti_circularity", "run_anti_circularity.py", ["b1", "b2", "b3", "b4", "b5", "b6"]),
    "C": ("C_pose_and_features", "run_pose_and_features.py", ["c1", "c2", "c3", "c4", "c5", "c6"]),
    "D": ("D_phase_segmentation", "run_phase_segmentation.py", ["d1", "d2", "d3", "d4", "d5"]),
    "E": ("E_robustness", "run_robustness.py", ["e1", "e2", "e3", "e4", "e5"]),
    "F": ("F_feedback", "run_feedback.py", ["f1", "f2", "f3"]),
    "G": ("G_engineering_reproducibility", "run_engineering_reproducibility.py", ["g1", "g2", "g3"]),
}
STATUS = {0: "OK", 1: "KHÔNG ĐẠT", 2: "LỖI", 3: "THIẾU DỮ LIỆU"}


def run_versions():
    out = {}
    for folder, _, _ in GROUPS.values():
        for rj in (HERE / folder / "output").glob("*/run_info.json"):
            try:
                d = json.loads(rj.read_text(encoding="utf-8"))
                out[f"{folder}/{rj.parent.name}"] = ((d.get("yaml_sport_md5") or "")[:8], (d.get("git") or {}).get("commit"),
                                                     (d.get("started_at") or "")[:16])
            except Exception:  # noqa: BLE001
                pass
    return out


def collect() -> str:
    rows = []
    for g, (folder, _, _) in GROUPS.items():
        for sj in sorted((HERE / folder / "output").glob("*/summary.json")):
            try:
                d = json.loads(sj.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                continue
            crit = d.get("criteria", [])
            for c in crit or [{"name": "(không có tiêu chí)", "value": None, "op": "", "threshold": "", "status": "INFO"}]:
                rows.append((g, sj.parent.name, c["name"], c["value"], f"{c['op']} {c['threshold']}", c["status"]))
        for nd in sorted((HERE / folder / "output").glob("*/NO_DATA.md")):
            rows.append((g, nd.parent.name, "THIẾU DỮ LIỆU — xem NO_DATA.md", None, "", "NO_DATA"))
    ver = run_versions()
    md5s = sorted({v[0] for v in ver.values()})
    cur = (env.md5_of(env.SPORT_YAML) or "")[:8]
    warn = ""
    if len(md5s) > 1 or (md5s and md5s[0] != cur):
        warn = ("**⚠ CẢNH BÁO PHIÊN BẢN:** các mục được chạy với YAML md5 " + ", ".join(md5s) + f" nhưng YAML hiện tại là `{cur}`. "
                "Hãy chạy lại các mục cũ (xoá thư mục output tương ứng) trước khi báo cáo.\n\n" +
                "\n".join(f"- `{k}`: YAML `{v[0]}`, commit `{v[1]}`, lúc {v[2]}" for k, v in sorted(ver.items())))
    lines = [f"# Tổng hợp đánh giá — {datetime.now():%Y-%m-%d %H:%M}", "",
             f"YAML hiện tại: `{env.SPORT_YAML.name}` md5 `{cur}` | git hiện tại: {env.git_info()}", "", warn, "",
             "| Nhóm | Mục | Tiêu chí | Giá trị | Ngưỡng | Kết quả |", "|---|---|---|---|---|---|"]
    for g, item, name, v, thr, st in rows:
        vs = "—" if v is None else f"{v:.3f}"
        lines.append(f"| {g} | {item} | {name} | {vs} | {thr} | {st} |")
    n = {s: sum(1 for r in rows if r[5] == s) for s in ("PASS", "FAIL", "N/A", "NO_DATA")}
    lines += ["", f"**Tổng:** PASS={n['PASS']} · FAIL={n['FAIL']} · N/A={n['N/A']} · THIẾU DỮ LIỆU={n['NO_DATA']}", "",
              "> FAIL không đồng nghĩa hệ thống sai: ngưỡng là mức tham khảo đã đăng ký trong config/assessment_config.yaml. "
              "Hãy đọc report.md của từng mục trước khi kết luận. Báo cáo cả kết quả FAIL — hội đồng đánh giá cao việc tự nêu giới hạn."]
    md = "\n".join(lines)
    (HERE / "SUMMARY.md").write_text(md, encoding="utf-8")
    return md


def main() -> int:
    ap = argparse.ArgumentParser(description="Chạy và tổng hợp đánh giá")
    ap.add_argument("--groups", nargs="*", default=list(GROUPS))
    ap.add_argument("--items", nargs="*", default=None)
    ap.add_argument("--collect-only", action="store_true")
    args, rest = ap.parse_known_args()
    if args.collect_only:
        print(collect()); return 0
    codes = {}
    for g in [x.upper() for x in args.groups]:
        folder, runner, items = GROUPS[g]
        sel = [i for i in items if not args.items or i in args.items]
        if not sel:
            continue
        for it in sel:
            cmd = [sys.executable, str(HERE / folder / runner), "--item", it, *rest]
            print("\n>>>", " ".join(cmd))
            codes[it] = subprocess.run(cmd, cwd=env.PROJECT_ROOT).returncode
    print("\n" + "=" * 60 + "\nTRẠNG THÁI TỪNG MỤC")
    for it, c in codes.items():
        print(f"  {it}: {STATUS.get(c, c)}")
    print(collect())
    return 0 if all(c in (0, 1, 3) for c in codes.values()) else 2


if __name__ == "__main__":
    if len(sys.argv) == 1 or sys.argv[1] == "--core":
        from evaluate_core import main as evaluate
        if sys.argv[1:2] == ["--core"]:
            del sys.argv[1]
        evaluate()
    else:
        sys.exit(main())

