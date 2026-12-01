"""
stage5_eval/synthetic_perturbation.py
=====================================
Mục đích : Kiểm thử "đáp án đã biết" (known-answer). Lấy clip HLV thật, CỐ Ý làm sai
           một khớp một lượng xác định (vd gối trước +10°, +20°, +30°), rồi chạy đúng
           pipeline chấm (với khoảng chuẩn hiệu chuẩn LỒNG, không rò rỉ) để trả lời:

  1. FIDELITY    : đặt lệch d° thì hệ thống ĐO ra lệch bao nhiêu? (độ dốc ~1 là tốt;
                   độ lệch dư còn cho ước lượng nhiễu đo của chính pipeline -> cơ sở
                   đặt tolerance).
  2. DETECTION   : tỉ lệ clip bị chấm < 60 theo từng mức lệch; "sai số nhỏ nhất phát
                   hiện được" (MDE: >= 80% clip bị bắt). Khoảng chuẩn quá rộng sẽ lộ
                   ra ở đây (MDE lớn).
  3. FALSE ALARM : tỉ lệ clip HLV nguyên bản (dose 0) bị chấm < 60 dưới LOSO lồng.
  4. CROSSTALK   : làm sai chỉ số A thì các chỉ số PRIMARY khác tụt bao nhiêu điểm?
                   (nên ~0; lớn nghĩa là chỉ số bị rối nhau hoặc front/back đảo nhãn).

Lưu ý quan trọng : điểm = hàm đã biết của khoảng cách ra ngoài [min,max], nên KHÔNG
dùng "điểm giảm đơn điệu" làm bằng chứng (hiển nhiên đúng). Giá trị kiểm chứng nằm ở
chuỗi đo: keypoint -> góc -> điểm, và ở MDE/false-alarm.

Cách chạy (cùng tham số loso_cv_eval, thêm --doses):
    python -m stage5_eval.synthetic_perturbation --sport sprint_start \
        --output-dir output/perturbation --doses -30 -20 -10 0 10 20 30

GIỚI HẠN: nhiễu loạn là xoay điểm trong mặt phẳng ảnh 2D, không mô phỏng lỗi pose thật;
front_side_hint được CỐ ĐỊNH theo chân trước gốc của clip để việc xoay cổ chân không
làm heuristic front/back đảo nhãn (nếu không sẽ gây nhiễu kết quả).
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from core.geometry import angle_at_vertex, angle_to_vertical
from core.pose_schema import PoseFrame
from core.side_mapping import determine_front_leg
from stage4_scoring.scorer_factory import build_scorer
from stage5_eval import loso_cv_eval as L
from stage5_eval.nested_loso import NestedLosoEvaluator

FLAG_BELOW = 60.0          # cùng ngưỡng với Scorer._error_class
EFFECT_MIN_RATIO = 0.5     # trial hợp lệ nếu đo được đúng chiều và >= 50% mức lệch danh nghĩa
DETECT_TARGET = 0.8

# (pha đánh giá, khóa chỉ số, loại nhiễu loạn, tham số)
TARGETS: List[Tuple[str, str, str, Optional[str]]] = [
    (L.EVAL_STATIC, "knee_front_angle", "knee", "front"),
    (L.EVAL_STATIC, "knee_back_angle", "knee", "back"),
    (L.EVAL_STATIC, "elbow_left", "elbow", "left"),
    (L.EVAL_SPRINT, "at_trunk_angle_vertical", "trunk", None),
]


# ----------------------------------------------------------------------------
# Phép biến đổi hình học (hàm thuần trên List[PoseFrame])
# ----------------------------------------------------------------------------
def _rot(p: np.ndarray, pivot: np.ndarray, deg: float) -> np.ndarray:
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    d = np.asarray(p, dtype=float) - pivot
    return pivot + np.array([c * d[0] - s * d[1], s * d[0] + c * d[1]])


def _clone(pf: PoseFrame, xy: np.ndarray) -> PoseFrame:
    return PoseFrame(frame_idx=pf.frame_idx, timestamp_s=pf.timestamp_s,
                     xy=xy.astype(np.float32), conf=pf.conf.copy(),
                     joint_names=pf.joint_names, bbox=pf.bbox, track_id=pf.track_id)


def _pick_rotation(measure, desired_change: float) -> float:
    """Chọn dấu xoay (+/-) để góc đo được đổi gần `desired_change` nhất.
    measure(theta) -> góc sau khi xoay theta. Quyết định 1 lần trên frame giữa."""
    cur = measure(0.0)
    mag = abs(desired_change)
    errs = {s: abs((measure(s * mag) - cur) - desired_change) for s in (+1.0, -1.0)}
    return (+1.0 if errs[+1.0] <= errs[-1.0] else -1.0) * mag


def bend_joint(seq: List[PoseFrame], a: str, vertex: str, moving: str, desired_change: float) -> List[PoseFrame]:
    """Xoay `moving` quanh `vertex` để góc a-vertex-moving đổi ~desired_change (độ)."""
    if desired_change == 0:
        return list(seq)
    mid = seq[len(seq) // 2]
    theta = _pick_rotation(
        lambda t: angle_at_vertex(mid.get(a), mid.get(vertex), _rot(mid.get(moving), mid.get(vertex), t)),
        desired_change)
    idx = seq[0].joint_names.index(moving)
    out = []
    for pf in seq:
        xy = pf.xy.copy()
        xy[idx] = _rot(pf.get(moving), pf.get(vertex), theta)
        out.append(_clone(pf, xy))
    return out


_UPPER = ("shoulder", "elbow", "wrist", "nose", "eye", "ear")


def tilt_trunk(seq: List[PoseFrame], desired_change: float) -> List[PoseFrame]:
    """Xoay toàn bộ thân trên quanh tâm hông để góc thân (so với phương đứng) đổi ~desired_change."""
    if desired_change == 0:
        return list(seq)
    names = seq[0].joint_names
    upper = [i for i, n in enumerate(names) if any(t in n for t in _UPPER)]

    def hip(pf):  # tâm hông
        return (pf.get("left_hip") + pf.get("right_hip")) / 2.0

    def trunk_angle(pf, t):
        pv = hip(pf)
        ms = _rot((pf.get("left_shoulder") + pf.get("right_shoulder")) / 2.0, pv, t)
        return angle_to_vertical(ms - pv)

    mid = seq[len(seq) // 2]
    theta = _pick_rotation(lambda t: trunk_angle(mid, t), desired_change)
    out = []
    for pf in seq:
        xy, pv = pf.xy.copy(), hip(pf)
        for i in upper:
            xy[i] = _rot(xy[i], pv, theta)
        out.append(_clone(pf, xy))
    return out


def dominant_front(seq: List[PoseFrame], override: Optional[str], min_share: float = 0.6) -> Optional[str]:
    """Chân trước của clip. Trả None nếu không xác định được chắc chắn (determine_front_leg có thể
    trả None ở frame mơ hồ). Khi None, KHÔNG được đoán: caller phải bỏ qua các nhiễu loạn gối,
    hoặc người dùng đặt `front_leg_override` trong phases.json sau khi xem video."""
    if override in ("left", "right"):
        return override
    votes = [v for v in (determine_front_leg(pf) for pf in seq) if v in ("left", "right")]
    if len(votes) < 0.5 * len(seq):
        return None
    top = max(set(votes), key=votes.count)
    return top if votes.count(top) / len(votes) >= min_share else None


def perturb(seq: List[PoseFrame], kind: str, arg: Optional[str], front: str, delta: float) -> List[PoseFrame]:
    if kind == "knee":
        side = front if arg == "front" else ("right" if front == "left" else "left")
        return bend_joint(seq, f"{side}_hip", f"{side}_knee", f"{side}_ankle", delta)
    if kind == "elbow":
        return bend_joint(seq, f"{arg}_shoulder", f"{arg}_elbow", f"{arg}_wrist", delta)
    if kind == "trunk":
        return tilt_trunk(seq, delta)
    raise ValueError(f"kind không hỗ trợ: {kind}")


# ----------------------------------------------------------------------------
# Tổng hợp kết quả (hàm thuần trên DataFrame)
# ----------------------------------------------------------------------------
def summarize(trials: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (phase, key), g in trials.groupby(["phase", "feature_key"]):
        base = g[g["dose"] == 0]
        eff = g[(g["dose"] != 0) & (g["effective"])]
        row: Dict[str, Any] = {
            "phase": phase, "feature_key": key,
            "n_clips": int(base["clip_id"].nunique()),
            "false_alarm_rate": float((base["score"] < FLAG_BELOW).mean()) if len(base) else float("nan"),
        }
        if "low_res" in base.columns and len(base):
            lr = base[base["low_res"]]
            nr = base[~base["low_res"]]
            row["false_alarm_lowres"] = float((lr["score"] < FLAG_BELOW).mean()) if len(lr) else float("nan")
            row["false_alarm_normal"] = float((nr["score"] < FLAG_BELOW).mean()) if len(nr) else float("nan")
        moved = g[(g["dose"] != 0) & g["launch_shift"].notna()] if "launch_shift" in g.columns else g.iloc[0:0]
        if len(moved):
            row["launch_moved_rate"] = float((moved["launch_shift"] != 0).mean())
        if len(eff) >= 3:
            slope, _ = np.polyfit(eff["dose"], eff["realized"], 1)
            row["fidelity_slope"] = float(slope)
            row["measure_resid_sd_deg"] = float(np.std(eff["realized"] - eff["dose"] * slope, ddof=1))
        row["effective_trials"] = f"{len(eff)}/{int((g['dose'] != 0).sum())}"
        for sign, label in ((+1, "up"), (-1, "down")):
            sub = g[(np.sign(g["dose"]) == sign) & (g["effective"])]
            det = sub.groupby("dose")["score"].apply(lambda s: float((s < FLAG_BELOW).mean()))
            ok = [abs(d) for d, r in det.items() if r >= DETECT_TARGET]
            row[f"MDE_{label}_deg"] = float(min(ok)) if ok else float("inf")
            for d, r in det.items():
                row[f"detect_{label}_{abs(int(d))}"] = round(r, 2)
        x20 = g[(g["dose"].abs() == 20) & (g["effective"])]
        row["crosstalk_drop_at_20"] = float(x20["other_primary_drop"].mean()) if len(x20) else float("nan")
        rows.append(row)
    return pd.DataFrame(rows).round(3)


# ----------------------------------------------------------------------------
# Chạy thực nghiệm
# ----------------------------------------------------------------------------
def run(args) -> Tuple[pd.DataFrame, List[str]]:
    ev = NestedLosoEvaluator(
        sport=args.sport, phases_to_evaluate=args.phases, holdout_strategy=args.holdout_strategy,
        output_dir=args.output_dir, raw_video_dir=args.raw_video_dir, phases_dir=args.phases_dir,
        pose_cache_dir=args.pose_cache_dir, config_dir=args.config_dir,
        statistical_method=args.statistical_method, make_plots=False,
        pose_extractor=L._load_callable(args.pose_extractor) if args.pose_extractor else None,
    )
    clips = ev._prepare_data()
    ev._validate_folds(clips)
    folds: Dict[str, List[Any]] = {}
    for c in clips:
        folds.setdefault(c.fold_id, []).append(c)

    rows: List[Dict[str, Any]] = []
    for fold_id, hold in sorted(folds.items()):
        ref = [c for c in clips if c.fold_id != fold_id]
        models, _ = ev._build_reference_models(ref)
        for cd in hold:
            if cd.load_error:
                continue
            poses, fps = ev.pose_loader.load(cd.record)
            ranges = L.parse_phase_ranges(cd.record.phases_path)
            override = L.read_front_leg_override(cd.record.phases_path)
            for phase, key, kind, arg in TARGETS:
                model = models.get(phase)
                if phase not in ev.score_phases or phase not in ranges or model is None:
                    continue
                a, b = ranges[phase]
                sub = [pf for pf in poses if a <= pf.frame_idx <= b]
                if len(sub) < ev.min_phase_frames:
                    continue
                front = dominant_front(sub, override)
                if kind == "knee" and front is None:
                    ev.warnings.append(f"[skip] {cd.clip_id} {key}: chưa xác định được chân trước "
                                       "-> đặt front_leg_override trong phases.json rồi chạy lại")
                    continue
                scorer = build_scorer(ev.plugin, L.SCORER_PHASE[phase], int(round(fps)))
                base_val, base_scores, base_launch = float("nan"), {}, float("nan")
                src = cd.bundles.get(phase)
                low_res = bool((getattr(src, "quality_flags", None) or {}).get("low_resolution"))
                for dose in sorted(set(args.doses) | {0.0}, key=lambda d: (d != 0, d)):   # dose 0 trước
                    try:
                        bundle = ev._get_extractor().extract(
                            perturb(sub, kind, arg, front, dose), fps=fps,
                            phase=L.ENGINE_PHASE[phase], front_side_hint=front)
                        report = scorer.score(bundle, model)
                    except Exception as e:                      # noqa: BLE001
                        ev.warnings.append(f"[perturb] {cd.clip_id} {key} {dose}: {type(e).__name__}: {e}")
                        continue
                    fs = report.get(key)
                    if fs is None or not np.isfinite(fs.student_value):
                        continue
                    primary = {f.feature_key: f.score_0_100 for f in report.feature_scores
                               if f.level == "PRIMARY" and np.isfinite(f.score_0_100)}
                    ss = getattr(bundle, "sprint_start_summary", None)
                    launch = float(ss.launch_frame_idx) if ss is not None else float("nan")
                    if dose == 0:
                        base_val, base_scores, base_launch = fs.student_value, primary, launch
                    realized = fs.student_value - base_val
                    others = [base_scores[k] - v for k, v in primary.items() if k != key and k in base_scores]
                    rows.append({
                        "clip_id": cd.clip_id, "fold_id": fold_id, "phase": phase, "feature_key": key,
                        "dose": float(dose), "realized": float(realized), "score": float(fs.score_0_100),
                        # hợp lệ: đúng CHIỀU và đạt >= 50% mức danh nghĩa (góc không dấu có thể bị kẹp ở 0°/180°)
                        "effective": bool(dose != 0 and realized * dose > 0
                                          and abs(realized) >= EFFECT_MIN_RATIO * abs(dose)),
                        "other_primary_drop": float(np.mean(others)) if others else float("nan"),
                        "low_res": low_res, "front_used": front,
                        "launch_shift": (launch - base_launch) if np.isfinite(launch) and np.isfinite(base_launch)
                                        else float("nan"),
                    })
    return pd.DataFrame(rows), list(ev.warnings)


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = L.build_arg_parser()
    p.add_argument("--doses", nargs="+", type=float, default=[-30, -20, -10, 0, 10, 20, 30],
                   help="mức thay đổi góc mong muốn (độ), dương = tăng góc")
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--output-dir" not in argv:
        argv += ["--output-dir", "output/perturbation"]
    args = p.parse_args(argv)
    for need in (L.EVAL_STATIC, L.EVAL_SPRINT):
        if need not in args.phases:
            p.error(f"--phases phải gồm '{need}'")

    trials, warns = run(args)
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    if trials.empty:
        print("Không có trial nào chạy được (kiểm tra pose cache, phases.json, cảnh báo trong log).")
        return 2
    trials.round(3).to_csv(out / "perturbation_trials.csv", index=False, encoding="utf-8")
    summary = summarize(trials)
    summary.to_csv(out / "perturbation_summary.csv", index=False, encoding="utf-8")
    pd.set_option("display.width", 200, "display.max_columns", 30)
    print("\n=== Kiểm thử nhiễu loạn tổng hợp (LOSO lồng) ===")
    print(summary.to_string(index=False))
    print("\nĐọc kết quả: fidelity_slope ~1 | measure_resid_sd_deg = nhiễu đo | "
          "MDE_* = lệch nhỏ nhất bị bắt >=80% | false_alarm_rate thấp | crosstalk ~0")
    skipped = sorted({w.split()[1] for w in warns if w.startswith("[skip]")})
    if skipped:
        print(f"\n!! {len(skipped)} clip bị BỎ khỏi phép thử gối do chưa rõ chân trước: {', '.join(skipped)}")
        print("   Kết quả knee_front/knee_back CHỈ đúng cho các clip còn lại (thiên lệch về clip dễ).")
    print(f"\nCảnh báo/lỗi bị bỏ qua khi chạy: {len(warns)} (xem đầy đủ trong perturbation_warnings.txt)")
    for w in warns[:15]:
        print("  ", w)
    (out / "perturbation_warnings.txt").write_text("\n".join(warns), encoding="utf-8")
    print("Kết quả:", out.resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())