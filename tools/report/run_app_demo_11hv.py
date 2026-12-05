"""Run the 11 reviewed trainee clips through demo.app_demo and collect its reports."""
import csv
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[2]
MAPPING = ROOT / "diemchamtayHV/NOI_BO_KHONG_GUI/PRIVATE_MAPPING.csv"
BALLOT = ROOT / "reports/front_leg_review_34/AI_nhan_dien_chan_truoc_34_video.xlsx"


def main():
    with MAPPING.open(encoding="utf-8-sig", newline="") as f:
        clips = list(csv.DictReader(f))
    expected = {f"V{i:03}" for i in range(1, 12)}
    if len(clips) != 11 or {c["code"] for c in clips} != expected:
        raise ValueError("Mapping phải có đúng V001–V011.")
    wb = load_workbook(BALLOT, read_only=True, data_only=True)
    sides = {}
    for row in list(wb.active.values)[1:]:
        code = row[2]
        if code in expected:
            votes = row[5:8]
            if code in sides or len(set(votes)) != 1 or votes[0] not in ("Chân trái", "Chân phải"):
                raise ValueError(f"{code}: kiểm tra lại phiếu chân trước.")
            sides[code] = {"Chân trái": "left", "Chân phải": "right"}[votes[0]]
    wb.close()
    if sides.keys() != expected:
        raise ValueError("Thiếu phiếu chân trước.")
    out = ROOT / "reports" / ("app_demo_11HV_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    out.mkdir(parents=True)
    rubric = ROOT / "config/sport_configs/sprint_start.yaml"
    snapshot = rubric.read_bytes()
    (out / rubric.name).write_bytes(snapshot)
    print(out, flush=True)
    with (out / "tong_hop.txt").open("w", encoding="utf-8-sig") as report, (out / "diem.csv").open("w", encoding="utf-8-sig", newline="") as table:
        writer = csv.writer(table)
        phases = ["vao_cho", "static", "sprint_start", "drive_phase"]
        writer.writerow(["Mã", "Video", "Chân trước", "Điểm tổng", "Tin cậy", *phases, "Cờ chất lượng"])
        for c in clips:
            code = c["code"]
            video = ROOT / "data/raw_videos/TRAINEE" / c["source_filename"]
            d = json.loads((ROOT / "data/phases" / c["reviewed_phase_file"]).read_text(encoding="utf-8-sig"))
            d["front_leg_override"] = sides[code]
            phase_file = out / (code + ".phases.json")
            phase_file.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
            detail = out / (code + ".log")
            result = out / (code + ".json")
            print(code, video.name, flush=True)
            with detail.open("w", encoding="utf-8") as log:
                subprocess.run([sys.executable, "-m", "demo.app_demo", "--mode", "video", "--sport", "sprint_start", "--video", str(video), "--phases", str(phase_file), "--output-json", str(result)], cwd=ROOT, env={**os.environ, "PYTHONIOENCODING":"utf-8"}, stdout=log, stderr=subprocess.STDOUT, check=True)
            r = json.loads(result.read_text(encoding="utf-8"))
            writer.writerow([code, video.name, sides[code], r["overall_score"], r["score_confidence"], *(r["sub_phases"].get(p, {}).get("score") for p in phases), ", ".join(k for k,v in r["quality_flags"].items() if v)])
            report.write(f"\n===== {code} | {video.name} | {sides[code]} =====\n" + detail.read_text(encoding="utf-8"))
    if rubric.read_bytes() != snapshot:
        raise RuntimeError("Cấu hình chấm đã thay đổi trong lần chạy. Cần chạy lại.")
    print(out / "tong_hop.txt")


if __name__ == "__main__":
    main()
