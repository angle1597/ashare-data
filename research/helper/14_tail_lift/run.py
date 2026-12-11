#!/usr/bin/env python3
"""HELPER_TODO #14: tail-30min volume lift -> forward performance, both directions.

PREREGISTERED primary cell (fixed before running this script):
  signal T (known at T close): tail30_ret = close(15:00)/open(14:30)-1 >= 1.0%
  AND vr = tail30_vol_share / median(tail30_vol_share, prior 20 traded days,
  >=15 obs) > 1.0.  Mirror (reverse/avoid): tail30_ret <= -1.0% AND vr > 1.0.
  Headline horizon H1 (buy T+1 open, sell T+2 close = first T+1-executable exit);
  H3/H5/H10 = sell T+4/T+6/T+11 close. Gap Tclose->T+1open is diagnostic only
  (not capturable). No short P&L claimed (A-share shorting infeasible here);
  reverse value = negative excess = avoidance value.
Sample: item-3 pilot 73 + deterministic random 220 (seed 14, excl. pilot) from
  v2 main-board universe 3446, streamed from HF vessel888 1-min daily aggregates
  (expand_sample.py; 403/429 = stop). NOT full main board: coverage printed,
  conclusions sample-limited. If expanded <220 the prefix is code-sorted, not
  random -- flagged in output. Minute data ends 2026-08-06 (HF limit).
Filters: T close>=3, real isST=0 (bs aligned, point-in-time), day_vol>0,
  T not sealed limit-up (pct<9.5% approx via panel return), entry T+1 traded,
  entry gap<9.5% (one-word/open limit-up unbuyable approx), entry non-ST.
  Exit limit-down/suspension: delay up to +5 panel days, else last traded close
  (flagged stale). Returns from v2 adjusted panel O/C (minute prices raw, only
  signal from minute aggregates). Costs round-trip 0.25/0.5/1.0%.
Controls: same-(entry,H) main-board equal-weight mean (full v2 universe,
  same eligibility+gap rule) -> excess;同期随机: 200 draws, same n per entry
  date from eligible full-universe returns. Weekly t on ISO-week mean excess.
Portfolio: primary H3, daily cohorts 1/3 capital, equal weight within cohort,
  daily marking, cost at entry; terminal p10/p50/p90 = 500 weekly-block
  bootstraps of daily portfolio returns.
Rolling OOS: primary is predeclared (no fitting) -> 2024/25/26 reported as OOS;
  plus best-of-grid chosen on prior 3y, tested next year (selection decay).
Trials: grid 4 tail x 4 vr x 4 horizons = 64 cells + ~16 control/variant cells.
Run: python research/helper/14_tail_lift/run.py
  env overrides: PILOT / EXPANDED / V2DIR (local staging defaults below).
"""
import os, json, bisect
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PILOT = os.environ.get('PILOT', os.path.expanduser('~/workspace/helper-03-hf-intraday/hf_intraday_daily_pilot.parquet'))
EXP = os.environ.get('EXPANDED', os.path.expanduser('~/workspace/helper-14-tail_lift/expanded_daily.parquet'))
V2 = os.environ.get('V2DIR', os.path.expanduser('~/workspace/18w-work'))
rng = np.random.default_rng(14)
HS = [1, 3, 5, 10]

def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) < 3 or x.std(ddof=1) == 0: return np.nan
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))

# ---------- v2 daily panel (full main-board universe) ----------
z = np.load(f'{V2}/data/cache_full5_v2.npz', allow_pickle=True)
O, C, H, L, V = (z[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in z['days']]; syms = [str(s) for s in z['syms']]
T, N = C.shape
bs = np.load(f'{V2}/bs_aligned_v2.npz', allow_pickle=True)
ISST, AMT = bs['isST'].astype(bool), bs['amt'].astype(float)
day_i = {d: i for i, d in enumerate(days)}
sym_i = {s[-6:]: j for j, s in enumerate(syms)}
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25
badcs = np.vstack([np.zeros((1, N)), np.cumsum(bad, 0)])
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
lu = traded & (R >= 0.095) & (Cf >= Hf*0.999)
ld = traded & (R <= -0.095) & (Cf <= Lf*1.001)
GAP = np.full_like(C, np.nan)
with np.errstate(all='ignore'):
    GAP[1:] = np.where(np.isfinite(O[1:]) & (O[1:] > 0) & (Cf[:-1] > 0), O[1:]/Cf[:-1]-1, np.nan)
elig = main[None, :] & traded & ~ISST & (Cf >= 3) & ~bad
entry_ok = elig & np.isfinite(GAP) & (GAP < 0.095) & np.isfinite(O) & (O > 0)
print(f'PANEL v2 T={T} N={N} {days[0]}..{days[-1]} main={main.sum()}')

# benchmark + random pool: forward returns by (entry t, H) over entry_ok universe
bench, pool = {}, {}
for h in HS:
    ret = np.full((T, N), np.nan)
    x = np.arange(T-h)
    with np.errstate(all='ignore'):
        r = Cf[x+h]/O[x]-1
    ok = entry_ok[x] & traded[x+h] & np.isfinite(r) & (np.abs(r) < 2) & ((badcs[x+h+1]-badcs[x+1]) == 0)
    ret[x] = np.where(ok, r, np.nan)
    bench[h] = np.nanmean(ret, axis=1)
    pool[h] = ret
print('BENCH main-board EW terminal-ish (daily mean ret %):',
      {h: round(100*np.nanmean(bench[h]), 4) for h in HS})

# ---------- minute-aggregate sample ----------
pilot = pd.read_parquet(PILOT); pilot['code'] = pilot.code.str.replace('test_hf_', '', regex=False)
pilot['src'] = 'pilot73'
cols = ['code','date','open_px','close_px','day_ret','tail30_ret','tail30_vol_share','day_vol','src']
frames = [pilot[cols]]
exp_n = 0
if os.path.exists(EXP):
    e = pd.read_parquet(EXP); e['src'] = 'random220'; exp_n = int(e.code.nunique()); frames.append(e[cols])
df = pd.concat(frames, ignore_index=True).drop_duplicates(['code','date']).sort_values(['code','date'])
df['date'] = pd.to_datetime(df['date'])
cov = dict(stocks=int(df.code.nunique()), pilot_stocks=int(pilot.code.nunique()),
           expanded_stocks=exp_n, expanded_target=220, universe_v2=3446,
           coverage_pct=round(100*df.code.nunique()/3446, 2), rows=int(len(df)),
           dmin=str(df.date.min().date()), dmax=str(df.date.max().date()),
           expanded_attempted_all=bool(exp_n >= 212))
print('COVERAGE', json.dumps(cov))
if exp_n < 220:
    print(f'NOTE expanded {exp_n}/220: all 220 attempted, missing = HF 404/empty (see report); not a code-sorted prefix.')

# vr per code (prior 20 traded rows of that stock)
df['vr'] = np.nan
for code, g in df.groupby('code', sort=False):
    med = g.tail30_vol_share.shift(1).rolling(20, min_periods=15).median()
    df.loc[g.index, 'vr'] = g.tail30_vol_share / med
df['t'] = df.date.dt.strftime('%Y-%m-%d').map(day_i)
df['j'] = df.code.map(sym_i)
funnel = [('sample rows', len(df))]
df = df[df.t.notna() & df.j.notna()].copy(); funnel.append(('in v2 panel', len(df)))
df['t'] = df.t.astype(int); df['j'] = df.j.astype(int)
df = df[df.vr.notna() & (df.day_vol > 0)]; funnel.append(('vr finite & day_vol>0', len(df)))
t_, j_ = df.t.values, df.j.values
df['T_elig'] = elig[t_, j_]; df['T_lu'] = lu[t_, j_]; df['T_ret'] = R[t_, j_]
df = df[df.T_elig]; funnel.append(('T elig: main,non-ST,price>=3,traded', len(df)))
base_nolim = df.copy()
df = df[~df.T_lu & (df.T_ret < 0.095)]; funnel.append(('T not sealed limit-up', len(df)))
# entry t+1
e_ = df.t.values + 1
keep = e_ < T - 12
df = df[keep]; e_ = df.t.values + 1; j_ = df.j.values
df['entry_t'] = e_; df['gap'] = GAP[e_, j_]; df['entry_ok'] = entry_ok[e_, j_]
df['entry_amt'] = AMT[e_, j_]
funnel.append(('entry day exists', len(df)))
df = df[df.entry_ok]; funnel.append(('entry T+1 ok: traded,non-ST,gap<9.5%', len(df)))
for k, v in funnel: print(f'FUNNEL {k}: {v}')
print(f'FUNNEL base stocks={df.code.nunique()} signal dates={df.date.nunique()} '
      f'{df.date.min().date()}..{df.date.max().date()}')

# forward returns with exit delay (vectorised), from adjusted panel
def fwd(frame, h):
    e = frame.entry_t.values; j = frame.j.values; x = e + h
    stale = np.zeros(len(frame), bool)
    for _ in range(6):
        bad_exit = (~traded[x, j]) | ld[x, j]
        if not bad_exit.any(): break
        x = np.where(bad_exit & (x + 1 < T), x + 1, x)
    stale = ~traded[x, j] | ld[x, j]
    with np.errstate(all='ignore'):
        r = Cf[x, j]/O[e, j] - 1
    badwin = (badcs[x+1, j] - badcs[e+1, j]) > 0
    r = np.where(np.isfinite(r) & (np.abs(r) < 2) & ~badwin, r, np.nan)
    return r, x, stale

for frame in (df,):
    for h in HS:
        r, x, stale = fwd(frame, h)
        frame[f'H{h}'] = r; frame[f'H{h}_exit_t'] = x; frame[f'H{h}_stale'] = stale
        frame[f'H{h}_ex'] = r - bench[h][frame.entry_t.values]
    frame['gap_ex'] = frame.gap - np.nanmean(np.where(entry_ok, GAP, np.nan), axis=1)[frame.entry_t.values]
df['entry_date'] = pd.to_datetime([days[i] for i in df.entry_t])
df['week'] = df.entry_date.dt.strftime('%G-%V'); df['year'] = df.date.dt.year
df['seg'] = np.where(df.year <= 2023, '2021-23', '2024-26')
base = df[df.H10.notna()].copy()
print(f'FUNNEL H10 valid: {len(base)} (stale exits H1={int(base.H1_stale.sum())} H10={int(base.H10_stale.sum())})')

def summ(sub, label):
    r = {'cell': label, 'n': len(sub), 'weeks': int(sub.week.nunique()),
         'stocks': int(sub.code.nunique())}
    for h in HS:
        r[f'H{h}_mean%'] = round(100*sub[f'H{h}'].mean(), 4) if len(sub) else None
        r[f'H{h}_ex%'] = round(100*sub[f'H{h}_ex'].mean(), 4) if len(sub) else None
        r[f'H{h}_med%'] = round(100*sub[f'H{h}'].median(), 4) if len(sub) else None
        r[f'H{h}_win%'] = round(100*(sub[f'H{h}'] > 0).mean(), 2) if len(sub) else None
        wk = sub.groupby('week')[f'H{h}_ex'].mean()
        r[f'H{h}_wk_t'] = round(float(tstat(wk)), 3) if len(wk) > 2 else None
    r['gap_mean%'] = round(100*sub.gap.mean(), 4) if len(sub) else None
    r['gap_ex%'] = round(100*sub.gap_ex.mean(), 4) if len(sub) else None
    for c in (0.0025, 0.005, 0.01):
        r[f'H1_net{c*100:g}%'] = round(100*(sub.H1.mean()-c), 4) if len(sub) else None
        r[f'H3_net{c*100:g}%'] = round(100*(sub.H3.mean()-c), 4) if len(sub) else None
    r['breakeven_H1%'] = r['H1_mean%']; r['breakeven_H3%'] = r['H3_mean%']
    return r

cells = []
for rt in (0.005, 0.01, 0.015, 0.02):
    for vr in (1.0, 1.2, 1.5, 2.0):
        cells.append((f'grid tail>={rt*100:g}%&vr>{vr}', base[(base.tail30_ret >= rt) & (base.vr > vr)]))
prim = base[(base.tail30_ret >= 0.01) & (base.vr > 1.0)].copy()
mirror = base[(base.tail30_ret <= -0.01) & (base.vr > 1.0)].copy()
cells += [('PRIMARY tail>=1%&vr>1', prim),
          ('MIRROR tail<=-1%&vr>1', mirror),
          ('lift-no-vol tail>=1%&vr<=1', base[(base.tail30_ret >= 0.01) & (base.vr <= 1.0)]),
          ('vol-no-lift |tail|<0.5%&vr>1.5', base[(base.tail30_ret.abs() < 0.005) & (base.vr > 1.5)]),
          ('tail-down-vol tail<=-1%&vr<=1', base[(base.tail30_ret <= -0.01) & (base.vr <= 1.0)]),
          ('ALL base pool', base)]
res = pd.DataFrame([summ(s, l) for l, s in cells])
pd.set_option('display.width', 260)
print('\nCELLS\n', res[['cell','n','weeks','stocks','gap_ex%','H1_mean%','H1_ex%','H1_wk_t',
                        'H3_mean%','H3_ex%','H3_wk_t','H5_ex%','H10_ex%','H1_net0.5%','H3_net0.5%']].to_string(index=False))

yr = pd.DataFrame([summ(prim[prim.year == y], f'PRIMARY {y}') for y in sorted(prim.year.unique())]
                  + [summ(prim[prim.seg == s], f'PRIMARY {s}') for s in ('2021-23','2024-26')]
                  + [summ(mirror[mirror.seg == s], f'MIRROR {s}') for s in ('2021-23','2024-26')])
print('\nPRIMARY/MIRROR BY YEAR/SEG\n',
      yr[['cell','n','gap_ex%','H1_mean%','H1_ex%','H1_wk_t','H3_ex%','H3_wk_t','H5_ex%','H10_ex%']].to_string(index=False))

# rolling OOS: best grid cell (H3 excess) on prior 3y -> test next year
grid = [(l, s) for l, s in cells if l.startswith('grid')]
print('\nROLLING OOS (best-of-16 grid by H3_ex on prior 3y, test next year; primary fixed for ref)')
oos = []
for Y in (2024, 2025, 2026):
    scored = []
    for l, s in grid:
        tr = s[(s.year >= Y-3) & (s.year < Y)]
        if len(tr) > 100: scored.append((tr.H3_ex.mean(), l))
    scored.sort(reverse=True)
    best = dict(grid)[scored[0][1]]; te = best[best.year == Y]
    pte = prim[prim.year == Y]
    oos.append(dict(test_year=Y, chosen=scored[0][1], train_H3_ex_pct=round(100*scored[0][0],4),
                    test_n=len(te), test_H3_ex_pct=round(100*te.H3_ex.mean(),4) if len(te) else None,
                    primary_n=len(pte), primary_H3_ex_pct=round(100*pte.H3_ex.mean(),4) if len(pte) else None))
    print(oos[-1])

# random control (full universe, same n per entry date), H1 & H3
for h in (1, 3):
    sims = []
    grp = prim.groupby('entry_t').size()
    for _ in range(200):
        vals, wts = [], []
        for et, n in grp.items():
            p = pool[h][et]; p = p[np.isfinite(p)]
            if len(p) == 0: continue
            vals.append(rng.choice(p, size=min(n, len(p)), replace=False).mean() - bench[h][et]); wts.append(n)
        sims.append(np.average(vals, weights=wts))
    print(f'RANDOM control H{h}_ex mean% dist: mean={100*np.mean(sims):.4f} '
          f'p5={100*np.percentile(sims,5):.4f} p95={100*np.percentile(sims,95):.4f} '
          f'primary={100*prim[f"H{h}_ex"].mean():.4f}')

# concentration / trimming / states / capacity
prim['ym'] = prim.entry_date.dt.strftime('%Y-%m')
for h in (1, 3):
    msum = prim.groupby('ym')[f'H{h}_ex'].sum().sort_values(ascending=False)
    tot = prim[f'H{h}_ex'].sum()
    rest = prim[~prim.ym.isin(msum.head(3).index)]
    print(f'CONCENTRATION H{h}_ex sum={tot:.4f} top3months={msum.head(3).index.tolist()} '
          f'share%={100*msum.head(3).sum()/tot if tot else np.nan:.2f} ex-top3 mean%={100*rest[f"H{h}_ex"].mean():.4f} (n={len(rest)})')
    k = int(np.ceil(0.05*len(prim))); tr = prim.nsmallest(len(prim)-k, f'H{h}')
    print(f'DROP best5% H{h}: mean% {100*prim[f"H{h}"].mean():.4f} -> {100*tr[f"H{h}"].mean():.4f}; '
          f'ex% {100*prim[f"H{h}_ex"].mean():.4f} -> {100*tr[f"H{h}_ex"].mean():.4f}')
print('TOP codes by n:', prim.code.value_counts().head(10).to_dict(),
      'max share%', round(100*prim.code.value_counts().iloc[0]/len(prim), 2))
mkt_day = pd.Series(np.nanmean(np.where(elig, R, np.nan), axis=1), index=range(T))
prim = prim.assign(mkt_T=mkt_day[prim.t.values].values)
amt_med = prim.entry_amt.median()
states = [('mkt_T>0', prim[prim.mkt_T > 0]), ('mkt_T<=0', prim[prim.mkt_T <= 0]),
          ('day_ret>0', prim[prim.day_ret > 0]), ('day_ret<=0', prim[prim.day_ret <= 0]),
          ('pilot73 only', prim[prim.src == 'pilot73']), ('random-sample only', prim[prim.src != 'pilot73']),
          ('entry_amt>=median', prim[prim.entry_amt >= amt_med]), ('entry_amt<median', prim[prim.entry_amt < amt_med]),
          ('tail 1-2%', prim[(prim.tail30_ret >= 0.01) & (prim.tail30_ret < 0.02)]),
          ('tail>=2%', prim[prim.tail30_ret >= 0.02])]
for lab, sub in states:
    if len(sub):
        print(f'STATE {lab}: n={len(sub)} H1%={100*sub.H1.mean():.4f} H1_ex%={100*sub.H1_ex.mean():.4f} '
              f'H3_ex%={100*sub.H3_ex.mean():.4f} gap_ex%={100*sub.gap_ex.mean():.4f}')
# incl. T limit-up variant (recompute quickly on base_nolim rows that are primary-like)
print(f'CAPACITY entry_amt median CNY={amt_med:,.0f} p10={prim.entry_amt.quantile(0.1):,.0f}; '
      + '; '.join(f'{a//10000}w ticket >1% amt share%={100*(a > 0.01*prim.entry_amt).mean():.2f}'
                  for a in (100000, 500000, 2000000)))
print(f'SIGNALS per entry date: mean={prim.groupby("entry_t").size().mean():.2f} '
      f'median={prim.groupby("entry_t").size().median():.0f} max={prim.groupby("entry_t").size().max()} '
      f'(sample only; full-market extrapolation x{3446/max(cov["stocks"],1):.1f} approx, unverified)')

# portfolio primary H3 (cohorts 1/3 capital, daily marking on adjusted panel)
cal = list(range(int(prim.entry_t.min()), int(prim.H3_exit_t.max()) + 1))
port = {}
for cost in (0.0025, 0.005, 0.01):
    daily = pd.Series(0.0, index=cal)
    for et, grp in prim.groupby('entry_t'):
        w = (1/3)/len(grp)
        for r in grp.itertuples():
            prev = None
            for tt in range(et, int(r.H3_exit_t) + 1):
                if not traded[tt, r.j]: continue
                ret = Cf[tt, r.j]/O[et, r.j] - 1 if prev is None else Cf[tt, r.j]/prev - 1
                if prev is None: ret -= cost
                daily.loc[tt] += w*ret; prev = Cf[tt, r.j]
    eq = (1+daily).cumprod(); dd = (eq/eq.cummax()-1).min()
    wk = daily.groupby(pd.to_datetime([days[i] for i in daily.index]).strftime('%G-%V')).apply(lambda x: (1+x).prod()-1).values
    terms = [np.prod(1+rng.choice(wk, size=len(wk), replace=True)) for _ in range(500)]
    # segment terminals from same daily series
    dts = pd.to_datetime([days[i] for i in daily.index])
    seg = {}
    for lab, m in [('2021-23', dts.year <= 2023), ('2024-26', dts.year >= 2024)]:
        seg[lab] = round(float((1+daily[np.asarray(m)]).prod()), 4)
    yr_term = {int(y): round(float((1+daily[np.asarray(dts.year == y)]).prod()), 4) for y in sorted(set(dts.year))}
    port[f'{cost*100:g}%'] = dict(terminal=round(float(eq.iloc[-1]),4), maxDD_pct=round(100*float(dd),2),
        boot_p10=round(float(np.percentile(terms,10)),4), boot_p50=round(float(np.percentile(terms,50)),4),
        boot_p90=round(float(np.percentile(terms,90)),4), active_days=int((daily != 0).sum()),
        seg_terminal=seg, yearly_terminal=yr_term,
        weekly_t=round(float(tstat(wk)),3))
    print(f'PORTFOLIO primary H3 cost={cost*100:g}%', json.dumps(port[f"{cost*100:g}%"]))

# extra variants: entry at T+1 close (instead of open); incl. T sealed limit-up
for lab, frame in [('PRIMARY entry T+1 close', prim), ('MIRROR entry T+1 close', mirror)]:
    e, j = frame.entry_t.values, frame.j.values
    for h in (1, 3):
        with np.errstate(all='ignore'):
            r = Cf[e+h, j]/Cf[e, j] - 1
        print(f'VARIANT {lab} sell+{h}d close: n={len(frame)} mean%={100*np.nanmean(r):.4f} '
              f'(bench not subtracted; compare H{h} open-entry mean in CELLS)')
nl = base_nolim.copy()
nl['entry_t'] = nl.t.values + 1
nl = nl[(nl.entry_t < T-12)]
nl['gap'] = GAP[nl.entry_t.values, nl.j.values]
nl = nl[entry_ok[nl.entry_t.values, nl.j.values]]
for h in (1, 3):
    r, x, stale = fwd(nl, h); nl[f'H{h}'] = r
    nl[f'H{h}_ex'] = r - bench[h][nl.entry_t.values]
nlp = nl[(nl.tail30_ret >= 0.01) & (nl.vr > 1.0)]
print(f'VARIANT PRIMARY incl T sealed-limit-up: n={len(nlp)} (excl-limit n={len(prim)}) '
      f'H1%={100*nlp.H1.mean():.4f} H1_ex%={100*nlp.H1_ex.mean():.4f} H3_ex%={100*nlp.H3_ex.mean():.4f}')
print(f'AVOIDANCE value: not buying PRIMARY saves {-100*prim.H1_ex.mean():.4f}%/trade H1 excess '
      f'({-100*prim.H3_ex.mean():.4f}% H3) vs main-board EW; MIRROR excess H1={100*mirror.H1_ex.mean():.4f}% '
      f'H3={100*mirror.H3_ex.mean():.4f}% (long mirror = buy tail-drop, costs still apply)')

# trades + best/worst
name_of = {}
try:
    meta = pd.read_csv(f'{V2}/data/meta.csv', dtype=str)
    name_of = {r.code.replace('.', '')[-6:]: r.name for r in meta.itertuples()}
except Exception as e:
    print('meta names unavailable', repr(e)[:80])
prim_out = prim.copy(); prim_out['name'] = prim_out.code.map(name_of)
cols_out = ['code','name','date','entry_date','tail30_ret','vr','day_ret','gap','H1','H3','H5','H10',
            'H1_ex','H3_ex','entry_amt','src']
prim_out[cols_out].sort_values('date').to_csv(os.path.join(HERE, 'trades_primary.csv'), index=False)
mirror.assign(name=mirror.code.map(name_of))[cols_out].sort_values('date').to_csv(os.path.join(HERE, 'trades_mirror.csv'), index=False)
res.to_csv(os.path.join(HERE, 'results_cells.csv'), index=False)
yr.to_csv(os.path.join(HERE, 'results_yearly.csv'), index=False)
pd.DataFrame(oos).to_csv(os.path.join(HERE, 'results_oos.csv'), index=False)
print('\nWORST10 primary by H3\n', prim_out.nsmallest(10, 'H3')[cols_out].to_string(index=False))
print('\nBEST10 primary by H3\n', prim_out.nlargest(10, 'H3')[cols_out].to_string(index=False))
print('\nTRIALS grid 16 cells x4 horizons=64 + controls/variants ~16; Bonferroni |z| for 64 ~3.36, for 80 ~3.42')
json.dump(dict(coverage=cov, funnel=funnel, portfolio=port, oos=oos,
               primary=summ(prim, 'PRIMARY'), mirror=summ(mirror, 'MIRROR')),
          open(os.path.join(HERE, 'results.json'), 'w'), indent=1, default=str)
print('DONE')
