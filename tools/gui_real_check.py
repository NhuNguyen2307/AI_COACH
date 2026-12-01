"""KIỂM TRA THẬT (không giả lập): video thật -> pose thật -> pha -> chấm điểm thật -> phần giao diện/báo cáo.

Chạy (từ thư mục gốc dự án):
    python tools/gui_real_check.py "D:\\videos\\hlv01.mp4"                       # dùng mô hình phân pha (registry) để đề xuất pha
    python tools/gui_real_check.py "D:\\videos\\hlv01.mp4" --phases data\\phases\\hlv01.phases.json   # dùng nhãn pha sẵn có
    python tools/gui_real_check.py video.mp4 --pose-cache app_data\\sessions\\...\\pose.json --phases ...  # bỏ qua bước trích pose

In ra điểm từng pha, điểm tổng, và PASS/FAIL cho các kiểm tra về pha THAM KHẢO (trọng số 0). Thoát mã 1 nếu có FAIL.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")      # chỉ dựng widget để kiểm tra, không mở cửa sổ

FAILS = []


def check(ok: bool, msg: str):
    print(("  PASS  " if ok else "  FAIL  ") + msg)
    if not ok:
        FAILS.append(msg)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--phases", help="file .phases.json có sẵn (nếu không có sẽ dùng mô hình phân pha)")
    ap.add_argument("--pose-cache", help="pose.json đã trích (bỏ qua bước trích pose thật)")
    ap.add_argument("--yaml", default=str(ROOT / "config" / "sport_configs" / "sprint_start.yaml"))
    ap.add_argument("--out", default=str(ROOT / "app_data" / "real_check"))
    a = ap.parse_args()

    from PyQt5.QtWidgets import QApplication, QFrame, QLabel
    app = QApplication.instance() or QApplication([])

    from gui_app import constants as C
    from gui_app.services import report_service as RS
    from gui_app.services.event_builder import build_events
    from gui_app.services.phase_roles import breakdown, load_weights, reference_phases, summary_html
    from gui_app.services.pipeline_service import PipelineService
    from gui_app.widgets.findings_panel import FindingsPanel
    from gui_app.widgets.phase_score_cards import PhaseScoreCards

    video, out = Path(a.video), Path(a.out); out.mkdir(parents=True, exist_ok=True)
    svc = PipelineService(C.SYSTEM_CONFIG, C.PHASE_MODEL_DIR)

    print("== 1) Đọc video ==")
    meta = svc.read_meta(str(video)); fps, total = float(meta["fps"]), int(meta["frames"])
    print(f"  {meta['width']}x{meta['height']} @ {fps:.2f} fps, {total} khung")

    print("== 2) Pose ==")
    t = time.time()
    if a.pose_cache:
        from render_overlay import load_pose_cache
        frames = load_pose_cache(a.pose_cache)
    else:
        frames = svc.extract_poses(str(video), meta["width"], meta["height"])        # RTMPose + YOLO thật
    print(f"  {len(frames)} khung pose ({time.time() - t:.1f}s)")
    check(len(frames) > 0, "có khung pose")

    print("== 3) Pha ==")
    if a.phases:
        phases_path = Path(a.phases)
    else:
        from core.phase_schema import save_phases
        from gui_app.services.phase_review_service import PhaseReviewService
        proposal = svc.propose_phases(frames, fps, video.stem)                        # cần models/phase_segmenter
        rv = PhaseReviewService(proposal, video.name, fps, total, manual=False)
        phases_path = out / f"{video.stem}.phases.json"
        save_phases(phases_path, rv.to_phase_set("auto_reviewed"), validate=True)      # như bấm "Xác nhận" không sửa gì
        print(f"  đề xuất của mô hình {proposal.model_version}: biên {rv.b}")
    print(f"  file pha: {phases_path}")

    print("== 4) Chấm điểm (pipeline thật) ==")
    res = svc.score(frames, fps, video.stem, str(phases_path))
    weights = load_weights(a.yaml)
    ref = reference_phases(weights)
    print(f"  trọng số pha: {weights}  ->  pha tham khảo: {sorted(ref)}")
    print(f"  điểm tổng={res.overall_score:.2f}  tin cậy={res.score_confidence}  nguồn pha={res.phase_source}")
    for ph in res.sub_phase_order:
        sp = res.sub_phase_results[ph]
        tag = "  [tham khảo]" if ph in ref else ""
        print(f"  - {ph:13s} " + (f"{sp.result.feedback.overall_score:6.1f}{tag}" if sp.has_score() else f"BỎ QUA: {sp.skip_reason}{tag}"))

    print("== 5) Kiểm tra ==")
    check(set(res.sub_phase_order) == set(C.PHASE_ORDER), f"đủ 4 pha trong kết quả: {list(res.sub_phase_order)}")
    counted = [(sp.result.feedback.overall_score, float(weights.get(ph, 1.0)))
               for ph, sp in res.sub_phase_results.items()
               if sp.has_score() and ph not in ref and float(weights.get(ph, 1.0)) > 0]
    if counted:
        expect = sum(s * w for s, w in counted) / sum(w for _, w in counted)
        check(abs(expect - res.overall_score) < 1e-6,
              f"điểm tổng {res.overall_score:.4f} = trung bình có trọng số của các pha TÍNH ĐIỂM ({expect:.4f})")
    else:
        check(math.isnan(res.overall_score), "không pha nào tính điểm -> điểm tổng là NaN")
    b = breakdown(res, ref)
    html = summary_html(res, ref)
    check(f"{b.counted_scored}/{b.counted_total} pha tính điểm" in html, "dòng tóm tắt đếm đúng pha tính điểm")
    if ref:
        check("Tham khảo (không tính vào điểm tổng)" in html, "dòng tóm tắt có mục 'Tham khảo'")
        check(f"/{len(res.sub_phase_order)} pha" not in html, "không còn kiểu '3/4 pha' gây hiểu nhầm")

    windows = {}
    try:
        import json
        d = json.loads(Path(phases_path).read_text(encoding="utf-8"))
        windows = {k: (v["start_frame"], v["end_frame"]) for k, v in d.get("phases", {}).items()
                   if not v.get("absent")}
    except Exception as e:
        print("  (không đọc được cửa sổ pha để dựng sự kiện:", e, ")")
    events, quality = build_events(res, windows, True, ref)
    for e in events:
        print(f"  sự kiện dừng: {e.phase:13s} khung {e.frame} {e.severity} reference_only={e.reference_only}")
    check(all(e.reference_only == (e.phase in ref) for e in events), "sự kiện của pha tham khảo được gắn cờ reference_only")

    cards = PhaseScoreCards(); cards.set_result(res, weights)
    card_by = {f.findChildren(QLabel)[0].text(): f for f in cards.findChildren(QFrame, "PhaseCard")}
    for ph in ref:
        name = C.PHASE_VI.get(ph, ph)
        f = next((v for k, v in card_by.items() if name in k), None)
        check(f is not None and f.property("reference") == "true", f"thẻ '{name}' có mặt và gắn nhãn tham khảo")
        if f is not None:
            print("     thẻ:", [l.text().replace("<b>", "").replace("</b>", "")[:60] for l in f.findChildren(QLabel)])
    fp = FindingsPanel(); fp.set_result(res, events, weights)
    tops = [fp.tree.topLevelItem(i).text(1) for i in range(fp.tree.topLevelItemCount())]
    for ph in ref:
        name = C.PHASE_VI.get(ph, ph)
        check(any(name in t and "tham khảo" in t for t in tops), f"danh sách lỗi có mục '{name}' kèm nhãn tham khảo")

    ctx = SimpleNamespace(result=res, student_code="REAL", student_name="Kiem tra", recorded_at=datetime.now(),
                          input_video=video, sport="sprint_start", yaml_path=Path(a.yaml), quality=quality)
    txt = RS.build_txt(ctx); RS.build_html(ctx)
    (out / "report_check.txt").write_text(txt, encoding="utf-8")
    check(not ref or "tham khảo" in txt, f"báo cáo TXT ghi pha tham khảo (đã lưu {out / 'report_check.txt'})")

    print("\n" + ("TẤT CẢ ĐẠT" if not FAILS else f"CÓ {len(FAILS)} MỤC FAIL:\n  - " + "\n  - ".join(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
