#!/usr/bin/env python3
"""HELPER_TODO #15: LHB institution-seat net buying / seat net-buy tiers.
PRIMARY (fixed before running): stock-day on LHB, deduped seat rows,
  inst_net = sum NET over rows OPERATEDEPT_NAME=='机构专用' (code 0, both sides)
  > 0; buy T+1 open (gap>=9.5% one-word/open limit-up unbuyable, excluded),
  H5/H10 = sell entry+5/entry+10 close (exit limit-down/suspension delay<=5d),
  H1 diagnostic. T = LHB trade date, list known after T close.
KNOWN-游资 first-appearance: NO sourced seat list available -> NOT tested as
  named-游资; only institution + all-seat net-buy tiers (游资未核实). One
  exploratory variant: any non-institution, non-Stock-Connect seat first seen
  in this stock in prior 250 panel days (not a 游资 claim).
Data: item-5 lhbseat_YYYY.parquet (758357 rows) + lhb_YYYY (79126) local
  staging; v2 panel (main board incl delisted, point-in-time real isST,
  price>=3). Multi-reason stock-days repeat identical seat rows: dedup on
  (date,code,side,dept_code,dept_name,BUY,SELL).
Controls: same-(entry,H) main-board EW;同期随机 200 draws same n/entry date.
Portfolio: PRIMARY H5 daily cohorts 1/5 capital, EW in cohort, daily marking,
  cost at entry; p10/p50/p90 = 500 weekly-block bootstraps.
Trials: ~14 cells x 3 horizons + ~12 variants ~= 54.
Run: python research/helper/15_lhb/run.py  (env LHBDATA / V2DIR override)
"""
import os, json, glob
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
LHB = os.environ.get('LHBDATA', os.path.expanduser('~/workspace/helper05_work/data'))
V2 = os.environ.get('V2DIR', os.path.expanduser('~/workspace/18w-work'))
rng = np.random.default_rng(15); HS = [1, 5, 10]
def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return np.nan if len(x) < 3 or x.std(ddof=1) == 0 else x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))

# ---- v2 panel (reused from helper-14) ----
z = np.load(f'{V2}/data/cache_full5_v2.npz', allow_pickle=True)
O, C, H, L, V = (z[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in z['days']]; syms = [str(s) for s in z['syms']]
T, N = C.shape
bs = np.load(f'{V2}/bs_aligned_v2.npz', allow_pickle=True)
ISST, AMT = bs['isST'].astype(bool), bs['amt'].astype(float)
day_i = {d: i for i, d in enumerate(days)}; sym_i = {s[-6:]: j for j, s in enumerate(syms)}
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; badcs = np.vstack([np.zeros((1, N)), np.cumsum(bad, 0)])
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
lu = traded & (R >= 0.095) & (Cf >= Hf*0.999); ld = traded & (R <= -0.095) & (Cf <= Lf*1.001)
GAP = np.full_like(C, np.nan)
with np.errstate(all='ignore'):
    GAP[1:] = np.where(np.isfinite(O[1:]) & (O[1:] > 0) & (Cf[:-1] > 0), O[1:]/Cf[:-1]-1, np.nan)
elig = main[None, :] & traded & ~ISST & (Cf >= 3) & ~bad
entry_ok = elig & np.isfinite(GAP) & (GAP < 0.095) & np.isfinite(O) & (O > 0)
print(f'PANEL v2 T={T} N={N} {days[0]}..{days[-1]} main={main.sum()}')
bench, pool = {}, {}
for h in HS:
    ret = np.full((T, N), np.nan); x = np.arange(T-h)
    with np.errstate(all='ignore'): r = Cf[x+h]/O[x]-1
    ok = entry_ok[x] & traded[x+h] & np.isfinite(r) & (np.abs(r) < 2) & ((badcs[x+h+1]-badcs[x+1]) == 0)
    ret[x] = np.where(ok, r, np.nan); bench[h] = np.nanmean(ret, axis=1); pool[h] = ret
print('BENCH EW daily mean ret %:', {h: round(100*np.nanmean(bench[h]), 4) for h in HS})

# ---- LHB seats -> stock-day aggregates ----
seat = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f'{LHB}/lhbseat_20*.parquet'))], ignore_index=True)
lhb = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f'{LHB}/lhb_20*.parquet'))], ignore_index=True)
funnel = [('seat rows raw', len(seat)), ('lhb detail rows raw', len(lhb))]
print(f'LHB seat {seat.TRADE_DATE.min()}..{seat.TRADE_DATE.max()} detail {lhb.TRADE_DATE.min()}..{lhb.TRADE_DATE.max()}')
both=seat.BUY.notna()&seat.SELL.notna()
print('seat NET non-null share', float(seat.NET.notna().mean()), 'NET==BUY-SELL where both present', float((np.abs(seat.loc[both,'NET']-(seat.loc[both,'BUY']-seat.loc[both,'SELL']))<1).mean()))
seat['date'] = pd.to_datetime(seat.TRADE_DATE).dt.strftime('%Y-%m-%d')
seat = seat.drop_duplicates(['date','SECURITY_CODE','side','OPERATEDEPT_CODE','OPERATEDEPT_NAME','BUY','SELL'])
funnel.append(('seat rows dedup multi-reason', len(seat)))
seat['is_inst'] = seat.OPERATEDEPT_NAME == '机构专用'
seat['is_connect'] = seat.OPERATEDEPT_NAME.isin(['沪股通专用','深股通专用'])
print('inst rows dedup', int(seat.is_inst.sum()), 'connect rows', int(seat.is_connect.sum()),
      'distinct seats', int(seat.OPERATEDEPT_NAME.nunique()))
g = seat.groupby(['date','SECURITY_CODE'])
agg = pd.DataFrame(dict(
    seat_net=g.NET.sum(), amt=g.ACCUM_AMOUNT.max(), n_seat_rows=g.size(),
    inst_net=seat[seat.is_inst].groupby(['date','SECURITY_CODE']).NET.sum(),
    inst_buy=seat[seat.is_inst & (seat.side == 'buy')].groupby(['date','SECURITY_CODE']).NET.sum(),
    inst_sell=seat[seat.is_inst & (seat.side == 'sell')].groupby(['date','SECURITY_CODE']).NET.sum(),
    connect_net=seat[seat.is_connect].groupby(['date','SECURITY_CODE']).NET.sum(),
)).reset_index().rename(columns={'SECURITY_CODE': 'code'})
for c in ['inst_net','inst_buy','inst_sell','connect_net']: agg[c] = agg[c].fillna(0.0)
agg['has_inst'] = agg.set_index(['date','code']).index.isin(
    seat[seat.is_inst].groupby(['date','SECURITY_CODE']).size().index)
agg['inst_ratio'] = agg.inst_net/agg.amt; agg['seat_ratio'] = agg.seat_net/agg.amt
# exploratory: non-inst non-connect seat first seen in stock within prior 250 panel days
s2 = seat[~seat.is_inst & ~seat.is_connect].copy(); s2['t'] = s2.date.map(day_i)
first_keys = set()
for (code, dept), gg in s2.dropna(subset=['t']).sort_values('t').groupby(['SECURITY_CODE','OPERATEDEPT_NAME']):
    prev = -10**9
    for d, t in zip(gg.date, gg.t):
        if t - prev > 250: first_keys.add((d, code))
        prev = t
agg['seat_first250'] = [(d, c) in first_keys for d, c in zip(agg.date, agg.code)]
funnel.append(('stock-days aggregated', len(agg)))
agg['t'] = agg.date.map(day_i); agg['j'] = agg.code.map(sym_i)
df = agg[agg.t.notna() & agg.j.notna()].copy(); funnel.append(('in v2 panel (main-board syms)', len(df)))
df['t'] = df.t.astype(int); df['j'] = df.j.astype(int)
df = df[(df.date >= '2021-01-04') & (df.amt > 0)]; funnel.append(('date>=2021-01-04 & amt>0', len(df)))
t_, j_ = df.t.values, df.j.values
df['T_elig'] = elig[t_, j_]; df['T_lu'] = lu[t_, j_]; df['T_ret'] = R[t_, j_]
df = df[df.T_elig]; funnel.append(('T elig main/non-ST/price>=3/traded', len(df)))
df['entry_t'] = df.t + 1
df = df[df.entry_t < T-12]; funnel.append(('entry day exists', len(df)))
e_, j_ = df.entry_t.values, df.j.values
df['gap'] = GAP[e_, j_]; df['entry_ok'] = entry_ok[e_, j_]; df['entry_amt'] = AMT[e_, j_]
n_unbuy = int((~df.entry_ok).sum())
df = df[df.entry_ok].copy(); funnel.append(('entry T+1 ok gap<9.5% non-ST traded', len(df)))
print(f'FUNNEL entry-unbuyable dropped={n_unbuy} (incl one-word/open limit-up approx)')
for k, v in funnel: print(f'FUNNEL {k}: {v}')

def fwd(frame, h):
    e, j = frame.entry_t.values, frame.j.values; x = e + h
    for _ in range(6):
        be = (~traded[x, j]) | ld[x, j]
        if not be.any(): break
        x = np.where(be & (x+1 < T), x+1, x)
    stale = ~traded[x, j] | ld[x, j]
    with np.errstate(all='ignore'): r = Cf[x, j]/O[e, j]-1
    r = np.where(np.isfinite(r) & (np.abs(r) < 2) & ((badcs[x+1, j]-badcs[e+1, j]) == 0), r, np.nan)
    return r, x, stale
for h in HS:
    r, x, stale = fwd(df, h)
    df[f'H{h}'] = r; df[f'H{h}_exit_t'] = x; df[f'H{h}_stale'] = stale
    df[f'H{h}_ex'] = r - bench[h][df.entry_t.values]
df['gap_ex'] = df.gap - np.nanmean(np.where(entry_ok, GAP, np.nan), axis=1)[df.entry_t.values]
df['entry_date'] = pd.to_datetime([days[i] for i in df.entry_t])
df['week'] = df.entry_date.dt.strftime('%G-%V'); df['year'] = pd.to_datetime(df.date).dt.year
df['seg'] = np.where(df.year <= 2023, '2021-23', '2024-26')
base = df[df.H10.notna()].copy()
print(f'FUNNEL H10 valid: {len(base)} stale H5={int(base.H5_stale.sum())} H10={int(base.H10_stale.sum())} '
      f'stocks={base.code.nunique()} dates={base.date.nunique()} {base.date.min()}..{base.date.max()}')
print('BASE has_inst share%', round(100*base.has_inst.mean(), 2),
      'inst_net>0 share%', round(100*(base.inst_net > 0).mean(), 2),
      'T sealed LU share%', round(100*base.T_lu.mean(), 2))

def summ(sub, label):
    r = {'cell': label, 'n': len(sub), 'weeks': int(sub.week.nunique()), 'stocks': int(sub.code.nunique())}
    for h in HS:
        r[f'H{h}_mean%'] = round(100*sub[f'H{h}'].mean(), 4) if len(sub) else None
        r[f'H{h}_ex%'] = round(100*sub[f'H{h}_ex'].mean(), 4) if len(sub) else None
        r[f'H{h}_med%'] = round(100*sub[f'H{h}'].median(), 4) if len(sub) else None
        r[f'H{h}_win%'] = round(100*(sub[f'H{h}'] > 0).mean(), 2) if len(sub) else None
        r[f'H{h}_wk_t'] = round(float(tstat(sub.groupby('week')[f'H{h}_ex'].mean())), 3) if len(sub) else None
    r['gap_ex%'] = round(100*sub.gap_ex.mean(), 4) if len(sub) else None
    for c in (0.0025, 0.005, 0.01):
        r[f'H5_net{c*100:g}%'] = round(100*(sub.H5.mean()-c), 4) if len(sub) else None
        r[f'H10_net{c*100:g}%'] = round(100*(sub.H10.mean()-c), 4) if len(sub) else None
    r['breakeven_H5%'] = r['H5_mean%']; r['breakeven_H10%'] = r['H10_mean%']
    return r

prim = base[base.inst_net > 0].copy()
cells = [('PRIMARY inst_net>0', prim),
         ('inst_net>=1%amt', base[base.inst_ratio >= 0.01]),
         ('inst_net>=3%amt', base[base.inst_ratio >= 0.03]),
         ('inst 0<ratio<1%', base[(base.inst_ratio > 0) & (base.inst_ratio < 0.01)]),
         ('inst 1-3%amt', base[(base.inst_ratio >= 0.01) & (base.inst_ratio < 0.03)]),
         ('inst present net<=0', base[base.has_inst & (base.inst_net <= 0)]),
         ('inst absent', base[~base.has_inst]),
         ('seat_net_ratio>=3%', base[base.seat_ratio >= 0.03]),
         ('seat_net_ratio 0-3%', base[(base.seat_ratio >= 0) & (base.seat_ratio < 0.03)]),
         ('seat_net_ratio -3-0%', base[(base.seat_ratio >= -0.03) & (base.seat_ratio < 0)]),
         ('seat_net_ratio<-3%', base[base.seat_ratio < -0.03]),
         ('connect_net>0', base[base.connect_net > 0]),
         ('EXPLOR seat_first250 (not 游资)', base[base.seat_first250]),
         ('ALL LHB base', base)]
res = pd.DataFrame([summ(s, l) for l, s in cells])
pd.set_option('display.width', 280)
print('\nCELLS\n', res[['cell','n','weeks','stocks','gap_ex%','H1_ex%','H1_wk_t','H5_mean%','H5_ex%','H5_wk_t',
                        'H10_mean%','H10_ex%','H10_wk_t','H5_net0.5%','H10_net0.5%']].to_string(index=False))
yr = pd.DataFrame([summ(prim[prim.year == y], f'PRIMARY {y}') for y in sorted(prim.year.unique())]
                  + [summ(prim[prim.seg == s], f'PRIMARY {s}') for s in ('2021-23','2024-26')]
                  + [summ(base[(base.inst_ratio >= 0.01) & (base.seg == s)], f'inst>=1% {s}') for s in ('2021-23','2024-26')])
print('\nPRIMARY BY YEAR/SEG\n', yr[['cell','n','gap_ex%','H5_mean%','H5_ex%','H5_wk_t','H10_ex%','H10_wk_t']].to_string(index=False))

print('\nROLLING OOS (best of inst tiers >0/>=1%/>=3% by H5_ex prior3y -> next yr; primary ref)')
tiers = dict(cells[0:3]); oos = []
for Y in (2024, 2025, 2026):
    scored = sorted(((s[(s.year >= Y-3) & (s.year < Y)].H5_ex.mean(), l) for l, s in tiers.items()
                     if len(s[(s.year >= Y-3) & (s.year < Y)]) > 100), reverse=True)
    te = tiers[scored[0][1]]; te = te[te.year == Y]; pte = prim[prim.year == Y]
    oos.append(dict(test_year=Y, chosen=scored[0][1], train_H5_ex_pct=round(100*scored[0][0], 4),
                    test_n=len(te), test_H5_ex_pct=round(100*te.H5_ex.mean(), 4),
                    primary_n=len(pte), primary_H5_ex_pct=round(100*pte.H5_ex.mean(), 4)))
    print(oos[-1])

for h in (5, 10):
    sims = []; grp = prim.groupby('entry_t').size()
    for _ in range(200):
        vals, wts = [], []
        for et, n in grp.items():
            p = pool[h][et]; p = p[np.isfinite(p)]
            if len(p): vals.append(rng.choice(p, size=min(n, len(p)), replace=False).mean()-bench[h][et]); wts.append(n)
        sims.append(np.average(vals, weights=wts))
    print(f'RANDOM H{h}_ex: mean={100*np.mean(sims):.4f} p5={100*np.percentile(sims,5):.4f} '
          f'p95={100*np.percentile(sims,95):.4f} primary={100*prim[f"H{h}_ex"].mean():.4f}')

prim = prim.assign(ym=prim.entry_date.dt.strftime('%Y-%m'))
for h in (5, 10):
    msum = prim.groupby('ym')[f'H{h}_ex'].sum().sort_values(ascending=False); tot = prim[f'H{h}_ex'].sum()
    rest = prim[~prim.ym.isin(msum.head(3).index)]
    print(f'CONCENTRATION H{h}_ex sum={tot:.4f} top3={msum.head(3).index.tolist()} '
          f'share%={100*msum.head(3).sum()/tot if tot else np.nan:.2f} ex-top3 mean%={100*rest[f"H{h}_ex"].mean():.4f} n={len(rest)}')
    k = int(np.ceil(0.05*len(prim))); tr = prim.nsmallest(len(prim)-k, f'H{h}')
    print(f'DROP best5% H{h}: mean% {100*prim[f"H{h}"].mean():.4f}->{100*tr[f"H{h}"].mean():.4f} '
          f'ex% {100*prim[f"H{h}_ex"].mean():.4f}->{100*tr[f"H{h}_ex"].mean():.4f}')
mkt_day = pd.Series(np.nanmean(np.where(elig, R, np.nan), axis=1), index=range(T))
prim = prim.assign(mkt_T=mkt_day[prim.t.values].values)
amt_med = prim.entry_amt.median()
states = [('mkt_T>0', prim[prim.mkt_T > 0]), ('mkt_T<=0', prim[prim.mkt_T <= 0]),
          ('T_ret>0', prim[prim.T_ret > 0]), ('T_ret<=0', prim[prim.T_ret <= 0]),
          ('T sealed LU', prim[prim.T_lu]), ('T not LU', prim[~prim.T_lu]),
          ('gap>0', prim[prim.gap > 0]), ('gap<=0', prim[prim.gap <= 0]),
          ('entry_amt>=med', prim[prim.entry_amt >= amt_med]), ('entry_amt<med', prim[prim.entry_amt < amt_med])]
for lab, sub in states:
    if len(sub): print(f'STATE {lab}: n={len(sub)} H5%={100*sub.H5.mean():.4f} H5_ex%={100*sub.H5_ex.mean():.4f} '
                       f'H10_ex%={100*sub.H10_ex.mean():.4f} gap_ex%={100*sub.gap_ex.mean():.4f}')
print(f'CAPACITY entry_amt med={amt_med:,.0f} p10={prim.entry_amt.quantile(0.1):,.0f}; ' +
      '; '.join(f'{a//10000}w>1%amt share%={100*(a > 0.01*prim.entry_amt).mean():.2f}' for a in (100000, 500000, 2000000)))
print(f'SIGNALS/entry date mean={prim.groupby("entry_t").size().mean():.2f} '
      f'median={prim.groupby("entry_t").size().median():.0f} max={prim.groupby("entry_t").size().max()}')

# portfolio PRIMARY H5, cohorts 1/5
cal = list(range(int(prim.entry_t.min()), int(prim.H5_exit_t.max())+1)); port = {}
for cost in (0.0025, 0.005, 0.01):
    daily = pd.Series(0.0, index=cal)
    for et, grp in prim.groupby('entry_t'):
        w = (1/5)/len(grp)
        for r in grp.itertuples():
            prev = None
            for tt in range(et, int(r.H5_exit_t)+1):
                if not traded[tt, r.j]: continue
                ret = Cf[tt, r.j]/O[et, r.j]-1 if prev is None else Cf[tt, r.j]/prev-1
                if prev is None: ret -= cost
                daily.loc[tt] += w*ret; prev = Cf[tt, r.j]
    eq = (1+daily).cumprod(); dd = (eq/eq.cummax()-1).min()
    wk = daily.groupby(pd.to_datetime([days[i] for i in daily.index]).strftime('%G-%V')).apply(lambda x: (1+x).prod()-1).values
    terms = [np.prod(1+rng.choice(wk, size=len(wk), replace=True)) for _ in range(500)]
    dts = pd.to_datetime([days[i] for i in daily.index])
    port[f'{cost*100:g}%'] = dict(
        terminal=round(float(eq.iloc[-1]), 4), maxDD_pct=round(100*float(dd), 2),
        boot_p10=round(float(np.percentile(terms, 10)), 4), boot_p50=round(float(np.percentile(terms, 50)), 4),
        boot_p90=round(float(np.percentile(terms, 90)), 4),
        seg_terminal={lab: round(float((1+daily[np.asarray(m)]).prod()), 4)
                      for lab, m in [('2021-23', dts.year <= 2023), ('2024-26', dts.year >= 2024)]},
        yearly_terminal={int(y): round(float((1+daily[np.asarray(dts.year == y)]).prod()), 4) for y in sorted(set(dts.year))},
        weekly_t=round(float(tstat(wk)), 3), worst_month_pct=round(100*float(
            daily.groupby(dts.strftime('%Y-%m')).apply(lambda x: (1+x).prod()-1).min()), 2))
    print(f'PORTFOLIO PRIMARY H5 cost={cost*100:g}%', json.dumps(port[f'{cost*100:g}%']))

# variants: entry T+1 close; excl T sealed LU
e, j = prim.entry_t.values, prim.j.values
for h in (5, 10):
    with np.errstate(all='ignore'): r = Cf[e+h, j]/Cf[e, j]-1
    print(f'VARIANT PRIMARY entry T+1 close sell+{h}d: mean%={100*np.nanmean(r):.4f} (no bench sub)')
nl = prim[~prim.T_lu]
print(f'VARIANT PRIMARY excl T sealed LU: n={len(nl)} H5%={100*nl.H5.mean():.4f} H5_ex%={100*nl.H5_ex.mean():.4f} H10_ex%={100*nl.H10_ex.mean():.4f}')

name_of = {}
try:
    meta = pd.read_csv(f'{V2}/data/meta.csv', dtype=str)
    name_of = {r.code.replace('.', '')[-6:]: r.name for r in meta.itertuples()}
except Exception as ex: print('meta unavailable', repr(ex)[:80])
out = prim.assign(name=prim.code.map(name_of))
cols = ['code','name','date','entry_date','inst_net','inst_ratio','seat_ratio','T_ret','gap',
        'H1','H5','H10','H5_ex','H10_ex','entry_amt']
out[cols].sort_values('date').to_csv(os.path.join(HERE, 'trades_primary.csv'), index=False)
base.assign(name=base.code.map(name_of))[cols+['has_inst','seat_first250']].sort_values('date').to_csv(
    os.path.join(HERE, 'trades_all_lhb.csv'), index=False)
res.to_csv(os.path.join(HERE, 'results_cells.csv'), index=False)
yr.to_csv(os.path.join(HERE, 'results_yearly.csv'), index=False)
pd.DataFrame(oos).to_csv(os.path.join(HERE, 'results_oos.csv'), index=False)
print('\nWORST10 primary by H5\n', out.nsmallest(10, 'H5')[cols].to_string(index=False))
print('\nBEST10 primary by H5\n', out.nlargest(10, 'H5')[cols].to_string(index=False))
print('\nTRIALS ~14 cells x3 horizons=42 + variants ~12 = ~54; Bonferroni |z| ~3.31')
json.dump(dict(funnel=funnel, portfolio=port, oos=oos, primary=summ(prim, 'PRIMARY')),
          open(os.path.join(HERE, 'results.json'), 'w'), indent=1, default=str)
print('DONE')
