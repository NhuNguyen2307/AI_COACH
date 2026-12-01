"""Hằng số dùng chung cho GUI. Không chứa logic nghiệp vụ."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_DATA = ROOT / "app_data"
SESSIONS_DIR = APP_DATA / "sessions"
DB_PATH = APP_DATA / "ai_coach.db"
SYSTEM_CONFIG = ROOT / "config" / "system_config.yaml"
SPORT_CONFIG_DIR = ROOT / "config" / "sport_configs"
PHASE_MODEL_DIR = ROOT / "models" / "phase_segmenter"
PHASE_FEEDBACK_LOG = ROOT / "data" / "phase_feedback" / "log.jsonl"
QSS_PATH = Path(__file__).parent / "resources" / "styles" / "dark_theme.qss"   # không còn dùng: theme.py sinh QSS
FONT_PATH = Path(__file__).parent / "resources" / "fonts" / "NotoSans-Regular.ttf"

GOOD_THRESHOLD = 85.0   # khớp feedback_generator.GOOD_THRESHOLD
WARN_THRESHOLD = 60.0   # khớp feedback_generator.WARN_THRESHOLD
CONF_HIGH, CONF_MID = 0.85, 0.60   # độ tin cậy biên pha (PhaseSegmenter.level_thresholds)
PAUSE_REPEAT_SECONDS = 2.0         # lặp khung khi xuất video có "dừng"
VIDEO_FILTER = "Video (*.mp4 *.mov *.avi *.mkv)"
POSE_BACKENDS = ["rtmpose", "mediapipe", "yolo"]
APP_NAME = "AI Personal Sports Coach"

# môn trên UI -> mã môn trong config/sport_configs/<mã>.yaml
SPORT_ALIAS = {"Chạy bộ": "sprint_start"}
COMING_SOON = ["Cầu lông", "Nâng tạ"]   # hiện thẻ mờ "Chưa có mô hình"

PHASE_ORDER = ("vao_cho", "static", "sprint_start", "drive_phase")
# Pha chỉ THAM KHẢO (hiện điểm + lỗi, KHÔNG vào điểm tổng). Nguồn chính là phase_weights == 0 trong YAML;
# hằng số này chỉ là mặc định khi không đọc được YAML (xem services/phase_roles.py).
REFERENCE_PHASES_DEFAULT = ("drive_phase",)
PHASE_VI = {"vao_cho": "Vào chỗ", "static": "Sẵn sàng",
            "sprint_start": "Bộc phát", "drive_phase": "Chạy lao"}
# render_overlay dùng BGR -> đổi sang RGB cho Qt
PHASE_RGB = {"vao_cho": (180, 180, 180), "static": (255, 220, 0),
             "sprint_start": (255, 140, 0), "drive_phase": (80, 220, 80)}

# ---- chế độ giao diện hiện tại (do gui_app.theme.apply cập nhật) -----------------------------
_UI = {"theme": "dark"}


def set_ui_theme(theme: str) -> None:
    _UI["theme"] = "light" if theme == "light" else "dark"


def ui_theme() -> str:
    return _UI["theme"]


def _pick(dark: str, light: str) -> str:
    return light if _UI["theme"] == "light" else dark


def score_color(score: float) -> str:
    """Màu điểm; nền sáng dùng sắc đậm hơn để đủ độ tương phản."""
    if score != score:  # NaN
        return _pick("#888888", "#6b6b6b")
    if score >= GOOD_THRESHOLD:
        return _pick("#2ecc71", "#1e8449")
    if score >= WARN_THRESHOLD:
        return _pick("#f1c40f", "#9a6700")
    return _pick("#e74c3c", "#c0392b")


def conf_color(c: float) -> str:
    if c >= CONF_HIGH:
        return _pick("#2ecc71", "#1e8449")
    if c >= CONF_MID:
        return _pick("#f1c40f", "#9a6700")
    return _pick("#e74c3c", "#c0392b")
