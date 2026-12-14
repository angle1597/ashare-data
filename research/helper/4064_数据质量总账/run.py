#!/usr/bin/env python3
"""4064 数据质量总账: 复权/缺失/重复/停牌填充统计与影响. 只读本地缓存, 不联网."""
import gzip, csv, collections
import numpy as np
from pathlib import Path

CACHE = Path.home()/"workspace/18w-work/data/cache_full5_v2.npz"
BS = Path.home()/"workspace/18w-work/bs_aligned_v2.npz"  # task文data/下无此文件, 实际在此
D3 = Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"

d = np.load(CACHE); b = np.load(BS)
days, syms = [str(x) for x in d['days']], [str(x) for x in d['syms']]
O,H,L,C,V = d['O'],d['H'],d['L'],d['C'],d['V']
T,N = C.shape
print(f"PANEL shape={T}x{N} cells={T*N} days={days[0]}..{days[-1]} syms={N}")
print(f"DUP days_dup={T-len(set(days))} syms_dup={N-len(set(syms))} days_monotonic={days==sorted(days)}")
for name,A in [('O',O),('H',H),('L',L),('C',C),('V',V)]:
    miss=int((~np.isfinite(A)).sum()); zero=int((A==0).sum()); neg=int((A<0).sum())
    print(f"MISS {name} nonfinite={miss} rate={miss/(T*N):.4f} zero={zero} neg={neg}")
traded=np.isfinite(C)&(C>0)
print(f"TRADED cells={int(traded.sum())} rate={traded.mean():.4f} per_day_min={int(traded.sum(1).min())} per_day_max={int(traded.sum(1).max())} per_day_last={int(traded[-1].sum())}")
never=int((traded.sum(0)==0).sum()); print(f"NEVER_TRADED stocks={never}/{N}")
# OHLC一致性(有交易格)
m=traded&np.isfinite(O)&np.isfinite(H)&np.isfinite(L)
print(f"OHLC checked={int(m.sum())} H<max(O,C)={int((m&(H<np.maximum(O,C)-1e-9)).sum())} L>min(O,C)={int((m&(L>np.minimum(O,C)+1e-9)).sum())} H<L={int((m&(H<L)).sum())}")
print(f"VOL traded_V0={int((traded&(V==0)).sum())} traded_Vnan={int((traded&~np.isfinite(V)).sum())}")
# Cf前填(4050同口径)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
filled=int((~np.isfinite(C)&np.isfinite(Cf)).sum()); still=int((~np.isfinite(Cf)).sum())
print(f"CFFILL filled_cells={filled} rate_of_cells={filled/(T*N):.4f} still_nan_leading={still}")
# 前填段长: 每股连续缺失(已上市后)最长
maxstreak=0; streaks=[]
for j in range(N):
    col=np.isfinite(C[:,j])
    if not col.any(): continue
    first=int(np.argmax(col)); run=0
    for x in col[first:]:
        run=0 if x else run+1; maxstreak=max(maxstreak,run)
        if x and run==0: pass
print(f"CFFILL max_consecutive_missing_after_first_trade_days={maxstreak}")
# R与Rc抹零
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
print(f"BADRET |R|>0.25 count={int(bad.sum())} rate_traded={bad.sum()/max(traded.sum(),1):.6f} pos={int((R>0.25).sum())} neg={int((R<-0.25).sum())}")
if bad.sum():
    print(f"BADRET R_bad mean={R[bad].mean():.4f} median={np.median(R[bad]):.4f} min={R[bad].min():.4f} max={R[bad].max():.4f} sum={R[bad].sum():.2f}")
    yrs=collections.Counter(days[t][:4] for t in np.where(bad.any(1))[0] for _ in range(int(bad[t].sum())))
    print("BADRET by_year",dict(sorted(yrs.items())))
    # 抹零影响: 全市场日均收益累计差(等权近似, 含填充格R=0)
    print(f"RC_IMPACT cum_meanR={np.prod(1+R.mean(1)):.4f} cum_meanRc={np.prod(1+Rc.mean(1)):.4f} mean_daily_diff={(R-Rc).mean():.6f}")
# isST / amt (bs)
print(f"BS days_match={ [str(x) for x in b['days']]==days } syms_match={ [str(x) for x in b['syms']]==syms }")
isST=b['isST']; amt=b['amt']; cbs=b['close_bs']
print(f"ISST dtype={isST.dtype} true_cells={int(isST.sum())} true_rate_traded={float((isST&traded).sum()/traded.sum()):.4f} last_day_true={int(isST[-1].sum())} (bool无NaN, 缺失不可见)")
print(f"AMT nonfinite={int((~np.isfinite(amt)).sum())} zero_traded={int((traded&(amt==0)).sum())}")
both=np.isfinite(C)&np.isfinite(cbs)
diff=np.abs(C[both]-cbs[both].astype(float))
print(f"CLOSE_BS both={int(both.sum())} max_absdiff={diff.max():.6f} diff>0.01={int((diff>0.01).sum())} cbs_nonfinite={int((~np.isfinite(cbs)).sum())}")
# data-3y
rows=0; keys=set(); dup=0; missc=collections.Counter(); dates=collections.Counter(); src=collections.Counter()
isST_by_date={}
with gzip.open(D3,'rt',newline='') as f:
    r=csv.DictReader(f); cols=r.fieldnames
    for row in r:
        rows+=1; k=(row['date'],row['symbol'])
        if k in keys: dup+=1
        keys.add(k); dates[row['date']]+=1; src[row['source']]+=1
        for c in cols:
            if row[c]=='' or row[c] is None: missc[c]+=1
        a=isST_by_date.setdefault(row['date'],[0,0]); a[0]+=1; a[1]+= (row['isST']!='')
print(f"D3Y rows={rows} cols={cols} dup_date_symbol={dup} ndays={len(dates)} range={min(dates)}..{max(dates)}")
print("D3Y source",dict(src))
for c in cols: print(f"D3Y_MISS {c} empty={missc[c]} rate={missc[c]/rows:.4f}")
empty_days=[dt for dt in sorted(isST_by_date) if isST_by_date[dt][1]==0]
print(f"D3Y_ISST fully_empty_days={empty_days} rows_in_them={sum(isST_by_date[dt][0] for dt in empty_days)}")
print("UNRESOLVED 复权口径未核实(面板价疑不复权, manifest称不复权, 除权日跳空混入R靠|R|>25%抹零兜底, 官方preclose缺失)")
print("UNRESOLVED 北向日频全缺+2024-08-19后结构性终止(4017); 回购金额/价上限字段全缺(4017)")
print("UNRESOLVED isST 2026-12-09/10/11/14非空0/12766(4027), 面板isST止2026-12-08, 延段fail-closed")
print("formal_pass=0 trials=0 (数据盘点, 无回测)")
