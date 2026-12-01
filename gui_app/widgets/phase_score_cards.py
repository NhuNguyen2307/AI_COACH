from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from gui_app import constants as C
from gui_app.services.phase_roles import partial_ratio, reference_phases


class PhaseScoreCards(QWidget):
    """Thẻ theo từng pha: tên, điểm (màu theo ngưỡng), trọng số.
    Pha THAM KHẢO (trọng số 0, vd Chạy lao): vẫn hiện điểm/lý do bỏ qua, viền nét đứt, ghi rõ không tính vào tổng."""

    def __init__(self):
        super().__init__()
        self.lay = QHBoxLayout(self); self.lay.setContentsMargins(0, 0, 0, 0)

    def set_result(self, result, weights: dict | None):
        ref = reference_phases(weights or None)
        while self.lay.count():
            w = self.lay.takeAt(0).widget()
            if w: w.deleteLater()
        for ph in result.sub_phase_order:
            sp = result.sub_phase_results.get(ph)
            is_ref = ph in ref
            f = QFrame(); f.setObjectName("PhaseCard"); v = QVBoxLayout(f)
            f.setProperty("reference", "true" if is_ref else "false")
            v.addWidget(QLabel(f"<b>{C.PHASE_VI.get(ph, ph)}</b>"))
            if sp and sp.has_score():
                sc = sp.result.feedback.overall_score
                v.addWidget(QLabel(f"<span style='font-size:22px;color:{C.score_color(sc)}'>{sc:.0f}</span>"))
                w = (weights or {}).get(ph)
                note = ("chỉ tham khảo — không tính vào điểm tổng" if is_ref
                        else (f"trọng số {w:.2f}" if w is not None else ""))
                n = QLabel(note); n.setWordWrap(True); v.addWidget(n)
                part = partial_ratio(sp)
                if part:        # điểm vẫn hiện, nhưng nói rõ độ đầy đủ của dữ liệu đo
                    p = QLabel(f"điểm dựa trên {part} chỉ số đo được")
                    p.setWordWrap(True); v.addWidget(p)
            else:
                v.addWidget(QLabel("<span style='font-size:18px;color:#888'>Bỏ qua</span>"))
                r = QLabel(sp.skip_reason if sp else ""); r.setWordWrap(True); v.addWidget(r)
                if is_ref:
                    n = QLabel("pha tham khảo — không ảnh hưởng điểm tổng"); n.setWordWrap(True); v.addWidget(n)
            self.lay.addWidget(f)
