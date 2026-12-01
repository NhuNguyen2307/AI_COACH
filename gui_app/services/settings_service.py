"""Lưu / đọc tùy chọn giao diện (ngôn ngữ, chế độ sáng-tối, cỡ chữ) bằng QSettings.

Giá trị được lưu theo từng máy/người dùng (Windows: Registry), tự khôi phục ở lần mở sau.
"""
from __future__ import annotations

from PyQt5.QtCore import QSettings

ORG, APP = "KLTN_AI_COACH", "AICoach"
LANGS = ("vi", "en")
THEMES = ("dark", "light")
FONT_MIN, FONT_MAX, FONT_DEFAULT = 9, 22, 12


class SettingsService:
    def __init__(self):
        self._s = QSettings(ORG, APP)

    @property
    def lang(self) -> str:
        v = str(self._s.value("ui/lang", "vi"))
        return v if v in LANGS else "vi"

    @property
    def theme(self) -> str:
        v = str(self._s.value("ui/theme", "dark"))
        return v if v in THEMES else "dark"

    @property
    def font_pt(self) -> int:
        try:
            v = int(self._s.value("ui/font_pt", FONT_DEFAULT))
        except (TypeError, ValueError):
            v = FONT_DEFAULT
        return max(FONT_MIN, min(FONT_MAX, v))

    def save(self, *, lang: str | None = None, theme: str | None = None, font_pt: int | None = None) -> None:
        if lang in LANGS:
            self._s.setValue("ui/lang", lang)
        if theme in THEMES:
            self._s.setValue("ui/theme", theme)
        if font_pt is not None:
            self._s.setValue("ui/font_pt", max(FONT_MIN, min(FONT_MAX, int(font_pt))))
        self._s.sync()
