"""Điểm vào: python -m gui_app   (hoặc python -m gui_app.main)"""
import sys

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QFontDatabase, QKeySequence
from PyQt5.QtWidgets import (QApplication, QButtonGroup, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
                             QPushButton, QShortcut, QStackedWidget, QVBoxLayout, QWidget)

from gui_app import constants as C
from gui_app import i18n, theme
from gui_app.app_context import AppContext
from gui_app.pages.add_sport_page import AddSportPage
from gui_app.pages.history_page import HistoryPage
from gui_app.pages.home_page import HomePage
from gui_app.pages.sport_page import SportPage
from gui_app.services.settings_service import FONT_DEFAULT, FONT_MAX, FONT_MIN, SettingsService
from gui_app.session import Step


class MainWindow(QMainWindow):
    def __init__(self, ctx: AppContext, settings: SettingsService | None = None):
        super().__init__()
        self.ctx = ctx
        self.settings = settings            # None (vd: trong test) -> không ghi tùy chọn ra máy
        self.font_family = None
        self.font_pt = settings.font_pt if settings else FONT_DEFAULT
        self.theme_name = settings.theme if settings else "dark"
        self.setWindowTitle(C.APP_NAME); self.setMinimumSize(1100, 680)
        self.home, self.sport = HomePage(ctx), SportPage(ctx)
        self.add_sport, self.history = AddSportPage(ctx), HistoryPage(ctx)
        self.stack = QStackedWidget()
        for w in (self.home, self.sport, self.add_sport, self.history): self.stack.addWidget(w)

        # ---- thanh trên: đường dẫn | cỡ chữ | ngôn ngữ | sáng-tối | Trang chủ / Lịch sử ----
        self.crumb = QLabel("Trang chủ")
        self.b_fdec, self.b_finc, self.b_freset = QPushButton("A−"), QPushButton("A+"), QPushButton()
        for b, tip in ((self.b_fdec, "Giảm cỡ chữ (Ctrl+-)"), (self.b_finc, "Tăng cỡ chữ (Ctrl+=)"),
                       (self.b_freset, "Đặt lại cỡ chữ (Ctrl+0)")):
            b.setToolTip(tip); b.setAutoDefault(False)
        self.b_fdec.clicked.connect(lambda: self.set_font(self.font_pt - 1))
        self.b_finc.clicked.connect(lambda: self.set_font(self.font_pt + 1))
        self.b_freset.clicked.connect(lambda: self.set_font(FONT_DEFAULT))
        self.b_vi, self.b_en = QPushButton("VI"), QPushButton("EN")
        grp = QButtonGroup(self); grp.setExclusive(True)
        for b, code in ((self.b_vi, "vi"), (self.b_en, "en")):
            b.setCheckable(True); b.setMinimumWidth(56); grp.addButton(b)
            b.setToolTip("Chọn ngôn ngữ giao diện" if code == "vi" else "Choose interface language")
            b.clicked.connect(lambda _=False, c=code: self.set_language(c))
        self.b_theme = QPushButton(); self.b_theme.clicked.connect(self.toggle_theme)
        self.b_home, self.b_hist = QPushButton("Trang chủ"), QPushButton("Lịch sử")
        self.b_home.clicked.connect(self._go_home); self.b_hist.clicked.connect(self._open_history)

        bar = QHBoxLayout(); bar.addWidget(self.crumb, 1)
        for w in (self.b_fdec, self.b_freset, self.b_finc): bar.addWidget(w)
        bar.addSpacing(10); bar.addWidget(self.b_vi); bar.addWidget(self.b_en)
        bar.addSpacing(10); bar.addWidget(self.b_theme)
        bar.addSpacing(10); bar.addWidget(self.b_home); bar.addWidget(self.b_hist)
        box = QWidget(); lay = QVBoxLayout(box); lay.addLayout(bar); lay.addWidget(self.stack, 1)
        self.setCentralWidget(box)

        self.home.sport_selected.connect(self._open_sport)
        self.home.add_sport_requested.connect(lambda: self._show(self.add_sport, "Trang chủ › Thêm môn"))
        self.home.history_requested.connect(self._open_history)
        self.home.quit_requested.connect(self.close)
        self.sport.home_requested.connect(self._go_home)
        self.sport.busy_changed.connect(self._busy)
        self.add_sport.finished.connect(self._go_home)
        self._status_busy = False
        self._refresh_status()
        for key, fn in (("Ctrl+=", lambda: self.set_font(self.font_pt + 1)), ("Ctrl++", lambda: self.set_font(self.font_pt + 1)),
                        ("Ctrl+-", lambda: self.set_font(self.font_pt - 1)), ("Ctrl+0", lambda: self.set_font(FONT_DEFAULT))):
            QShortcut(QKeySequence(key), self, activated=fn)
        self._lang_cb = lambda _l: self._on_language_changed()
        i18n.add_listener(self._lang_cb)
        self.destroyed.connect(lambda *_: i18n.remove_listener(self._lang_cb))
        self._sync_controls()

    # ---- điều khiển giao diện ----
    def _sync_controls(self):
        lang = i18n.language()
        self.b_vi.setChecked(lang == "vi"); self.b_en.setChecked(lang == "en")
        # nút nêu rõ hành động sẽ xảy ra khi bấm
        if self.theme_name == "dark":
            self.b_theme.setText("Chế độ sáng"); self.b_theme.setToolTip("Chuyển sang giao diện sáng")
        else:
            self.b_theme.setText("Chế độ tối"); self.b_theme.setToolTip("Chuyển sang giao diện tối")
        self.b_freset.setText(f"{self.font_pt} pt")
        self.b_fdec.setEnabled(self.font_pt > FONT_MIN); self.b_finc.setEnabled(self.font_pt < FONT_MAX)

    def set_font(self, pt: int):
        self.font_pt = max(FONT_MIN, min(FONT_MAX, int(pt)))
        theme.apply(QApplication.instance(), self.theme_name, self.font_pt, self.font_family)
        if self.settings: self.settings.save(font_pt=self.font_pt)
        self._sync_controls()

    def toggle_theme(self):
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        theme.apply(QApplication.instance(), self.theme_name, self.font_pt, self.font_family)
        if self.settings: self.settings.save(theme=self.theme_name)
        self._sync_controls()
        self.home.refresh()                      # vẽ lại các phần có màu theo điểm

    def set_language(self, code: str):
        if code == i18n.language():
            self._sync_controls(); return
        i18n.set_language(code)
        if self.settings: self.settings.save(lang=code)

    def _on_language_changed(self):
        self._sync_controls(); self._refresh_status()
        sp = self.sport
        if sp.ctx.result is not None and sp.isTabEnabled(Step.REPORT):
            sp.rp.refresh()                      # dựng lại báo cáo theo ngôn ngữ mới

    def _refresh_status(self):
        self.statusBar().showMessage(i18n.tr("Đang xử lý…") if self._status_busy else i18n.tr(self.ctx.pipeline.describe()))

    # ---- điều hướng ----
    def _show(self, w, crumb):
        self.stack.setCurrentWidget(w); self.crumb.setText(crumb); i18n.refresh(self.crumb)

    def _busy(self, b: bool):                       # khóa điều hướng khi worker chạy
        self.b_home.setEnabled(not b); self.b_hist.setEnabled(not b)
        self._status_busy = b; self._refresh_status()

    def _go_home(self):
        if self.stack.currentWidget() is self.sport and self.sport.busy(): return
        self.home.refresh(); self._show(self.home, "Trang chủ")

    def _open_history(self):
        if self.sport.busy(): return
        self.history.refresh(); self._show(self.history, "Trang chủ › Lịch sử")

    def _open_sport(self, sport: str):
        self.sport.start(sport)
        name = {v: k for k, v in C.SPORT_ALIAS.items()}.get(sport, sport)
        self._show(self.sport, f"Trang chủ › {name}")

    def closeEvent(self, e):                         # D01
        if QMessageBox.question(self, "Thoát", "Thoát ứng dụng?") != QMessageBox.Yes:
            e.ignore(); return
        if self.sport.busy():
            if QMessageBox.question(self, "Đang xử lý", "Tác vụ đang chạy. Hủy và thoát?") != QMessageBox.Yes:
                e.ignore(); return
            self.sport.cancel_all()
        e.accept()


def _install_excepthook():
    """Lỗi trong slot PyQt5 sẽ làm app abort nếu không có excepthook -> hiện hộp thoại D21 (chi tiết lỗi)."""
    import traceback

    def hook(et, ev, tb):
        text = "".join(traceback.format_exception(et, ev, tb))
        print(text, file=sys.stderr)
        box = QMessageBox(); box.setIcon(QMessageBox.Critical); box.setWindowTitle("Lỗi không mong muốn")
        box.setText(f"{et.__name__}: {ev}"); box.setDetailedText(text); box.exec_()
    sys.excepthook = hook


def main():
    _install_excepthook()
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app = QApplication(sys.argv)
    app.setApplicationName(C.APP_NAME)
    settings = SettingsService()
    family = None
    if C.FONT_PATH.exists():
        fid = QFontDatabase.addApplicationFont(str(C.FONT_PATH))
        fam = QFontDatabase.applicationFamilies(fid)
        if fam: family = fam[0]
    i18n.install(app, settings.lang)                       # ngôn ngữ đã lưu
    win = MainWindow(AppContext(), settings)
    win.font_family = family
    theme.apply(app, settings.theme, settings.font_pt, family)   # sáng/tối + cỡ chữ đã lưu
    win._sync_controls(); win._refresh_status()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
