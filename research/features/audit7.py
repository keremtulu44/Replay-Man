import pandas as pd, glob, numpy as np
print("="*94); print("DENETIM 7: KALAN SACMA SENARYOLAR"); print("="*94)

def load(iv,n=30):
    pat=f'research/features/{iv}/bist_equities/*.{"parquet" if iv=="1d" else "csv.gz"}'
    fs=sorted(glob.glob(pat))[:n]
    return pd.concat([pd.read_parquet(f) if iv=='1d' else pd.read_csv(f) for f in fs],ignore_index=True)

alld=load('4h',40)
# 1) RSI bantlari toplami = tum barlar mi (bosluk var mi)
bands=[(0,30),(30,50),(50,70),(70,80),(80,101)]
cnt=sum(int(((alld.rsi>=lo)&(alld.rsi<hi)).sum()) for lo,hi in bands)
print(f"1) RSI bant toplami {cnt} vs rsi dolu {alld.rsi.notna().sum()} -> {'OK' if cnt==alld.rsi.notna().sum() else 'BOSLUK VAR'}")

# 2) RSI >100 veya <0 var mi
print(f"2) RSI araligi disi (<0 veya >100): {int(((alld.rsi<0)|(alld.rsi>100)).sum())}")

# 3) ATR sifir/negatif mi
print(f"3) atr_pct<=0: {int((alld.atr_pct<=0).sum())}  atr_pct NaN: {int(alld.atr_pct.isna().sum())}")

# 4) bb_width asiri buyuk (veri hatasi belirtisi)
q=alld.bb_width.quantile([0.5,0.99,0.999]).round(3).to_dict()
print(f"4) bb_width medyan/p99/p999: {q}")
print(f"   >5 (asiri): {int((alld.bb_width>5).sum())}")

# 5) rvol asiri (bölünme/temettü etkisi)
print(f"5) rvol >50: {int((alld.rvol>50).sum())}  rvol NaN: {int(alld.rvol.isna().sum())}")

# 6) hv_percentile 0-1 araliginda mi
hv=alld.hv_percentile.dropna()
print(f"6) hv_percentile araligi: {hv.min():.3f} .. {hv.max():.3f}  -> {'OK' if hv.min()>=0 and hv.max()<=1 else 'HATA'}")

# 7) teknik ikili mi (0/1) ve NaN var mi
techs=[c for c in alld if c.startswith('t_')]
nan_tech=sum(int(alld[t].isna().sum()) for t in techs)
print(f"7) teknik kolonlarinda NaN: {nan_tech}  {'OK' if nan_tech==0 else 'HATA'}")

# 8) ayni barda birden fazla celiskili teknik (engulf_bull VE engulf_bear)
both=int(((alld.t_engulf_bull==1)&(alld.t_engulf_bear==1)).sum())
print(f"8) ayni barda hem engulf_bull hem engulf_bear: {both}  {'OK' if both==0 else 'KONTROL'}")

# 9) three_soldiers VE three_crows ayni barda
both2=int(((alld.t_three_soldiers==1)&(alld.t_three_crows==1)).sum())
print(f"9) ayni barda uc asker + uc karga: {both2}  {'OK' if both2==0 else 'MANTIK HATASI'}")

# 10) squeeze + compress_break ayni barda (mantikli olabilir, kontrol)
print(f"10) squeeze=1 ve compress_break_up=1 ayni barda: {int(((alld.squeeze==1)&(alld.t_compress_break_up==1)).sum())}")
