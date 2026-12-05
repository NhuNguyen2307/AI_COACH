"""Comparison of recorded attempts used by the report preview and both exports."""
from collections import Counter
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from html import escape
from math import isfinite

from gui_app import constants as C
from gui_app.i18n import language, tr


def _label(vi, en):
    return en if language() == "en" else vi


def _points(value):
    if value is None or not isfinite(value):
        return None
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _number(value, signed=False):
    if value is None:
        return "—"
    text = format(value, "+.2f" if signed else ".2f")
    return text if language() == "en" else text.replace(".", ",")


def fault_key(phase, feature, value, center):
    direction = ""
    if value is not None and center is not None and isfinite(value) and isfinite(center):
        if value > center:
            direction = "high"
        elif value < center:
            direction = "low"
    return phase, feature, direction


def _current(ctx):
    phases, faults = {}, {}
    for phase, sub in ctx.result.sub_phase_results.items():
        if sub and sub.has_score():
            feedback = sub.result.feedback
            phases[phase] = feedback.overall_score
            for item in feedback.items:
                kind = getattr(item.error_type, "value", item.error_type)
                if kind == "technique_error" and item.status_symbol in ("✗", "⚠"):
                    key = fault_key(phase, item.feature_key, item.student_value, item.reference_center)
                    faults[key] = item.display_name
    return dict(recorded_at=ctx.recorded_at.isoformat(timespec="seconds"), phases=phases,
                input_file_name=ctx.source_video.name if ctx.source_video else "",
                config_yaml_path=str(ctx.yaml_path), overall_score=ctx.result.overall_score, faults=faults)


def progress_section(ctx, reference, *, html):
    current = _current(ctx)
    attempts = [*getattr(ctx, "training_history", []), current]
    phases = [ph for ph in ctx.result.sub_phase_order if ph not in reference]
    heading = _label("Tiến bộ theo thời gian quay", "Progress by recording time")
    columns = [_label("Thời gian quay", "Recorded at"), "Video", tr("Điểm tổng"),
               _label("So với lần trước", "Change since previous"),
               *(tr(C.PHASE_VI.get(ph, ph)) for ph in phases)]
    rows = []
    last_time = None
    previous = None
    at_time = []
    counts, names = Counter(), {}
    for attempt in attempts:
        stamp = attempt["recorded_at"]
        if stamp != last_time:
            previous = at_time[0] if len(at_time) == 1 else None
            at_time = []
            last_time = stamp
        at_time.append(attempt)
        total = _points(attempt["overall_score"])
        delta = None
        if previous and previous["config_yaml_path"] == attempt["config_yaml_path"]:
            old = _points(previous["overall_score"])
            if old is not None and total is not None and all(
                _points(record["phases"].get(ph)) is not None
                for record in (previous, attempt) for ph in phases
            ):
                delta = total - old
        filename = attempt["input_file_name"]
        if attempt is current:
            filename += _label(" (hiện tại)", " (current)")
        rows.append([datetime.fromisoformat(stamp).strftime("%d/%m/%Y %H:%M:%S"), filename,
                     _number(total), _number(delta, signed=True),
                     *(_number(_points(attempt["phases"].get(ph))) for ph in phases)])
        counts.update(attempt["faults"].keys())
        names.update(attempt["faults"])

    if len(attempts) == 1:
        conclusion = _label("Đây là lần quay đầu tiên có trong báo cáo. Chưa có điểm trước để so sánh.",
                            "This is the first recording in this report. No earlier score is available.")
    elif delta is None:
        conclusion = _label("Chưa đủ căn cứ so sánh. Cần xác định được lần quay trước, cùng cấu hình và đủ điểm các pha tính tổng.",
                            "Comparison requires an identifiable previous recording, the same configuration and scores for all counted phases.")
    elif delta > 0:
        conclusion = _label(f"Có tiến bộ về điểm tổng so với lần quay trước: tăng {_number(delta)} điểm.",
                            f"The total score improved by {_number(delta)} points since the previous recording.")
    elif delta < 0:
        conclusion = _label(f"Điểm tổng giảm {_number(-delta)} điểm so với lần quay trước.",
                            f"The total score fell by {_number(-delta)} points since the previous recording.")
    else:
        conclusion = _label("Điểm tổng giữ nguyên so với lần quay trước.", "The total score is unchanged.")
    directions = {"high": _label("cao", "high"), "low": _label("thấp", "low")}
    issues = []
    for key, count in counts.most_common():
        if count >= 2:
            phase, _, direction = key
            suffix = f" ({directions[direction]})" if direction else ""
            issues.append(f"{tr(C.PHASE_VI.get(phase, phase))} · {tr(names[key])}{suffix} ({count}/{len(attempts)} video)")
    fault_heading = _label("Lỗi kỹ thuật lặp lại", "Recurring technique findings")
    if not issues:
        issues.append(_label("Chưa ghi nhận cùng một lỗi kỹ thuật ở ít nhất hai video.",
                             "No technique finding has been recorded in at least two clips."))
    if not html:
        return "\n".join([heading, " | ".join(columns), *(" | ".join(row) for row in rows),
                          conclusion, fault_heading, *issues])
    table = "<tr>" + "".join(f"<th>{escape(col)}</th>" for col in columns) + "</tr>"
    for row in rows:
        table += "<tr>" + "".join(f"<td>{escape(cell)}</td>" for cell in row) + "</tr>"
    return (f"<h3>{heading}</h3><table border='1' cellspacing='0' cellpadding='4'>{table}</table>"
            f"<p><b>{escape(conclusion)}</b></p><p><b>{fault_heading}</b></p><ul>"
            + "".join(f"<li>{escape(issue)}</li>" for issue in issues) + "</ul>")
