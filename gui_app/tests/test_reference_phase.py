"""Pha THAM KHẢO (trọng số 0 — vd Chạy lao): vẫn hiện điểm + lỗi, nhưng không tính vào điểm tổng, không làm mẫu số '3/4'."""
from types import SimpleNamespace as NS

import pytest
from PyQt5.QtWidgets import QApplication, QFrame, QLabel

from gui_app.services.event_builder import build_events
from gui_app.services.phase_roles import breakdown, reference_phases, summary_html
from gui_app.widgets.findings_panel import FindingsPanel
from gui_app.widgets.phase_score_cards import PhaseScoreCards

_APP = QApplication.instance() or QApplication([])   # giữ QApplication sống cả phiên test

ORDER = ["vao_cho", "static", "sprint_start", "drive_phase"]
W = {"vao_cho": 0.3, "static": 0.4, "sprint_start": 0.3, "drive_phase": 0.0}


def item(sym="✗", et="technique_error", level="SECONDARY"):
    return NS(status_symbol=sym, error_type=et, level=level, display_name="Xu hướng bước", message="Bước chưa tăng.",
              student_value=-0.5, reference_center=0.0, unit="")


def phase(score, items=()):
    return NS(has_score=lambda: True, skip_reason="",
              result=NS(feedback=NS(overall_score=score, items=list(items))))


def skipped(reason):
    return NS(has_score=lambda: False, skip_reason=reason, result=None)


def result(drive):
    return NS(sub_phase_order=ORDER, overall_score=80.0, score_confidence="high", phase_source="manual",
              quality_flags={}, n_phases_scored=3,
              sub_phase_results={"vao_cho": phase(80), "static": phase(80), "sprint_start": phase(80),
                                 "drive_phase": drive})


@pytest.fixture(scope="module")
def app():
    return _APP


def test_reference_from_weights():
    assert reference_phases(W) == {"drive_phase"}
    assert reference_phases({"a": 0.5, "b": 0.0}) == {"b"}          # không gắn cứng tên pha
    assert reference_phases(None) == {"drive_phase"}                # không đọc được YAML -> mặc định


def test_summary_counts_only_scored_phases():
    r = result(phase(95))
    b = breakdown(r, reference_phases(W))
    assert (b.counted_scored, b.counted_total) == (3, 3)            # trước đây hiện "3/4 pha"
    html = summary_html(r, reference_phases(W))
    assert "3/3 pha tính điểm" in html and "Chạy lao 95" in html and "không tính vào điểm tổng" in html
    assert "3/4" not in html


def test_skipped_reference_phase_is_explained():
    r = result(skipped("Không đủ bước để chấm trend (1 bước)"))
    html = summary_html(r, reference_phases(W))
    assert "Chạy lao: không chấm được (Không đủ bước" in html and "3/3 pha tính điểm" in html


def test_drive_errors_still_shown_but_flagged(app):
    r = result(phase(40, [item()]))
    ev, _ = build_events(r, {"drive_phase": (60, 100)}, include_warn=True, reference=reference_phases(W))
    drive = [e for e in ev if e.phase == "drive_phase"]
    assert len(drive) == 1 and drive[0].reference_only and drive[0].severity == "error"   # lỗi VẪN hiển thị

    fp = FindingsPanel(); fp.set_result(r, ev, W)
    tops = [fp.tree.topLevelItem(i) for i in range(fp.tree.topLevelItemCount())]
    d = next(t for t in tops if "Chạy lao" in t.text(1))
    assert "40" in d.text(1) and "không tính vào tổng" in d.text(1) and d.childCount() == 1


def test_cards_mark_reference(app):
    cards = PhaseScoreCards(); cards.set_result(result(phase(95)), W)
    fr = {f.findChildren(QLabel)[0].text(): f for f in cards.findChildren(QFrame, "PhaseCard")}
    drive = next(f for k, f in fr.items() if "Chạy lao" in k)
    assert drive.property("reference") == "true"
    texts = [l.text() for l in drive.findChildren(QLabel)]
    assert any("95" in t for t in texts) and any("không tính vào điểm tổng" in t for t in texts)
    cards.set_result(result(skipped("thiếu dữ liệu")), W)
    from PyQt5.QtCore import QCoreApplication, QEvent
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)      # thẻ cũ bị deleteLater()
    drive = next(f for f in cards.findChildren(QFrame, "PhaseCard") if "Chạy lao" in f.findChildren(QLabel)[0].text())
    assert any("không ảnh hưởng điểm tổng" in l.text() for l in drive.findChildren(QLabel))


def test_partial_reference_score_is_shown_with_note(app):
    from gui_app.services.phase_roles import partial_ratio
    rep = NS(is_partial=True, notes=["Tham khảo: điểm chỉ dựa trên 1/4 chỉ số đo được (x)"])
    drive = NS(has_score=lambda: True, skip_reason="", result=NS(feedback=NS(overall_score=100.0, items=[]), score_report=rep))
    r = result(drive)
    assert partial_ratio(drive) == "1/4"
    assert "Chạy lao 100 (dựa trên 1/4 chỉ số)" in summary_html(r, reference_phases(W))
    cards = PhaseScoreCards(); cards.set_result(r, W)
    texts = [l.text() for f in cards.findChildren(QFrame, "PhaseCard") for l in f.findChildren(QLabel)]
    assert any("100" in t for t in texts) and any("dựa trên 1/4 chỉ số đo được" in t for t in texts)
