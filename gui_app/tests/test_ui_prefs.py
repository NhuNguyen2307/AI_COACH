"""Kiểm thử: không trùng thẻ môn, đổi ngôn ngữ, sáng/tối, cỡ chữ."""
import json
import shutil

import pytest
from PyQt5.QtWidgets import QApplication, QLabel, QMessageBox, QPushButton

from gui_app import constants as C
from gui_app import i18n, theme

_APP = QApplication.instance() or QApplication([])   # giữ QApplication sống cả phiên (tạo/hủy lặp lại dễ gây crash trên Windows)

YAML = "sport: sprint_start\nphases: [static, sprint_start]\ncyclic: {static: false, sprint_start: false}\n"


@pytest.fixture()
def win(tmp_path, monkeypatch):
    cfg = tmp_path / "config" / "sport_configs"; cfg.mkdir(parents=True)
    (cfg / "sprint_start.yaml").write_text(YAML, encoding="utf-8")
    (cfg / "sprint_start (1).yaml").write_text(YAML, encoding="utf-8")     # bản sao gây trùng thẻ
    md = tmp_path / "models" / "phase_segmenter"; md.mkdir(parents=True)
    (md / "registry.json").write_text(json.dumps({"current": "v1", "versions": {"v1": {}}}))
    for k, v in dict(ROOT=tmp_path, APP_DATA=tmp_path / "ad", SESSIONS_DIR=tmp_path / "ad" / "s",
                     DB_PATH=tmp_path / "ad" / "t.db", SYSTEM_CONFIG=tmp_path / "config" / "system_config.yaml",
                     SPORT_CONFIG_DIR=cfg, PHASE_MODEL_DIR=md).items():
        monkeypatch.setattr(C, k, v)
    app = _APP
    i18n.install(app, "vi")
    from gui_app.app_context import AppContext
    from gui_app.main import MainWindow
    w = MainWindow(AppContext()); w.show(); theme.apply(app, "dark", 12)
    yield w
    i18n.set_language("vi"); theme.apply(app, "dark", 12)
    w.hide(); w.deleteLater()
    from PyQt5.QtCore import QCoreApplication, QEvent
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete); app.processEvents()


def pump(n=3):
    import time
    for _ in range(n):
        QApplication.instance().processEvents(); time.sleep(0.3)


def texts(w):
    return {b.text() for b in w.findChildren(QPushButton)} | {l.text() for l in w.findChildren(QLabel)}


def test_single_running_card(win):
    infos = win.ctx.registry.scan()
    assert [i.display for i in infos].count("Chạy bộ") == 1
    assert len(infos) == 3                                    # Chạy bộ + 2 môn "sắp có"
    assert win.home.grid.count() == 3


def test_language_toggle(win):
    assert win.b_home.text() == "Trang chủ" and win.b_vi.isChecked()
    win.b_en.click(); pump()
    assert win.b_home.text() == "Home" and win.b_hist.text() == "History" and win.b_en.isChecked()
    t = texts(win.home)
    assert "Choose a training sport" in t and "＋ Add training sport" in t and "Exit" in t
    assert "Running" in t and "● Ready" in t and "Badminton" in t
    assert win.crumb.text() == "Home"
    win._open_sport("sprint_start"); pump()
    assert win.crumb.text() == "Home › Running"
    assert win.sport.tabText(0) == "Guide"
    assert win.sport.tabText(1).replace("&&", "&") == "① Video & Settings"
    win.b_vi.click(); pump()
    assert win.b_home.text() == "Trang chủ" and win.sport.tabText(1).replace("&&", "&") == "① Video & Cấu hình"
    assert win.crumb.text() == "Trang chủ › Chạy bộ"


def _msgbox(parent):
    box = QMessageBox(parent)
    box.setText("Thoát ứng dụng?"); box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
    return box


def test_dialog_buttons_follow_language(win):
    """Dịch hộp thoại KHÔNG cần show() cửa sổ gốc (tránh crash native trên Windows khi test)."""
    box = _msgbox(win); i18n.refresh(box)
    assert {b.text().replace("&", "") for b in box.buttons()} == {"Có", "Không"}      # không còn Yes/No
    win.b_en.click(); pump(2)
    box2 = _msgbox(win); i18n.refresh(box2)
    assert {b.text().replace("&", "") for b in box2.buttons()} == {"Yes", "No"}
    assert box2.findChild(QLabel, "qt_msgbox_label").text() == "Exit the application?"
    box.deleteLater(); box2.deleteLater()


def test_theme_toggle(win):
    app = QApplication.instance()
    assert win.b_theme.text() == "Chế độ sáng" and "#1e1f24" in app.styleSheet()
    dark_green = C.score_color(95)
    win.b_theme.click(); pump(1)
    assert win.theme_name == "light" and "#f4f5f7" in app.styleSheet()
    assert win.b_theme.text() == "Chế độ tối" and C.score_color(95) != dark_green
    win.b_theme.click(); pump(1)
    assert win.theme_name == "dark" and C.score_color(95) == dark_green


def test_font_size(win):
    app = QApplication.instance()
    assert win.font_pt == 12 and "font-size: 12pt" in app.styleSheet()
    win.b_finc.click(); win.b_finc.click()
    assert win.font_pt == 14 and app.font().pointSize() == 14 and "font-size: 14pt" in app.styleSheet()
    assert win.b_freset.text() == "14 pt"
    for _ in range(30): win.b_finc.click() if win.b_finc.isEnabled() else None
    assert win.font_pt == 22 and not win.b_finc.isEnabled()
    win.b_freset.click(); assert win.font_pt == 12
    for _ in range(30): win.b_fdec.click() if win.b_fdec.isEnabled() else None
    assert win.font_pt == 9
