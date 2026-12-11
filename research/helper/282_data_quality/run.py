#!/usr/bin/env python3
"""282 data-quality spot check: random 50 stocks x 20 trading days.
Source A = cache_full5_v2.npz (crude qfq panel used by backtests).
Source B = daily_bs.parquet (raw OHLC + preclose); exact qfq rebuilt from
f = preclose/prev_raw_close, anchored last traded day = raw (qfq direction).
No network. External source: not fetched -> unverified (no bypass).
Seed/window/sample are predeclared here; no parameter search.
"""
import sys, os, hashlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pandas as pd

DATA = os.path.expanduser('~/workspace/18w-work/data')
SEED, N_STOCK, N_DAY = 282, 50, 20

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

for fn in ('cache_full5_v2.npz', 'daily_bs.parquet', 'meta.csv'):
    print(f'INPUT_SHA256 {fn} {sha(os.path.join(DATA, fn))}')

d = np.load(f'{DATA}/cache_full5_v2.npz')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
O, C, H, L, V = d['O'], d['C'], d['H'], d['L'], d['V']
T, N = C.shape
print(f'PANEL shape={C.shape} days={days[0]}..{days[-1]} syms={N} fields={list(d.files)}')

meta = pd.read_csv(f'{DATA}/meta.csv', dtype=str)
meta['c'] = meta['code'].str.replace('.', '', regex=False)
name = dict(zip(meta.c, meta.name))

df = pd.read_parquet(f'{DATA}/daily_bs.parquet',
                     columns=['date','code','open','high','low','close','preclose',
                              'volume','amount','tradestatus','isST','pctChg'])
df['date'] = df['date'].astype(str).str[:10]
df['code'] = df['code'].str.replace('.', '', regex=False)
print(f'DAILY_BS rows={len(df)} codes={df.code.nunique()} dates={df.date.min()}..{df.date.max()}')
df = df[df['date'].isin(set(days)) & df['code'].isin(set(syms))].copy()
df = df.sort_values(['code','date']).reset_index(drop=True)
dup = int(df.duplicated(['code','date']).sum())
print(f'DAILY_BS_IN_PANEL rows={len(df)} codes={df.code.nunique()} dup_code_date={dup}')

# ---- predeclared random draw: window start first, then stocks
rng = np.random.default_rng(SEED)
start = int(rng.integers(250, T - N_DAY))          # window [start, start+20)
win = list(range(start, start + N_DAY))
print(f'DRAW seed={SEED} window_start_idx={start} window={days[win[0]]}..{days[win[-1]]} ndays={N_DAY}')

# eligibility: cache OHLC finite on prev day + window; bs traded=1 all those days
traded = df[df.tradestatus == 1]
traded_set = set(zip(traded.code, traded.date))
need_dates = [days[start - 1]] + [days[i] for i in win]
elig = []
for j, s in enumerate(syms):
    if not np.all(np.isfinite(C[start-1:start+N_DAY, j])):
        continue
    if not np.all(np.isfinite(O[win, j])) or not np.all(np.isfinite(H[win, j])) or not np.all(np.isfinite(L[win, j])):
        continue
    if all((s, dt) in traded_set for dt in need_dates):
        elig.append(j)
print(f'ELIGIBLE n={len(elig)} of {N} (cache OHLC finite prev+window, bs traded all {len(need_dates)} days)')
pick = sorted(rng.choice(np.array(elig), size=N_STOCK, replace=False).tolist())
sample = [syms[j] for j in pick]
print(f'SAMPLE n={len(sample)} codes={" ".join(sample)}')

# ---- exact qfq reconstruction for sampled codes (full panel span)
sub_all = df[df.code.isin(sample)].copy()
rows = []
for s in sample:
    g = sub_all[sub_all.code == s].sort_values('date').reset_index(drop=True)
    prev_close = g['close'].shift()
    f = (g['preclose'] / prev_close).where(g.tradestatus == 1)
    # future product of f over traded days strictly after t (anchor: last traded = raw)
    logf = np.log(f.fillna(1.0).to_numpy())
    fut = np.exp(np.cumsum(logf[::-1])[::-1] - logf)   # prod_{s>t} f_s
    g['f'] = f; g['qfq_factor'] = fut
    g['qfq_close'] = g['close'] * fut
    rows.append(g)
bs = pd.concat(rows, ignore_index=True)
win_dates = [days[i] for i in win]
w = bs[bs.date.isin(win_dates)].copy()
print(f'WINDOW_CELLS expected={N_STOCK*N_DAY} bs_rows={len(w)} codes={w.code.nunique()} '
      f'traded={int((w.tradestatus==1).sum())} isST_cells={int((w.isST==1).sum())} '
      f'dup={int(w.duplicated(["code","date"]).sum())}')
assert len(w) == N_STOCK * N_DAY

sidx = {s: i for i, s in enumerate(syms)}; didx = {x: i for i, x in enumerate(days)}
w['ti'] = w.date.map(didx); w['si'] = w.code.map(sidx)
for col, arr in [('cacheO', O), ('cacheC', C), ('cacheH', H), ('cacheL', L), ('cacheV', V)]:
    w[col] = arr[w.ti.to_numpy(), w.si.to_numpy()]
w['prev_cacheC'] = C[(w.ti - 1).to_numpy(), w.si.to_numpy()]

# ---- level comparison: cache (crude qfq) vs exact qfq from bs
w['rel_close'] = w.cacheC / w.qfq_close - 1
for c, raw in [('O','open'), ('H','high'), ('L','low')]:
    w[f'rel_{c}'] = w[f'cache{c}'] / (w[raw] * w.qfq_factor) - 1
def summ(label, x):
    x = np.asarray(x, float); ax = np.abs(x)
    print(f'{label} n={len(x)} mean={x.mean():+.6f} median={np.median(x):+.6f} '
          f'p10={np.quantile(x,.1):+.6f} p90={np.quantile(x,.9):+.6f} '
          f'min={x.min():+.6f} max={x.max():+.6f} '
          f'abs<=0.001:{(ax<=0.001).mean():.4f} <=0.005:{(ax<=0.005).mean():.4f} '
          f'<=0.01:{(ax<=0.01).mean():.4f} abs>0.05:{int((ax>0.05).sum())}')
summ('LEVEL_REL cacheC/exact_qfqC-1', w.rel_close)
summ('LEVEL_REL_O cacheO/exact_qfqO-1', w.rel_O)
summ('LEVEL_REL_H cacheH/exact_qfqH-1', w.rel_H)
summ('LEVEL_REL_L cacheL/exact_qfqL-1', w.rel_L)
# raw-level ratio (how much adjustment cache applied at all in window)
summ('CACHE_OVER_RAW cacheC/rawC-1', w.cacheC / w.close - 1)
summ('EXACT_FACTOR qfq_factor-1', w.qfq_factor - 1)

# ---- within-window returns (rebased; immune to post-window factors)
w = w.sort_values(['code','date'])
w['r_cache'] = w.cacheC / w.prev_cacheC - 1          # 20 returns incl. first vs prev day
# prev_cacheC for non-first days is prior panel day close (finite by eligibility; no suspension in window)
w['r_true'] = w.close / w.preclose - 1
w['r_raw'] = np.nan
w['ret_diff_pp'] = (w.r_cache - w.r_true) * 100
summ('RET_DIFF_PP (cache-true)*100', w.ret_diff_pp)
print(f'RET_DIFF |diff|>0.1pp:{int((w.ret_diff_pp.abs()>0.1).sum())} '
      f'>0.5pp:{int((w.ret_diff_pp.abs()>0.5).sum())} >1pp:{int((w.ret_diff_pp.abs()>1).sum())} '
      f'exact0(<=1e-9):{int((w.ret_diff_pp.abs()<=1e-9).sum())}/{len(w)}')
print(f'PCTCHG_CHECK max|pctChg-100*r_true| pp={float((w.pctChg-100*w.r_true).abs().max()):.3e}')
ex = w[(w.f - 1).abs() > 0.002]
print(f'EX_EVENTS_IN_WINDOW |f-1|>0.2%: n={len(ex)} codes={ex.code.nunique()}')
for _, r in ex.iterrows():
    print(f'EX {r.code} {name.get(r.code,"?")} {r.date} f={r.f:.6f} r_true%={r.r_true*100:+.4f} '
          f'r_cache%={r.r_cache*100:+.4f} diff_pp={r.ret_diff_pp:+.4f}')

# 19-day in-window cumulative (day0 -> day19), cache vs exact
cum = []
for s, g in w.groupby('code'):
    g = g.sort_values('date')
    cum.append((s, g.cacheC.iloc[-1]/g.cacheC.iloc[0]-1, g.qfq_close.iloc[-1]/g.qfq_close.iloc[0]-1,
                g.close.iloc[-1]/g.close.iloc[0]-1, float(g.rel_close.abs().max()),
                float(g.ret_diff_pp.abs().max())))
cum = pd.DataFrame(cum, columns=['code','cum_cache','cum_exact','cum_raw','max_abs_rel','max_abs_retdiff_pp'])
summ('CUM19_DIFF cache-exact', cum.cum_cache - cum.cum_exact)
print(f'CUM19 stocks |diff|<=0.1pp:{int(((cum.cum_cache-cum.cum_exact).abs()<=0.001).sum())}/50 '
      f'<=0.5pp:{int(((cum.cum_cache-cum.cum_exact).abs()<=0.005).sum())}/50')

# ---- OHLC sanity + factor consistency + volume units
def ohlc_bad(o,h,l,c):
    return int(((h < np.maximum(o,c)-1e-9) | (l > np.minimum(o,c)+1e-9) | (h < l)).sum())
print(f'OHLC_BAD cache={ohlc_bad(w.cacheO,w.cacheH,w.cacheL,w.cacheC)} '
      f'bs_raw={ohlc_bad(w.open,w.high,w.low,w.close)} of {len(w)}')
fac = np.column_stack([w.cacheO/w.open, w.cacheH/w.high, w.cacheL/w.low, w.cacheC/w.close])
spread = fac.max(axis=1) / fac.min(axis=1) - 1
summ('CACHE_FACTOR_SPREAD max/min-1 across OHLC', spread)
vr = (w.cacheV / w.volume).replace([np.inf,-np.inf], np.nan)
print(f'VOLUME cacheV/bs_volume median={vr.median():.6f} p10={vr.quantile(.1):.6f} '
      f'p90={vr.quantile(.9):.6f} finite={int(vr.notna().sum())}/{len(w)} '
      f'cacheV_nan={int(w.cacheV.isna().sum())} bs_vol0={int((w.volume==0).sum())}')

# worst cells + per-stock table
worst = w.reindex(w.rel_close.abs().sort_values(ascending=False).index).head(10)
for _, r in worst.iterrows():
    print(f'WORST {r.code} {name.get(r.code,"?")} {r.date} cacheC={r.cacheC:.4f} exact_qfqC={r.qfq_close:.4f} '
          f'rawC={r.close:.2f} rel={r.rel_close:+.6f} qfq_factor={r.qfq_factor:.6f} cache/raw={r.cacheC/r.close:.6f}')
worst_ret = w.reindex(w.ret_diff_pp.abs().sort_values(ascending=False).index).head(5)
for _, r in worst_ret.iterrows():
    print(f'WORST_RET {r.code} {name.get(r.code,"?")} {r.date} f={r.f:.6f} r_cache%={r.r_cache*100:+.4f} '
          f'r_true%={r.r_true*100:+.4f} diff_pp={r.ret_diff_pp:+.4f}')
for _, r in cum.sort_values('code').iterrows():
    print(f'STOCK {r.code} {name.get(r.code,"?")} cum_cache={r.cum_cache:+.6f} cum_exact={r.cum_exact:+.6f} '
          f'cum_raw={r.cum_raw:+.6f} max_abs_rel={r.max_abs_rel:.6f} max_abs_retdiff_pp={r.max_abs_retdiff_pp:.6f}')
print(f'STOCKS max_abs_rel<=1%:{int((cum.max_abs_rel<=0.01).sum())}/50 '
      f'<=5%:{int((cum.max_abs_rel<=0.05).sum())}/50 >5%:{int((cum.max_abs_rel>0.05).sum())}/50')

# ---- diagnostics for >5% level-diff stocks: where does cache/raw ratio step?
print(f'ZERO_RET_CELLS cache r==0: {int((w.r_cache==0).sum())}/1000 codes={w[w.r_cache==0].code.nunique()}')
for s in cum[cum.max_abs_rel > 0.05].sort_values('max_abs_rel', ascending=False).code:
    g = bs[bs.code == s].sort_values('date').copy()
    g['cacheC'] = C[g.date.map(didx).to_numpy(), sidx[s]]
    g = g[g.cacheC.notna() & (g.tradestatus == 1)]
    g['ratio'] = g.cacheC / g.close
    g['ratio_prev'] = g.ratio.shift(); g['prev_close'] = g.close.shift(); g['prev_cacheC'] = g.cacheC.shift()
    steps = g[(g.ratio / g.ratio_prev - 1).abs() > 0.001]
    gw = w[w.code == s]
    print(f'DIAG {s} {name.get(s,"?")} win_rel_median={gw.rel_close.median():+.6f} '
          f'cache/raw_win={float((gw.cacheC/gw.close).median()):.6f} exact_factor_win={float(gw.qfq_factor.median()):.6f} '
          f'ratio_steps_in_panel={len(steps)} last_bs_date={g.date.max()}')
    for _, r in steps.iterrows():
        print(f'  STEP {r.date} ratio {r.ratio_prev:.6f}->{r.ratio:.6f} f={r.f:.6f} '
              f'raw {r.prev_close:.2f}->{r.close:.2f} cache {r.prev_cacheC:.4f}->{r.cacheC:.4f} pctChg={r.pctChg:+.4f}')
print('EXTERNAL_SOURCE not_fetched_unverified (no network, no bypass)')
print('DONE')
