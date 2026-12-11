#!/usr/bin/env python3
"""HELPER_TODO #257: item-16 holders rule, last-12-months OOS review ONLY.
Frozen rule from research/helper/16_holders (no retuning, 0 new trials):
  ratio_i=HOLDER_NUM/PRE_HOLDER_NUM-1<=-10% AND ratio_{i-1}<=-10%,
  rp250=(C-min250)/(max250-min250)<=0.20 on signal day.
  Entry: first trading day strictly after HOLD_NOTICE_DATE, open;
  gap>=9.5% unbuyable excluded. Exit: close entry+H (H=20/60),
  limit-down/suspension delay<=10d. Main board incl delisted, PIT isST=0
  signal+entry, signal close>=3, latest published netProfit>0 (<=400d).
Window: entry dates in last 12 calendar months of panel
  [panel_end-12mo+1d, panel_end]; per H, entries whose exit is beyond
  panel end are censored (counted, excluded). Pre-window same-rule
  stats printed as reference only.
Controls: same-(entry,H) eligible main-board EW excess;同期随机 200 draws.
Weekly t on ISO-week mean excess / net. Basket: single-stock
  non-overlapping, 30 seeds, 0.5% cost (same as item 16).
Run: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH \
     python3 research/helper/257_holders_oos/run.py
Env: V2DIR (default ~/workspace/18w-work), HOLDERS_DIR
     (default ~/workspace/helper05_work/data), OUTDIR (default script dir).
"""
import os, json, glob
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = os.environ.get('V2DIR', os.path.expanduser('~/workspace/18w-work'))
HD = os.environ.get('HOLDERS_DIR', os.path.expanduser('~/workspace/helper05_work/data'))
OUT = os.environ.get('OUTDIR', HERE)
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(257)
HS = [20, 60]

def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) < 3 or x.std(ddof=1) == 0: return float('nan')
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

def pct(x): return None if x is None or not np.isfinite(x) else round(100*float(x), 4)
def r4(x): return None if x is None or not np.isfinite(x) else round(float(x), 4)

# ---------- v2 panel (identical construction to item 16) ----------
z = np.load(f'{V2}/data/cache_full5_v2.npz', allow_pickle=True)
O, C, Hh, Ll, V = (z[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in z['days']]; syms = [str(s) for s in z['syms']]
T, N = C.shape
bs = np.load(f'{V2}/bs_aligned_v2.npz', allow_pickle=True)
ISST, AMT = bs['isST'].astype(bool), bs['amt'].astype(float)
sym_i = {s[-6:]: j for j, s in enumerate(syms)}
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25
badcs = np.vstack([np.zeros((1, N)), np.cumsum(bad, 0)])
Lf = np.where(np.isfinite(Ll), Ll, Cf)
ld = traded & (R <= -0.095) & (Cf <= Lf*1.001)
GAP = np.full_like(C, np.nan)
with np.errstate(all='ignore'):
    GAP[1:] = np.where(np.isfinite(O[1:]) & (O[1:] > 0) & (Cf[:-1] > 0), O[1:]/Cf[:-1]-1, np.nan)
Cdf = pd.DataFrame(Cf)
mn = Cdf.rolling(250).min().values; mx = Cdf.rolling(250).max().values
with np.errstate(all='ignore'):
    rp250 = np.where(mx > mn, (Cf-mn)/(mx-mn), np.nan)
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
panel_end = pd.Timestamp(days[-1])
win_start = panel_end - pd.DateOffset(months=12) + pd.Timedelta(days=1)
print(f'PANEL v2 T={T} N={N} {days[0]}..{days[-1]} main={main.sum()}')
print(f'WINDOW entry {win_start.date()}..{panel_end.date()} (last 12 calendar months of panel)')

bench, pool = {}, {}
for h in HS:
    ret = np.full((T, N), np.nan); x = np.arange(T-h)
    with np.errstate(all='ignore'): r = Cf[x+h]/O[x]-1
    ok = entry_ok[x] & traded[x+h] & np.isfinite(r) & (np.abs(r) < 2) & ((badcs[x+h+1]-badcs[x+1]) == 0)
    ret[x] = np.where(ok, r, np.nan); bench[h] = np.nanmean(ret, axis=1); pool[h] = ret
daily_ew = np.nanmean(np.where(elig, R, np.nan), axis=1)

# ---------- holders (item 5), identical cleaning to item 16 ----------
fs = sorted(glob.glob(f'{HD}/holdernum_*.parquet'))
df = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
for c in ['END_DATE','PRE_END_DATE','HOLD_NOTICE_DATE']: df[c] = pd.to_datetime(df[c])
df['code'] = df.SECURITY_CODE.astype(str).str.zfill(6)
funnel = [('holders rows item5', len(df))]
df = df.sort_values(['code','END_DATE','HOLD_NOTICE_DATE']).reset_index(drop=True)
df['ratio'] = df.HOLDER_NUM/df.PRE_HOLDER_NUM - 1
g = df.groupby('code')
df['ratio_prev'] = g.ratio.shift(1)
df['prev_holder'] = g.HOLDER_NUM.shift(1)
df['prev_notice'] = g.HOLD_NOTICE_DATE.shift(1)
chk = df[df.prev_holder.notna()]
print(f'HOLDERS codes={df.code.nunique()} notice {df.HOLD_NOTICE_DATE.min().date()}..{df.HOLD_NOTICE_DATE.max().date()} '
      f'pre_match={np.isclose(chk.PRE_HOLDER_NUM, chk.prev_holder).mean():.6f} '
      f'notice_lag_med_d={(df.HOLD_NOTICE_DATE-df.END_DATE).dt.days.median()} '
      f'notice_before_end={int((df.HOLD_NOTICE_DATE<df.END_DATE).sum())}')
df = df[df.HOLDER_NUM > 0]; funnel.append(('holder_num>0', len(df)))
df = df[df.HOLD_NOTICE_DATE >= df.END_DATE]; funnel.append(('notice>=end (drop data errors)', len(df)))
df = df[df.prev_notice <= df.HOLD_NOTICE_DATE]; funnel.append(('prev record disclosed by notice', len(df)))
sig = df[(df.ratio <= -0.10) & (df.ratio_prev <= -0.10)].copy()
funnel.append(('two periods each <=-10% (frozen)', len(sig)))
sig['entry_t'] = np.searchsorted(day_ts.values, sig.HOLD_NOTICE_DATE.values, side='right')
funnel.append(('entry beyond panel end (notice after last panel day)', int((sig.entry_t >= T).sum())))
s = sig[(sig.entry_t >= 250) & (sig.entry_t < T)].copy()
s['j'] = s.code.map(sym_i); s = s[s.j.notna()].copy(); s['j'] = s.j.astype(int)
s['sig_t'] = s.entry_t - 1
e, j, st = s.entry_t.values, s.j.values, s.sig_t.values
s['rp250'] = rp250[st, j]; s['sig_close'] = Cf[st, j]; s['gap'] = GAP[e, j]
s['sig_elig'] = elig[st, j]; s['entry_ok'] = entry_ok[e, j]
s = s.sort_values(['code','entry_t','HOLD_NOTICE_DATE']).drop_duplicates(['code','entry_t'])
funnel += [('in panel window+dedup code-entry', len(s)),
           ('rp250<=0.20 (frozen)', int((s.rp250 <= 0.20).sum())),
           ('+sig elig (main,nonST,>=3,profit>0)', int(((s.rp250 <= 0.20) & s.sig_elig).sum())),
           ('+entry ok (gap<9.5%,traded,nonST)', int(((s.rp250 <= 0.20) & s.sig_elig & s.entry_ok).sum()))]
for k, v in funnel: print(f'FUNNEL {k}: {v}')
prim = s[(s.rp250 <= 0.20) & s.sig_elig & s.entry_ok].copy()
prim['entry_date'] = [days[t] for t in prim.entry_t.values]
prim['entry_ts'] = pd.to_datetime(prim.entry_date)
print(f'PRIM all entries n={len(prim)} {prim.entry_date.min()}..{prim.entry_date.max()}')

def fwd(s_, h):
    e = s_.entry_t.values; j = s_.j.values; x = e + h
    xx = x.copy()
    for _ in range(10):
        badx = (~traded[xx, j]) | ld[xx, j]
        if not badx.any(): break
        xx = np.where(badx & (xx < T-1), xx+1, xx)
    stale = (~traded[xx, j]) | ld[xx, j]
    with np.errstate(all='ignore'): r = Cf[xx, j]/O[e, j]-1
    badjump = (badcs[np.minimum(xx, T-1)+1, j] - badcs[e+1, j]) > 0
    ok = np.isfinite(r) & (np.abs(r) < 2) & ~badjump
    return np.where(ok, r, np.nan), xx, stale, int(badjump.sum())

def stats(d, label):
    """d: trades with ret/excess/entry_date. Returns dict; prints one line."""
    if len(d) == 0:
        print(f'{label}: n=0'); return dict(n=0)
    wk = d.groupby('week').excess.mean(); wkn = d.groupby('week').ret.mean()
    res = dict(n=len(d), weeks=int(d.week.nunique()), codes=int(d.code.nunique()),
               entry_range=[d.entry_date.min(), d.entry_date.max()],
               gross_mean_pct=pct(d.ret.mean()), median_pct=pct(d.ret.median()),
               win=r4((d.ret > 0).mean()), excess_mean_pct=pct(d.excess.mean()),
               bench_mean_pct=pct((d.ret-d.excess).mean()),
               weekly_t_excess=r4(tstat(wk)), weekly_t_net05=r4(tstat(wkn-0.005)),
               trade_t_excess=r4(tstat(d.excess)), stale=int(d.stale.sum()))
    for cst in (0.0025, 0.005, 0.01): res[f'net_mean_{cst}_pct'] = pct(d.ret.mean()-cst)
    print(f'{label}: n={res["n"]} wks={res["weeks"]} range={res["entry_range"]} '
          f'gross={res["gross_mean_pct"]}% net025={res["net_mean_0.0025_pct"]}% '
          f'net05={res["net_mean_0.005_pct"]}% net1={res["net_mean_0.01_pct"]}% '
          f'median={res["median_pct"]}% win={res["win"]} bench={res["bench_mean_pct"]}% '
          f'excess={res["excess_mean_pct"]}% wk_t_excess={res["weekly_t_excess"]} '
          f'wk_t_net05={res["weekly_t_net05"]} trade_t_excess={res["trade_t_excess"]} stale={res["stale"]}')
    return res

def basket(d, label):
    terms, dds, ntr = [], [], []
    dd_ = d.sort_values('entry_t').reset_index(drop=True)
    for seed in range(30):
        r_ = np.random.default_rng(1000+seed)
        order = dd_.assign(k=r_.random(len(dd_))).sort_values(['entry_t','k'])
        last_exit = -1; eq = [1.0]; cnt = 0
        for row in order.itertuples():
            if row.entry_t > last_exit:
                eq.append(eq[-1]*(1+row.ret-0.005)); last_exit = row.exit_t; cnt += 1
        eq = np.array(eq); terms.append(eq[-1]); ntr.append(cnt)
        dds.append(float((eq/np.maximum.accumulate(eq)-1).min()))
    res = dict(term_median=r4(np.median(terms)), p10=r4(np.quantile(terms,.1)),
               p90=r4(np.quantile(terms,.9)), maxdd_median=r4(np.median(dds)),
               trades_median=int(np.median(ntr)))
    print(f'{label} BASKET05 term_med={res["term_median"]} p10={res["p10"]} p90={res["p90"]} '
          f'maxdd_med={res["maxdd_median"]} trades_med={res["trades_median"]}')
    return res

def random_ctrl(d, h, label):
    draws = []
    for _ in range(200):
        tot, cnt = 0.0, 0
        for e_, n in d.groupby('entry_t').size().items():
            p = pool[h][e_]; p = p[np.isfinite(p)]
            if len(p):
                k = min(n, len(p)); tot += rng.choice(p, size=k, replace=False).sum(); cnt += k
        draws.append(tot/cnt)
    draws = np.array(draws)
    res = dict(random_draw_mean_pct=pct(draws.mean()),
               random_draw_p5_p95_pct=[pct(np.quantile(draws,.05)), pct(np.quantile(draws,.95))],
               signal_gross_vs_random_p=r4((draws >= d.ret.mean()).mean()))
    print(f'{label} RANDOM200 mean={res["random_draw_mean_pct"]}% '
          f'p5_p95={res["random_draw_p5_p95_pct"]} p_signal_ge={res["signal_gross_vs_random_p"]}')
    return res

results = {'window': [str(win_start.date()), str(panel_end.date())],
           'panel': [days[0], days[-1]], 'funnel': funnel, 'trials_new': 0}
for h in HS:
    inwin = prim[(prim.entry_ts >= win_start) & (prim.entry_ts <= panel_end)].copy()
    censored = inwin[inwin.entry_t + h >= T]
    obs = inwin[inwin.entry_t + h < T].copy()
    pre = prim[(prim.entry_ts < win_start) & (prim.entry_t + h < T)].copy()
    print(f'--- H{h}: window signals={len(inwin)} censored_exit_beyond_panel={len(censored)} '
          f'observable={len(obs)} pre_window_observable={len(pre)}')
    out_h = dict(window_signals=len(inwin), censored=int(len(censored)))
    for name, part in [('window', obs), ('pre_window_ref', pre)]:
        if len(part) == 0:
            out_h[name] = dict(n=0); continue
        r, xx, stale, nbad = fwd(part, h)
        d = part.assign(ret=r, exit_t=xx, stale=stale)
        d = d[np.isfinite(d.ret)].copy()
        d['bench'] = bench[h][d.entry_t.values]; d['excess'] = d.ret - d.bench
        d['week'] = pd.to_datetime(d.entry_date).dt.strftime('%G-%V')
        d['quarter'] = pd.to_datetime(d.entry_date).dt.year.astype(str) + 'Q' + \
                       pd.to_datetime(d.entry_date).dt.quarter.astype(str)
        d['year'] = pd.to_datetime(d.entry_date).dt.year
        lab = f'H{h} {name.upper()}'
        res = stats(d, lab); res['badjump_excluded'] = nbad
        if name == 'window':
            res['basket05'] = basket(d, lab)
            res['random'] = random_ctrl(d, h, lab)
            # quarterly table (all quarters intersecting window, incl n=0)
            qs = pd.period_range(win_start, panel_end, freq='Q')
            qtab = {}
            for q in qs:
                qn = f'{q.year}Q{q.quarter}'
                sub = d[d.quarter == qn]
                qtab[qn] = stats(sub, f'H{h} QUARTER {qn}') if len(sub) else dict(n=0)
                if len(sub) == 0: print(f'H{h} QUARTER {qn}: n=0')
            res['quarterly'] = qtab
            res['yearly'] = {str(y): stats(sub, f'H{h} YEAR {y}')
                             for y, sub in d.groupby('year')}
            d_out = d[['code','SECURITY_NAME_ABBR','END_DATE','HOLD_NOTICE_DATE','ratio',
                       'ratio_prev','rp250','sig_close','gap','entry_date','ret','bench',
                       'excess','stale']].copy()
            d_out['exit_date'] = [days[t] for t in d.exit_t.values]
            d_out.to_csv(f'{OUT}/trades_window_h{h}.csv', index=False)
            top = d.nlargest(min(5,len(d)), 'ret')[['code','SECURITY_NAME_ABBR','entry_date','ret','excess']]
            bot = d.nsmallest(min(5,len(d)), 'ret')[['code','SECURITY_NAME_ABBR','entry_date','ret','excess']]
            print(f'H{h} WINDOW BEST5\n{top.to_string(index=False)}')
            print(f'H{h} WINDOW WORST5\n{bot.to_string(index=False)}')
        out_h[name] = res
    results[f'H{h}'] = out_h

# replication check vs item16 (entries <=2026-08-31, both H)
for h in HS:
    part = prim[(prim.entry_ts <= '2026-08-31') & (prim.entry_t + h < T)].copy()
    r, xx, stale, _ = fwd(part, h)
    d = part.assign(ret=r); d = d[np.isfinite(d.ret)].copy()
    d['bench'] = bench[h][d.entry_t.values]; d['excess'] = d.ret - d.bench
    d['week'] = pd.to_datetime(d.entry_date).dt.strftime('%G-%V'); d['stale'] = stale[:len(d)] if len(stale)==len(d) else False
    stats(d, f'H{h} REPLICATION_le20260831 (item16: n=169)')

ew = {}
for lab, m in [('window', (day_ts >= win_start) & (day_ts <= panel_end)),
               ('pre_window', day_ts < win_start)]:
    ew[lab] = r4(np.prod(1+daily_ew[np.asarray(m)]))
print('BENCH_EW_DAILY_TERMINAL gross elig universe:', ew)
results['bench_ew_daily_terminal'] = ew
with open(f'{OUT}/results.json', 'w') as f:
    json.dump(results, f, ensure_ascii=False, indent=1, default=str)
print('TRIALS_NEW 0 (frozen rule, review only; item16 counted 38 cells)')
print('DONE')
