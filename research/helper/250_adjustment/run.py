#!/usr/bin/env python3
"""250 adjustment-caliber audit. No network, paper only.
cache_full5_v2 (crude back-adjust) vs daily_bs raw (unadjusted) vs
preclose-implied exact adjustment (f=preclose/prevclose).
"""
import sys, os
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pandas as pd
import pyarrow.parquet as pq

DATA = os.path.expanduser('~/workspace/18w-work/data')
d = np.load(f'{DATA}/cache_full5_v2.npz')
d0 = np.load(f'{DATA}/cache_full5.npz')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
C = d['C']
print('FIELDS cache_full5_v2', list(d.files), 'shape', C.shape, 'days', days[0], days[-1], 'syms', len(syms))
print('FIELDS cache_full5 keys', list(d0.files), 'C identical to v2:', bool(np.allclose(d0['C'], C, equal_nan=True)),
      'syms identical:', list(map(str, d0['syms'])) == syms)
pf = pq.ParquetFile(f'{DATA}/daily_bs.parquet')
print('FIELDS daily_bs', pf.schema_arrow.names, 'rows', pf.metadata.num_rows)
print('ADJ_FACTOR_FIELD explicit: none in either file (no adj/qfq/hfq/factor column)')

meta = pd.read_csv(f'{DATA}/meta.csv', dtype=str)
meta['c'] = meta['code'].str.replace('.', '', regex=False)
name = dict(zip(meta.c, meta.name))

df = pd.read_parquet(f'{DATA}/daily_bs.parquet',
                     columns=['date','code','open','close','preclose','tradestatus','isST','pctChg'])
df['date'] = df['date'].astype(str).str[:10]
df['code'] = df['code'].str.replace('.', '', regex=False)
df = df[df['date'].isin(set(days)) & df['code'].isin(set(syms))].copy()
df = df.sort_values(['code','date']).reset_index(drop=True)
didx = {x:i for i,x in enumerate(days)}; sidx = {s:i for i,s in enumerate(syms)}
df['ti'] = df['date'].map(didx).astype(int); df['si'] = df['code'].map(sidx).astype(int)
df['cacheC'] = C[df['ti'].to_numpy(), df['si'].to_numpy()]
g = df.groupby('code', sort=False)
df['prevclose'] = g['close'].shift(); df['prevcache'] = g['cacheC'].shift(); df['prevdate'] = g['date'].shift()
df = df[df.prevclose.notna() & (df.tradestatus == 1) & df.cacheC.notna() & df.prevcache.notna()].copy()
df['f'] = df.preclose / df.prevclose          # exact ex-div factor implied by reference price
df['go'] = df.open / df.prevclose; df['gc'] = df.close / df.prevclose
df['trig'] = (df.go < 0.895) & (df.gc < 0.895)  # build5 crude-adjust trigger
df['r_unadj'] = df.close / df.prevclose - 1
df['r_true'] = df.close / df.preclose - 1
df['r_cache'] = df.cacheC / df.prevcache - 1
print(f"ROWS grid&traded&cache {len(df)} codes {df.code.nunique()} dates {df.date.min()}..{df.date.max()}")
print('PCTCHG_CHECK max|pctChg-100*r_true| pp', float((df.pctChg - df.r_true*100).abs().max()))
print('F_RANGE min %.6f max %.6f  f>1 count %d  f==1 count %d' % (df.f.min(), df.f.max(), (df.f>1).sum(), (df.f==1).sum()))

for th in (0.0, 0.002):
    e = df[(df.f-1).abs() > th]
    print(f"EVENTS th={th}: n={len(e)} trig={int(e.trig.sum())} missed={int((~e.trig).sum())} "
          f"f<0.895={int((e.f<0.895).sum())} missed_f<0.895={int(((e.f<0.895)&~e.trig).sum())}")
e = df[(df.f-1).abs() > 0.002].copy()   # main event definition (>0.2%, above cent-rounding)
false_trig = df[df.trig & ((df.f-1).abs() <= 0.002)]
print(f"TRIG total={int(df.trig.sum())} ex&trig={int(e.trig.sum())} ex&missed={int((~e.trig).sum())} "
      f"false_trig(no ex)={len(false_trig)} trig_f>=0.895={int((df.trig&(df.f>=0.895)).sum())}")
bins = [0,.5,.7,.895,.95,.99,.998]
print('F_BINS', pd.cut(e.f, bins).value_counts().sort_index().to_dict())
print('F_QUANTILES', {str(k): round(float(v),4) for k,v in e.f.quantile([0,.25,.5,.75,.9,1]).items()})
missed = e[~e.trig]
print(f"MISSED mean 1-f={float((1-missed.f).mean()):.4%} median={float((1-missed.f).median()):.4%} "
      f"p90={float((1-missed.f).quantile(.9)):.4%}")
for label, sub in [('ex_trig', e[e.trig]), ('ex_missed', missed), ('false_trig', false_trig)]:
    err_c = (sub.r_cache - sub.r_true) * 100; err_u = (sub.r_unadj - sub.r_true) * 100
    print(f"EVENT_ERR_PP {label} n={len(sub)} cache-true mean={err_c.mean():+.4f} median={err_c.median():+.4f} "
          f"p10={err_c.quantile(.1):+.4f} p90={err_c.quantile(.9):+.4f} | unadj-true mean={err_u.mean():+.4f} median={err_u.median():+.4f}")

ratio = df.cacheC / df.close
last = df.groupby('code').tail(1)
print(f"CACHE_RATIO cache/raw: ==1 frac={float((ratio.sub(1).abs()<1e-9).mean()):.4f} <1 cells={int((ratio<1-1e-9).sum())} "
      f">1 cells={int((ratio>1+1e-9).sum())} min={float(ratio.min()):.4f} | last-row !=1 codes={int((last.cacheC/last.close).sub(1).abs().gt(1e-6).sum())}/{len(last)}")

# ---- 10-stock sample: 5 smallest f (large split/bonus) + 5 cash-dividend-like distinct codes
large = e.nsmallest(20, 'f').drop_duplicates('code').head(5)
cash = e[(e.f>=0.96)&(e.f<0.99)&(~e.code.isin(large.code))].sort_values('prevclose', ascending=False).drop_duplicates('code').head(5)
sample = pd.concat([large, cash])
print('SAMPLE10 code name date prevclose preclose open close f go trig r_unadj% r_true% r_cache% '
      'ret_m60_p60_unadj% ret_m60_p60_true% ret_m60_p60_cache% full_unadj_x full_true_x full_cache_x prod_f_full')
for _, r in sample.iterrows():
    sub = df[df.code == r.code].reset_index(drop=True)
    pos = int(np.where(sub.date.values == r.date)[0][0])
    a, b = max(0, pos-60), min(len(sub)-1, pos+60)
    pf_win = float(np.prod(sub.f.values[a+1:b+1]))
    ru = sub.close[b]/sub.close[a]-1; rt = (sub.close[b]/sub.close[a])/pf_win-1; rc = sub.cacheC[b]/sub.cacheC[a]-1
    pf_full = float(np.prod(sub.f.values[1:]))
    fu = sub.close.iloc[-1]/sub.close.iloc[0]; ft = fu/pf_full; fc = sub.cacheC.iloc[-1]/sub.cacheC.iloc[0]
    print(f"SAMPLE {r.code} {name.get(r.code,'?')} {r.date} {r.prevclose:.2f} {r.preclose:.2f} {r.open:.2f} {r.close:.2f} "
          f"f={r.f:.4f} go={r.go:.4f} trig={bool(r.trig)} {r.r_unadj*100:+.2f} {r.r_true*100:+.2f} {r.r_cache*100:+.2f} "
          f"|m60p60 {ru*100:+.2f} {rt*100:+.2f} {rc*100:+.2f} |full {fu:.4f} {ft:.4f} {fc:.4f} prod_f={pf_full:.4f} "
          f"win={sub.date[a]}..{sub.date[b]}")
    # exact qfq vs hfq return identity on this stock
    farr = sub.f.values.copy(); raw = sub.close.values
    hfq = raw / np.cumprod(np.concatenate([[1.0], farr[1:]]))          # back-adj (past scaled down... level rises)
    qfq = raw * np.cumprod(np.concatenate([farr[:0:-1], [1.0]]))[::-1] if False else None
    # qfq: scale past by product of future f
    fut = np.ones(len(raw))
    for i in range(len(raw)-2, -1, -1): fut[i] = fut[i+1]*farr[i+1]
    qfq = raw * fut
    rq = qfq[1:]/qfq[:-1]-1; rh = hfq[1:]/hfq[:-1]-1; rt2 = sub.r_true.values[1:]
    print(f"QFQ_HFQ {r.code} max|rq-rh|={np.abs(rq-rh).max():.3e} max|rq-r_true|={np.abs(rq-rt2).max():.3e} "
          f"qfq_last/raw_last={qfq[-1]/raw[-1]:.4f} hfq_last/raw_last={hfq[-1]/raw[-1]:.4f}")

# ---- per-stock cumulative missed drag + 10d window hit rate
df['logf_missed'] = np.where(((df.f-1).abs()>0.002) & ~df.trig, np.log(df.f), 0.0)
per = df.groupby('code')['logf_missed'].sum()
per = per[per < 0]
print(f"MISSED_CUM stocks_with_missed={len(per)} prod_f_missed median={float(np.exp(per.median())):.4f} "
      f"p10={float(np.exp(per.quantile(.1))):.4f} p90={float(np.exp(per.quantile(.9))):.4f} min={float(np.exp(per.min())):.4f}")
yrs = (pd.Timestamp(days[-1]) - pd.Timestamp(days[0])).days/365.25
print(f"MISSED_ANNUAL_DRAG median={float(np.exp(per.median()/yrs)-1):.4%} over {yrs:.2f}y (cache understates true by this, approx)")
df['cumlog'] = df.groupby('code')['logf_missed'].cumsum()
df['win10'] = df['cumlog'] - df.groupby('code')['cumlog'].shift(10)
w = df['win10'].dropna()
print(f"WIN10 windows={len(w)} frac_containing_missed_ex={float((w< -0.002).mean()):.4%} "
      f"mean_drag_when_hit={float((np.exp(w[w<-0.002])-1).mean()):.4%} mean_drag_all={float((np.exp(w)-1).mean()):.4%}")

# ---- daily equal-weight (rebalanced) three calibers
ew = df.groupby('date')[['r_unadj','r_true','r_cache']].mean()
ew = ew[ew.index >= '2021-01-04']
def term(sub, col): return float(np.prod(1+sub[col].values))
for label, sub in [('ALL2021-2026', ew), ('2021-23', ew[ew.index<='2023-12-31']), ('2024-26', ew[ew.index>='2024-01-01'])]:
    print(f"EW {label} days={len(sub)} unadj={term(sub,'r_unadj'):.4f} cache={term(sub,'r_cache'):.4f} true={term(sub,'r_true'):.4f}")
for y in range(2021, 2027):
    sub = ew[ew.index.str[:4] == str(y)]
    if len(sub): print(f"EW_YEAR {y} days={len(sub)} unadj={term(sub,'r_unadj'):.4f} cache={term(sub,'r_cache'):.4f} true={term(sub,'r_true'):.4f}")
for cost in (0.0025, 0.005, 0.01):
    print(f"EW_COST {cost:.2%} one-roundtrip-haircut unadj={term(ew,'r_unadj')*(1-cost):.4f} "
          f"cache={term(ew,'r_cache')*(1-cost):.4f} true={term(ew,'r_true')*(1-cost):.4f}")
# drawdown of cache EW
nav = np.cumprod(1+ew.r_cache.values); dd = float((nav/np.maximum.accumulate(nav)-1).min())
navt = np.cumprod(1+ew.r_true.values); ddt = float((navt/np.maximum.accumulate(navt)-1).min())
print(f"EW_DD cache={dd:.4f} true={ddt:.4f}")
# weekly paired diff (5-trading-day blocks)
diff = (np.log1p(ew.r_cache) - np.log1p(ew.r_true)).values
nw = len(diff)//5; wk = diff[:nw*5].reshape(nw,5).sum(axis=1)
t = wk.mean()/(wk.std(ddof=1)/np.sqrt(nw))
print(f"WEEKLY cache-true logdiff weeks={nw} mean={wk.mean()*100:+.4f}% t={t:.2f}")
for label, sub in [('FALSE_TRIG_EX', false_trig.reindex(false_trig.r_cache.sub(false_trig.r_true).abs().sort_values(ascending=False).index).head(5)),
                   ('MISSED_BIG_EX', missed[missed.f<0.895].nsmallest(5,'f'))]:
    for _, r in sub.iterrows():
        print(f"{label} {r.code} {name.get(r.code,'?')} {r.date} prevclose={r.prevclose:.2f} preclose={r.preclose:.2f} open={r.open:.2f} close={r.close:.2f} f={r.f:.4f} go={r.go:.4f} gc={r.gc:.4f} r_true%={r.r_true*100:+.2f} r_cache%={r.r_cache*100:+.2f}")
print('DONE')
