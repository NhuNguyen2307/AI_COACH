from datetime import datetime
from pathlib import Path
from types import SimpleNamespace as NS

from gui_app.services.db_service import DbService
from gui_app.services.report_service import build_html, build_txt
from gui_app.session import SessionContext


def attempt(day, score, kind="technique_error", student="H001"):
    item = NS(feature_key="knee", display_name="Góc gối", error_type=kind, status_symbol="✗",
              student_value=75., reference_center=65., score_0_100=50., message="Xem lại góc gối", unit="°")
    feedback = NS(overall_score=score, items=[item], summary_line="", render_text=lambda: "")
    sub = NS(has_score=lambda: True, result=NS(feedback=feedback), skip_reason="")
    result = NS(sub_phase_results={"static": sub}, sub_phase_order=["static"], overall_score=score,
                score_confidence="medium", phase_source="manual", quality_flags={})
    return SessionContext(student_code=student, student_name="An", recorded_at=datetime(2026, 12, day),
                          source_video=Path(f"clip{day}.mov"), session_dir=Path(f"{student}_{day}"),
                          result=result)


def test_recording_progress_preview_and_export(tmp_path):
    db = DbService(tmp_path / "training.db")
    current = attempt(4, 71.)
    for ctx in (current, attempt(2, 62., "measurement_error"), attempt(1, 60.), attempt(3, 68.),
                attempt(5, 74.), attempt(3, 88., student="OTHER")):
        ctx.db_session_id = db.save_session(ctx)
    current.training_history = db.training_history(current)
    assert [a["overall_score"] for a in current.training_history] == [60., 62., 68.]
    for report in (build_html(current), build_txt(current)):
        assert "3/4 video" in report and "+3,00" in report and "Có tiến bộ" in report
        assert report.index("clip1.mov") < report.index("clip3.mov")
        assert "clip5.mov" not in report
    current.result.overall_score = 65.
    assert "giảm 3,00" in build_txt(current)
    current.result.overall_score = 68.
    assert "giữ nguyên" in build_txt(current)
    first = attempt(1, 60.)
    first.training_history = db.training_history(first)
    assert "Chưa có điểm trước" in build_html(first)
