from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
COACH_DIR = ROOT / "diemchamtayHLV" / "Danh_sach_Video"
TRAINEE_DIR = ROOT / "diemchamtayHV" / "GUI_HLV" / "Danh_sach_Video"
OUT_DIR = ROOT / "reports" / "front_leg_review_34"
CACHE_DIR = OUT_DIR / "pose_cache"
OUTPUT_XLSX = OUT_DIR / "AI_nhan_dien_chan_truoc_34_video.xlsx"


def collect_videos() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for i in range(1, 24):
        code = f"C{i:03d}"
        path = COACH_DIR / f"{code}.mp4"
        if not path.is_file():
            raise FileNotFoundError(f"Thiếu video HLV: {path}")
        items.append({"group": "Huấn luyện viên", "code": code, "path": path})
    for i in range(1, 12):
        code = f"V{i:03d}"
        matches = [p for p in TRAINEE_DIR.iterdir() if p.is_file() and p.stem.upper() == code]
        if len(matches) != 1:
            raise FileNotFoundError(f"Cần đúng 1 video cho {code}, tìm thấy {len(matches)} trong {TRAINEE_DIR}")
        items.append({"group": "Học viên", "code": code, "path": matches[0]})
    return items


def load_or_extract(item: dict[str, Any], service, cache_dir: Path):
    from core.pose_schema import PoseFrame

    video = item["path"]
    cache = cache_dir / f"{item['code']}.json"
    stat = video.stat()
    if cache.is_file():
        try:
            blob = json.loads(cache.read_text(encoding="utf-8"))
            if blob.get("size") == stat.st_size and blob.get("mtime_ns") == stat.st_mtime_ns:
                return [PoseFrame.from_dict(x) for x in blob["poses"]], True
        except (OSError, ValueError, KeyError, TypeError):
            pass

    meta = service.read_meta(str(video))
    poses = service.extract_poses(str(video), meta["width"], meta["height"])
    if not poses:
        raise RuntimeError("AI không trích xuất được khung xương nào")
    cache.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "video": str(video.resolve()),
        "size": stat.st_size,
        "mtime_ns": stat.st_mtime_ns,
        "fps": meta["fps"],
        "poses": [p.to_dict() for p in poses],
    }
    cache.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return poses, False


def predict_front_leg(poses) -> str:
    # Đúng thuật toán tự chọn chân dùng trong Normalizer khi không có nhãn người dùng:
    # majority vote toàn video, ngưỡng conf 0.2, nếu không quyết định thì fallback trái.
    from stage3_features.normalizer import Normalizer

    side = Normalizer._majority_front_side(poses)
    if side not in ("left", "right"):
        raise ValueError(f"Heuristic trả nhãn không hợp lệ: {side!r}")
    return "Chân trái" if side == "left" else "Chân phải"


def write_workbook(rows: list[dict[str, Any]], output: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Đánh giá 34 video"
    headers = [
        "STT", "Nhóm", "Mã video", "Video xem", "AI nhận diện",
        "Lập trình viên nhận diện", "Huấn luyện viên A nhận diện", "Huấn luyện viên B nhận diện",
    ]
    ws.append(headers)
    for n, row in enumerate(rows, 1):
        ws.append([n, row["group"], row["code"], row["path"].name, row.get("ai", ""), "", "", ""])
        link = ws.cell(ws.max_row, 4)
        link.hyperlink = row["path"].resolve().as_uri()
        link.style = "Hyperlink"
    header_fill = PatternFill("solid", fgColor="17365D")
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    widths = {"A": 7, "B": 22, "C": 14, "D": 24, "E": 20, "F": 28, "G": 30, "H": 30}
    for col, width in widths.items():
        ws.column_dimensions[col].width = width
    ws.row_dimensions[1].height = 36
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    ws.sheet_view.showGridLines = False
    human_choice = DataValidation(type="list", formula1='"Chân trái,Chân phải"', allow_blank=True)
    for row_idx in range(2, ws.max_row + 1):
        for col_idx in range(5, 9):
            ws.cell(row_idx, col_idx).alignment = Alignment(horizontal="center", vertical="center")
        for col_idx in (6, 7, 8):
            human_choice.add(ws.cell(row_idx, col_idx))
    ws.add_data_validation(human_choice)
    output.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output)


def main() -> int:
    parser = argparse.ArgumentParser(description="AI tự dự đoán chân trước cho 23 video HLV + 11 video học viên, tạo Excel để 3 người ghi nhãn.")
    parser.add_argument("--output", type=Path, default=OUTPUT_XLSX, help="Đường dẫn file Excel đầu ra")
    args = parser.parse_args()

    sys.path.insert(0, str(ROOT))
    items = collect_videos()
    from gui_app.services.pipeline_service import PipelineService
    from gui_app import constants as C

    service = PipelineService(C.SYSTEM_CONFIG, C.PHASE_MODEL_DIR)
    rows: list[dict[str, Any]] = []
    failures: list[str] = []
    for index, item in enumerate(items, 1):
        try:
            poses, from_cache = load_or_extract(item, service, CACHE_DIR)
            item["ai"] = predict_front_leg(poses)
            rows.append(item)
            mode = "cache" if from_cache else "trích xuất mới"
            print(f"[{index:02d}/34] {item['code']}: {item['ai']} ({mode})")
        except Exception as exc:  # lưu dòng vẫn giữ đủ 34 clip, lỗi ghi console
            failures.append(f"{item['code']}: {type(exc).__name__}: {exc}")
            item["ai"] = ""
            rows.append(item)
            print(f"[{index:02d}/34] {item['code']}: LỖI {type(exc).__name__}: {exc}")
    write_workbook(rows, args.output)
    print(f"\nĐã tạo Excel: {args.output.resolve()}")
    print(f"Video có nhãn AI: {sum(bool(r.get('ai')) for r in rows)}/34")
    if failures:
        print("Các video cần chạy lại sau khi khắc phục lỗi:")
        for error in failures:
            print(f" - {error}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
