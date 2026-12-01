"""Tạo data/labels.jsonl GIẢ (2 người chấm) từ điểm hệ thống + nhiễu — chỉ để smoke test A1/A3/F2."""
from __future__ import annotations
import argparse, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "assessment"))
import numpy as np
from assess_lib import env, scoring, clips as C
from stage1_data.data_labeling import Annotation, LabelStore

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="data/labels.jsonl"); ap.add_argument("--seed", type=int, default=1)
a = ap.parse_args(); env.setup(); rng = np.random.default_rng(a.seed)
p = Path(a.out); p.unlink(missing_ok=True)
store = LabelStore(str(p))
cl = C.discover("all"); runs = scoring.run_all(cl, allow_extract=False, verbose=False)
for ann in ("HLV_A", "HLV_B"):
    bias = rng.normal(0, 2)
    for s, r in runs.items():
        if not np.isfinite(r.overall): continue
        ov = float(np.clip(r.overall + bias + rng.normal(0, 4) - (25 if r.group == "trainee" else 0), 0, 100))
        ps = {k: float(np.clip(v + rng.normal(0, 5), 0, 100)) for k, v in r.phase_scores.items() if k in C.PHASES and np.isfinite(v)}
        tags = [f"{ph}.{k}:low" for ph, d in r.features.items() if ph in C.PHASES for k, f in d.items()
                if not f["info"] and np.isfinite(f["score"]) and f["score"] < 60 and rng.random() < 0.8]
        m = C.STEM_RE.match(s)
        store.add(Annotation(video_id=s, subject_id=m.group(2), subject_role=m.group(1).lower(), sport="sprint_start",
                             annotator_id=ann, phase="combined", overall_score=ov, phase_scores=ps, error_tags=tags))
print("labels:", p)
