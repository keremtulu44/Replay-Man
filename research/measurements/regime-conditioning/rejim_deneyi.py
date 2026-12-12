import csv, statistics
from datetime import datetime

# 1) XU100 4h barlar
path='data/ohlcv/bist_indices/IDX_XU100/a97fe58f2aea28cc401450dcb1c92b614be15d92ce3747da1652faf67525c4ab/bars/4h.csv'
bars=[]
for r in csv.DictReader(open(path)):
    bars.append((r['ts_utc'], float(r['close'])))
bars.sort()
ts=[b[0] for b in bars]; cl=[b[1] for b in bars]
print(f'XU100 4h bar: {len(bars)}  {ts[0]} -> {ts[-1]}')
print(f'XU100 ilk kapanis {cl[0]:.0f}  son kapanis {cl[-1]:.0f}  toplam getiri %{(cl[-1]/cl[0]-1)*100:+.1f}')

# 2) Rejim: 20 bar onceki kapanisa gore yon + 50 bar MA'ya uzaklik
REG={}  # ts -> (yon, ma_uzaklik)
for i in range(len(bars)):
    if i < 50: continue
    r20 = cl[i]/cl[i-20]-1
    ma50 = sum(cl[i-49:i+1])/50
    dma = cl[i]/ma50-1
    yon = 'YUKARI' if r20 > 0.02 else ('ASAGI' if r20 < -0.02 else 'YATAY')
    band = 'MA_USTU_GUCLU' if dma>0.03 else ('MA_USTU' if dma>0 else ('MA_ALTI' if dma>-0.03 else 'MA_ALTI_GUCLU'))
    REG[ts[i]]=(yon,band,r20,dma)

import bisect
def regime_at(t):
    i=bisect.bisect_right(ts,t)-1
    if i<50: return None
    return REG[ts[i]]

# 3) Olaylari yukle ve rejimle etiketle
rows=[]
for r in csv.DictReader(open('research/measurements/attempts/attempt_events.csv')):
    if r['interval']!='4h': continue
    try: ex=float(r['directional_excess_60'])
    except: continue
    reg=regime_at(r['event_ts'])
    if not reg: continue
    rows.append({
        'asset':r['asset_id'],'event':r['event'],'dir':r['thesis_direction'],
        'ts':r['event_ts'],'excess':ex,'split':r['time_split'],
        'yon':reg[0],'band':reg[1],
    })
print(f'\n4h eslesen olay: {len(rows)}')

def stat(sub):
    if len(sub)<10: return None
    vals=[x['excess'] for x in sub]
    return len(vals), statistics.median(vals), sum(1 for v in vals if v>0)/len(vals)

print('\n'+'='*78)
print('SONUC 1: OLAY TIPI x PIYASA YONU  (60 bar XU100-asiri medyan)')
print('='*78)
for ev in ['new_extreme_success','new_extreme_failure']:
    print(f'\n--- {ev} ---')
    for yon in ['YUKARI','YATAY','ASAGI']:
        sub=[x for x in rows if x['event']==ev and x['yon']==yon]
        s=stat(sub)
        if s: print(f'  XU100 {yon:7s}: n={s[0]:5d}  medyan=%{s[1]*100:+6.2f}  pozitif=%{s[2]*100:5.1f}')
        else: print(f'  XU100 {yon:7s}: ornek yetersiz (n={len(sub)})')

print('\n'+'='*78)
print('SONUC 2: KOSULLAMA KARARSIZLIGI COZER MI?  (train vs test)')
print('='*78)

def cell(ev,dirn,yon,split):
    sub=[x for x in rows if x['event']==ev and x['dir']==dirn and x['yon']==yon and x['split']==split]
    s=stat(sub)
    return s

for ev in ['new_extreme_success','new_extreme_failure']:
    for dirn in ['up','down']:
        print(f'\n### {ev}  (tez yonu: {dirn})')
        print(f'  {"kosul":22s} {"TRAIN":>22s} {"TEST":>22s}   kararli?')
        # kosulsuz
        tr=cell(ev,dirn,None,'train') if False else None
        sub_tr=[x for x in rows if x['event']==ev and x['dir']==dirn and x['split']=='train']
        sub_te=[x for x in rows if x['event']==ev and x['dir']==dirn and x['split']=='test']
        a,b=stat(sub_tr),stat(sub_te)
        if a and b:
            isaret_a = '+' if a[1]>0 else '-'
            isaret_b = '+' if b[1]>0 else '-'
            uyum = 'EVET' if isaret_a==isaret_b else 'HAYIR'
            print(f'  {"REJIMSIZ (hepsi)":22s} n={a[0]:5d} %{a[1]*100:+6.2f}   n={b[0]:5d} %{b[1]*100:+6.2f}   {uyum}')
        for yon in ['YUKARI','YATAY','ASAGI']:
            a,b=cell(ev,dirn,yon,'train'),cell(ev,dirn,yon,'test')
            if a and b:
                isaret_a = '+' if a[1]>0 else '-'
                isaret_b = '+' if b[1]>0 else '-'
                uyum = 'EVET' if isaret_a==isaret_b else 'HAYIR'
                print(f'  {"  + XU100 "+yon:22s} n={a[0]:5d} %{a[1]*100:+6.2f}   n={b[0]:5d} %{b[1]*100:+6.2f}   {uyum}')
            else:
                print(f'  {"  + XU100 "+yon:22s} {"ornek yetersiz":>22s}')
