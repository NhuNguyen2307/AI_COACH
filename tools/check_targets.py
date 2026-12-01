import sys, numpy as np, pandas as pd
v, ai_p, map_p, vocab_p = sys.argv[1:5]
rd=lambda p: pd.read_csv(p,encoding="utf-8-sig").rename(columns=lambda c:c.strip())
A=rd(v+"/HLV_A.csv").set_index("code").sort_index(); B=rd(v+"/HLV_B.csv").set_index("code").sort_index()
mp=rd(map_p); mp["hlv"]=mp.original_filename.str.extract(r"^coach_(HLV\d+)_")[0]
ai=rd(ai_p).merge(mp[["code","hlv"]],left_on="code",right_on="hlv",suffixes=("_h","")).set_index("code").sort_index()
voc=[t for t in rd(vocab_p).tag if t!="other"]; n=len(A)
def icc(a,b):
    X=np.c_[a,b];k=2;gm=X.mean();msr=k*((X.mean(1)-gm)**2).sum()/(n-1);msc=n*((X.mean(0)-gm)**2).sum()/(k-1)
    mse=((X-X.mean(1,keepdims=True)-X.mean(0)+gm)**2).sum()/((n-1)*(k-1));return (msr-mse)/(msr+mse+2*(msc-mse)/n),(msr-mse)/(msr+mse)
def mat(s): return np.array([[t in [x.strip() for x in str(r).split(";")] for t in voc] for r in s.fillna("")])
def kap(x,y):
    po=(x==y).mean();pe=x.mean()*y.mean()+(1-x.mean())*(1-y.mean());return (po-pe)/(1-pe)
TB=(A.overall_score+B.overall_score)/2; S=ai.overall_score
i21,i31=icc(S.values,TB.values)
print("AI ~ TB(A,B): ICC21=%.3f  ICC31=%.3f  MAE=%.2f"%(i21,i31,(S-TB).abs().mean()))
k=(kap(mat(ai.error_tags).ravel(),mat(A.error_tags).ravel())+kap(mat(ai.error_tags).ravel(),mat(B.error_tags).ravel()))/2
print("Kappa gop AI ~ HLV (TB A,B): %.3f"%k)
