"""Báo cáo TXT + PDF (QTextDocument + QPrinter). Nội dung theo NGÔN NGỮ đang chọn trên giao diện."""
from __future__ import annotations

from datetime import datetime
from html import escape
from pathlib import Path

from PyQt5.QtCore import QSize, Qt, QUrl
from PyQt5.QtGui import QImageReader, QTextDocument
from PyQt5.QtPrintSupport import QPrinter

from gui_app import constants as C
from gui_app.i18n import tr
from gui_app.services.progress_report import progress_section
from gui_app.services.phase_roles import breakdown, load_weights, partial_ratio, reference_phases


def _phase(ph: str) -> str:
    return tr(C.PHASE_VI.get(ph, ph))


def _ref(ctx) -> set:
    """Pha tham khảo (trọng số 0 trong YAML) — vẫn có trong báo cáo, nhưng ghi rõ không tính vào điểm tổng."""
    return reference_phases(load_weights(getattr(ctx, "yaml_path", None)))


def _summary_line(ctx, ref: set) -> str:
    r = ctx.result
    b = breakdown(r, ref)
    score = "—" if r.overall_score != r.overall_score else f"{r.overall_score:.0f}/100"
    line = (f"{tr('Điểm tổng')}: {score} ({tr('tin cậy')}: {tr(str(r.score_confidence))}, "
            f"{b.counted_scored}/{b.counted_total} {tr('pha tính điểm')}, {tr('nguồn pha')}: {r.phase_source})")
    refs = []
    for ph, sc, _ in b.reference:
        part = partial_ratio(r.sub_phase_results.get(ph))
        refs.append((f"{_phase(ph)} {sc:.0f}" + (f" ({tr('dựa trên')} {part} {tr('chỉ số')})" if part else ""))
                    if sc is not None else f"{_phase(ph)}: {tr('không chấm được')}")
    if refs:
        line += f"\n{tr('Tham khảo (không tính vào điểm tổng)')}: " + "; ".join(refs)
    return line


def build_txt(ctx) -> str:
    head = [f"{tr('Ngày chấm :')} {datetime.now():%d/%m/%Y %H:%M}",
            f"{tr('Học viên  :')} {ctx.student_code} - {ctx.student_name}",
            f"{tr('Quay lúc  :')} {ctx.recorded_at:%d/%m/%Y %H:%M}",
            f"Video     : {ctx.input_video.name if ctx.input_video else ''}",
            f"{tr('Môn       :')} {ctx.sport}   YAML: {ctx.yaml_path}", ""]
    tail = []
    ref = _ref(ctx)
    flags = [k for k, v in ctx.result.quality_flags.items() if v]
    if flags:
        tail += ["", f"{tr('Cảnh báo chất lượng dữ liệu:')} {', '.join(flags)}"]
    body = [_summary_line(ctx, ref), "", progress_section(ctx, ref, html=False), ""]
    for ph in ctx.result.sub_phase_order:
        sp = ctx.result.sub_phase_results.get(ph)
        note = f" ({tr('tham khảo, không tính vào điểm tổng')})" if ph in ref else ""
        part = partial_ratio(sp)
        if part:
            note += f" [{tr('dựa trên')} {part} {tr('chỉ số')}]"
        if sp and sp.has_score():
            body += [f"--- {_phase(ph)}{note} ---", sp.result.feedback.render_text(), ""]
        elif sp:
            body += [f"--- {_phase(ph)}{note} ---", f"{tr('Bỏ qua —')} {sp.skip_reason}", ""]
    return "\n".join(head + body + tail)


def build_html(ctx, snapshots: dict | None = None) -> str:
    r = ctx.result
    ref = _ref(ctx)
    b = breakdown(r, ref)
    score = "—" if r.overall_score != r.overall_score else f"{r.overall_score:.0f}/100"
    h = [f"<h2>{tr('Báo cáo huấn luyện')} — {escape(ctx.student_name)} ({escape(ctx.student_code)})</h2>",
         f"<p>{tr('Điểm tổng')}: <b>{score}</b> · {tr('tin cậy')}: {tr(str(r.score_confidence))} · "
         f"{b.counted_scored}/{b.counted_total} {tr('pha tính điểm')} · {tr('nguồn pha')}: {escape(r.phase_source)}</p>"]
    if b.reference:
        refs = []
        for ph, sc, _ in b.reference:
            part = partial_ratio(r.sub_phase_results.get(ph))
            refs.append((f"{_phase(ph)} <b>{sc:.0f}</b>" + (f" ({tr('dựa trên')} {part} {tr('chỉ số')})" if part else ""))
                        if sc is not None else f"{_phase(ph)}: {tr('không chấm được')}")
        h.append(f"<p><i>{tr('Tham khảo (không tính vào điểm tổng)')}: " + "; ".join(refs) + "</i></p>")
    h.append(progress_section(ctx, ref, html=True))
    for ph in r.sub_phase_order:
        sp = r.sub_phase_results.get(ph)
        note = f" <small>({tr('tham khảo, không tính vào điểm tổng')})</small>" if ph in ref else ""
        part = partial_ratio(sp)
        if part:
            note += f" <small>[{tr('dựa trên')} {part} {tr('chỉ số')}]</small>"
        phase_score = f" — {sp.result.feedback.overall_score:.0f}/100" if sp and sp.has_score() else ""
        h.append(f"<h3>{_phase(ph)}{phase_score}{note}</h3>")
        if not sp or not sp.has_score():
            h.append(f"<p><i>{tr('Bỏ qua —')} {escape(sp.skip_reason if sp else '')}</i></p>"); continue
        if snapshots and ph in snapshots:
            path = Path(snapshots[ph]).resolve()
            size = QImageReader(str(path)).size()
            if not size.isEmpty():
                size.scale(QSize(320, 210), Qt.KeepAspectRatio)
                url = escape(QUrl.fromLocalFile(str(path)).toString(QUrl.FullyEncoded), quote=True)
                h.append(f"<p align='center' style='margin:8px 0'>"
                         f"<img src='{url}' width='{size.width()}' height='{size.height()}'/></p>")
        h.append("<table border='1' cellspacing='0' cellpadding='4'><tr><th></th>"
                 f"<th>{tr('Chỉ số')}</th><th>{tr('Của bạn')}</th><th>{tr('Chuẩn')}</th><th>{tr('Lời khuyên')}</th></tr>")
        for it in sp.result.feedback.items:
            h.append(f"<tr><td>{it.status_symbol}</td><td>{escape(it.display_name)}</td>"
                     f"<td>{it.student_value:.1f}{it.unit}</td><td>{it.reference_center:.1f}{it.unit}</td>"
                     f"<td>{escape(it.message)}</td></tr>")
        h.append("</table>")
    flags = [k for k, v in r.quality_flags.items() if v]
    if flags:
        h.append(f"<p><b>{tr('Cảnh báo chất lượng dữ liệu:')}</b> {', '.join(flags)}</p>")
    return "".join(h)


def build_pdf(ctx, path: Path, snapshots: dict | None = None) -> None:
    doc = QTextDocument()
    # PDF luôn chữ đen/nền trắng, không phụ thuộc chế độ sáng-tối của giao diện
    doc.setDefaultStyleSheet("body,p,td,th,li,h2,h3,i,b{color:#000000;}")
    doc.setHtml("<body style='color:#000000;background-color:#ffffff'>" + build_html(ctx, snapshots) + "</body>")
    pr = QPrinter(QPrinter.HighResolution)
    pr.setOutputFormat(QPrinter.PdfFormat)
    pr.setOutputFileName(str(path))
    doc.print_(pr)
