#!/usr/bin/env python3
"""4863: 10d +50% base rate by year, K1 (4672) replication + executable variant.
Local data only ~2023-12-12..2026-12-15; 2021-22 NOT available (unverified).
Base (4672): isST[t]==0, close[t]>=3, close[t+10]/close[t]>=1.5 (calibration, not tradable)
Exec primary: signal after close[t], entry open[t+1], exit close[t+11] (=entry+10 sessions),
  isST[t]==0, close[t]>=3, entry not sealed limit-up, entry isST known (fail-closed).
Exec-A (reconciliation to 4672d): open[t+1]->close[t+10], same filters minus sealed for one row.
Future rows by stock's own row order (suspension shifts), same as 4672.
"""
import os, hashlib
import numpy as np, pandas as pd
PATH=os.environ.get("ASHARE_DAILY", os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
h=hashlib.sha256()
with open(PATH,'rb') as f:
    for b in iter(lambda:f.read(1<<20),b''): h.update(b)
df=pd.read_csv(PATH, parse_dates=['date'], dtype={'code':str})
df=df.sort_values(['code','date']).reset_index(drop=True)
print(f"file={PATH}\nsha256={h.hexdigest()}")
print(f"rows={len(df)} codes={df.code.nunique()} date {df.date.min().date()}~{df.date.max().date()}")
print(f"isST NaN rows={df.isST.isna().sum()} from {df.loc[df.isST.isna(),'date'].min()}")
print("isST value counts:", df.isST.value_counts(dropna=False).to_dict())
print("NOTE: local data starts 2023-12-12; 2021-2022 base rates UNVERIFIED (no data), not claimed.")
g=df.groupby('code', sort=False)
for k in [1,9,10,11]:
    df[f'close_p{k}']=g['close'].shift(-k)
df['open_p1']=g['open'].shift(-1); df['high_p1']=g['high'].shift(-1); df['low_p1']=g['low'].shift(-1)
df['prevclose_p1']=g['prev_close'].shift(-1); df['isST_p1']=g['isST'].shift(-1); df['vol_p1']=g['volume'].shift(-1)
df['date_p1']=g['date'].shift(-1); df['date_p10']=g['date'].shift(-10); df['date_p11']=g['date'].shift(-11)
df['prevclose_p11']=g['prev_close'].shift(-11); df['high_p11']=g['high'].shift(-11); df['low_p11']=g['low'].shift(-11)
df['close_p12']=g['close'].shift(-12)
# max close t+1..t+10 for variant c
df['maxclose_1_10']=pd.concat([g['close'].shift(-k) for k in range(1,11)],axis=1).max(axis=1)
df['year']=df.date.dt.year
base_mask=(df.isST==0)&(df.close>=3)&(df.close>0)&df.close_p10.notna()&(df.close_p10>0)
df['hit_base']=np.where(base_mask, (df.close_p10/df.close>=1.5).astype(float), np.nan)
print(f"\nfunnel: rows={len(df)} has_t+10&close>0={int((df.close_p10.notna()&(df.close>0)).sum())} base_denom={int(base_mask.sum())}")

def summ(mask, hit):
    n=int(mask.sum()); k=int((mask&hit).sum())
    return k,n,(100*k/n if n else float('nan'))
def yearly(mask, hit, label):
    print(f"\n[{label}] year | numerator | denominator | hit_rate%")
    for y in sorted(df.loc[mask,'year'].unique()):
        m=mask&(df.year==y); k,n,r=summ(m,hit); print(f"{y} | {k} | {n} | {r:.4f}%")
    k,n,r=summ(mask,hit); print(f"ALL | {k} | {n} | {r:.4f}%")
    return k,n,r

hit_base=df.close_p10/df.close>=1.5
kb,nb,rb=yearly(base_mask, hit_base, "BASE 4672 replication close[t]->close[t+10]")

# 4672 variants full-period reconciliation
variants=[
 ("base isST==0,close>=3,close[t+10]/close[t]", base_mask, hit_base),
 ("(a) incl ST isST in {0,1},close>=3", df.isST.isin([0,1])&(df.close>=3)&(df.close>0)&df.close_p10.notna(), hit_base),
 ("(b) no price floor isST==0", (df.isST==0)&(df.close>0)&df.close_p10.notna(), hit_base),
 ("(c) max close[t+1..t+10]/close[t]>=1.5", base_mask, df.maxclose_1_10/df.close>=1.5),
 ("(d) close[t+10]/open[t+1]>=1.5", base_mask&(df.open_p1>0), df.close_p10/df.open_p1>=1.5),
 ("(e) close[t+9]/close[t]>=1.5", base_mask, df.close_p9/df.close>=1.5),
]
print("\n[4672 variants full period] variant | num | den | rate% | diff_vs_base_pp")
for name,m,hit in variants:
    k,n,r=summ(m,hit); print(f"{name} | {k} | {n} | {r:.4f}% | {r-rb:+.4f}")

# Executable
sealed_up_entry=(df.open_p1/df.prevclose_p1-1>=0.099)&(df.high_p1==df.low_p1)
limitup_open_entry=(df.open_p1/df.prevclose_p1-1>=0.099)
exec_pre=(df.isST==0)&(df.close>=3)&(df.close>0)&(df.open_p1>0)&(df.vol_p1>0)&df.isST_p1.notna()&df.close_p11.notna()&(df.close_p11>0)
print(f"\nexec funnel: pre_sealed_denom={int(exec_pre.sum())} sealed_limitup_entry_excluded={int((exec_pre&sealed_up_entry).sum())} "
      f"limitup_open_entry_total={int((exec_pre&limitup_open_entry).sum())} entry_isST_NaN_excluded_from_base={int((base_mask&df.isST_p1.isna()).sum())}")
exec_mask=exec_pre&~sealed_up_entry
hit_exec=df.close_p11/df.open_p1>=1.5
ke,ne,re_=yearly(exec_mask, hit_exec, "EXEC primary open[t+1]->close[t+11] (entry+10 sessions), sealed-up entry excluded")
# exec-A reconciliation
hit_execA=df.close_p10/df.open_p1>=1.5
execA_mask=exec_pre&~sealed_up_entry  # note requires t+11 exists; also give without t+11 req below
yearly(execA_mask, hit_execA, "EXEC-A open[t+1]->close[t+10] (4672d timing, sealed excluded, t+11 required)")
execA2_mask=(df.isST==0)&(df.close>=3)&(df.open_p1>0)&(df.vol_p1>0)&df.isST_p1.notna()&df.close_p10.notna()&~sealed_up_entry
k,n,r=summ(execA2_mask,hit_execA); print(f"\nEXEC-A no-t+11-req full: {k}/{n}={r:.4f}%")
k,n,r=summ(exec_pre,hit_exec); print(f"EXEC primary incl sealed entry (diagnostic): {k}/{n}={r:.4f}% diff_vs_exec_pp={r-re_:+.4f}")
# costs: net hit requires gross >=1.5*(1+cost)
print("\n[EXEC primary cost-adjusted hit] cost | num | den | rate%")
for c in [0.0025,0.005,0.01]:
    k,n,r=summ(exec_mask, df.close_p11/df.open_p1>=1.5*(1+c)); print(f"{c*100:.2f}% | {k} | {n} | {r:.4f}%")
# exit sealed limit-down count + defer-1 sensitivity
sealed_dn_exit=(df.close_p11/df.prevclose_p11-1<=-0.099)&(df.high_p11==df.low_p11)
print(f"\nexit sealed limit-down at t+11 among exec denom: {int((exec_mask&sealed_dn_exit).sum())}")
defer_mask=exec_mask&(~sealed_dn_exit|df.close_p12.notna())
hit_defer=np.where(sealed_dn_exit, df.close_p12/df.open_p1>=1.5, hit_exec)
k,n,r=summ(defer_mask, pd.Series(hit_defer,index=df.index).fillna(False)); print(f"EXEC exit-defer-1-if-sealed-down: {k}/{n}={r:.4f}%")
# segments (local only)
print("\n[segments local] label | base k/n rate% | exec k/n rate%")
for lab,ym in [("2023-12(partial)+2024",df.year<=2024),("2025-2026(partial)",df.year>=2025),("2024 only",df.year==2024),("2025 only",df.year==2025)]:
    k1,n1,r1=summ(base_mask&ym,hit_base); k2,n2,r2=summ(exec_mask&ym,hit_exec)
    print(f"{lab} | {k1}/{n1} {r1:.4f}% | {k2}/{n2} {r2:.4f}%")
print("2021-23 segment: UNVERIFIED (local data starts 2023-12-12)")
# weekly paired diff exec vs base (common denom = exec_mask, base hit on same rows)
df['week']=df.date.dt.strftime('%G-%V')
common=exec_mask.copy()
wk=df[common].assign(hb=hit_base[common].astype(float), he=hit_exec[common].astype(float)).groupby('week').agg(n=('hb','size'),rb=('hb','mean'),re=('he','mean'))
wk=wk[wk.n>=100]; d=(wk.re-wk.rb)*100
t=d.mean()/(d.std(ddof=1)/np.sqrt(len(d))) if len(d)>1 else float('nan')
print(f"\nweekly paired (common denom, weeks n>=100): weeks={len(wk)} mean weekly base%={wk.rb.mean()*100:.4f} exec%={wk.re.mean()*100:.4f} "
      f"mean diff pp={d.mean():+.4f} t={t:.2f}")
wk2=df[base_mask].assign(hb=hit_base[base_mask].astype(float)).groupby('week').agg(n=('hb','size'),rb=('hb','mean')); wk2=wk2[wk2.n>=100]
print(f"weekly base only: weeks={len(wk2)} mean weekly rate%={wk2.rb.mean()*100:.4f} sd pp={wk2.rb.std(ddof=1)*100:.4f} min%={wk2.rb.min()*100:.4f} max%={wk2.rb.max()*100:.4f}")
print("\nhistorical reference: 0.221% vs 0.217%, diff=0.004pp, rel~1.8% (source sample/period UNVERIFIED locally)")
print("trial/variant count: base+5 variants(4672)+exec primary+exec-A+3 costs+defer = 12 reported, no parameter search")
print("formal_pass=0 (calibration/audit item, not a strategy; no five-line/split-half claim)")
