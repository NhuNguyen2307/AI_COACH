"""G3 — Rà soát NHẤT QUÁN giữa tài liệu, YAML và code (không chạy pose). Phát hiện sai khác mà hội đồng dễ bắt:
 1. Phiên bản YAML: file đang dùng vs các bản 'sprint_start (1).yaml' (V3.1?) — bản nào là bản hiệu chuẩn bằng nhóm chuẩn?
 2. Cấu trúc: phase_weights tổng = 1; mỗi chỉ số tính điểm có khoảng chuẩn + dung sai + câu gợi ý (low/high); trọng số mồ côi; khoảng chuẩn min<=max.
 3. Nhóm hiệu chuẩn: header YAML nói gì (15 clip hay 8 HLV) vs config/assessment_config.yaml.
 4. data/reference_models/*.json còn sót (Pipeline.from_config nạp và có thể ghi đè YAML).
 5. Thống kê dữ liệu: số video, phân bố độ phân giải/FPS vs số liệu trong tài liệu (--docx tuỳ chọn, trích số bằng regex).
"""
from __future__ import annotations

import glob
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np                                      # noqa: E402
import pandas as pd                                     # noqa: E402
import yaml                                             # noqa: E402

from assess_lib import clips as C, env, report      # noqa: E402

env.setup()
TITLE = "G3: Rà soát nhất quán tài liệu - YAML - code"


def docx_text(path: Path) -> str:
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf8", "ignore")
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", xml.replace("</w:p>", "\n")))


def version_of(path: Path):
    t = path.read_text(encoding="utf-8-sig", errors="ignore")[:1500]
    m = re.search(r"V(\d+)\.(\d+)", t)
    return (int(m.group(1)), int(m.group(2))) if m else None


def run(argv=None) -> int:
    ap = report.make_cli(TITLE)
    ap.add_argument("--docx", type=Path, default=None, help="MAINDOCUMENT.docx để đối chiếu số liệu")
    args = ap.parse_args(argv)
    cfg = env.load_config()
    out = env.out_dir(HERE, "g3_consistency_audit")
    findings = []

    def add(sev, area, msg):
        findings.append({"severity": sev, "area": area, "finding": msg})

    try:
        y = yaml.safe_load(open(env.SPORT_YAML, encoding="utf-8"))
        sysc = yaml.safe_load(open(env.SYSTEM_YAML, encoding="utf-8"))
    except yaml.YAMLError as exc:
        print(f"[G3] YAML không đọc được ({exc}). Thử: python assessment\\tools\\repair_yaml_encoding.py config\\system_config.yaml")
        return 2
    # 1) phiên bản
    cdir = env.PROJECT_ROOT / "config" / "sport_configs"
    ver_rows = []
    for p in sorted(cdir.glob("sprint_start*.yaml")):
        ver_rows.append({"file": p.name, "version": ".".join(map(str, version_of(p) or ())) or "?", "header": env.yaml_version_header(p, 4)[:160],
                         "active": p.resolve() == env.SPORT_YAML.resolve() or (p.name == "sprint_start.yaml")})
    vt = pd.DataFrame(ver_rows)
    report.save_df(vt, out / "g3_yaml_versions.csv")
    act = version_of(cdir / "sprint_start.yaml")
    for p in cdir.glob("sprint_start*.yaml"):
        if p.name != "sprint_start.yaml" and (version_of(p) or (0, 0)) > (act or (0, 0)):
            add("CAO", "phiên bản YAML", f"{p.name} (V{'.'.join(map(str, version_of(p)))}) MỚI HƠN bản đang dùng sprint_start.yaml (V{'.'.join(map(str, act or ()))}). "
                f"Nếu báo cáo/tài liệu mô tả bản mới thì kết quả hệ thống chưa phản ánh bản đó. Đổi tên/ghi đè có chủ đích, hoặc chạy đánh giá với --sport-yaml '{p.name}'.")
    hdr = (cdir / "sprint_start.yaml").read_text(encoding="utf-8-sig")[:3000]
    if re.search(r"23 clip|15 clip", hdr) and not re.search(r"8 HLV", hdr):
        add("CAO", "nhóm hiệu chuẩn", "Header YAML đang dùng mô tả hiệu chuẩn trên toàn bộ/15 clip HLV, KHÔNG phải nhóm 8 HLV chuẩn. Tài liệu/báo cáo phải nói đúng bản nào.")
    pool = env.cfg_get(cfg, "calibration.pool_hlv_ids", [])
    add("TT", "nhóm hiệu chuẩn", f"assessment_config.calibration.pool_hlv_ids = {pool} ({len(pool)} HLV). Khớp với bản YAML bạn báo cáo?")
    # 2) cấu trúc
    pw = y.get("phase_weights", {})
    if abs(sum(v for v in pw.values()) - 1.0) > 1e-6:
        add("TB", "trọng số pha", f"phase_weights tổng = {sum(pw.values()):.3f} (≠ 1). Điểm tổng vẫn chuẩn hoá khi gộp, nhưng tài liệu nên ghi đúng.")
    tol = y.get("tolerance", {})
    default_tol, over = tol.get("default"), tol.get("overrides", {})
    adv = y.get("feedback_advice", {})
    rows = []
    for ph in y.get("phases", []):
        fw = (y.get("feature_weights") or {}).get(ph, {})
        fr = {r["feature_key"]: r for r in (y.get("fixed_reference_ranges") or {}).get(ph, [])}
        fs = (y.get("feature_specs") or {}).get(ph, {})
        keys = sorted(set(fw) | set(fr) | set(fs))
        for k in keys:
            r = fr.get(k)
            problems = []
            if k in fw and fw[k] > 0 and r is None:
                problems.append("có trọng số nhưng KHÔNG có khoảng chuẩn")
            if r is not None and k not in fw:
                problems.append("có khoảng chuẩn nhưng KHÔNG có trọng số")
            if r is not None and r["min"] > r["max"]:
                problems.append("min > max")
            if k not in over and default_tol is not None and r is not None:
                problems.append(f"dùng dung sai mặc định {default_tol}")
            a = adv.get(ph, {}) or {}
            if r is not None and fw.get(k, 0) > 0 and not any(x.startswith(k + ":") for x in a):
                problems.append("thiếu câu gợi ý (feedback_advice) low/high")
            rows.append({"phase": ph, "feature": k, "weight": fw.get(k), "min": r and r["min"], "max": r and r["max"],
                         "tolerance": over.get(k, default_tol), "problems": "; ".join(problems)})
    st = pd.DataFrame(rows)
    report.save_df(st, out / "g3_structure.csv")
    for r in st[st.problems != ""].itertuples():
        add("TB" if "mặc định" in r.problems and "KHÔNG" not in r.problems else "CAO", f"YAML {r.phase}.{r.feature}", r.problems)
    # 3) reference_models JSON
    js = glob.glob(str(env.PROJECT_ROOT / sysc.get("reference_model_dir", "data/reference_models") / "*.json"))
    if js:
        add("CAO", "reference_models", f"Có {len(js)} file reference model JSON ({', '.join(Path(j).name for j in js[:4])}). Pipeline.from_config nạp chúng và chúng CÓ THỂ ghi đè YAML. Xác nhận đây là chủ ý.")
    # 4) dữ liệu
    cl = C.discover("all")
    d = pd.DataFrame([{"band": c.band, "fps": c.fps, "group": c.group} for c in cl])
    if len(d):
        cnt = d.groupby(["group", "band"]).size().rename("n").reset_index()
        fp = d.groupby(["group", "fps"]).size().rename("n").reset_index()
        report.save_df(cnt, out / "g3_data_resolution.csv"); report.save_df(fp, out / "g3_data_fps.csv")
        add("TT", "dữ liệu", f"{len(cl)} clip: " + ", ".join(f"{r.group}/{r.band}={r.n}" for r in cnt.itertuples()) + " | FPS: " + ", ".join(f"{r.group}/{r.fps:g}={r.n}" for r in fp.itertuples()))
    # 5) tài liệu
    if args.docx and args.docx.exists():
        t = docx_text(args.docx)
        checks = {"rtmpose-m": "rtmpose" in env.cfg_get(sysc, "pose_backend_kwargs.rtmpose_onnx", "").lower() or sysc.get("pose_backend") == "rtmpose",
                  "23 video": len(C.discover("coach")) == 23}
        for key, ok in checks.items():
            if key.lower() in t.lower() and not ok:
                add("CAO", "tài liệu↔code", f"Tài liệu nhắc '{key}' nhưng code/dữ liệu không khớp.")
        for ph, w in pw.items():
            if ph in ("drive_phase",):
                continue
            if not re.search(rf"{w}".replace(".", r"[\.,]"), t):
                add("TB", "tài liệu↔YAML", f"Không thấy trọng số pha {ph}={w} trong tài liệu.")
        add("TT", "tài liệu", f"Đã trích {len(t)} ký tự từ {args.docx.name}; kiểm tra thủ công các bảng B (so sánh model) và C (cách tính điểm) còn trống.")
    else:
        add("TT", "tài liệu", "Chưa truyền --docx: bỏ qua đối chiếu tài liệu. Chạy: g3_consistency_audit.py --docx MAINDOCUMENT.docx")
    f = pd.DataFrame(findings)
    order = {"CAO": 0, "TB": 1, "TT": 2}
    f = f.sort_values("severity", key=lambda s: s.map(order)).reset_index(drop=True)
    report.save_df(f, out / "g3_findings.csv")
    n_high = int((f.severity == "CAO").sum())
    crit = [report.criterion("Số phát hiện mức CAO (cần xử lý/giải thích trước khi bảo vệ)", float(n_high), "<=", 0.0)]
    return report.finish("g3_consistency_audit", out, {"n_findings": len(f), "n_high": n_high}, crit, args.seed, report.md_table(f, max_rows=100) + "\n" + report.md_table(vt), title=TITLE)


if __name__ == "__main__":
    sys.exit(run())
