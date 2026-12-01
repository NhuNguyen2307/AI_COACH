# -*- coding: utf-8 -*-
"""HLV_RERUN_V1 - chay lai app_demo.py cho tat ca clip HLV (video that + file pha co san),
roi xuat bao cao .txt tung HLV va bang tong hop.

  python tools\\hlv_rerun.py run    [--out output\\hlv_rerun] [--only HLV01 HLV02] [--force] [--timeout 1800]
  python tools\\hlv_rerun.py report [--out output\\hlv_rerun]

'run'   : goi `python -m demo.app_demo --mode video --sport sprint_start --video V --phases P --output-json J --output-report T`
          cho tung clip. Pose duoc trich lai tu VIDEO (khong doc pose cache). Khong sua YAML; dung ngay neu MD5 YAML doi.
'report': doc cac file JSON, doi chieu khoang dat/tolerance trong YAML, ghi <out>\\report\\<clip>.txt,
          00_TONG_HOP.csv va 00_THONG_KE.txt (gia tri trung vi, P10/P90, ti le HLV nam trong khoang)."""
import sys, os, re, csv, json, time, math, hashlib, pathlib, argparse, subprocess
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("cmd", choices=["run", "report"])
ap.add_argument("--out", default="output/hlv_rerun")
ap.add_argument("--yaml", default="config/sport_configs/sprint_start.yaml")
ap.add_argument("--phases-dir", default="data/phases")
ap.add_argument("--video-dir", default="data/raw_videos")
ap.add_argument("--only", nargs="*", default=None, help="vd: HLV01 HLV022")
ap.add_argument("--force", action="store_true")
ap.add_argument("--timeout", type=int, default=1800)
a = ap.parse_args()

OUT = pathlib.Path(a.out); YAML = pathlib.Path(a.yaml)
md5 = lambda p: hashlib.md5(pathlib.Path(p).read_bytes()).hexdigest().upper()
stem_of = lambda c: c if c.startswith("coach_") else f"coach_{c}_running_v001"

def clips():
    stems = sorted(p.name[:-len(".phases.json")] for p in pathlib.Path(a.phases_dir).glob("coach_*.phases.json"))
    if a.only: want = {stem_of(c) for c in a.only}; stems = [s for s in stems if s in want]
    return stems

def find_video(stem):
    for ext in ("mp4", "MP4", "mov", "MOV"):
        h = list(pathlib.Path(a.video_dir).rglob(f"{stem}.{ext}"))
        if h: return h[0]
    return None

# ------------------------------------------------------------------ RUN
def cmd_run():
    if not YAML.exists(): sys.exit(f"Khong thay {YAML}")
    y0 = md5(YAML); (OUT / "logs").mkdir(parents=True, exist_ok=True)
    print(f"YAML: {YAML} | MD5 = {y0}"); rows = []; env = dict(os.environ, PYTHONPATH=os.getcwd(), PYTHONIOENCODING="utf-8")
    sl = clips()
    if not sl: sys.exit("Khong co file coach_*.phases.json trong " + a.phases_dir)
    old = {}
    if (OUT / "run_manifest.csv").exists():
        old = {r["stem"]: r for r in csv.DictReader(open(OUT / "run_manifest.csv", encoding="utf-8"))}
    print(f"So clip: {len(sl)} | thu muc ket qua: {OUT}")
    for i, stem in enumerate(sl, 1):
        vid = find_video(stem); ph = pathlib.Path(a.phases_dir) / f"{stem}.phases.json"; js = OUT / f"{stem}.json"; tx = OUT / f"{stem}.txt"
        try: ov = json.loads(ph.read_text(encoding="utf-8-sig")).get("front_leg_override")
        except Exception: ov = "?"
        row = dict(stem=stem, status="", seconds="", returncode="", yaml_md5=y0, front_leg_override=ov, video=str(vid or ""), phases=str(ph))
        if vid is None: row["status"] = "THIEU_VIDEO"; rows.append(row); print(f"[{i}/{len(sl)}] {stem}: THIEU VIDEO"); continue
        if js.exists() and not a.force:
            row = old.get(stem) or dict(row, status="DA_CO(bo qua)"); rows.append(row); print(f"[{i}/{len(sl)}] {stem}: da co ket qua, bo qua (dung --force de chay lai)"); continue
        cmd = [sys.executable, "-m", "demo.app_demo", "--mode", "video", "--sport", "sprint_start", "--video", str(vid),
               "--phases", str(ph), "--output-json", str(js), "--output-report", str(tx)]
        t0 = time.time()
        try:
            r = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=a.timeout)
            rc, so, se = r.returncode, r.stdout, r.stderr
        except subprocess.TimeoutExpired as e:
            rc, so, se = -9, "", f"TIMEOUT sau {a.timeout}s"
        dt = time.time() - t0
        (OUT / "logs" / f"{stem}.log").write_text(f"CMD: {' '.join(cmd)}\nRETURNCODE: {rc}\n--- STDOUT ---\n{so}\n--- STDERR ---\n{se}\n", encoding="utf-8")
        ok = rc == 0 and js.exists()
        row.update(status="OK" if ok else "LOI", seconds=f"{dt:.0f}", returncode=rc); rows.append(row)
        print(f"[{i}/{len(sl)}] {stem}: {'OK' if ok else 'LOI (xem logs)'} ({dt:.0f}s)")
        if md5(YAML) != y0: sys.exit(f"!!! YAML da bi doi trong luc chay (MD5 {md5(YAML)}). DUNG.")
    with open(OUT / "run_manifest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    n_ok = sum(r["status"] == "OK" for r in rows)
    print(f"\nXong: {n_ok} OK / {len(rows)} clip. Bang: {OUT / 'run_manifest.csv'} | YAML MD5 truoc = sau = {md5(YAML)}")

# ------------------------------------------------------------------ REPORT
def fin(x):
    try: return x is not None and math.isfinite(float(x))
    except Exception: return False

def cmd_report():
    import yaml
    Y = yaml.safe_load(YAML.read_text(encoding="utf-8-sig")); ymd5 = md5(YAML)
    ranges = {ph: {r["feature_key"]: (float(r["min"]), float(r["max"]), r.get("unit", "")) for r in lst}
              for ph, lst in (Y.get("fixed_reference_ranges") or {}).items()}
    specs = Y.get("feature_specs", {}); tol = Y.get("tolerance", {}); tol_def = float(tol.get("default", 12.0)); tol_ov = tol.get("overrides", {}) or {}
    pw = Y.get("phase_weights", {})
    files = sorted(OUT.glob("coach_*.json"))
    if not files: sys.exit(f"Khong co file JSON trong {OUT}. Chay 'run' truoc.")
    (OUT / "report").mkdir(exist_ok=True); wide = []; per = {}
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8")); stem = f.stem
        ph = pathlib.Path(a.phases_dir) / f"{stem}.phases.json"
        try: ov = json.loads(ph.read_text(encoding="utf-8-sig")).get("front_leg_override")
        except Exception: ov = None
        L = [f"BAO CAO {stem}", f"YAML MD5: {ymd5}   (YAML dung de doi chieu khoang dat; gia tri do va diem lay tu ket qua app_demo)",
             f"front_leg_override: {ov}", f"Diem tong: {d.get('overall_score')}   do tin cay: {d.get('score_confidence')}",
             f"Co chat luong: {d.get('quality_flags')}", ""]
        row = dict(clip=stem, front_leg_override=ov, overall=d.get("overall_score"), confidence=d.get("score_confidence"),
                   low_resolution=(d.get("quality_flags") or {}).get("low_resolution"))
        order = d.get("sub_phase_order") or list((d.get("sub_phases") or {}).keys())
        for phase in order:
            sp = (d.get("sub_phases") or {}).get(phase, {})
            L.append("=" * 100); L.append(f"PHA {phase}  (trong so {pw.get(phase, '?')})  | cham diem: {sp.get('is_scored')}  | diem pha: {sp.get('score', 'n/a')}")
            if sp.get("skip_reason"): L.append(f"  Ly do khong cham: {sp['skip_reason']}")
            fs = sp.get("feature_scores") or []
            if fs:
                L.append(f"  {'chi so':28s}{'muc':>10s}{'khoang dat':>16s}{'tol':>6s}{'gia tri do':>12s}{'diem':>8s}  trang thai")
            for x in fs:
                k = x["feature_key"]; v = x.get("student_value"); lo_hi = ranges.get(phase, {}).get(k)
                t = tol_ov.get(k, tol_def); lvl = x.get("level") or (specs.get(phase, {}).get(k, {}) or {}).get("level", "")
                if lo_hi and fin(v):
                    lo, hi, _ = lo_hi; dv = 0.0 if lo <= v <= hi else (lo - v if v < lo else v - hi); st = "TRONG" if dv == 0 else ("NGOAI -%.1f" % dv if v < lo else "NGOAI +%.1f" % dv)
                    rg = f"{lo:g}-{hi:g}"
                else:
                    st = "KHONG DO" if not fin(v) else ""; rg = f"{lo_hi[0]:g}-{lo_hi[1]:g}" if lo_hi else ""
                sc = x.get("score"); star = " *" if st.startswith("NGOAI") else ""
                L.append(f"  {k:28s}{str(lvl):>10s}{rg:>16s}{t:>6g}{(f'{v:.2f}' if fin(v) else 'NaN'):>12s}{(f'{sc:.1f}' if fin(sc) else '-'):>8s}  {st}{star}")
                row[f"{phase}.{k}"] = v if fin(v) else ""
                per.setdefault((phase, k), []).append((float(v) if fin(v) else math.nan, lo_hi))
            row[f"{phase}.score"] = sp.get("score", "")
        L += ["", "Luu y: gia tri pha 'static' dung ranh gioi pha hien tai, co the con lan tu the Vao cho. Diem pha/diem tong do app_demo tinh."]
        (OUT / "report" / f"{stem}.txt").write_text("\n".join(L), encoding="utf-8"); wide.append(row)
    cols = []; [cols.append(c) for r in wide for c in r if c not in cols]
    with open(OUT / "report" / "00_TONG_HOP.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(wide)
    S = [f"THONG KE TREN {len(files)} CLIP HLV   (YAML MD5 {ymd5})", "",
         f"{'pha.chi so':40s}{'n':>4s}{'trung vi':>10s}{'P10':>9s}{'P90':>9s}{'khoang dat':>14s}{'trong khoang':>14s}"]
    for (phase, k), vals in per.items():
        v = np.array([x[0] for x in vals]); v = v[np.isfinite(v)]; lo_hi = vals[0][1]
        if len(v) == 0: S.append(f"{phase + '.' + k:40s}{0:>4d}"); continue
        p10, p50, p90 = np.percentile(v, [10, 50, 90])
        rg = f"{lo_hi[0]:g}-{lo_hi[1]:g}" if lo_hi else ""
        inn = f"{int(((v >= lo_hi[0]) & (v <= lo_hi[1])).sum())}/{len(v)}" if lo_hi else ""
        S.append(f"{phase + '.' + k:40s}{len(v):>4d}{p50:>10.2f}{p10:>9.2f}{p90:>9.2f}{rg:>14s}{inn:>14s}")
    S += ["", "Khoang dat lay tu chinh cac clip HLV, nen ti le 'trong khoang' cao la dieu hien nhien, khong phai bang chung he thong cham dung."]
    (OUT / "report" / "00_THONG_KE.txt").write_text("\n".join(S), encoding="utf-8")
    print("\n".join(S)); print(f"\nDa ghi {len(files)} bao cao + bang tong hop vao {OUT / 'report'}")

(cmd_run if a.cmd == "run" else cmd_report)()
