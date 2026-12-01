"""Phân vai các pha: pha TÍNH ĐIỂM (trọng số > 0) và pha THAM KHẢO (trọng số = 0 trong YAML).

Pha tham khảo (vd: Chạy lao / drive_phase) vẫn được chấm, vẫn hiển thị điểm + lỗi + lời khuyên,
nhưng KHÔNG đi vào điểm tổng (engine: core/pipeline.py:_aggregate_overall bỏ qua pha có trọng số 0).
Module này chỉ giúp GIAO DIỆN gọi đúng tên và đếm đúng — không tự tính lại điểm tổng.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from gui_app import constants as C


def load_weights(yaml_path) -> Optional[Dict[str, float]]:
    """Trọng số pha từ YAML; None nếu không đọc được (khi đó dùng mặc định)."""
    if not yaml_path:
        return None
    try:
        from gui_app.services.config_service import ConfigService
        return dict(ConfigService(Path(yaml_path)).cfg.phase_weights or {})
    except Exception:
        return None


def reference_phases(weights: Optional[Dict[str, float]]) -> set:
    """Tập pha chỉ để tham khảo. `weights` None -> mặc định của hằng số (drive_phase)."""
    if weights is None:
        return set(C.REFERENCE_PHASES_DEFAULT)
    out = set()
    for ph, w in weights.items():
        try:
            if float(w) <= 0.0:
                out.add(ph)
        except (TypeError, ValueError):
            continue
    return out


def partial_ratio(sp) -> str:
    """'1/4' nếu điểm của pha chỉ dựa trên một phần chỉ số đo được (ScoreReport.is_partial), ngược lại ''."""
    import re
    rep = getattr(getattr(sp, "result", None), "score_report", None)
    if not getattr(rep, "is_partial", False):
        return ""
    for note in getattr(rep, "notes", None) or []:
        m = re.search(r"(\d+)/(\d+) chỉ số", str(note))
        if m:
            return f"{m.group(1)}/{m.group(2)}"
    return "một phần"


@dataclass
class Breakdown:
    counted_total: int = 0              # số pha tính điểm (trọng số > 0)
    counted_scored: int = 0             # trong đó đã chấm được
    reference: List[Tuple[str, Optional[float], str]] = field(default_factory=list)  # (pha, điểm|None, lý do bỏ qua)


def breakdown(result, ref: set) -> Breakdown:
    b = Breakdown()
    for ph in result.sub_phase_order:
        sp = result.sub_phase_results.get(ph)
        scored = bool(sp and sp.has_score())
        if ph in ref:
            score = sp.result.feedback.overall_score if scored else None
            b.reference.append((ph, score, "" if scored else (sp.skip_reason if sp else "")))
        else:
            b.counted_total += 1
            b.counted_scored += int(scored)
    return b


def summary_html(result, ref: set) -> str:
    """Dòng tóm tắt kết quả. Mẫu số chỉ đếm pha TÍNH ĐIỂM nên không còn hiện '3/4 pha' gây hiểu nhầm là mất 1 pha."""
    b = breakdown(result, ref)
    nan = result.overall_score != result.overall_score
    score = "—" if nan else f"{result.overall_score:.0f}/100"
    txt = (f"<b>Điểm tổng {score}</b> · tin cậy: {result.score_confidence} · "
           f"{b.counted_scored}/{b.counted_total} pha tính điểm · nguồn pha: {result.phase_source}")
    if b.reference:
        parts = []
        for ph, sc, reason in b.reference:
            name = C.PHASE_VI.get(ph, ph)
            part = partial_ratio(result.sub_phase_results.get(ph))
            parts.append((f"{name} {sc:.0f}" + (f" (dựa trên {part} chỉ số)" if part else "")) if sc is not None
                         else f"{name}: không chấm được ({reason})")
        txt += "<br>Tham khảo (không tính vào điểm tổng): " + "; ".join(parts)
    return txt
