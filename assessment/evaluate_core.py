"""Đánh giá đầu ra đã lưu của app_demo và hai phiếu độc lập V3.2."""
from pathlib import Path
import argparse
import json
import hashlib
import re

import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PHASES = {"Vào chỗ": "vao_cho", "Sẵn sàng": "static", "Bộc phát": "sprint_start"}
NAMES = {"Góc gối chân trước":"knee_front_angle", "Góc gối chân sau":"knee_back_angle",
         "Độ cao hông so với vai":"hip_above_shoulder_norm", "Độ rộng hai tay / vai":"wrist_width_ratio"}
CODES = {f"V{i:03}" for i in range(1, 12)}


def feedback(path):
    alerts = {}
    phase = None
    for line in path.read_text(encoding="utf8").splitlines():
        section = re.fullmatch(r"\[(vao_cho|static|sprint_start|drive_phase)\]", line)
        if section:
            phase = section[1]
        if line.startswith("✗") and phase in PHASES.values():
            m = re.match(r"✗ \[(.+)/[^\]]+\] ([^:]+):", line)
            if not m or m[2] not in NAMES or m[1] not in ("Lỗi kỹ thuật","Lỗi đo lường (pose/camera)"):
                raise ValueError(f"Kiểm tra ánh xạ phản hồi: {path.name}: {line}")
            direction = "Cao" if "cao hơn mức tham chiếu" in line else "Thấp" if "thấp hơn mức tham chiếu" in line else None
            if not direction:
                raise ValueError(line)
            alerts[phase,NAMES[m[2]]] = (m[1],direction)
    return alerts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=ROOT/"reports/app_demo_11HV_20261205_124739_013619")
    args = parser.parse_args()
    run = args.run_dir.resolve()
    out = HERE/"ket_qua_chinh"/run.name
    books = [pd.read_excel(ROOT/f"diemchamtayHV/GUI_HLV/Phieu_doc_lap_V32/HLV_{x}_V32.xlsx",sheet_name=None) for x in "AB"]
    rows, decisions = [], []
    for book in books:
        for name in PHASES:
            sheet = book[name].set_index("Mã video",verify_integrity=True)
            if set(sheet.index)!=CODES:
                raise ValueError(name)
            book[name]=sheet
    for code in sorted(CODES):
        data=json.loads((run/f"{code}.json").read_text(encoding="utf8"))
        # Older exports only recorded the alert type in the human-readable log.
        legacy = any(s.get("is_scored") and "findings" not in s for s in data["sub_phases"].values())
        alert = feedback(run/f"{code}.log") if legacy else {}
        totals=[0.,0.]
        for (name,key),weight in zip(PHASES.items(),(.3,.4,.3)):
            sub=data["sub_phases"][key]
            labels=[book[name].loc[code] for book in books]
            scores=[l["Điểm pha /100"] for l in labels]
            totals=[total+weight*score for total,score in zip(totals,scores)]
            rows.append([code,key,sub.get("score"),*scores])
            specs=books[0]["Tiêu chí"]
            features={f["feature_key"]:f for f in sub.get("feature_scores",[])}
            for finding in sub.get("findings", []):
                kinds = {"technique_error": "Lỗi kỹ thuật", "measurement_error": "Lỗi đo lường (pose/camera)"}
                if finding["status"] != "✗" or finding["error_type"] not in kinds:
                    continue
                key_name = finding["feature_key"]
                fs = features[key_name]
                direction = "Cao" if fs["student_value"] > fs["reference_center"] else "Thấp"
                alert[key, key_name] = kinds[finding["error_type"]], direction
            for _,item in specs[specs.iloc[:,0]==name].iterrows():
                title,feature=item.iloc[1],item.iloc[4]
                a,b=[l[title] for l in labels]
                kind,direction=alert.get((key,feature),("",""))
                f=features.get(feature,{})
                decisions.append([code,key,feature,a,b,pd.notna(f.get("student_value")),kind,direction])
        rows.append([code,"overall",data["overall_score"],*totals])
    out.mkdir(parents=True,exist_ok=True)
    scores=pd.DataFrame(rows,columns=["code","phase","AI","A","B"])
    scores["delta"]=scores.AI-(scores.A+scores.B)/2
    scores.to_csv(out/"diem.csv",index=False,encoding="utf-8-sig")
    lines=["# Đánh giá Sprint_start V3.2", "",f"Nguồn AI: reports/{run.name}. Hai phiếu V3.2, pha đã duyệt, chân trước đã xác nhận.","","| Pha | Số so được / 11 | MAE | Bias AI − TB HLV | Lệch ≤10 | AI đạt 100 / số AI có điểm |","|---|---:|---:|---:|---:|---:|"]
    for phase,g in scores.groupby("phase",sort=False):
        z=g.delta.dropna()
        lines.append(f"| {phase} | {len(z)}/11 | {z.abs().mean():.2f} | {z.mean():+.2f} | {(z.abs()<=10).sum()} | {(g.AI==100).sum()}/{g.AI.count()} |")
    z=scores.loc[scores.phase=="overall","delta"].dropna()
    lines.append(f"\nMục tiêu điểm tổng MAE ≤5 và ít nhất 9/11 clip lệch ≤10: {'ĐẠT' if z.abs().mean()<=5 and (z.abs()<=10).sum()>=9 else 'KHÔNG ĐẠT'}.")
    cells=pd.DataFrame(decisions,columns=["code","phase","feature","A","B","AI_measured","alert_type","direction"])
    cells.to_csv(out/"phan_hoi.csv",index=False,encoding="utf-8-sig")
    g=cells[cells.A.eq(cells.B)&cells.A.isin(["Cao","Thấp","Đạt"])&cells.AI_measured]
    pred=g.alert_type.eq("Lỗi kỹ thuật")
    truth=g.A.ne("Đạt")
    tp=(pred & g.direction.eq(g.A)).sum()
    lines.extend(["","## Phản hồi kỹ thuật",f"Đối chiếu {len(g)}/{len(cells)} lượt có số đo và hai HLV thống nhất. Cảnh báo chất lượng được tách theo loại app_demo in ra.",
                  f"Đúng chỉ số và hướng: {tp}. Số cảnh báo kỹ thuật: {pred.sum()}. Số lỗi HLV thống nhất: {truth.sum()}.",
                  f"Precision: {tp/pred.sum():.1%}." if pred.any() else "Precision: không xác định.",
                  f"Recall: {tp/truth.sum():.1%}." if truth.any() else "Recall: không xác định.",
                  f"Cảnh báo đo lường trong các lượt đối chiếu: {g.alert_type.str.startswith('Lỗi đo').sum()}."])
    legs=pd.read_excel(ROOT/"reports/front_leg_review_34/AI_nhan_dien_chan_truoc_34_video.xlsx").set_index("Mã video",verify_integrity=True)
    if set(legs.index)!=CODES|{f"C{i:03}" for i in range(1,24)}:
        raise ValueError("Thiếu mã video trong phiếu chân trước")
    lines+=["","## Gợi ý chân trước trước khi người dùng sửa"]
    for group,part in legs.groupby("Nhóm"):
        votes=part[["Lập trình viên nhận diện","Huấn luyện viên A nhận diện","Huấn luyện viên B nhận diện"]]
        for_side=votes.apply(lambda s:s.value_counts(),axis=1).reindex(columns=["Chân trái","Chân phải"]).fillna(0)
        valid=for_side.max(axis=1)>=2
        correct=part["AI nhận diện"].eq(for_side.idxmax(axis=1)) & valid
        lines.append(f"- {group}: đúng {correct.sum()}/{valid.sum()} video có nhãn đa số (tổng {len(part)}).")
    snapshot = run / "sprint_start.yaml"
    if snapshot.is_file():
        content = snapshot.read_bytes()
        rubric = yaml.safe_load(content.decode("utf-8-sig"))
        lines += ["", "## Phụ lục khoảng chấm theo cấu hình của lần chạy",
                  f"SHA-256 của {snapshot.name}: {hashlib.sha256(content).hexdigest()}",
                  "", "| Pha | Chỉ số | Cận dưới | Cận trên | Đơn vị |",
                  "|---|---|---:|---:|---|"]
        for phase, items in rubric["fixed_reference_ranges"].items():
            for item in items:
                lines.append(f"| {phase} | {item['feature_key']} | {item['min']} | {item['max']} | {item.get('unit', '')} |")
    path=out/"BAO_CAO.md"
    path.write_text("\n".join(lines)+"\n",encoding="utf8")
    print(path)


if __name__=="__main__":
    main()

