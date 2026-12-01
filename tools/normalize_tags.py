import sys, difflib, pandas as pd
from pathlib import Path
d, vocab_path = Path(sys.argv[1]), sys.argv[2]
v = pd.read_csv(vocab_path, encoding="utf-8-sig"); v.columns = [c.strip() for c in v.columns]
desc_col = next((c for c in v.columns if c != "tag"), None)
tags = set(v["tag"]); desc = {str(r[desc_col]).strip(): r["tag"] for _, r in v.iterrows()} if desc_col else {}
out = d / "normalized"; out.mkdir(exist_ok=True); fuzzy = {}; unknown = set()
def conv(tok):
    tok = tok.strip()
    if tok in tags: return tok
    if tok in desc: return desc[tok]
    m = difflib.get_close_matches(tok, list(desc), n=1, cutoff=0.6)
    if m: fuzzy[tok] = (m[0], desc[m[0]]); return desc[m[0]]
    unknown.add(tok); return tok
for n in ("HLV_A.csv", "HLV_B.csv"):
    x = pd.read_csv(d / n, encoding="utf-8-sig", sep=None, engine="python", dtype={"error_tags": object, "notes": object})
    x.columns = [c.strip() for c in x.columns]
    x["error_tags"] = x["error_tags"].apply(lambda s: "" if pd.isna(s) else ";".join(conv(t) for t in str(s).split(";") if t.strip()))
    x.to_csv(out / n, index=False, encoding="utf-8-sig")
print("Mo ta khop gan dung (KIEM TRA LAI):")
for k, (m, t) in fuzzy.items(): print(f"  '{k}'  ->  '{m}'  [{t}]")
print("Khong khop duoc:", sorted(unknown) or "khong co")
