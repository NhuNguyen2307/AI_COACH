"""Hướng dẫn quay, duyệt pha và xác nhận trước khi tạo lượt chấm Chạy bộ."""
from pathlib import Path

from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QLabel, QMessageBox,
    QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from gui_app import constants as C
from gui_app.resources.running_guide import SECTIONS
from gui_app.widgets.video_player import VideoPlayer


# Hình trong tài liệu quay/cắt, đặt ngay sau đoạn văn mô tả thao tác.
GUIDE_IMAGES = {
    (0, 0): ("camera_position.png", "Vị trí đặt máy so với hướng chạy"),
    (0, 1): ("framing.png", "Bố cục toàn thân và hai lỗi đặt máy quá gần, quá xa"),
    (1, 0): ("clip_trim.png", "Điểm cắt đầu và cuối của một lần thực hiện"),
    (2, 2): ("start_phases.png", "Vào chỗ, Sẵn sàng, Bộc phát, Chạy lao"),
}
IMAGE_DIR = Path(__file__).resolve().parents[1] / "resources/guide"


class RunningGuide(QWidget):
    proceed = pyqtSignal()

    def __init__(self):
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 14, 20, 14)
        header = QHBoxLayout()
        title = QLabel("Hướng dẫn xuất phát thấp")
        title.setObjectName("Title")
        header.addWidget(title, 1)
        sample = QPushButton("▶  Xem video mẫu HLV02")
        sample.clicked.connect(self.show_sample)
        header.addWidget(sample)
        root.addLayout(header)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        sections = QVBoxLayout(content)
        sections.setContentsMargins(8, 8, 20, 16)
        sections.setSpacing(10)
        for index, (heading, *paragraphs) in enumerate(SECTIONS):
            if index:
                line = QFrame()
                line.setFrameShape(QFrame.HLine)
                sections.addWidget(line)
            label = QLabel(heading[0])
            label.setObjectName("CardTitle")
            sections.addWidget(label)
            for paragraph_index, (vi, _) in enumerate(paragraphs):
                label = QLabel(vi)
                label.setWordWrap(True)
                sections.addWidget(label)
                figure = GUIDE_IMAGES.get((index, paragraph_index))
                if figure:
                    filename, description = figure
                    pixmap = QPixmap(str(IMAGE_DIR / filename))
                    diagram = QLabel()
                    diagram.setAccessibleName(description)
                    diagram.setAlignment(Qt.AlignCenter)
                    diagram.setPixmap(pixmap.scaledToWidth(min(pixmap.width(), 880), Qt.SmoothTransformation))
                    sections.addWidget(diagram)
        self.scroll.setWidget(content)
        root.addWidget(self.scroll, 1)

        self.hint = QLabel("Cuộn đến cuối hướng dẫn để mở ô xác nhận.")
        root.addWidget(self.hint)
        footer = QHBoxLayout()
        self.consent = QCheckBox("Tôi đã đọc hết hướng dẫn và đồng ý với điều khoản sử dụng.")
        self.consent.setEnabled(False)
        self.next = QPushButton("Tiếp tục đến ① Video && Cấu hình")
        self.next.setEnabled(False)
        footer.addWidget(self.consent, 1)
        footer.addWidget(self.next)
        root.addLayout(footer)
        self.accepted = False
        self.consent.toggled.connect(self.next.setEnabled)
        self.next.clicked.connect(self._continue)
        bar = self.scroll.verticalScrollBar()
        bar.valueChanged.connect(self._check_end)
        bar.rangeChanged.connect(self._check_end)

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self._check_end)

    def _check_end(self, *_):
        bar = self.scroll.verticalScrollBar()
        if self.isVisible() and not self.accepted and bar.value() == bar.maximum():
            self.consent.setEnabled(True)
            self.hint.setText("Hãy xác nhận bên dưới để chuyển sang bước chọn video.")

    def _continue(self):
        if self.consent.isChecked():
            self.accepted = True
            self.hint.setText("Bạn đã xác nhận hướng dẫn cho lượt chấm này.")
            self.consent.setEnabled(False)
            self.proceed.emit()

    def show_sample(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Video mẫu HLV02")
        dialog.resize(900, 600)
        layout = QVBoxLayout(dialog)
        player = VideoPlayer()
        layout.addWidget(player, 1)
        close = QDialogButtonBox(QDialogButtonBox.Close)
        close.rejected.connect(dialog.reject)
        layout.addWidget(close)
        try:
            player.load(str(C.ROOT / "data/raw_videos/COACH/coach_HLV02_running_v001.mp4"))
            if player.view.pixmap() is None:
                QMessageBox.warning(self, "Video mẫu HLV02", "Không mở được video mẫu. Hãy kiểm tra tệp coach_HLV02_running_v001.mp4.")
                return
            player.play()
            dialog.exec_()
        finally:
            player.release()
            dialog.deleteLater()
