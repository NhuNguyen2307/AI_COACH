#!/usr/bin/env python3
"""Compare the 11 trainee AI scores with two coach CSV forms.

Reads the anonymized HLV_A/HLV_B sheets, PRIVATE_MAPPING.csv, the existing AI
summary CSV, and findings saved by gui_app in app_data/ai_coach.db. Writes
joined score and error-audit tables. Measurement/data warnings are kept apart
from AI findings classified as technique errors.
"""
from __future__ import annotations

import csv
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "assessment"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from assess_lib import stats as S  # noqa: E402


FORM_DIR = ROOT / "diemchamtayHV" / "GUI_HLV"
MAP_FILE = ROOT / "diemchamtayHV" / "NOI_BO_KHONG_GUI" / "PRIVATE_MAPPING.csv"
AI_FILE = ROOT / "output" / "fileimportant" / "bao_cao_11_TRAINE" / "report" / "00_TONG_HOP.csv"
OUT_DIR = ROOT / "output" / "validity" / "trainee11"
DB_FILE = ROOT / "app_data" / "ai_coach.db"
PHASES = ("vao_cho", "static", "sprint_start")
AI_WARN_SCORE = 60.0


def read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy: {path}")
    frame = pd.read_csv(path, encoding="utf-8-sig", dtype=str)
    frame.columns = [str(c).strip() for c in frame.columns]
    if "code" in frame.columns:
        frame["code"] = frame["code"].astype(str).str.strip()
    return frame


def num(value, field: str, code: str, required: bool = False):
    if value is None or pd.isna(value) or str(value).strip() == "":
        if required:
            raise ValueError(f"Thiếu {field} ở mã {code}")
        return np.nan
    out = float(str(value).strip().replace(",", "."))
    if not 0 <= out <= 100:
        raise ValueError(f"{field}={out} ngoài [0,100] ở mã {code}")
    return out


def paired_metrics(system, reference):
    x, y = S.finite_pair(system, reference)
    if len(x) == 0:
        return {"n": 0, "mae": np.nan, "rmse": np.nan, "bias": np.nan,
                "ccc": np.nan, "spearman": np.nan}
    err = S.error_metrics(x, y)
    rho, _ = S.spearman(x, y)
    return {"n": int(len(x)), "mae": err["mae"], "rmse": err["rmse"],
            "bias": err["bias"], "ccc": S.lin_ccc(x, y), "spearman": rho}


def fmt(x):
    return "—" if not np.isfinite(x) else f"{x:.3f}"


def split_tags(value):
    if value is None or pd.isna(value):
        return set()
    return {x.strip() for x in str(value).split("|") if x.strip()}


def read_gui_findings(source_filename: str):
    """Read saved GUI findings; only technique_error is treated as an AI error tag."""
    if not DB_FILE.exists():
        raise FileNotFoundError(f"Không tìm thấy database GUI: {DB_FILE}")
    con = sqlite3.connect(f"file:{DB_FILE.as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        sessions = con.execute(
            "SELECT id, session_uid FROM sessions WHERE lower(input_file_name)=lower(?) ORDER BY scored_at DESC",
            (source_filename,),
        ).fetchall()
        if not sessions:
            raise ValueError(f"Không có session GUI cho video {source_filename}")
        sid = sessions[0]["id"]
        findings = con.execute(
            "SELECT phase, feature_key, student_value, reference_center, score, error_type "
            "FROM session_findings WHERE session_id=? ORDER BY id",
            (sid,),
        ).fetchall()
        technique, measurement, insufficient = [], [], []
        for f in findings:
            tag = None
            if f["student_value"] is not None and f["reference_center"] is not None:
                direction = "low" if f["student_value"] < f["reference_center"] else "high"
                tag = f"{f['phase']}.{f['feature_key']}:{direction}"
            et = f["error_type"] or ""
            if et == "technique_error" and f["score"] is not None and f["score"] < AI_WARN_SCORE and tag:
                technique.append(tag)
            elif et == "measurement_error" and f["score"] is not None and f["score"] < AI_WARN_SCORE:
                measurement.append(tag or f"{f['phase']}.{f['feature_key']}")
            elif et == "insufficient_data":
                insufficient.append(f"{f['phase']}.{f['feature_key']}")
        return {"session_uid": sessions[0]["session_uid"], "technique": set(technique),
                "measurement": set(measurement), "insufficient": set(insufficient)}
    finally:
        con.close()


def main() -> int:
    a = read_csv(FORM_DIR / "HLV_A.csv")
    b = read_csv(FORM_DIR / "HLV_B.csv")
    mapping = read_csv(MAP_FILE)
    ai = read_csv(AI_FILE)

    for name, frame in (("HLV_A", a), ("HLV_B", b)):
        required = {"code", "overall_score", *PHASES}
        missing = required - set(frame.columns)
        if missing:
            raise ValueError(f"{name} thiếu cột: {sorted(missing)}")
        if frame["code"].duplicated().any():
            raise ValueError(f"{name} có mã video trùng")

    for name, frame, key in (("mapping", mapping, "code"), ("AI summary", ai, "clip")):
        if key not in frame.columns:
            raise ValueError(f"{name} thiếu cột {key}")
        if frame[key].duplicated().any():
            raise ValueError(f"{name} có mã bị trùng ở cột {key}")

    if "source_stem" not in mapping.columns:
        raise ValueError("Mapping thiếu cột source_stem")
    source_to_code = dict(zip(mapping["source_stem"].astype(str).str.strip(), mapping["code"].astype(str).str.strip()))
    ai["clip"] = ai["clip"].astype(str).str.strip()
    ai["code"] = ai["clip"].map(source_to_code)
    if ai["code"].isna().any():
        missed = ai.loc[ai["code"].isna(), "clip"].tolist()
        raise ValueError(f"Không nối được các clip AI vào mapping: {missed}")

    a_idx, b_idx, ai_idx = (x.set_index("code") for x in (a, b, ai))
    codes = [str(x).strip() for x in mapping["code"].tolist()]
    if len(codes) != 11 or len(set(codes)) != 11:
        raise ValueError(f"Mapping cần đúng 11 mã riêng biệt, hiện có {len(set(codes))}")
    missing_a = sorted(set(codes) - set(a_idx.index))
    missing_b = sorted(set(codes) - set(b_idx.index))
    missing_ai = sorted(set(codes) - set(ai_idx.index))
    if missing_a or missing_b or missing_ai:
        raise ValueError(f"Thiếu mã: HLV_A={missing_a}; HLV_B={missing_b}; AI={missing_ai}")

    rows, error_rows = [], []
    for code in codes:
        map_row = mapping.loc[mapping["code"].astype(str).str.strip() == code].iloc[0]
        src = str(map_row["source_stem"]).strip()
        source_filename = str(map_row["source_filename"]).strip()
        row = {"code": code, "source_stem": src}
        for label, data in (("hlv_a", a_idx.loc[code]), ("hlv_b", b_idx.loc[code])):
            for field in ("overall_score", *PHASES):
                row[f"{label}_{field}"] = num(data[field], field, code, required=(field == "overall_score"))
        ai_row = ai_idx.loc[code]
        for field in ("overall", *(f"{p}.score" for p in PHASES)):
            row[f"ai_{field.replace('.', '_')}"] = num(ai_row.get(field), field, code)
        for field in ("overall_score", *PHASES):
            row[f"hlv_mean_{field}"] = np.nanmean([row[f"hlv_a_{field}"], row[f"hlv_b_{field}"]])
        rows.append(row)

        tags_a = split_tags(a_idx.loc[code].get("error_tags", ""))
        tags_b = split_tags(b_idx.loc[code].get("error_tags", ""))
        common = tags_a & tags_b
        disagreement = tags_a ^ tags_b
        findings = read_gui_findings(source_filename)
        hit = findings["technique"] & common
        missed = common - findings["technique"]
        unconfirmed = findings["technique"] - common
        error_rows.append({
            "code": code, "source_stem": src, "gui_session": findings["session_uid"],
            "hlv_a_tags": " | ".join(sorted(tags_a)), "hlv_b_tags": " | ".join(sorted(tags_b)),
            "hlv_both_agree_tags": " | ".join(sorted(common)),
            "hlv_disagreement_tags": " | ".join(sorted(disagreement)),
            "ai_technique_error_tags": " | ".join(sorted(findings["technique"])),
            "ai_hits_both_hlv": " | ".join(sorted(hit)),
            "ai_missed_both_hlv": " | ".join(sorted(missed)),
            "ai_not_confirmed_by_both": " | ".join(sorted(unconfirmed)),
            "ai_measurement_warnings": " | ".join(sorted(findings["measurement"])),
            "ai_insufficient_data": " | ".join(sorted(findings["insufficient"])),
        })

    joined = pd.DataFrame(rows)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    joined.to_csv(OUT_DIR / "trainee11_joined_scores.csv", index=False, encoding="utf-8-sig")

    result = ["ĐỐI CHIẾU ĐIỂM AI VỚI HAI HLV — 11 VIDEO HỌC VIÊN", "",
              "AI trừ điểm tham chiếu (trung bình HLV) là bias: số dương nghĩa AI chấm cao hơn.",
              "Các chỉ số chỉ mô tả 11 video này; không diễn giải thành phần trăm chính xác.", ""]
    metric_rows = []
    for label, col in (("Tổng", "overall_score"), *((p, p) for p in PHASES)):
        a_scores = joined[f"hlv_a_{col}"].to_numpy(float)
        b_scores = joined[f"hlv_b_{col}"].to_numpy(float)
        human_mean = joined[f"hlv_mean_{col}"].to_numpy(float)
        ai_col = "ai_overall" if col == "overall_score" else f"ai_{col}_score"
        ai_scores = joined[ai_col].to_numpy(float)
        valid_h = np.isfinite(a_scores) & np.isfinite(b_scores)
        h = {"mae": float(np.mean(np.abs(a_scores[valid_h] - b_scores[valid_h]))) if valid_h.any() else np.nan,
             "icc": S.icc_matrix(np.column_stack([a_scores[valid_h], b_scores[valid_h]]), "ICC2_1") if valid_h.sum() >= 3 else np.nan}
        m = paired_metrics(ai_scores, human_mean)
        metric_rows.append({"hạng_mục": label, "HLV_n": int(valid_h.sum()), "HLV_MAE": h["mae"], "HLV_ICC2_1": h["icc"], **{f"AI_{k}": v for k, v in m.items()}})
        result.append(f"{label}: HLV đồng thuận — MAE={fmt(h['mae'])}, ICC(2,1)={fmt(h['icc'])}; "
                      f"AI so với TB HLV — n={m['n']}, MAE={fmt(m['mae'])}, RMSE={fmt(m['rmse'])}, "
                      f"bias={fmt(m['bias'])}, CCC={fmt(m['ccc'])}, Spearman={fmt(m['spearman'])}")

    pd.DataFrame(metric_rows).to_csv(OUT_DIR / "trainee11_metrics.csv", index=False, encoding="utf-8-sig")
    err_df = pd.DataFrame(error_rows)
    err_df.to_csv(OUT_DIR / "trainee11_error_audit.csv", index=False, encoding="utf-8-sig")
    common_count = sum(len(split_tags(x)) for x in err_df["hlv_both_agree_tags"])
    hit_count = sum(len(split_tags(x)) for x in err_df["ai_hits_both_hlv"])
    ai_tech_count = sum(len(split_tags(x)) for x in err_df["ai_technique_error_tags"])
    union_count = sum(len(split_tags(r["hlv_a_tags"]) | split_tags(r["hlv_b_tags"])) for r in error_rows)
    precision = hit_count / ai_tech_count if ai_tech_count else np.nan
    recall = hit_count / common_count if common_count else np.nan
    hlv_tag_agreement = common_count / union_count if union_count else np.nan
    measurement_count = sum(len(split_tags(r["ai_measurement_warnings"])) for r in error_rows)
    measurement_videos = sum(bool(split_tags(r["ai_measurement_warnings"])) for r in error_rows)
    insufficient_count = sum(len(split_tags(r["ai_insufficient_data"])) for r in error_rows)
    insufficient_videos = sum(bool(split_tags(r["ai_insufficient_data"])) for r in error_rows)
    result += ["", f"Đối chiếu lỗi: hai HLV cùng đánh dấu {common_count} tag; AI bắt đúng {hit_count}; "
               f"AI có {ai_tech_count} tag kỹ thuật. Precision={fmt(precision)}, recall={fmt(recall)}.",
               f"Tỉ lệ tag trùng giữa hai HLV (Jaccard gộp)={fmt(hlv_tag_agreement)}.",
               f"AI có {measurement_count} cảnh báo measurement_error trên {measurement_videos}/11 video; "
               f"{insufficient_count} mục insufficient_data trên {insufficient_videos}/11 video.",
               "Chỉ tính lỗi AI phân loại technique_error. Cảnh báo measurement_error và insufficient_data được liệt kê riêng; không xem chúng là lỗi kỹ thuật chắc chắn của học viên.",
               "Tag chỉ được coi là nhãn HLV đồng thuận khi CẢ HAI HLV ghi đúng cùng pha, chỉ số và hướng low/high.",
               f"Bảng ghép từng video: {OUT_DIR / 'trainee11_joined_scores.csv'}",
               f"Bảng chỉ số: {OUT_DIR / 'trainee11_metrics.csv'}",
               f"Bảng kiểm tra lỗi: {OUT_DIR / 'trainee11_error_audit.csv'}"]
    (OUT_DIR / "trainee11_summary.txt").write_text("\n".join(result), encoding="utf-8")
    print("\n".join(result))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"LỖI: {exc}", file=sys.stderr)
        raise SystemExit(2)
