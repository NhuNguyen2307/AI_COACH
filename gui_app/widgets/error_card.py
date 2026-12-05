from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from gui_app import constants as C


class ErrorCard(QFrame):
    """Thẻ lỗi khi dừng: tiêu đề pha, đỏ = lỗi, xanh = động tác đúng; phân trang '1/N' nếu nhiều lỗi."""

    def __init__(self, on_continue, on_next_error):
        super().__init__()
        self.setObjectName("ErrorCard")
        self.title, self.err, self.ok = QLabel(), QLabel(), QLabel()
        for l in (self.err, self.ok):
            l.setWordWrap(True)
        self.page = QLabel(); self.ev, self.i = None, 0
        b_prev, b_nx = QPushButton("◀"), QPushButton("▶")
        b_prev.clicked.connect(lambda: self._go(-1)); b_nx.clicked.connect(lambda: self._go(1))
        b_c, b_n = QPushButton("Tiếp tục"), QPushButton("Pha cần xem tiếp ▶")
        b_c.clicked.connect(on_continue); b_n.clicked.connect(on_next_error)
        nav = QHBoxLayout()
        for w in (b_prev, self.page, b_nx): nav.addWidget(w)
        nav.addStretch(); nav.addWidget(b_c); nav.addWidget(b_n)
        lay = QVBoxLayout(self)
        for w in (self.title, self.err, self.ok): lay.addWidget(w)
        lay.addLayout(nav); self.hide()

    def show_event(self, ev, index=0):
        self.ev, self.i = ev, index; self._fill(); self.show()

    def message(self, text: str):
        self.ev = None; self.title.setText(text); self.err.setText(""); self.ok.setText(""); self.page.setText(""); self.show()

    def _go(self, d):
        if self.ev: self.i = (self.i + d) % len(self.ev.items); self._fill()

    def _fill(self):
        it = self.ev.items[self.i]
        kind = it.get("kind", "technique_error")
        if kind == "technique_error":
            sev = "✗ Lỗi kỹ thuật" if it["severity"] == "error" else "⚠ Cảnh báo kỹ thuật"
            advice = "Hướng dẫn: " + it["message_correct"]
        elif kind == "insufficient_data":
            sev = "Thiếu dữ liệu"
            advice = "Kiểm tra mốc pha và xem khớp có bị che hoặc ra ngoài khung hình. Quay lại nếu cần."
        elif kind == "measurement_error":
            sev = "Số đo cần kiểm tra"
            advice = it["message_correct"]
        else:
            sev = "Điểm cần cải thiện"
            advice = it["message_correct"]
        ref = " · tham khảo, không tính vào điểm tổng" if getattr(self.ev, "reference_only", False) else ""
        self.err.setProperty("role", "err" if kind == "technique_error" and it["severity"] == "error" else "warn")
        self.err.style().unpolish(self.err)
        self.err.style().polish(self.err)
        self.title.setText(f"<b>{C.PHASE_VI.get(self.ev.phase, self.ev.phase)}</b> — {sev}{ref}")
        self.err.setText(it["message_error"]); self.ok.setText(advice)
        self.page.setText(f"{self.i + 1}/{len(self.ev.items)}")


