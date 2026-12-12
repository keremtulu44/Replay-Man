import csv, statistics, collections
def fl(x):
    try: return float(x)
    except: return None

FILES={
 'momentum':'research/measurements/cilt1-momentum/symbol_results.csv',
 'trend':'research/measurements/cilt1-trend-systems/symbol_results.csv',
 'volatility':'research/measurements/cilt1-volatility/symbol_results.csv',
 'level-tools':'research/measurements/cilt1-level-tools/symbol_results.csv',
 'drawing':'research/measurements/cilt1-drawing-tools/symbol_results.csv',
 'MA':'research/measurements/cilt1-moving-averages/symbol_results.csv',
 'vwap':'research/measurements/cilt1-volume-vwap/symbol_results.csv',
 
}
rows=[]
for fam,p in FILES.items():
    for r in csv.DictReader(open(p)):
        v=fl(r['median_excess_60']); n=fl(r['observations'])
        if v is None or n is None or n<5: continue
        rows.append({'fam':fam,'ev':r['event'],'iv':r['interval'],'sym':r['asset_id'],'x':v,'n':n})

print("="*82)
print("TEST 1: 'Sadece pozitif olanlari secelim' -- secim yanliligi var mi?")
print("="*82)
# Her (fam,ev,iv) icin sembollerin pozitif orani
g=collections.defaultdict(list)
for r in rows: g[(r['fam'],r['ev'],r['iv'])].append(r['x'])
worst=[]
for k,v in g.items():
    if len(v)<30: continue
    pos=sum(1 for x in v if x>0)/len(v)
    worst.append((pos,statistics.median(v),len(v),k))
worst.sort()
print("\nEN KOTU 10 (sembollerin cogunda NEGATIF):")
for pos,med,n,k in worst[:10]:
    print(f"  {k[0]:11s} {k[2]:3s} {k[1][:36]:36s} pozitif=%{pos*100:5.1f} medyan=%{med*100:+6.2f}")
print("\nEN IYI 10 (sembollerin cogunda POZITIF):")
for pos,med,n,k in worst[-10:]:
    print(f"  {k[0]:11s} {k[2]:3s} {k[1][:36]:36s} pozitif=%{pos*100:5.1f} medyan=%{med*100:+6.2f}")
tot=len(worst)
pos_events=sum(1 for pos,_,_,_ in worst if pos>=0.6)
neg_events=sum(1 for pos,_,_,_ in worst if pos<=0.4)
print(f"\n  Toplam test edilebilir olay: {tot}")
print(f"  Sembollerin >=%60'inda pozitif: {pos_events} (%{pos_events/tot*100:.0f})")
print(f"  Sembollerin >=%60'inda NEGATIF: {neg_events} (%{neg_events/tot*100:.0f})")
print(f"  Karisik (~%50): {tot-pos_events-neg_events}")

print()
print("="*82)
print("TEST 2: 'Hangi kosulda en iyi calisiyor' -- PERIYOT kosulu")
print("="*82)
print("Ayni olay farkli periyotlarda ne yapiyor? (RSI>70 ornegi)")
for fam,ev in [('momentum','rsi_above_70'),('volatility','bb_reentry_down'),('momentum','stoch_cross_down_80')]:
    print(f"\n  {ev}:")
    for iv in ['1h','2h','4h','1d']:
        v=[r['x'] for r in rows if r['ev']==ev and r['iv']==iv]
        if len(v)<30: continue
        pos=sum(1 for x in v if x>0)/len(v)
        print(f"    {iv:3s} sembol={len(v):3d} pozitif=%{pos*100:5.1f} medyan=%{statistics.median(v)*100:+6.2f}")
