"""SprintStartFullResult -> List[PauseEvent]. Quy tắc:
- chỉ dừng với technique_error (⚠/✗ tuỳ cờ); measurement_error/insufficient_data -> cảnh báo chất lượng
- mỗi pha dừng 1 lần, gom lỗi vào 1 thẻ (phân trang); khung dừng = khung giữa pha
- pha bộc phát: dùng khung launch nếu bundle còn events/launch_frame_idx
"""
from __future__ import annotations

from typing import List, Tuple
from math import isfinite

from gui_app import constants as C
from gui_app.session import PauseEvent

TECH = "technique_error"


def _etype(item) -> str:
    et = getattr(item, "error_type", None)
    return getattr(et, "value", et) or ""


def _launch_frame(sp) -> int | None:
    b = sp.result.bundle if sp.result else None
    for attr in ("sprint_start_summary", "explosive_summary"):
        s = getattr(b, attr, None)
        if s is not None and getattr(s, "launch_frame_idx", None) is not None:
            return int(s.launch_frame_idx)
    return None


def _phase_window(sp, windows) -> Tuple[int, int] | None:
    b = sp.result.bundle if sp.result else None
    for attr in ("static_summary", "sprint_start_summary"):
        s = getattr(b, attr, None)
        if s is not None and hasattr(s, "segment_start_frame"):
            return s.segment_start_frame, s.segment_end_frame
    return None


def build_events(result, windows: dict, include_warn: bool = False,
                 reference: set | None = None, *, for_review=False) -> Tuple[List[PauseEvent], List[str]]:
    """reference: tập pha chỉ tham khảo (trọng số 0). None -> mặc định (drive_phase). Lỗi của pha này VẪN được
    tạo sự kiện để hiển thị, chỉ gắn cờ reference_only (không ảnh hưởng điểm tổng)."""
    reference = set(C.REFERENCE_PHASES_DEFAULT) if reference is None else set(reference)
    events: List[PauseEvent] = []
    quality: List[str] = []
    for phase in result.sub_phase_order:
        sp = result.sub_phase_results.get(phase)
        if sp is None or not sp.has_score():
            continue
        items = []
        for row_index, it in enumerate(sp.result.feedback.items):
            sym = it.status_symbol
            if sym == "✓" or it.level == "INFO":
                continue
            kind = _etype(it)
            if kind in ("measurement_error", "insufficient_data"):
                tag = " (tham khảo)" if phase in reference else ""
                quality.append(f"[{C.PHASE_VI.get(phase, phase)}{tag}] {it.display_name}: {it.message}")
            if kind != TECH and not for_review:
                continue
            if sym == "⚠" and not (include_warn or for_review):
                continue
            measurement = it.display_name
            if isfinite(it.student_value) and isfinite(it.reference_center):
                measurement += (f": {it.student_value:.1f}{it.unit} "
                                f"(mốc tham chiếu {it.reference_center:.1f}{it.unit})")
            items.append(dict(name=it.display_name, row_index=row_index, kind=kind,
                              severity="error" if sym == "✗" else "warn",
                              message_error=measurement,
                              message_correct=it.message))
        if not items:
            continue
        win = windows.get(phase) or _phase_window(sp, windows)
        if not win:
            continue
        frame = (_launch_frame(sp) if phase == "sprint_start" else None) or (win[0] + win[1]) // 2
        sev = "error" if any(i["severity"] == "error" for i in items) else "warn"
        events.append(PauseEvent(frame=frame, phase=phase, severity=sev, items=items,
                                 reference_only=phase in reference))
    events.sort(key=lambda e: e.frame)
    return events, quality


