"""Giao diện: bảng màu SÁNG / TỐI + cỡ chữ điều chỉnh được. Sinh QSS tại chỗ (không cần file .qss).

Dùng:  theme.apply(app, theme="light"|"dark", font_pt=12)
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from PyQt5.QtCore import QPointF, Qt
from PyQt5.QtGui import QColor, QFont, QPainter, QPalette, QPen, QPixmap, QPolygonF
from PyQt5.QtWidgets import QApplication

from gui_app import constants as C

# ---- bảng màu ------------------------------------------------------------------------------
_DARK = dict(bg="#1e1f24", surface="#272930", surface2="#32353d", text="#e8e8ea", muted="#9a9ca5",
             border="#454851", accent="#3b82f6", accent_text="#ffffff", hover="#3a3d46",
             warn="#f1c40f", err="#e74c3c", ok="#2ecc71", sel="#2f5fb3")
_LIGHT = dict(bg="#f4f5f7", surface="#ffffff", surface2="#e9ebef", text="#1b1c20", muted="#5c606b",
              border="#b9bdc7", accent="#1d4ed8", accent_text="#ffffff", hover="#dfe3ea",
              warn="#9a6700", err="#c0392b", ok="#1e8449", sel="#bcd0f7")


def colors(theme: str) -> dict:
    return _LIGHT if theme == "light" else _DARK


def make_icons(theme: str) -> dict:
    """Vẽ dấu tích + mũi tên (PNG trong thư mục tạm) để QSS dùng — QSS không tự vẽ được các ký hiệu này.
    Trả về {} nếu không ghi được (giao diện vẫn chạy, chỉ thiếu ký hiệu)."""
    try:
        d = Path(tempfile.gettempdir()) / "aicoach_ui"; d.mkdir(parents=True, exist_ok=True)
        text = QColor(colors(theme)["text"])

        def save(name: str, w: int, h: int, draw) -> str:
            pm = QPixmap(w, h); pm.fill(Qt.transparent)
            p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing); draw(p); p.end()
            f = d / f"{theme}_{name}.png"; pm.save(str(f), "PNG")
            return f.as_posix()

        def check(p):
            pen = QPen(QColor("#ffffff"), 4); pen.setCapStyle(Qt.RoundCap); pen.setJoinStyle(Qt.RoundJoin); p.setPen(pen)
            p.drawPolyline(QPolygonF([QPointF(7, 17), QPointF(13, 23), QPointF(25, 9)]))

        def tri(up: bool):
            def draw(p):
                p.setPen(Qt.NoPen); p.setBrush(text)
                pts = [(2, 11), (14, 11), (8, 4)] if up else [(2, 5), (14, 5), (8, 12)]
                p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in pts]))
            return draw
        return {"check": save("check", 32, 32, check), "up": save("up", 16, 16, tri(True)),
                "down": save("down", 16, 16, tri(False))}
    except Exception:
        return {}


def build_qss(theme: str, font_pt: int, family: str | None = None, icons: dict | None = None) -> str:
    c = colors(theme)
    icons = icons or {}
    ind = max(18, round(font_pt * 1.7))                       # ô tích to theo cỡ chữ
    check_img = f"image: url({icons['check']});" if "check" in icons else ""
    up_img = f"image: url({icons['up']}); width: 12px; height: 12px;" if "up" in icons else ""
    down_img = f"image: url({icons['down']}); width: 12px; height: 12px;" if "down" in icons else ""
    fam = f'font-family: "{family}";' if family else ""
    big, mid = round(font_pt * 1.9), round(font_pt * 1.25)
    return f"""
* {{ font-size: {font_pt}pt; {fam} }}
QWidget {{ background-color: {c['bg']}; color: {c['text']}; }}
QMainWindow, QDialog, QMessageBox {{ background-color: {c['bg']}; }}
QLabel {{ background: transparent; }}
QLabel#Title {{ font-size: {big}pt; font-weight: bold; color: {c['accent']}; }}
QLabel#CardTitle {{ font-size: {mid}pt; font-weight: bold; }}
QLabel[role="warn"] {{ color: {c['warn']}; }}
QLabel[role="err"] {{ color: {c['err']}; }}
QLabel[role="ok"] {{ color: {c['ok']}; }}
QToolTip {{ background-color: {c['surface']}; color: {c['text']}; border: 1px solid {c['border']}; padding: 4px; }}

QPushButton {{ background-color: {c['surface2']}; color: {c['text']}; border: 1px solid {c['border']};
               border-radius: 6px; padding: 6px 14px; min-height: 1.4em; }}
QPushButton:hover {{ background-color: {c['hover']}; border-color: {c['accent']}; }}
QPushButton:pressed {{ background-color: {c['accent']}; color: {c['accent_text']}; }}
QPushButton:checked {{ background-color: {c['accent']}; color: {c['accent_text']}; border-color: {c['accent']}; }}
QPushButton:disabled {{ color: {c['muted']}; background-color: {c['surface']}; border-color: {c['surface2']}; }}

QLineEdit, QPlainTextEdit, QTextEdit, QTextBrowser, QSpinBox, QDoubleSpinBox, QDateTimeEdit, QComboBox {{
    background-color: {c['surface']}; color: {c['text']}; border: 1px solid {c['border']};
    border-radius: 5px; padding: 4px 6px; selection-background-color: {c['sel']}; selection-color: {c['text']}; }}
QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QComboBox:focus, QDateTimeEdit:focus {{ border-color: {c['accent']}; }}
QComboBox QAbstractItemView {{ background-color: {c['surface']}; color: {c['text']};
    selection-background-color: {c['sel']}; selection-color: {c['text']}; border: 1px solid {c['border']}; }}

QGroupBox {{ border: 1px solid {c['border']}; border-radius: 8px; margin-top: 1.4em; padding: 8px; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 6px; font-weight: bold; }}
QCheckBox {{ spacing: 8px; background: transparent; }}
QCheckBox::indicator {{ width: {ind}px; height: {ind}px; border: 2px solid {c['muted']}; border-radius: 4px;
                        background: {c['surface']}; }}
QCheckBox::indicator:hover {{ border-color: {c['accent']}; }}
QCheckBox::indicator:checked {{ background: {c['accent']}; border-color: {c['accent']}; {check_img} }}
QCheckBox::indicator:disabled {{ border-color: {c['border']}; background: {c['surface2']}; }}

QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: center right; width: 26px;
                        border-left: 1px solid {c['border']}; }}
QComboBox::down-arrow {{ {down_img} }}
QSpinBox::up-button, QDoubleSpinBox::up-button, QDateTimeEdit::up-button {{
    subcontrol-origin: border; subcontrol-position: top right; width: 24px; background: {c['surface2']};
    border-left: 1px solid {c['border']}; border-top-right-radius: 5px; }}
QSpinBox::down-button, QDoubleSpinBox::down-button, QDateTimeEdit::down-button {{
    subcontrol-origin: border; subcontrol-position: bottom right; width: 24px; background: {c['surface2']};
    border-left: 1px solid {c['border']}; border-bottom-right-radius: 5px; }}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow, QDateTimeEdit::up-arrow {{ {up_img} }}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow, QDateTimeEdit::down-arrow {{ {down_img} }}

QTabWidget::pane {{ border: 1px solid {c['border']}; border-radius: 6px; }}
QTabBar::tab {{ background: {c['surface2']}; color: {c['text']}; padding: 8px 16px; border: 1px solid {c['border']};
                border-top-left-radius: 6px; border-top-right-radius: 6px; margin-right: 2px; }}
QTabBar::tab:selected {{ background: {c['accent']}; color: {c['accent_text']}; }}
QTabBar::tab:disabled {{ color: {c['muted']}; background: {c['surface']}; }}

QTableWidget, QTreeWidget {{ background-color: {c['surface']}; alternate-background-color: {c['surface2']};
    gridline-color: {c['border']}; border: 1px solid {c['border']}; selection-background-color: {c['sel']};
    selection-color: {c['text']}; }}
QHeaderView::section {{ background-color: {c['surface2']}; color: {c['text']}; padding: 5px;
    border: 1px solid {c['border']}; font-weight: bold; }}

QProgressBar {{ background: {c['surface']}; border: 1px solid {c['border']}; border-radius: 5px; text-align: center;
    color: {c['text']}; }}
QProgressBar::chunk {{ background: {c['accent']}; border-radius: 4px; }}
QSlider::groove:horizontal {{ height: 6px; background: {c['border']}; border-radius: 3px; }}
QSlider::handle:horizontal {{ background: {c['accent']}; width: 16px; margin: -6px 0; border-radius: 8px; }}
QScrollBar:vertical {{ background: {c['bg']}; width: 14px; }}
QScrollBar:horizontal {{ background: {c['bg']}; height: 14px; }}
QScrollBar::handle {{ background: {c['border']}; border-radius: 6px; min-height: 24px; min-width: 24px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QStatusBar {{ background: {c['surface2']}; color: {c['muted']}; }}
QMenu {{ background: {c['surface']}; color: {c['text']}; border: 1px solid {c['border']}; }}
QMenu::item:selected {{ background: {c['sel']}; }}

QFrame#SportCard {{ background-color: {c['surface']}; border: 2px solid {c['border']}; border-radius: 12px; }}
QFrame#SportCard[ready="true"] {{ border-color: {c['accent']}; }}
QFrame#SportCard[ready="true"]:hover {{ background-color: {c['hover']}; }}
QFrame#SportCard[ready="false"] QLabel {{ color: {c['muted']}; }}
QFrame#PhaseCard, QFrame#ErrorCard {{ background-color: {c['surface']}; border: 1px solid {c['border']}; border-radius: 8px; }}
QFrame#PhaseCard[reference="true"] {{ border: 2px dashed {c['muted']}; }}
QWidget#BusyOverlay {{ background-color: rgba(0,0,0,175); }}
QWidget#BusyOverlay QLabel {{ color: #ffffff; }}
QWidget#BusyOverlay QProgressBar {{ color: #ffffff; }}
"""


def build_palette(theme: str) -> QPalette:
    c = colors(theme)
    p = QPalette()
    for role, key in ((QPalette.Window, "bg"), (QPalette.Base, "surface"), (QPalette.AlternateBase, "surface2"),
                      (QPalette.Button, "surface2"), (QPalette.ToolTipBase, "surface"), (QPalette.Highlight, "sel")):
        p.setColor(role, QColor(c[key]))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText, QPalette.ToolTipText, QPalette.HighlightedText):
        p.setColor(role, QColor(c["text"]))
    p.setColor(QPalette.Link, QColor(c["accent"]))
    p.setColor(QPalette.PlaceholderText, QColor(c["muted"]))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        p.setColor(QPalette.Disabled, role, QColor(c["muted"]))
    return p


def apply(app: QApplication, theme: str, font_pt: int, family: str | None = None) -> None:
    """Áp dụng giao diện cho toàn app (đổi tức thì, không cần khởi động lại)."""
    from gui_app import i18n
    C.set_ui_theme(theme)
    i18n.set_theme_hint(theme)
    app.setStyle("Fusion")
    app.setPalette(build_palette(theme))
    f = QFont(app.font()); f.setPointSize(font_pt)
    if family:
        f.setFamily(family)
    app.setFont(f)
    app.setStyleSheet(build_qss(theme, font_pt, family, make_icons(theme)))
    i18n.retranslate_all()      # đổi màu inline cũ (vàng/đỏ/xanh) cho hợp nền sáng/tối
