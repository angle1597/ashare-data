#!/usr/bin/env python3
"""HELPER_TODO #16: holder count falls >=10% in each of two consecutive
disclosed periods + price near 250-day low, hold 20/60d.

PREREGISTERED primary (fixed before running):
  ratio_i = HOLDER_NUM/PRE_HOLDER_NUM-1 <= -10% AND ratio_{i-1} <= -10%
  (i-1 = previous disclosed record of same code; PRE fields cross-checked
  against previous record). Disclosure timing: signal usable only AFTER
  HOLD_NOTICE_DATE (actual disclosure date in item-5 data, not END_DATE);
  entry = first trading day strictly after notice date, at open (conservative:
  notice intraday timing unknown). rp250 = (C-min250)/(max250-min250) over
  250 trading days ending signal day (=last trading day <= notice), <=0.20.
  Hold H=20/60: sell close of entry+H (exit limit-down/suspension delay<=10d).
Filters: main board, incl. delisted (v2 panel), PIT isST=0 at signal+entry,
  signal close>=3, latest published netProfit>0 (fin_bs pubDate<=notice;
  missing/stale>400d excluded), entry gap<9.5% (one-word limit-up unbuyable
  approx), entry traded. Costs round-trip 0.25/0.5/1%.
Controls: same-(entry,H) eligible main-board EW mean -> excess;同期随机
  200 draws same n per entry date. Weekly t on ISO-week mean excess.
Portfolio terminal: single-stock non-overlapping basket, 30 seeds.
Rolling OOS: grid thr{5,10,15%} x rp{0.1,0.2,0.3} x H{20,60}=18 cells,
  prior-3y best net mean -> next year; fixed primary also reported.
Trials: 18 grid cells + 10 variant configs x2H = 38 cells.
Run: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH \
     python3 research/helper/16_holders/run.py
Env: V2DIR (default ~/workspace/18w-work), HOLDERS_DIR (item-5 parquet dir,
  default ~/workspace/helper05_work/data), OUTDIR (default script dir).
"""
import os, json, glob
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = os.environ.get('V2DIR', os.path.expanduser('~/workspace/18w-work'))
HD = os.environ.get('HOLDERS_DIR', os.path.expanduser('~/workspace/helper05_work/data'))
OUT = os.environ.get('OUTDIR', HERE)
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(16)
HS = [20, 60]

def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) < 3 or x.std(ddof=1) == 0: return float('nan')
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

def pct(x): return None if x is None or not np.isfinite(x) else round(100*float(x), 4)

# ---------- v2 panel ----------
z = np.load(f'{V2}/data/cache_full5_v2.npz', allow_pickle=True)
O, C, Hh, Ll, V = (z[k].astype(float) for k in 'OCHLV')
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
Hf = np.where(np.isfinite(Hh), Hh, Cf); Lf = np.where(np.isfinite(Ll), Ll, Cf)
ld = traded & (R <= -0.095) & (Cf <= Lf*1.001)
GAP = np.full_like(C, np.nan)
with np.errstate(all='ignore'):
    GAP[1:] = np.where(np.isfinite(O[1:]) & (O[1:] > 0) & (Cf[:-1] > 0), O[1:]/Cf[:-1]-1, np.nan)
# rp250 (250 trading days incl t, adjusted close; require t>=249)
rp250 = np.full_like(C, np.nan); distlow = np.full_like(C, np.nan)
Cdf = pd.DataFrame(Cf)
mn = Cdf.rolling(250).min().values; mx = Cdf.rolling(250).max().values
with np.errstate(all='ignore'):
    rp250 = np.where(mx > mn, (Cf-mn)/(mx-mn), np.nan)
    distlow = Cf/mn - 1
# latest published netProfit>0 matrix (fin_bs, pubDate PIT)
fin = pd.read_parquet(f'{V2}/data/fin_bs.parquet')
fin['code6'] = fin.code.astype(str).str[-6:]
fin['pub'] = pd.to_datetime(fin.pubDate)
fin['netProfit'] = pd.to_numeric(fin.netProfit, errors='coerce')
profit_ok = np.zeros((T, N), bool)
day_ts = pd.to_datetime(days)
for code, g in fin.sort_values('pub').groupby('code6'):
    j = sym_i.get(code)
    if j is None: continue
    idx = np.searchsorted(g.pub.values, day_ts.values, side='right') - 1
    ok = idx >= 0
    vals = np.where(ok, g.netProfit.values[np.maximum(idx, 0)], np.nan)
    age = np.where(ok, (day_ts.values - g.pub.values[np.maximum(idx, 0)]).astype('timedelta64[D]').astype(float), 1e9)
    profit_ok[:, j] = ok & (vals > 0) & (age <= 400)
elig = main[None, :] & traded & ~ISST & (Cf >= 3) & ~bad & profit_ok
entry_ok = elig & np.isfinite(GAP) & (GAP < 0.095) & np.isfinite(O) & (O > 0)
print(f'PANEL v2 T={T} N={N} {days[0]}..{days[-1]} main={main.sum()} profit_ok_share={profit_ok[main[None,:].repeat(T,0)].mean():.4f}')

# benchmark + random pool per H (eligible universe, entry open -> entry+H close)
bench, pool = {}, {}
for h in HS:
    ret = np.full((T, N), np.nan); x = np.arange(T-h)
    with np.errstate(all='ignore'): r = Cf[x+h]/O[x]-1
    ok = entry_ok[x] & traded[x+h] & np.isfinite(r) & (np.abs(r) < 2) & ((badcs[x+h+1]-badcs[x+1]) == 0)
    ret[x] = np.where(ok, r, np.nan); bench[h] = np.nanmean(ret, axis=1); pool[h] = ret
# market state: prior-20d EW daily mean cum
daily_ew = np.nanmean(np.where(elig, R, np.nan), axis=1)
mkt20 = pd.Series(daily_ew).rolling(20).sum().values

# ---------- holders (item 5) ----------
fs = sorted(glob.glob(f'{HD}/holdernum_*.parquet'))
df = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
for c in ['END_DATE','PRE_END_DATE','HOLD_NOTICE_DATE']: df[c] = pd.to_datetime(df[c])
df['code'] = df.SECURITY_CODE.astype(str).str.zfill(6)
funnel = [('holders rows item5', len(df))]
df = df.sort_values(['code','END_DATE','HOLD_NOTICE_DATE']).reset_index(drop=True)
df['ratio'] = df.HOLDER_NUM/df.PRE_HOLDER_NUM - 1
g = df.groupby('code')
df['ratio_prev'] = g.ratio.shift(1)
df['cum2'] = df.HOLDER_NUM/g.PRE_HOLDER_NUM.shift(1) - 1
df['prev_holder'] = g.HOLDER_NUM.shift(1); df['prev_end'] = g.END_DATE.shift(1)
df['prev_notice'] = g.HOLD_NOTICE_DATE.shift(1)
chk = df[df.prev_holder.notna()]
print(f'HOLDERS codes={df.code.nunique()} notice {df.HOLD_NOTICE_DATE.min().date()}..{df.HOLD_NOTICE_DATE.max().date()} '
      f'pre_match={np.isclose(chk.PRE_HOLDER_NUM, chk.prev_holder).mean():.6f} '
      f'notice_lag_med_d={(df.HOLD_NOTICE_DATE-df.END_DATE).dt.days.median()} '
      f'notice_before_end={int((df.HOLD_NOTICE_DATE<df.END_DATE).sum())}')
df = df[df.HOLDER_NUM > 0]; funnel.append(('holder_num>0', len(df)))
df = df[df.HOLD_NOTICE_DATE >= df.END_DATE]; funnel.append(('notice>=end (drop data errors)', len(df)))
df = df[df.prev_notice <= df.HOLD_NOTICE_DATE]; funnel.append(('prev record disclosed by notice', len(df)))

def build(mask, label):
    """mask over df -> trades frame with entry/rp/filters applied."""
    s = df[mask].copy()
    n0 = len(s)
    # entry = first trading day strictly after notice; signal day = entry-1
    s['entry_t'] = np.searchsorted(day_ts.values, s.HOLD_NOTICE_DATE.values, side='right')
    s = s[(s.entry_t >= 250) & (s.entry_t < T-61)].copy()
    s['j'] = s.code.map(sym_i); s = s[s.j.notna()].copy(); s['j'] = s.j.astype(int)
    s['sig_t'] = s.entry_t - 1
    e, j, st = s.entry_t.values, s.j.values, s.sig_t.values
    s['rp250'] = rp250[st, j]; s['distlow'] = distlow[st, j]
    s['sig_close'] = Cf[st, j]; s['gap'] = GAP[e, j]; s['entry_amt'] = AMT[e, j]
    s['sig_elig'] = elig[st, j]; s['entry_ok'] = entry_ok[e, j]
    s['mkt20'] = mkt20[st]
    s = s.sort_values(['code','entry_t','HOLD_NOTICE_DATE']).drop_duplicates(['code','entry_t'])
    print(f'BUILD {label}: raw={n0} in_panel_window={len(s)} sig_elig={int(s.sig_elig.sum())} entry_ok={int(s.entry_ok.sum())}')
    return s

def fwd(s, h, delay_entry=0):
    e = s.entry_t.values + delay_entry; j = s.j.values; x = e + h
    stale = np.zeros(len(s), bool); xx = x.copy()
    for _ in range(10):
        badx = (~traded[xx, j]) | ld[xx, j]
        if not badx.any(): break
        xx = np.where(badx & (xx < T-1), xx+1, xx)
    stale = (~traded[xx, j]) | ld[xx, j]
    with np.errstate(all='ignore'): r = Cf[xx, j]/O[e, j]-1
    badjump = (badcs[np.minimum(xx, T-1)+1, j] - badcs[e+1, j]) > 0
    ok = np.isfinite(r) & (np.abs(r) < 2) & ~badjump
    return np.where(ok, r, np.nan), xx, stale, int(badjump.sum())

def summarise(s, label, delay_entry=0):
    """s already filtered to primary-eligible rows. Returns dict per H."""
    out = {}
    for h in HS:
        r, xx, stale, nbad = fwd(s, h, delay_entry)
        d = s.assign(ret=r, exit_t=xx, stale=stale)
        d = d[np.isfinite(d.ret)].copy()
        d['bench'] = bench[h][d.entry_t.values + delay_entry]
        d['excess'] = d.ret - d.bench
        d['entry_date'] = [days[t] for t in d.entry_t.values + delay_entry]
        d['year'] = pd.to_datetime(d.entry_date).dt.year
        d['week'] = pd.to_datetime(d.entry_date).dt.strftime('%G-%V')
        wk = d.groupby('week').excess.mean(); wkn = d.groupby('week').ret.mean()
        res = dict(n=len(d), weeks=int(d.week.nunique()), codes=int(d.code.nunique()),
                   gross_mean_pct=pct(d.ret.mean()), median_pct=pct(d.ret.median()),
                   win=round(float((d.ret > 0).mean()), 4) if len(d) else None,
                   excess_mean_pct=pct(d.excess.mean()), weekly_t_excess=round(tstat(wk), 3),
                   weekly_t_net05=round(tstat(wkn-0.005), 3), stale=int(d.stale.sum()), badjump=nbad,
                   breakeven_cost_pct=pct(d.ret.mean()),
                   entry_range=[d.entry_date.min(), d.entry_date.max()] if len(d) else None)
        for cst in (0.0025, 0.005, 0.01): res[f'net_mean_{cst}_pct'] = pct(d.ret.mean()-cst)
        res['segments'] = {seg: dict(n=int(len(q)), net05_pct=pct(q.ret.mean()-0.005),
                                     excess_pct=pct(q.excess.mean()))
                           for seg, q in [('2021-23', d[d.year <= 2023]), ('2024-26', d[d.year >= 2024])]}
        res['yearly'] = {str(y): dict(n=int(len(q)), net05_pct=pct(q.ret.mean()-0.005),
                                      excess_pct=pct(q.excess.mean()))
                         for y, q in d.groupby('year')}
        # concentration: top-3 months by sum of net05
        d['month'] = d.entry_date.str[:7]; d['net05'] = d.ret-0.005
        ms = d.groupby('month').net05.sum().sort_values(ascending=False)
        res['top3_months'] = {k: round(float(v), 4) for k, v in ms.head(3).items()}
        res['top3_share_of_pos_months'] = round(float(ms.head(3).sum()/ms[ms > 0].sum()), 4) if (ms > 0).any() else None
        res['ex_top3m_net05_pct'] = pct(d[~d.month.isin(ms.head(3).index)].net05.mean())
        res['trim_best5_net05_pct'] = pct(d[d.ret <= d.ret.quantile(0.95)].net05.mean())
        res['trim_best5_excess_pct'] = pct(d[d.ret <= d.ret.quantile(0.95)].excess.mean())
        # random control: 200 draws, same n per entry date
        draws = []
        by_e = d.groupby(d.entry_t.values + delay_entry).size()
        for _ in range(200):
            tot, cnt = 0.0, 0
            for e, n in by_e.items():
                p = pool[h][e]; p = p[np.isfinite(p)]
                if len(p):
                    k = min(n, len(p)); tot += rng.choice(p, size=k, replace=False).sum(); cnt += k
            draws.append(tot/cnt)
        draws = np.array(draws)
        res['random_excess_mean_pct'] = pct(d.excess.mean())  # vs EW bench; random dist below
        res['random_draw_mean_pct'] = pct(draws.mean())
        res['random_draw_p5_p95_pct'] = [pct(np.quantile(draws, .05)), pct(np.quantile(draws, .95))]
        res['signal_gross_vs_random_p'] = round(float((draws >= d.ret.mean()).mean()), 4)
        # single-stock non-overlap basket, 30 seeds, cost 0.5% (and 0.25/1 via shift approx per trade count)
        terms, dds, ntr = [], [], []
        dd_ = d.sort_values('entry_t').reset_index(drop=True)
        for seed in range(30):
            r_ = np.random.default_rng(1000+seed)
            order = dd_.assign(k=r_.random(len(dd_))).sort_values(['entry_t','k'])
            # same-day random pick: shuffle within day then greedy non-overlap
            last_exit = -1; eq = [1.0]; cnt = 0
            for row in order.itertuples():
                if row.entry_t + delay_entry > last_exit:
                    eq.append(eq[-1]*(1+row.ret-0.005)); last_exit = row.exit_t; cnt += 1
            eq = np.array(eq); terms.append(eq[-1]); ntr.append(cnt)
            dds.append(float((eq/np.maximum.accumulate(eq)-1).min()))
        terms = np.array(terms)
        res['basket05'] = dict(term_median=round(float(np.median(terms)), 4),
                               p10=round(float(np.quantile(terms, .1)), 4),
                               p90=round(float(np.quantile(terms, .9)), 4),
                               maxdd_median=round(float(np.median(dds)), 4),
                               trades_median=int(np.median(ntr)))
        # capacity
        amt = d.entry_amt.values
        res['capacity'] = dict(amt_median_yi=round(float(np.nanmedian(amt))/1e8, 4),
                               amt_p10_yi=round(float(np.nanquantile(amt, .1))/1e8, 4),
                               over1pct={str(w): round(float(np.nanmean(w > 0.01*amt)), 4)
                                         for w in (100000, 500000, 2000000)})
        # market-state split
        res['mkt_state'] = {k: dict(n=int(len(q)), net05_pct=pct(q.ret.mean()-0.005),
                                    excess_pct=pct(q.excess.mean()))
                            for k, q in [('mkt20_up', d[d.mkt20 > 0]), ('mkt20_down', d[d.mkt20 <= 0])]}
        out[h] = res
        print(f'{label} H{h}: n={res["n"]} wks={res["weeks"]} gross={res["gross_mean_pct"]}% '
              f'net05={res["net_mean_0.005_pct"]}% excess={res["excess_mean_pct"]}% wk_t={res["weekly_t_excess"]} '
              f'basket_med={res["basket05"]["term_median"]} dd={res["basket05"]["maxdd_median"]} '
              f'seg={res["segments"]} rand_p={res["signal_gross_vs_random_p"]}')
        if label == 'PRIMARY':
            d_out = d[['code','SECURITY_NAME_ABBR','END_DATE','HOLD_NOTICE_DATE','ratio','ratio_prev',
                       'rp250','distlow','sig_close','gap','entry_date','ret','excess','stale']].copy()
            d_out['exit_date'] = [days[t] for t in d.exit_t.values]
            d_out.to_csv(f'{OUT}/trades_h{h}.csv', index=False)
            top = d.nlargest(10, 'ret')[['code','SECURITY_NAME_ABBR','entry_date','ret','excess']]
            bot = d.nsmallest(10, 'ret')[['code','SECURITY_NAME_ABBR','entry_date','ret','excess']]
            print(f'PRIMARY H{h} BEST10\n{top.to_string(index=False)}')
            print(f'PRIMARY H{h} WORST10\n{bot.to_string(index=False)}')
    return out

# primary + funnel
base = build((df.ratio <= -0.10) & (df.ratio_prev <= -0.10), 'holder2x-10%')
funnel += [('two periods each <=-10%', int(((df.ratio <= -0.10) & (df.ratio_prev <= -0.10)).sum())),
           ('in panel window+dedup code-entry', len(base)),
           ('rp250<=0.20', int((base.rp250 <= 0.20).sum())),
           ('+sig elig (main,nonST,>=3,profit>0)', int(((base.rp250 <= 0.20) & base.sig_elig).sum())),
           ('+entry ok (gap<9.5%,traded,nonST)', int(((base.rp250 <= 0.20) & base.sig_elig & base.entry_ok).sum()))]
for k, v in funnel: print(f'FUNNEL {k}: {v}')
prim = base[(base.rp250 <= 0.20) & base.sig_elig & base.entry_ok].copy()
results = {'primary': summarise(prim, 'PRIMARY')}

# variants
def elig_rows(s, rp=None):
    m = s.sig_elig & s.entry_ok
    if rp is not None: m &= s.rp250 <= rp
    return s[m].copy()
variants = {}
for thr in (0.05, 0.15):
    s = build((df.ratio <= -thr) & (df.ratio_prev <= -thr), f'thr{thr}')
    variants[f'thr{int(thr*100)}_rp20'] = summarise(elig_rows(s, 0.20), f'THR{int(thr*100)}')
for rp in (0.10, 0.30):
    variants[f'thr10_rp{int(rp*100)}'] = summarise(elig_rows(base, rp), f'RP{int(rp*100)}')
s = build((df.cum2 <= -0.10) & (df.ratio < 0) & (df.ratio_prev < 0), 'cum2')
variants['cum2_rp20'] = summarise(elig_rows(s, 0.20), 'CUM2')
variants['thr10_nolow'] = summarise(elig_rows(base, None), 'NOLOW')
# low-only control: all disclosures rp<=0.2 without holder condition (dedup code-entry)
s = build(df.ratio.notna(), 'all-disclosures')
variants['low_only'] = summarise(elig_rows(s, 0.20), 'LOWONLY')
# entry delay +5 trading days (disclosure-lag sensitivity)
variants['delay5'] = summarise(prim, 'DELAY5', delay_entry=5)
# 60-trading-day cooldown per code
cd = prim.sort_values(['code','entry_t']); keep, last = [], {}
for row in cd.itertuples():
    if row.entry_t - last.get(row.code, -10**9) >= 60:
        keep.append(row.Index); last[row.code] = row.entry_t
variants['cooldown60'] = summarise(prim.loc[keep], 'COOLDOWN60')
# no profit filter
base_noprofit = base.copy()
# elig without profit: recompute flags
e, j, st = base_noprofit.entry_t.values, base_noprofit.j.values, base_noprofit.sig_t.values
base_noprofit['sig_elig'] = (main[j] & traded[st, j] & ~ISST[st, j] & (Cf[st, j] >= 3))
base_noprofit['entry_ok'] = base_noprofit['sig_elig'] & entry_ok[e, j] | (main[j] & traded[e, j] & ~ISST[e, j] & (GAP[e, j] < 0.095))
variants['no_profit_filter'] = summarise(elig_rows(base_noprofit, 0.20), 'NOPROFIT')
results['variants'] = variants

# rolling OOS: grid thr x rp x H, prior-3y best net05 mean -> next year
grid = {}
for thr in (0.05, 0.10, 0.15):
    s = build((df.ratio <= -thr) & (df.ratio_prev <= -thr), f'grid{thr}')
    for rp in (0.10, 0.20, 0.30):
        ss = elig_rows(s, rp)
        for h in HS:
            r, xx, stale, _ = fwd(ss, h)
            d = ss.assign(ret=r); d = d[np.isfinite(d.ret)]
            d['year'] = pd.to_datetime([days[t] for t in d.entry_t.values]).year
            grid[(thr, rp, h)] = d
oos = []
for y in (2024, 2025, 2026):
    best = None
    for k, d in grid.items():
        tr = d[(d.year >= y-3) & (d.year < y)]
        if len(tr) >= 30:
            score = tr.ret.mean()-0.005
            if best is None or score > best[0]: best = (score, k, len(tr))
    score, k, ntr = best
    te = grid[k][grid[k].year == y]
    oos.append(dict(test_year=y, chosen=dict(thr=k[0], rp=k[1], h=k[2]),
                    train_net05_pct=pct(score), train_n=int(ntr),
                    test_n=len(te), test_net05_pct=pct(te.ret.mean()-0.005) if len(te) else None))
    print(f'OOS {y}: chosen thr={k[0]} rp={k[1]} H={k[2]} train_net05={pct(score)}% (n={ntr}) '
          f'test_net05={pct(te.ret.mean()-0.005) if len(te) else None}% (n={len(te)})')
results['rolling_oos'] = oos
ew = {}
for y0,y1 in [(2021,2026),(2021,2023),(2024,2026)]:
    m = np.array([y0 <= int(d[:4]) <= y1 for d in days])
    ew[f'{y0}-{y1}'] = round(float(np.prod(1+daily_ew[m])),4)
print('BENCH_EW_DAILY_TERMINAL gross, elig universe:', ew)
results['bench_ew_daily_terminal'] = ew
results['funnel'] = funnel
results['trials'] = 'grid 3thr x 3rp x 2H = 18 cells + 10 variant configs x 2H = 20 cells (thr5,thr15,rp10,rp30,cum2,nolow,lowonly,delay5,cooldown60,noprofit; some overlap grid) = 38 cells counted; Bonferroni |z|~3.22'
with open(f'{OUT}/results.json', 'w') as f: json.dump(results, f, ensure_ascii=False, indent=1, default=str)
print('TRIALS', results['trials'])
print('DONE')
