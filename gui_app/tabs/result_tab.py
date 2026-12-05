"""Tab ③ Kết quả: video overlay dừng tại lỗi + danh sách phát hiện."""
from PyQt5.QtCore import QTimer, pyqtSignal
from PyQt5.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QLabel, QMessageBox,
                             QPushButton, QSpinBox, QVBoxLayout, QWidget)

from gui_app import constants as C
from gui_app.services.config_service import ConfigService
from gui_app.services.event_builder import build_events
from gui_app.services.overlay_renderer import OverlayRenderer
from gui_app.services.phase_roles import load_weights, reference_phases, summary_html
from gui_app.widgets.busy_overlay import BusyOverlay
from gui_app.widgets.error_card import ErrorCard
from gui_app.widgets.findings_panel import FindingsPanel
from gui_app.widgets.phase_score_cards import PhaseScoreCards
from gui_app.widgets.video_player import VideoPlayer
from gui_app.workers.export_video_worker import ExportVideoWorker


class ResultTab(QWidget):
    back, next_report = pyqtSignal(), pyqtSignal()
    busy_changed = pyqtSignal(bool)

    def __init__(self, app, ctx):
        super().__init__()
        self.app, self.ctx, self.renderer, self._w = app, ctx, None, None
        self.summary = QLabel(); self.summary.setWordWrap(True)
        self.cards = PhaseScoreCards()
        self.player, self.panel = VideoPlayer(), FindingsPanel()
        self.card = ErrorCard(self._continue, self._next_error)
        self.review_events = {}
        self.review_windows = {}
        self._resume_timer = QTimer(self)
        self._resume_timer.setSingleShot(True)
        self._resume_timer.timeout.connect(self._continue)
        self.auto = QCheckBox("Tự động dừng tại lỗi"); self.auto.setChecked(True)
        self.warn = QCheckBox("Dừng cả cảnh báo ⚠")
        self.resume = QSpinBox(); self.resume.setRange(0, 30); self.resume.setSpecialValueText("chờ bấm"); self.resume.setSuffix(" giây")
        self.speed = QComboBox(); self.speed.addItems(["0.25x", "0.5x", "1x", "2x"]); self.speed.setCurrentText("1x")
        self.b_save = QPushButton("Lưu video…"); self.b_save.clicked.connect(self.save_video)
        b_back = QPushButton("← Sửa pha"); b_back.clicked.connect(self.back.emit)
        b_next = QPushButton("Sang báo cáo →"); b_next.clicked.connect(self.next_report.emit)
        ctrl = QHBoxLayout()
        for w in (self.auto, self.warn, QLabel("Tự tiếp tục sau:"), self.resume, QLabel("Tốc độ:"), self.speed):
            ctrl.addWidget(w)
        ctrl.addStretch()
        left = QVBoxLayout(); left.addWidget(self.player, 1); left.addWidget(self.card); left.addLayout(ctrl)
        foot = QHBoxLayout(); foot.addWidget(self.b_save); foot.addStretch(); foot.addWidget(b_back); foot.addWidget(b_next)
        body = QHBoxLayout(); body.addLayout(left, 3); body.addWidget(self.panel, 2)
        root = QVBoxLayout(self)
        for w in (self.summary, self.cards): root.addWidget(w)
        root.addLayout(body, 1); root.addLayout(foot)
        self.busy = BusyOverlay(self)
        self.auto.toggled.connect(lambda v: setattr(self.player, "auto_pause", v))
        self.warn.toggled.connect(self._rebuild_pauses)
        self.speed.currentTextChanged.connect(lambda t: self.player.set_speed(float(t[:-1])))
        self.player.paused_at_event.connect(self._show_card)
        self.player.frame_changed.connect(self._sync_card)
        self.panel.finding_selected.connect(self._select_finding)

    def resizeEvent(self, e):
        super().resizeEvent(e); self.busy.resize(self.size())

    # ---- hiển thị ----
    def show_result(self):
        c, r = self.ctx, self.ctx.result
        weights = load_weights(c.yaml_path)                 # None nếu không đọc được -> dùng mặc định
        self.weights, ref = weights, reference_phases(weights)
        nan = r.overall_score != r.overall_score
        flags = [k for k, v in r.quality_flags.items() if v]
        txt = summary_html(r, ref)        # mẫu số chỉ đếm pha TÍNH ĐIỂM; pha tham khảo ghi riêng bên dưới
        if nan: txt += "<br><span style='color:#f1c40f'>⚠ Không đủ dữ liệu cho điểm tổng (cần ≥ 2 pha được chấm)</span>"
        if flags: txt += f"<br>⚠ cờ chất lượng: {', '.join(flags)}"
        self.summary.setText(txt)
        self.cards.set_result(r, weights)
        windows = self._windows()
        self._resume_timer.stop()
        self.review_windows = windows
        review, _ = build_events(r, windows, reference=ref, for_review=True)
        self.review_events = {event.phase: event for event in review}
        self.renderer = OverlayRenderer(c.frames, r, windows, c.fps, c.total_frames,
                                        source=c.phase_set.marked_by if c.phase_set else "auto_reviewed")
        self.player.frame_hook = self.renderer.render
        self.player.load(str(c.input_video))
        self.player.pauses, self.player.auto_pause = c.pauses, self.auto.isChecked()
        self.panel.set_result(r, review, weights)
        if review:
            self._select_finding(review[0].phase, 0)
        else:
            self.card.message("Không có chỉ số cần xem lại trong các pha đã chấm.")

    def _windows(self):
        return {n: (w.start_frame, w.end_frame) for n, w in self.ctx.phase_set.reps[0].present()}

    def _rebuild_pauses(self, *_):
        if not self.ctx.result: return
        ref = reference_phases(getattr(self, "weights", None))
        self.ctx.pauses, self.ctx.quality = build_events(self.ctx.result, self._windows(), self.warn.isChecked(), ref)
        self.player.pauses = self.ctx.pauses

    # ---- dừng / tiếp tục ----
    def _show_card(self, ev):
        self._resume_timer.stop()
        review = self.review_events[ev.phase]
        row = ev.items[0]["row_index"]
        index = next(i for i, item in enumerate(review.items) if item["row_index"] == row)
        self.card.show_event(review, index)
        if self.resume.value() > 0:
            self._resume_timer.start(self.resume.value() * 1000)

    def _continue(self):
        self._resume_timer.stop()
        self.player.continue_play()

    def _sync_card(self, frame):
        self._resume_timer.stop()
        for phase, (start, end) in self.review_windows.items():
            if start <= frame <= end and phase in self.review_events:
                event = self.review_events[phase]
                if self.card.ev is not event:
                    self.card.show_event(event)
                return
        if self.card.ev is not None:
            self.card.message("Chọn một chỉ số trong bảng để xem lại tại pha tương ứng.")

    def _select_finding(self, phase, index):
        event = self.review_events[phase]
        self._resume_timer.stop()
        self.player.stop()
        self.player.seek(event.frame)
        self.card.show_event(event, index)

    def _next_error(self):
        events = list(self.review_events.values())
        if events:
            nxt = next((e for e in events if e.frame > self.player.idx), events[0])
            self._select_finding(nxt.phase, 0)

    # ---- lưu video ----
    def save_video(self):
        p, _ = QFileDialog.getSaveFileName(self, "Lưu video", str(self.ctx.session_dir / "overlay.mp4"), "MP4 (*.mp4)")  # D13
        if not p: return
        self._w = ExportVideoWorker(self.ctx, self.renderer, p)
        self.busy.cancel_cb = self._w.cancel
        self.busy.show_busy("Đang ghi video…"); self.busy_changed.emit(True)           # D14
        self._w.progress.connect(self.busy.update_progress)
        self._w.finished_ok.connect(self._saved); self._w.failed.connect(self._save_failed); self._w.start()

    def _saved(self, out):
        self.busy.done(); self.busy_changed.emit(False)
        if out is None: return
        self.ctx.overlay_path = out
        if self.ctx.db_session_id: self.app.db.update_paths(self.ctx.db_session_id, output_video_path=out)
        QMessageBox.information(self, "Đã lưu", f"Đã lưu video:\n{out}")

    def _save_failed(self, msg, tb):
        self.busy.done(); self.busy_changed.emit(False)
        m = QMessageBox(self); m.setIcon(QMessageBox.Critical); m.setText(f"Không ghi được video: {msg}"); m.setDetailedText(tb); m.exec_()


