"""fix_front_side_hint.py — sửa lỗi ValueError: front_side_hint phải là 'front', 'side' hoặc None (eval_oof / train / heuristic).

NGUYÊN NHÂN: stage3_features/phase_model/core/phase_dataset.py gán nhãn CHÂN TRƯỚC ('left'/'right', từ phases.json
front_leg_override) vào ClipData.front_side_override, rồi 10 chỗ gọi (train_phase_model, eval_oof, eval_phase_segmenter,
make_heuristic_baseline) đưa nó vào build_feature_matrix(front_side_hint=...) vốn nhận GÓC QUAY CAMERA ('front'/'side').

CÁCH SỬA (một điểm duy nhất, không đụng 10 chỗ gọi):
  - ClipData có thêm trường front_leg_override (giữ nhãn chân trước, dùng cho C4/đánh giá);
  - front_side_override giờ là góc quay camera, đọc từ phases.json extra['camera_view'] ('front'|'side'); không có -> None (= quay ngang).
Chạy:  python assessment\\tools\\fix_front_side_hint.py          (tạo phase_dataset.py.bak trước khi sửa; chạy lại an toàn)
Hoàn tác:  copy phase_dataset.py.bak đè lại phase_dataset.py
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "stage3_features" / "phase_model" / "core" / "phase_dataset.py"

FIELD_OLD = "    front_side_override: Optional[str] = None\n"
FIELD_NEW = ("    # Nhãn CHÂN TRƯỚC ('left'|'right') gán tay trong phases.json (front_leg_override). KHÔNG đưa vào build_feature_matrix.\n"
             "    front_leg_override: Optional[str] = None\n"
             "    # Góc quay camera ('front'|'side'|None) — đây mới là thứ build_feature_matrix(front_side_hint=...) cần.\n"
             "    front_side_override: Optional[str] = None\n")
CALL_OLD = '        front_side_override=override if override in ("left", "right") else None,\n'
CALL_NEW = ('        front_leg_override=override if override in ("left", "right") else None,\n'
            "        front_side_override=_camera_view(ps),\n")
HELPER = '''def _camera_view(ps) -> Optional[str]:
    """Góc quay camera từ phases.json (extra['camera_view'] = 'front'|'side'); None = coi như quay ngang (side).
    TRƯỚC ĐÂY nhãn chân trước ('left'/'right') bị truyền nhầm vào tham số này làm eval_oof/train dừng với
    ValueError: front_side_hint phải là 'front', 'side' hoặc None."""
    v = ps.extra.get("camera_view")
    return v if v in ("front", "side") else None


'''


def main() -> int:
    if not TARGET.exists():
        print("Không thấy", TARGET); return 2
    s = TARGET.read_text(encoding="utf-8")
    if "def _camera_view(" in s:
        print("Đã sửa trước đó, không làm gì thêm."); return 0
    for name, old in (("trường ClipData", FIELD_OLD), ("lời gọi trong load_clip", CALL_OLD), ("def load_clip(", "def load_clip(")):
        if s.count(old) != 1:
            print(f"KHÔNG áp dụng được: không tìm thấy đúng 1 chỗ khớp cho '{name}'. File của bạn khác bản tôi đã đọc; "
                  "hãy gửi lại phase_dataset.py để tôi sửa đúng.")
            return 1
    shutil.copyfile(TARGET, TARGET.with_suffix(".py.bak"))
    s = s.replace(FIELD_OLD, FIELD_NEW, 1).replace(CALL_OLD, CALL_NEW, 1).replace("def load_clip(", HELPER + "def load_clip(", 1)
    TARGET.write_text(s, encoding="utf-8")
    print("Đã sửa", TARGET, "(bản gốc:", TARGET.with_suffix(".py.bak").name + ")")
    return 0


if __name__ == "__main__":
    sys.exit(main())
