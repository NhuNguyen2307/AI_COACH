#!/usr/bin/env python3
"""Phân tích phiếu chấm 2 HLV (+ điểm AI nếu có).
python analyze_coaches.py --a HLV_A.csv --b HLV_B.csv --vocab goi_HLV\\error_vocab.csv --out results
  (tuỳ chọn) --ai ai_scores.csv --mapping private\\_mapping.csv
ai_scores.csv: cột code (C001.. hoặc HLV015..), overall_score, vao_cho, static, sprint_start, [error_tags]
"""
import argparse, re, sys
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLS = ["overall_score", "vao_cho", "static", "sprint_start"]
rng = np.random.default_rng(2026)

def icc(x, y):
    d = np.column_stack([x, y]).astype(float); n, k = d.shape
    gm = d.mean(); rm = d.mean(1, keepdims=True); cm = d.mean(0, keepdims=True)
    msr = k*((rm-gm)**2).sum()/(n-1); msc = n*((cm-gm)**2).sum()/(k-1)
    mse = ((d-rm-cm+gm)**2).sum()/((n-1)*(k-1))
    return ((msr-mse)/(msr+(k-1)*mse+k*(msc-mse)/n), (msr-mse)/(msr+(k-1)*mse))

def icc_ci(x, y, B=2000):
    x, y = np.asarray(x, float), np.asarray(y, float); n = len(x); v = []
    for _ in range(B):
        i = rng.integers(0, n, n)
        if x[i].std() > 0 and y[i].std() > 0: v.append(icc(x[i], y[i])[0])
    return np.percentile(v, [2.5, 97.5]) if v else (np.nan, np.nan)

def kappa(a, b):
    a, b = np.asarray(a, int), np.asarray(b, int); po = (a == b).mean()
    pe = a.mean()*b.mean() + (1-a.mean())*(1-b.mean())
    return np.nan if pe == 1 else (po-pe)/(1-pe)

def load(path):
    df = pd.read_csv(path, encoding="utf-8-sig", sep=None, engine="python")
    df.columns = [c.strip() for c in df.columns]
    df["code"] = df["code"].astype(str).str.strip()
    return df

def tags(s):
    return {t.strip() for t in str(s).split(";") if t.strip() and str(s) != "nan"}

def validate(df, name, vocab, codes=None):
    errs = []
    need = ["code"] + COLS + ["error_tags", "notes"]
    miss = [c for c in need if c not in df.columns]
    if miss: errs.append(f"{name}: thiếu cột {miss}"); return errs
    if df["code"].duplicated().any(): errs.append(f"{name}: trùng code")
    if codes is not None and set(df["code"]) != set(codes): errs.append(f"{name}: tập code khác phiếu kia")
    for c in COLS:
        v = pd.to_numeric(df[c], errors="coerce")
        bad = df.loc[v.isna(), "code"].tolist()
        if bad: errs.append(f"{name}: cột {c} trống/không phải số ở {bad}")
        nonint = df.loc[v.notna() & (v != v.round()), "code"].tolist()
        if nonint: errs.append(f"{name}: cột {c} không phải số nguyên ở {nonint}")
        out = df.loc[v.notna() & ((v < 0) | (v > 100)), "code"].tolist()
        if out: errs.append(f"{name}: cột {c} ngoài 0-100 ở {out}")
    for _, r in df.iterrows():
        unk = tags(r["error_tags"]) - vocab
        if unk: errs.append(f"{name}: {r['code']} tag lạ {sorted(unk)}")
    return errs

def pair_stats(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    i21, i31 = icc(x, y); lo, hi = icc_ci(x, y)
    return dict(n=len(x), ICC21=i21, CI_lo=lo, CI_hi=hi, ICC31=i31,
                Spearman=pd.Series(x).corr(pd.Series(y), method="spearman"),
                MAE=np.abs(x-y).mean(), bias_x_minus_y=(x-y).mean(), within5=(np.abs(x-y) <= 5).mean())

def bland_altman(x, y, title, path):
    m, d = (x+y)/2, x-y; bias, sd = d.mean(), d.std(ddof=1)
    plt.figure(figsize=(5.5, 4)); plt.scatter(m, d, s=22)
    for yv, ls in ((bias, "-"), (bias+1.96*sd, "--"), (bias-1.96*sd, "--")): plt.axhline(yv, ls=ls, c="gray")
    plt.title(title); plt.xlabel("Trung bình 2 nguồn"); plt.ylabel("Hiệu"); plt.tight_layout(); plt.savefig(path, dpi=150); plt.close()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True); ap.add_argument("--b", required=True)
    ap.add_argument("--vocab", required=True); ap.add_argument("--out", default="results")
    ap.add_argument("--ai"); ap.add_argument("--mapping")
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

    vocab = set(pd.read_csv(a.vocab, encoding="utf-8-sig")["tag"])
    A, B = load(a.a), load(a.b)
    errs = validate(A, "HLV_A", vocab) + validate(B, "HLV_B", vocab, A["code"])
    if errs:
        print("PHIẾU CÓ LỖI, SỬA TRƯỚC KHI PHÂN TÍCH:"); [print(" -", e) for e in errs]; sys.exit(1)
    print(f"Kiểm tra phiếu: OK ({len(A)} video)")
    A, B = A.set_index("code").sort_index(), B.set_index("code").sort_index()
    rows = []
    for c in COLS:
        rows.append(dict(so_sanh="HLV_A ~ HLV_B", chi_so=c, **pair_stats(A[c], B[c])))
    bland_altman(A["overall_score"].values.astype(float), B["overall_score"].values.astype(float), "Bland-Altman: HLV A vs B (overall)", out/"bland_altman_A_B.png")

    ai = None
    if a.ai:
        ai = load(a.ai)
        if ai["code"].str.startswith("HLV").any():
            if not a.mapping: sys.exit("File AI dùng tên HLV: cần --mapping private\\_mapping.csv")
            mp = pd.read_csv(a.mapping, encoding="utf-8-sig")
            mp["hlv"] = mp["original_filename"].str.extract(r"coach_(HLV\d+)_")[0]
            ai["code"] = ai["code"].map(dict(zip(mp["hlv"], mp["code"])))
        ai = ai.dropna(subset=["code"]).set_index("code").sort_index()
        ai = ai.loc[ai.index.intersection(A.index)]
        for c in COLS:
            ok = pd.to_numeric(ai[c], errors="coerce").notna()
            idx = ai.index[ok]
            if len(idx) < 5: continue
            av = ai.loc[idx, c].astype(float)
            for nm, ref in (("AI ~ HLV_A", A.loc[idx, c]), ("AI ~ HLV_B", B.loc[idx, c]),
                            ("AI ~ TB(A,B)", (A.loc[idx, c]+B.loc[idx, c])/2)):
                rows.append(dict(so_sanh=nm, chi_so=c, **pair_stats(av, ref)))
        idx = ai.index[pd.to_numeric(ai["overall_score"], errors="coerce").notna()]
        bland_altman(ai.loc[idx, "overall_score"].astype(float).values,
                     ((A.loc[idx, "overall_score"]+B.loc[idx, "overall_score"])/2).values,
                     "Bland-Altman: AI vs TB(A,B) (overall)", out/"bland_altman_AI_TB.png")
    pd.DataFrame(rows).round(3).to_csv(out/"agreement_scores.csv", index=False, encoding="utf-8-sig")

    # Mã lỗi
    trows = []
    for t in sorted(vocab):
        ta = np.array([t in tags(x) for x in A["error_tags"]]); tb = np.array([t in tags(x) for x in B["error_tags"]])
        if ta.sum() + tb.sum() == 0: continue
        r = dict(tag=t, n_A=int(ta.sum()), n_B=int(tb.sum()), n_ca_hai=int((ta & tb).sum()),
                 kappa_AB=round(kappa(ta, tb), 3) if (ta.sum() >= 3 and tb.sum() >= 3) else "n<3")
        if ai is not None and "error_tags" in ai.columns:
            tai = np.array([t in tags(ai.loc[i, "error_tags"]) if i in ai.index else False for i in A.index])
            ref = ta & tb; tp = (tai & ref).sum()
            r.update(n_AI=int(tai.sum()), precision=round(tp/tai.sum(), 3) if tai.sum() else "", recall=round(tp/ref.sum(), 3) if ref.sum() else "")
        trows.append(r)
    pd.DataFrame(trows).to_csv(out/"error_tags_agreement.csv", index=False, encoding="utf-8-sig")

    # Ca lệch
    fl = pd.DataFrame({"code": A.index, "A": A["overall_score"].values, "B": B["overall_score"].values})
    fl["A-B"] = fl["A"]-fl["B"]
    if ai is not None: fl["AI"] = ai["overall_score"].reindex(A.index).values; fl["AI-TB"] = fl["AI"]-(fl["A"]+fl["B"])/2
    mask = fl["A-B"].abs() > 15
    if ai is not None: mask |= fl["AI-TB"].abs() > 15
    fl[mask].to_csv(out/"flagged_videos.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    print(f"\nCa lệch >15 điểm: {int(mask.sum())} video -> flagged_videos.csv")
    print("Đã ghi:", ", ".join(p.name for p in sorted(out.iterdir())))

if __name__ == "__main__": main()
