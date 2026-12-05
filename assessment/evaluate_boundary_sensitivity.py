"""Dịch riêng từng biên nội bộ trên bản sao; chấm lại từ pose của phiên đã duyệt."""
import argparse
import csv
from copy import deepcopy
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.pipeline import Pipeline
from render_overlay import load_pose_cache

PHASES = ("vao_cho", "static", "sprint_start", "drive_phase")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    args = parser.parse_args()
    pipe = Pipeline.from_config(str(ROOT / "config/system_config.yaml"), sport="sprint_start")
    rows = []
    with TemporaryDirectory() as tmp:
        for source in sorted(args.run_dir.glob("V*.phases.json")):
            original = json.loads(source.read_text(encoding="utf8"))
            code = source.name.split(".")[0]
            # Rebase the original GUI session path so a copied project also works.
            session = Path(original["review"]["source_file"].replace("\\", "/")).parent.name
            poses = load_pose_cache(str(ROOT / "app_data/sessions" / session / "pose.json"))
            def score(path):
                result = pipe.process_sprint_start_sequence(poses, original["fps"], video_id=code, phases_path=str(path))
                counted = tuple(p for p in PHASES[:3] if result.sub_phase_results[p].has_score())
                return result.overall_score, counted

            baseline, base_phases = score(source)
            for left, right in zip(PHASES, PHASES[1:]):
                for shift in (-5, -3, 3, 5):
                    data = deepcopy(original)
                    phases = data["reps"][0]["phases"]
                    a, b = phases[left], phases[right]
                    if a.get("absent") or b.get("absent") or a["end_frame"]+1 != b["start_frame"]:
                        raise ValueError(f"{code}: unsupported boundary {left}/{right}")
                    a["end_frame"] += shift
                    b["start_frame"] += shift
                    if a["end_frame"] < a["start_frame"] or b["end_frame"] < b["start_frame"]:
                        raise ValueError(f"{code}: shift would remove a phase")
                    data["phases"] = phases
                    path = Path(tmp) / f"{code}.phases.json"
                    path.write_text(json.dumps(data), encoding="utf8")
                    value, counted = score(path)
                    delta = value-baseline if counted == base_phases and math.isfinite(value-baseline) else None
                    rows.append([code, right, shift, baseline, value, ",".join(base_phases), ",".join(counted), delta])
            print(code, flush=True)
    out = ROOT / "assessment/ket_qua_chinh" / args.run_dir.name / "phase_sensitivity.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["code","boundary_start","shift_frames","baseline","shifted","baseline_phases","shifted_phases","delta_same_phases"])
        writer.writerows(rows)
    print(out)


if __name__ == "__main__":
    main()
