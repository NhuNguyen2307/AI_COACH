"""Đa ngôn ngữ Việt (vi) <-> Anh (en), đổi TỨC THÌ, không cần khởi động lại.

Nguyên tắc: mã nguồn viết chuỗi gốc bằng TIẾNG VIỆT. Khi chọn "en", module này dịch:
  1. khớp nguyên câu  -> 2. mẫu regex cho câu có số/tên biến  -> 3. thay cụm từ đã biết.
Một bộ lọc sự kiện (event filter) + bộ định giờ nhẹ quét các widget đang hiện và dịch text/nút/tiêu đề/
tab/cột bảng/tooltip; hộp thoại (QMessageBox...) được dịch ngay khi mở. Ở chế độ "vi" các nút chuẩn của Qt
(Yes/No/OK/Cancel...) cũng được Việt hóa để không bị lẫn Anh-Việt.

API: tr(text), set_language(code), language(), install(app), retranslate_all().
Không dịch: dữ liệu người dùng (tên học viên, nội dung ô nhập, YAML) và lời khuyên sinh từ YAML.
"""
from __future__ import annotations

import re
from functools import lru_cache
from typing import Callable, List

from PyQt5.QtCore import QEvent, QLocale, QObject, Qt, QTimer
from PyQt5.QtWidgets import (QAbstractButton, QAbstractSpinBox, QApplication, QComboBox, QFileDialog, QGroupBox,
                             QLabel, QLineEdit, QPlainTextEdit, QTabWidget, QTableWidget, QTextEdit, QTreeWidget,
                             QWidget)

from gui_app.resources.running_guide import SECTIONS as GUIDE_SECTIONS

_STATE = {"lang": "vi", "theme": "dark"}
_LISTENERS: List[Callable[[str], None]] = []

# --------------------------------------------------------------------------------------------
# TỪ ĐIỂN  VI -> EN  (khóa là chuỗi gốc đã .strip())
# --------------------------------------------------------------------------------------------
_EN = {
    # --- chung ---
    "Trang chủ": "Home", "Lịch sử": "History", "Thoát": "Exit", "Đóng": "Close", "Hủy": "Cancel",
    "Thoát ứng dụng?": "Exit the application?", "Đang xử lý…": "Processing…", "Đang xử lý": "Processing",
    "Tác vụ đang chạy. Hủy và thoát?": "A task is still running. Cancel it and exit?",
    "Lỗi không mong muốn": "Unexpected error", "Thêm môn": "Add sport",
    "Chạy bộ": "Running", "Cầu lông": "Badminton", "Nâng tạ": "Weightlifting",
    "Vào chỗ": "Into position", "Sẵn sàng": "Set", "Bộc phát": "Explosive start", "Chạy lao": "Drive phase",
    "đang active nhưng thiếu phase_weights": "is active but phase_weights is missing",
    "Thiếu level_weights cho": "Missing level_weights for",
    # --- pha tham khảo ---
    "pha tính điểm": "scored phases", "không chấm được": "could not be scored",
    "Tham khảo (không tính vào điểm tổng)": "Reference only (not counted in the overall score)",
    "tham khảo, không tính vào điểm tổng": "reference only, not counted in the overall score",
    "chỉ tham khảo — không tính vào điểm tổng": "reference only — not counted in the overall score",
    "pha tham khảo — không ảnh hưởng điểm tổng": "reference phase — does not affect the overall score",
    "· tham khảo, không tính vào điểm tổng": "· reference only, not counted in the overall score",
    "(tham khảo)": "(reference)", "dựa trên": "based on", "chỉ số đo được": "measured metrics",
    "chỉ số": "metrics", "một phần": "partial",
    "Nháp": "Draft", "Chưa có mô hình": "No model yet", "● Sẵn sàng": "● Ready",
    "Đầu clip": "Clip start", "Cuối clip": "Clip end",
    "Cao": "High", "Trung bình": "Medium", "Thấp": "Low",
    # --- thanh điều khiển giao diện ---
    "Cỡ chữ": "Font size", "Ngôn ngữ": "Language", "Giao diện": "Theme",
    "Chế độ sáng": "Light mode", "Chế độ tối": "Dark mode",
    "Chuyển sang giao diện sáng": "Switch to light theme", "Chuyển sang giao diện tối": "Switch to dark theme",
    "Giảm cỡ chữ (Ctrl+-)": "Decrease font size (Ctrl+-)", "Tăng cỡ chữ (Ctrl+=)": "Increase font size (Ctrl+=)",
    "Đặt lại cỡ chữ (Ctrl+0)": "Reset font size (Ctrl+0)", "Tiếng Việt": "Vietnamese",
    "Chọn ngôn ngữ giao diện": "Choose interface language",
    # --- trang chủ ---
    "Chọn môn huấn luyện": "Choose a training sport", "＋ Thêm môn huấn luyện": "＋ Add training sport",
    "Chưa sẵn sàng": "Not ready", "⚠ Thiếu:": "⚠ Missing:",
    "một số chức năng sẽ không chạy được": "some features will not work",
    # --- sport page ---
    "① Video & Cấu hình": "① Video & Settings", "② Trích xuất pha": "② Phase extraction",
    "③ Kết quả": "③ Results", "④ Báo cáo & Lưu": "④ Report & Save",
    "Đang chấm điểm…": "Scoring…", "Không chấm được": "Cannot score", "Thử lại": "Retry",
    "Về tab ②": "Back to tab ②", "Sửa pha": "Edit phases", "Tiếp tục không lưu": "Continue without saving",
    "Tất cả pha bị bỏ qua (thiếu dữ liệu hoặc cần duyệt lại). Hãy kiểm tra lại các pha ở tab ②.":
        "All phases were skipped (missing data or review needed). Please check the phases in tab ②.",
    "Thay đổi sẽ xóa kết quả chấm hiện tại. Tiếp tục?":
        "Changing this will discard the current scoring result. Continue?",
    "Lỗi chấm điểm:": "Scoring error:", "Lỗi ghi CSDL:": "Database write error:",
    # --- tab 1 ---
    "Chưa chọn video": "No video selected", "Chọn video…  (Ctrl+O)": "Choose video…  (Ctrl+O)",
    "Chọn lại": "Choose again", "Xóa": "Delete", "Chọn file YAML…": "Choose YAML file…",
    "Tiếp tục → Trích xuất pha": "Continue → Extract phases", "Video đầu vào": "Input video",
    "Học viên": "Trainee", "Mã học viên *": "Trainee ID *", "Họ tên *": "Full name *", "Họ tên": "Full name",
    "Thời gian quay": "Recording time", "Ghi chú": "Notes", "Cấu hình môn": "Sport configuration",
    "Chọn video": "Choose video", "Chọn YAML": "Choose YAML", "✓ Hợp lệ": "✓ Valid", "fps thấp": "Low fps",
    "Vẫn tiếp tục": "Continue anyway", "Chọn video khác": "Choose another video",
    "✗ Chưa có file YAML": "✗ No YAML file", "Dùng tên cũ": "Use existing name", "Sửa mã": "Edit ID",
    "Lỗi ghi file": "File write error", "VD: HV001": "e.g. HV001",
    "các chỉ số thời gian có thể kém tin cậy": "timing metrics may be less reliable",
    "Không mở được video:": "Cannot open video:", "Video không có khung hình": "Video has no frames",
    "Học viên mới": "New trainee",
    # --- tab 2 ---
    "Trích xuất pha": "Extract phases", "OK – Chạy chấm điểm": "OK – Run scoring", "← Quay lại": "← Back",
    "Trích xuất lại": "Extract again", "Không phân pha tự động được": "Cannot split phases automatically",
    "Đánh dấu thủ công": "Mark manually", "Biên:": "Boundary:", "khung": "frames",
    "Đặt biên tại khung hiện tại": "Set boundary at current frame", "Hoàn tác": "Undo", "Làm lại": "Redo",
    "Khôi phục đề xuất": "Restore proposal", "Pha vắng mặt:": "Absent phases:",
    "Mô tả pha đang chọn": "Selected phase description",
    "✎ CHẾ ĐỘ ĐÁNH DẤU THỦ CÔNG — chưa có mô hình phân pha. Hãy tự đặt 4 biên.":
        "✎ MANUAL MARKING MODE — no phase model available. Please set the 4 boundaries yourself.",
    "Đề xuất của mô hình": "Proposal from model", "Chưa có mô hình phân pha.": "No phase model yet.",
    "Mô hình phân pha báo lỗi.": "The phase model reported an error.",
    "Không phát hiện người trong video.": "No person detected in the video.",
    "Còn biên độ tin cậy thấp. Bạn đã kiểm tra chưa?": "Some boundaries have low confidence. Have you reviewed them?",
    "Kiểm tra lại": "Review again", "Xác nhận & chấm": "Confirm & score",
    "Bỏ các chỉnh sửa hiện tại?": "Discard the current edits?", "Không lưu được nhãn pha": "Could not save phase labels",
    "⚠ Cờ:": "⚠ Flags:", "Chỉ số sẽ chấm:": "Metrics to be scored:", "Lỗi:": "Error:",
    "pose_frame_gaps (pose thiếu khung — biên có thể lệch)":
        "pose_frame_gaps (pose frames missing — boundaries may be off)",
    "Đang phân pha…": "Splitting phases…", "Đang trích xuất khung xương…": "Extracting skeleton…",
    "Bắt đầu": "Start", "Kết thúc": "End", "Tin cậy (đầu→cuối)": "Confidence (start→end)",
    "Trạng thái": "Status", "Vắng": "Absent", "Có mặt": "Present", "Pha": "Phase",
    "Hai tay rộng bằng vai, chống đất. Gối sau chạm đất, gối trước gập ~100°.":
        "Hands shoulder-width apart on the ground. Back knee on the ground, front knee bent ~100°.",
    "Hông cao hơn vai 10–20cm. Gối trước ~90°, gối sau 120–140°.":
        "Hips 10–20 cm above the shoulders. Front knee ~90°, back knee 120–140°.",
    "Chân sau rời bàn đạp trước, thân lao về trước.": "Back foot leaves the block first, trunk drives forward.",
    "Độ dài bước tăng dần, thân dựng thẳng dần.": "Step length increases gradually, trunk rises gradually.",
    # --- tab 3 ---
    "Tự động dừng tại lỗi": "Auto-pause at errors", "Dừng cả cảnh báo ⚠": "Also pause on warnings ⚠",
    "chờ bấm": "wait for click", "giây": "sec",
    "Cảnh báo chất lượng (không phải lỗi của học viên)": "Quality warnings (not the trainee's fault)",
    "Lưu video…": "Save video…", "← Sửa pha": "← Edit phases", "Sang báo cáo →": "To report →",
    "Tự tiếp tục sau:": "Auto-resume after:", "Tốc độ:": "Speed:", "Không có.": "None.",
    "Không phát hiện lỗi kỹ thuật cần dừng.": "No technical errors requiring a pause were detected.",
    "Lưu video": "Save video", "Đã lưu": "Saved", "Đang ghi video…": "Writing video…",
    "Không ghi được video:": "Could not write video:", "Không ghi được:": "Could not write:",
    "Điểm tổng": "Overall score", "tin cậy": "confidence", "nguồn pha": "phase source",
    "⚠ Không đủ dữ liệu cho điểm tổng (cần ≥ 2 pha được chấm)":
        "⚠ Not enough data for an overall score (≥ 2 scored phases needed)",
    "⚠ cờ chất lượng:": "⚠ quality flags:", "pha ·": "phases ·",
    "✗ Lỗi kỹ thuật": "✗ Technical error", "⚠ Cảnh báo": "⚠ Warning", "Tiếp tục": "Continue",
    "Lỗi tiếp ▶": "Next error ▶", "✓ Động tác đúng:": "✓ Correct movement:",
    "Tất cả": "All", "Lỗi kỹ thuật": "Technical errors", "Cảnh báo đo lường": "Measurement warnings", "Đạt": "Passed",
    "Chỉ số": "Metric", "Giá trị / chuẩn": "Value / standard", "Lời khuyên": "Advice",
    "(chỉ tham khảo, không tính vào tổng)": "(reference only, not counted in total)",
    "chỉ tham khảo — không tính vào điểm tổng": "reference only — not counted in the overall score",
    "trọng số": "weight", "— Bỏ qua": "— Skipped", "Bỏ qua": "Skip", "Của bạn": "Yours", "Chuẩn": "Standard",
    # --- tab 4 ---
    "Xuất báo cáo": "Export report", "Chấm tiếp": "Score next", "Về trang chủ": "Back to home",
    "Chọn thư mục lưu báo cáo": "Choose folder to save the report", "Đang xuất báo cáo…": "Exporting report…",
    "Đã xuất báo cáo.": "Report exported.", "Mở thư mục": "Open folder", "Mở PDF": "Open PDF",
    "Bạn chưa xuất báo cáo hoặc lưu video.": "You have not exported a report or saved the video.",
    "Xuất ngay": "Export now", "Chấm tiếp cho:": "Score next for:", "Cùng học viên (video mới)": "Same trainee (new video)",
    "Kèm ảnh pha": "Include phase images", "Tùy chọn xuất:": "Export options:",
    "⚠ Chưa lưu CSDL": "⚠ Not saved to database", "Hãy chọn ít nhất PDF hoặc TXT.": "Select at least PDF or TXT.",
    "Lỗi ghi file:": "File write error:", "Ghi đè": "Overwrite",
    # --- lịch sử ---
    "Ngày chấm": "Scored on", "Mã HV": "Trainee ID", "Môn": "Sport", "Điểm": "Score", "Tin cậy": "Confidence",
    "Lọc theo mã/tên học viên…": "Filter by trainee ID/name…", "Tất cả môn": "All sports",
    "Chi tiết phiên": "Session details", "Xuất CSV": "Export CSV", "Xem chi tiết": "View details",
    "Mở báo cáo": "Open report", "Mở video": "Open video", "Báo cáo": "Report", "Báo cáo PDF": "PDF report",
    "Phiên này chưa xuất báo cáo (hoặc file đã bị xóa).": "This session has no exported report (or the file was deleted).",
    "Không tìm thấy file video.": "Video file not found.", "· điểm:": "· score:", "bỏ qua": "skipped",
    # --- thêm môn ---
    "1. Thông tin môn": "1. Sport info", "2. Video mẫu": "2. Sample videos", "3. Chọn mô hình": "3. Choose models",
    "4. Cấu hình YAML": "4. YAML configuration",
    "⚠ Engine hiện gắn cứng 4 pha của xuất phát thấp: môn mới chỉ được lưu ở trạng thái Nháp cho đến khi mở rộng engine.":
        "⚠ The engine is currently hard-wired to the 4 low-start phases: new sports are only saved as Draft until the engine is extended.",
    "vd: long_jump (chữ thường không dấu, số, _)": "e.g. long_jump (lowercase, no accents, digits, _)",
    "Tên hiển thị *": "Display name *", "Mã môn *": "Sport code *", "Mô tả": "Description",
    "＋ Thêm pha": "＋ Add phase", "Xóa pha chọn": "Delete selected phase", "Tải video…": "Upload videos…",
    "Bỏ video chọn": "Remove selected video", "Đánh dấu pha (mở công cụ gán nhãn)": "Mark phases (open labeling tool)",
    "Video mẫu": "Sample videos", "Mô hình pose": "Pose model", "Đường dẫn ONNX": "ONNX path",
    "Mô hình phân pha": "Phase model", "Huấn luyện mô hình pha…": "Train phase model…",
    "Cần các file nhãn trong data/phases và pose cache trong data/pose_cache.":
        "Requires label files in data/phases and pose cache in data/pose_cache.",
    "Tạo từ mẫu sprint_start.yaml": "Create from sprint_start.yaml template", "Nhập file YAML…": "Import YAML file…",
    "Kiểm tra": "Validate", "Nhập YAML": "Import YAML", "Quay lại": "Back", "Tiếp": "Next", "Lưu môn": "Save sport",
    "Mã pha": "Phase code", "Tên pha": "Phase name", "Thứ tự": "Order", "Trọng số": "Weight",
    "Các pha kỹ thuật": "Technique phases", "Đánh dấu pha": "Mark phases",
    "Chọn một video trong danh sách trước.": "Select a video in the list first.",
    "Khoảng chuẩn cố định (đọc từ YAML)": "Fixed reference ranges (read from YAML)",
    "YAML chưa hợp lệ.": "YAML is not valid yet.", "Công cụ đánh dấu pha": "Phase marking tool",
    "Huấn luyện mô hình phân pha": "Train phase model", "Chưa có": "None yet", "⚠ Cảnh báo:": "⚠ Warning:",
    "Thông tin môn": "Sport info",
    "Nhập tên hiển thị và mã môn (chữ thường không dấu, số, _).":
        "Enter a display name and a sport code (lowercase without accents, digits, _).",
    "Trùng mã": "Duplicate code",
    "Mã môn đã tồn tại. Tiếp tục (sẽ hỏi ghi đè khi lưu)?":
        "Sport code already exists. Continue (you will be asked to overwrite when saving)?",
    "Đã lưu môn ở trạng thái Nháp:": "Sport saved as Draft:",
    # --- tiến trình / trạng thái ---
    "Dừng": "Stop", "Kết thúc, mã thoát": "Finished, exit code",
    "Mô hình phân pha:": "Phase model:", "chưa có": "none",
    # --- báo cáo ---
    "Ngày chấm :": "Scored on :", "Học viên  :": "Trainee   :", "Quay lúc  :": "Recorded  :",
    "Môn       :": "Sport     :", "Báo cáo huấn luyện": "Training report",
    "Cảnh báo đo lường (không phải lỗi học viên):": "Measurement warnings (not the trainee's fault):",
    "Cảnh báo đo lường (không phải lỗi của học viên)": "Measurement warnings (not the trainee's fault)",
    "Cảnh báo chất lượng dữ liệu:": "Data quality warnings:", "Bỏ qua —": "Skipped —", "chuẩn": "standard",
}

_EN.update(pair for section in GUIDE_SECTIONS for pair in section)
_EN.update({
    "Pha cần xem tiếp ▶": "Next phase to review ▶",
    "Số đo cần kiểm tra": "Measurement to verify",
    "mốc tham chiếu": "reference value",
    "Hướng dẫn:": "Guidance:",
    "⚠ Cảnh báo kỹ thuật": "⚠ Technique warning",
    "Kiểm tra khung xương và bên chân. Nếu HLV xác nhận số đo phù hợp với động tác, tham khảo nhận xét:":
        "Check the pose and leg assignment. If the coach confirms the measurement, consider this feedback:",
    "Kiểm tra mốc pha và xem khớp có bị che hoặc ra ngoài khung hình. Quay lại nếu cần.":
        "Check the phase boundaries and look for hidden or out-of-frame joints. Record again if needed.",
    "Không có chỉ số cần xem lại trong các pha đã chấm.": "No metrics need review in the scored phases.",
    "Chọn một chỉ số trong bảng để xem lại tại pha tương ứng.": "Select a finding in the table to review its phase.",
    "Hướng dẫn": "Guide", "Hướng dẫn xuất phát thấp": "Crouch start guide",
    "▶  Xem video mẫu HLV02": "▶  Watch coach HLV02",
    "Video mẫu HLV02": "Coach HLV02 sample",
    "Cuộn đến cuối hướng dẫn để mở ô xác nhận.": "Scroll to the end to enable confirmation.",
    "Tôi đã đọc hết hướng dẫn và đồng ý với điều khoản sử dụng.": "I have read the guide and agree to the terms of use.",
    "Tiếp tục đến ① Video && Cấu hình": "Continue to ① Video && Settings",
    "Hãy xác nhận bên dưới để chuyển sang bước chọn video.": "Confirm below to continue to video selection.",
    "Bạn đã xác nhận hướng dẫn cho lượt chấm này.": "You have confirmed the guide for this scoring session.",
    "Không mở được video mẫu. Hãy kiểm tra tệp coach_HLV02_running_v001.mp4.": "Cannot play the sample. Check the file coach_HLV02_running_v001.mp4.",
})

_VI_FIX = {"OK – Chạy chấm điểm": "Xác nhận – Chạy chấm điểm"}   # bỏ chữ Anh lẫn trong giao diện Việt

# Nút chuẩn của Qt (Yes/No/OK...) -> tiếng Việt khi chọn "vi"
_QT_VI = {"Yes": "Có", "No": "Không", "OK": "Đồng ý", "Cancel": "Hủy", "Close": "Đóng", "Save": "Lưu",
          "Open": "Mở", "Retry": "Thử lại", "Ignore": "Bỏ qua", "Abort": "Hủy bỏ", "Discard": "Bỏ",
          "Apply": "Áp dụng", "Help": "Trợ giúp", "Reset": "Đặt lại", "Yes to All": "Có cho tất cả",
          "No to All": "Không cho tất cả", "Don't Save": "Không lưu", "Save All": "Lưu tất cả",
          "Choose": "Chọn", "Back": "Quay lại", "Next": "Tiếp"}

# Mẫu regex cho câu có biến (áp dụng khi không khớp nguyên câu)
_PATTERNS = [
    (re.compile(r"^Môn '(.*)' chưa có mô hình hoặc chưa hoàn thiện\.$"), r"Sport '\1' has no model or is not finished yet."),
    (re.compile(r"^Mã '(.*)' đã gán cho '(.*)'\.$"), r"ID '\1' is already assigned to '\2'."),
    (re.compile(r"^'(.*)' đã tồn tại\.$"), r"'\1' already exists."),
    (re.compile(r"^Xóa bản ghi #(\d+)\? \(file trong thư mục phiên được giữ lại\)$"),
     r"Delete record #\1? (files in the session folder are kept)"),
    (re.compile(r"^Đã xuất (\d+) dòng\.$"), r"Exported \1 rows."),
    (re.compile(r"^Đã lưu bản ghi #(\d+) ✓$"), r"Saved record #\1 ✓"),
    (re.compile(r"^fps = (.*) < (.*): các chỉ số thời gian có thể kém tin cậy\.$"),
     r"fps = \1 < \2: timing metrics may be less reliable."),
    (re.compile(r"^sport='(.*)' không khớp môn đã chọn '(.*)'$"), r"sport='\1' does not match the selected sport '\2'"),
    (re.compile(r"^Đã lưu video:\n(.*)$", re.S), r"Video saved:\n\1"),
    (re.compile(r"^Đã lưu môn ở trạng thái Nháp:\n(.*)$", re.S), r"Sport saved as Draft:\n\1"),
    (re.compile(r"^Trang chủ › (.*)$"), r"Home › \1"),
    (re.compile(r"^(\d+)/(\d+)$"), r"\1/\2"),
    (re.compile(r"^điểm dựa trên (\d+/\d+|một phần) chỉ số đo được$"), r"score based on \1 measured metrics"),
    (re.compile(r"^(.*): không chấm được \((.*)\)$", re.S), r"\1: could not be scored (\2)"),
]

_SHORT_PHRASES = {"Pha", "Điểm", "Môn", "Đạt", "Vắng", "Cao", "Thấp"}
_PH_EXTRA = {"Bỏ qua": "Skipped"}      # dạng cụm (nằm trong câu) khác dạng nút nguyên câu


def _build_phrases():
    ph = {}
    for k, v in _EN.items():
        k = k.strip()
        if "\n" in k:
            continue
        if len(k) >= 5 or k in _SHORT_PHRASES:
            ph[k] = v.strip()
    ph.update(_PH_EXTRA)
    keys = sorted(ph, key=len, reverse=True)
    rx = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(k) for k in keys) + r")(?!\w)")
    return ph, rx


_PH, _PH_RX = _build_phrases()
_EN_STRIPPED = {k.strip(): v for k, v in _EN.items()}

_LIGHT_COLORS = {"#f1c40f": "#9a6700", "#2ecc71": "#1e8449", "#e74c3c": "#c0392b",
                 "#888888": "#6b6b6b", "#888": "#6b6b6b", "#777": "#6b6b6b"}
_HEX_RX = re.compile(r"#[0-9a-fA-F]{3,6}\b")
_AMP_RX = re.compile(r"(?<!&)&(?=\s)")


@lru_cache(maxsize=16384)
def _render(core: str, lang: str, theme: str, button: bool) -> str:
    out = core
    if lang == "vi":
        plain = core.replace("&", "")
        out = _VI_FIX.get(core) or (_QT_VI.get(plain, core) if button else core)
    else:
        hit = _EN_STRIPPED.get(core)
        if hit is None:
            for rx, rep in _PATTERNS:
                m = rx.match(core)
                if m:
                    hit = m.expand(rep)
                    break
        out = _PH_RX.sub(lambda m: _PH[m.group(0)], hit if hit is not None else core)
    if button:                                   # "A & B" trong nút/tab: Qt coi '&' là phím tắt -> thoát thành '&&'
        out = _AMP_RX.sub("&&", out)
    if theme == "light" and "#" in out:
        out = _HEX_RX.sub(lambda m: _LIGHT_COLORS.get(m.group(0).lower(), m.group(0)), out)
    return out


def tr(text: str, button: bool = False) -> str:
    """Dịch 1 chuỗi gốc tiếng Việt theo ngôn ngữ hiện tại (giữ nguyên khoảng trắng đầu/cuối)."""
    if not text:
        return text
    core = text.strip()
    if not core:
        return text
    lead = text[: len(text) - len(text.lstrip())]
    trail = text[len(text.rstrip()):]
    return lead + _render(core, _STATE["lang"], _STATE["theme"], button) + trail


def language() -> str:
    return _STATE["lang"]


def set_theme_hint(theme: str) -> None:
    _STATE["theme"] = "light" if theme == "light" else "dark"


def add_listener(fn: Callable[[str], None]) -> None:
    _LISTENERS.append(fn)


def remove_listener(fn: Callable[[str], None]) -> None:
    if fn in _LISTENERS:
        _LISTENERS.remove(fn)


def set_language(code: str) -> None:
    _STATE["lang"] = "en" if code == "en" else "vi"
    QLocale.setDefault(QLocale(QLocale.English if code == "en" else QLocale.Vietnamese))
    retranslate_all()
    for fn in list(_LISTENERS):
        try:
            fn(_STATE["lang"])
        except Exception:        # listener lỗi không được làm hỏng việc đổi ngôn ngữ
            import traceback; traceback.print_exc()


# --------------------------------------------------------------------------------------------
# Đồng bộ text của widget
# --------------------------------------------------------------------------------------------
_K_S, _K_T = "_i18n_s_", "_i18n_t_"
_ROLE_S, _ROLE_T = int(Qt.UserRole) + 701, int(Qt.UserRole) + 702
_MAX_CELLS = 800


def _sync(cur: str, get_st: Callable, set_st: Callable, setter: Callable, button: bool = False) -> None:
    if not cur or not cur.strip():
        return
    shown = get_st(1)
    src = get_st(0) if (shown is not None and cur == shown) else cur
    new = tr(src, button)
    if new != cur:
        setter(new); set_st(src, new)
    elif shown is not None and cur != shown:     # app vừa ghi text mới (không phải bản ta dịch) -> bỏ trạng thái cũ
        set_st(None, None)


def _prop(obj: QObject, name: str):
    return (lambda i: obj.property((_K_S if i == 0 else _K_T) + name),
            lambda s, t: (obj.setProperty(_K_S + name, s), obj.setProperty(_K_T + name, t)))


def _sync_prop(obj, name, cur, setter, button=False):
    g, s = _prop(obj, name)
    _sync(cur, g, s, setter, button)


def _item_ops(item, col=None):
    if col is None:       # QListWidgetItem / header item đơn
        return (lambda i: item.data(_ROLE_S if i == 0 else _ROLE_T)), (lambda s, t: (item.setData(_ROLE_S, s), item.setData(_ROLE_T, t)))
    return (lambda i: item.data(col, _ROLE_S if i == 0 else _ROLE_T)), (lambda s, t: (item.setData(col, _ROLE_S, s), item.setData(col, _ROLE_T, t)))


def _walk_tree(item, fn):
    fn(item)
    for i in range(item.childCount()):
        _walk_tree(item.child(i), fn)


def _process(w: QWidget) -> None:
    lang_en, light = _STATE["lang"] == "en", _STATE["theme"] == "light"
    if isinstance(w, QLabel):
        _sync_prop(w, "text", w.text(), w.setText)
    elif isinstance(w, QAbstractButton):
        _sync_prop(w, "text", w.text(), w.setText, button=True)
    if isinstance(w, QGroupBox):
        _sync_prop(w, "title", w.title(), w.setTitle)
    if isinstance(w, QLineEdit):
        _sync_prop(w, "ph", w.placeholderText(), w.setPlaceholderText)
    if isinstance(w, QAbstractSpinBox) and hasattr(w, "suffix"):
        _sync_prop(w, "suf", w.suffix(), w.setSuffix)
        _sync_prop(w, "spec", w.specialValueText(), w.setSpecialValueText)
    if w.isWindow():
        _sync_prop(w, "wt", w.windowTitle(), w.setWindowTitle)
    tip = w.toolTip()
    if tip:
        _sync_prop(w, "tip", tip, w.setToolTip)
    if isinstance(w, QTabWidget):
        for i in range(w.count()):
            _sync_prop(w, f"tab{i}", w.tabText(i), lambda t, i=i: w.setTabText(i, t), button=True)
    elif isinstance(w, QComboBox):
        for i in range(w.count()):
            g = lambda k, i=i: w.itemData(i, _ROLE_S if k == 0 else _ROLE_T)
            s = lambda a, b, i=i: (w.setItemData(i, a, _ROLE_S), w.setItemData(i, b, _ROLE_T))
            _sync(w.itemText(i), g, s, lambda t, i=i: w.setItemText(i, t))
    elif isinstance(w, QTableWidget):
        for c in range(w.columnCount()):
            it = w.horizontalHeaderItem(c)
            if it is not None:
                g, s = _item_ops(it); _sync(it.text(), g, s, it.setText)
        if w.rowCount() * w.columnCount() <= _MAX_CELLS and (lang_en or light):
            for r in range(w.rowCount()):
                for c in range(w.columnCount()):
                    it = w.item(r, c)
                    if it is not None:
                        g, s = _item_ops(it); _sync(it.text(), g, s, it.setText)
    elif isinstance(w, QTreeWidget):
        h = w.headerItem()
        if h is not None:
            for c in range(h.columnCount()):
                g, s = _item_ops(h, c); _sync(h.text(c), g, s, lambda t, c=c: h.setText(c, t))
        for r in range(min(w.topLevelItemCount(), 200)):
            def fix(it):
                for c in range(it.columnCount()):
                    g, s = _item_ops(it, c); _sync(it.text(c), g, s, lambda t, c=c, it=it: it.setText(c, t))
            _walk_tree(w.topLevelItem(r), fix)
    elif type(w) is QPlainTextEdit and w.isReadOnly():          # YamlViewer/ô nhập KHÔNG bị dịch
        txt = w.toPlainText()
        if len(txt) < 3000:
            _sync_prop(w, "pt", txt, w.setPlainText)
    if light and w.styleSheet() and "#" in w.styleSheet():       # màu inline cũ (vàng/đỏ/xanh) -> hợp nền sáng
        _sync_prop(w, "qss", w.styleSheet(), w.setStyleSheet)


def _process_html(w: QTextEdit) -> None:
    if _STATE["lang"] != "en":
        return
    html = w.toHtml()
    new = _PH_RX.sub(lambda m: _PH[m.group(0)], html)
    if new != html:
        w.setHtml(new)


def _process_tree(root: QWidget) -> None:
    _process(root)
    for ch in root.findChildren(QWidget):
        _process(ch)
        if isinstance(ch, QTextEdit):
            _process_html(ch)
    if isinstance(root, QTextEdit):
        _process_html(root)


def retranslate_all() -> None:
    app = QApplication.instance()
    if app is None:
        return
    for w in app.allWidgets():
        try:
            _process(w)
            if isinstance(w, QTextEdit) and w.isVisible():
                _process_html(w)
        except RuntimeError:                     # widget đã bị xóa
            continue


def refresh(w: QWidget | None = None) -> None:
    """Dịch NGAY một widget (và con của nó) — dùng sau khi code vừa đổi text; w=None: toàn bộ."""
    if w is None:
        retranslate_all()
        return
    try:
        from PyQt5 import sip
        if sip.isdeleted(w):
            return
        _process_tree(w)
    except RuntimeError:        # widget đã bị xóa
        pass


class _Watcher(QObject):
    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Show and isinstance(obj, QWidget):
            refresh(obj)                                         # trước khi hiện
            # Qt có thể đặt lại chữ nút chuẩn (Yes/No...) ngay sau Show -> dịch lại ở vòng sự kiện kế tiếp
            QTimer.singleShot(0, lambda o=obj: refresh(o))
        return False

    def tick(self):
        if _STATE["lang"] != "en" and _STATE["theme"] != "light":
            return
        for w in QApplication.allWidgets():
            try:                                 # widget có thể vừa bị deleteLater() -> bỏ qua, không dừng cả vòng quét
                if w.isVisible():
                    _process(w)
            except RuntimeError:
                continue
            except Exception:
                continue


_WATCHER = None
_APP = None


def _patch_file_dialogs() -> None:
    """Dịch tiêu đề hộp thoại chọn file (hộp thoại gốc của Windows không đi qua widget Qt)."""
    for name in ("getOpenFileName", "getOpenFileNames", "getSaveFileName", "getExistingDirectory"):
        orig = getattr(QFileDialog, name)
        if getattr(orig, "_i18n_wrapped", False):
            continue

        def make(orig=orig):
            def wrapper(*a, **k):
                a = list(a)
                if len(a) > 1 and isinstance(a[1], str):
                    a[1] = tr(a[1])
                if isinstance(k.get("caption"), str):
                    k["caption"] = tr(k["caption"])
                return orig(*a, **k)
            wrapper._i18n_wrapped = True
            return staticmethod(wrapper)
        setattr(QFileDialog, name, make())


def install(app: QApplication, lang: str = "vi") -> None:
    """Gọi 1 lần trong main(), sau khi tạo QApplication (gọi lại an toàn; tự dựng lại nếu QApplication đổi)."""
    global _WATCHER, _APP
    if _WATCHER is None or _APP is not app:
        _APP = app                                   # giữ tham chiếu để app không bị thu hồi sớm
        _WATCHER = _Watcher(app)
        app.installEventFilter(_WATCHER)
        t = QTimer(_WATCHER); t.setInterval(250); t.timeout.connect(_WATCHER.tick); t.start()
        _patch_file_dialogs()
    set_language(lang)
