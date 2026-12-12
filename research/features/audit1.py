import pandas as pd, glob, numpy as np, sys
sys.path.insert(0,'.')
from replayman.research_features import build_feature_matrix
from replayman.replay import load_bars

print("="*90); print("DENETIM 1: SIZINTI AVI — gelecek barlari boz, gecmis feature degisiyor mu?"); print("="*90)
f=glob.glob('data/ohlcv/bist_equities/BIST_AEFES/*/bars/4h.csv')[0]
bars=load_bars(f); cut=300
base=build_feature_matrix(bars, include_context=False)
corrupt=bars.copy(); rng=np.random.default_rng(1)
for col in ['open','high','low','close']:
    corrupt.loc[cut:,col]=corrupt.loc[cut:,col]*rng.uniform(0.5,2.0,size=len(corrupt)-cut)
corrupt.loc[cut:,'high']=corrupt.loc[cut:,['open','close','high']].max(axis=1)
corrupt.loc[cut:,'low']=corrupt.loc[cut:,['open','close','low']].min(axis=1)
after=build_feature_matrix(corrupt, include_context=False)

bad=[]
for c in base.columns:
    if c not in after: continue
    if not pd.api.types.is_numeric_dtype(base[c]): continue
    a=base[c].iloc[:cut].to_numpy(dtype='float64', na_value=np.nan)
    b=after[c].iloc[:cut].to_numpy(dtype='float64', na_value=np.nan)
    m=np.nanmax(np.abs(a-b)) if np.isfinite(a-b).any() or np.isnan(a-b).any() else 0
    ndiff=int(np.sum(~((a==b)|(np.isnan(a)&np.isnan(b)))))
    if ndiff>0: bad.append((c,ndiff,m))
if bad:
    print(f"  !!! SIZINTI: {len(bad)} kolon")
    for c,n,m in bad[:20]: print(f"     {c:26s} {n:4d} bar farkli, max fark {m:.6g}")
else:
    print("  OK: hicbir feature gelecek bar degisince degismedi")
