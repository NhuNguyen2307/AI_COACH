import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# Mặc định test GUI luôn dùng code lõi GIẢ (fakes.py): nhanh, không cần GPU/trọng số/video thật.
# Trước đây: hễ có thư mục core/ là dùng code thật -> bước "Trích xuất pha" chạy RTMPose/YOLO thật trên video giả
# và bị timeout. Muốn thử với code lõi thật:  set GUI_TEST_REAL_CORE=1   (PowerShell: $env:GUI_TEST_REAL_CORE="1")
if os.environ.get("GUI_TEST_REAL_CORE") == "1":
    try:
        import core.phase_schema  # noqa: F401
    except Exception:
        from gui_app.tests import fakes
        fakes.install()
else:
    from gui_app.tests import fakes
    fakes.install()


import sys as _sys, traceback as _tb
ERRORS = []

def _hook(et, ev, tb):                 # PyQt5 abort nếu slot ném lỗi mà không có excepthook
    ERRORS.append("".join(_tb.format_exception(et, ev, tb)))
    print(ERRORS[-1])

_sys.excepthook = _hook


