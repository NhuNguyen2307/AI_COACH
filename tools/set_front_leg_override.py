# -*- coding: utf-8 -*-
"""Ghi front_leg_override vao *.phases.json (co sao luu). Vi du:
   python tools\\set_front_leg_override.py HLV04=left HLV06=right
   python tools\\set_front_leg_override.py --dry-run HLV04=left"""
import sys, json, shutil, pathlib, datetime
args = [x for x in sys.argv[1:] if not x.startswith("--")]
dry = "--dry-run" in sys.argv
PH = pathlib.Path("data/phases")
if not args: sys.exit("Thieu doi so, vi du: HLV04=left")
bk = pathlib.Path("_backup") / ("phases_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
for item in args:
    if "=" not in item: sys.exit(f"Sai dinh dang '{item}' (can HLV04=left)")
    clip, side = item.split("=", 1); side = side.strip().lower()
    if side not in ("left", "right"): sys.exit(f"'{item}': gia tri chi duoc la left hoac right")
    stem = clip if clip.startswith(("coach_", "trainee_")) else f"coach_{clip}_running_v001"
    p = PH / f"{stem}.phases.json"
    if not p.exists(): sys.exit(f"Khong thay {p}")
    d = json.loads(p.read_text(encoding="utf-8-sig"))
    old = d.get("front_leg_override")
    print(f"{stem}: {old} -> {side}" + ("  (dry-run)" if dry else ""))
    if dry: continue
    bk.mkdir(parents=True, exist_ok=True); shutil.copy2(p, bk / p.name)
    d["front_leg_override"] = side
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(p)
if not dry: print("Da sao luu ban goc vao", bk)
