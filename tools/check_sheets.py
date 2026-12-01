import sys, pandas as pd
d = sys.argv[1]
def rd(n):
    x = pd.read_csv(f"{d}\\{n}", encoding="utf-8-sig", sep=None, engine="python", dtype={"error_tags": object, "notes": object})
    x.columns = [c.strip() for c in x.columns]; return x.set_index("code").sort_index()
A, B = rd("HLV_A.csv"), rd("HLV_B.csv")
print("Cot A:", list(A.columns)); print("So dong A/B:", len(A), len(B))
cols = ["overall_score", "vao_cho", "static", "sprint_start"]
print("O trong A:", A[cols].isna().sum().to_dict()); print("O trong B:", B[cols].isna().sum().to_dict())
print("Diem A: min %d max %d | B: min %d max %d" % (A[cols].min().min(), A[cols].max().max(), B[cols].min().min(), B[cols].max().max()))
print("Video A va B cham GIONG HET 4 cot:", (A[cols] == B[cols]).all(axis=1).sum(), "/", len(A))
print("Do lech tuyet doi TB A-B (overall): %.2f" % (A["overall_score"] - B["overall_score"]).abs().mean())
print("Diem tong A: TB %.1f, SD %.1f | B: TB %.1f, SD %.1f" % (A.overall_score.mean(), A.overall_score.std(), B.overall_score.mean(), B.overall_score.std()))
