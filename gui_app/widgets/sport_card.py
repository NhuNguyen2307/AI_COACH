"""Thẻ môn trên trang chủ. Màu/độ mờ do theme.py quản lý qua thuộc tính `ready` (hợp cả nền sáng/tối)."""
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import QFrame, QLabel, QSizePolicy, QVBoxLayout


class SportCard(QFrame):
    clicked = pyqtSignal(object)

    def __init__(self, info):
        super().__init__()
        self.info = info
        self.setMinimumSize(210, 150)            # co giãn theo cỡ chữ (trước đây cố định 200x150 nên dễ bị cắt chữ)
        self.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Minimum)
        self.setCursor(Qt.PointingHandCursor if info.ready else Qt.ArrowCursor)
        self.setObjectName("SportCard")
        self.setProperty("ready", "true" if info.ready else "false")
        lay = QVBoxLayout(self)
        t = QLabel(info.display); t.setAlignment(Qt.AlignCenter); t.setObjectName("CardTitle"); t.setWordWrap(True)
        b = QLabel(("● " if info.ready else "") + info.badge); b.setAlignment(Qt.AlignCenter); b.setWordWrap(True)
        lay.addStretch(); lay.addWidget(t); lay.addWidget(b); lay.addStretch()

    def mousePressEvent(self, e):
        self.clicked.emit(self.info)
