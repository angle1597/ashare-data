"""4408 62 random same-day same-count control x1000, frozen base, trial_count=1, formal_pass=0.

Mechanism: if 62 terminal 2.7307 were only same-day eligible-pool drift / slot
compounding, drawing the SAME number of stocks on the SAME entry days from the
same-day buyable pool should reach a similar terminal; rank of 2.7307 in that
distribution measures selection increment only (in-sample, not OOS/tradability).
Pool (same filters as 62 entry): main board, traded, listed>=120d, price>=3,
PIT isST excluded, no |ret|>25% in prior 60d, finite r20/off60, amt20>0,
not sealed limit-up on entry day (= elig62[t] & traded[t] & ~luS[t]).
Each rep: per entry day draw len(62 cands[t]) stocks w/o replacement from pool
(pool includes 62 cands themselves), feed to identical 8-slot/10d engine
(T+1 close buy, sealed-down/suspension exit deferral, 0.5% round-trip).
Seeds fixed 4408000..4408999 (draw + slot pick share the rep rng stream).
62 anchor: 30 seeds 0..29 median terminal must reproduce 2.7307 (4401-4405).
"""
import datetime, hashlib, warnings, sys, os, time
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
W = os.path.expanduser('~/workspace/18w-work')
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()[:16]
print('SHA cache_full5_v2', sha(f'{W}/data/cache_full5_v2.npz'), 'bs_aligned_v2', sha(f'{W}/bs_aligned_v2.npz'),
      'fin_bs', sha(f'{W}/data/fin_bs.csv.gz'), 'meta', sha(f'{W}/data/meta.csv'))
d = np.load(f'{W}/data/cache_full5_v2.npz'); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]; T, N = C.shape
b = np.load(f'{W}/bs_aligned_v2.npz'); isST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
Rc = np.where(np.abs(R) > 0.25, 0.0, R); valid = np.isfinite(C) & (np.abs(R) <= 0.25)
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
idx = [t for t, x in enumerate(days) if '2021-01-04' <= x <= '2026-11-30']; s, e = idx[0], idx[-1]
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window={days[s]}..{days[e]} trial_count=1')
ISST = isST.astype(float); bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full((T, N), np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full((T, N), np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig62 = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig62[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask62 = elig62 & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
cn = np.array([int(mask62[t].sum()) for t in range(s, e)])
print(f'FUNNEL_62 sig_days={len(cn)} cand_total={int(cn.sum())} cand_per_day_median={np.median(cn):.1f} zero_days={int((cn==0).sum())} burst_days_gt20={int((cn>20).sum())}')
strat_cands = {}; pool = {}
for t in range(s, e):
    if int(mask62[t-1].sum()) > 20: continue
    ii = np.where(mask62[t-1] & traded[t] & elig62[t] & ~luS[t])[0]
    if len(ii):
        strat_cands[t] = ii
        pool[t] = np.where(elig62[t] & traded[t] & ~luS[t])[0]
entry_days = sorted(strat_cands)
print(f'ENTRY_62 entry_days={len(strat_cands)} cand_total={int(sum(len(v) for v in strat_cands.values()))} '
      f'pool_size_median={np.median([len(pool[t]) for t in entry_days]):.0f} pool_size_min={min(len(pool[t]) for t in entry_days)} '
      f'cand_per_entry_day_median={np.median([len(strat_cands[t]) for t in entry_days]):.1f} cand_max={max(len(strat_cands[t]) for t in entry_days)}')
assert all(len(pool[t]) >= len(strat_cands[t]) for t in entry_days)
ew_r = np.array([float(np.mean(Rc[t, valid[t] & np.isfinite(C[t-1]) & (V[t-1] > 0) & (~isST[t-1]) & (Cf[t-1] >= 3)])) for t in idx])
print(f'CONTROL EW_PIT_gross terminal={np.prod(1+ew_r):.4f} target4235=1.3400')
def monday(x):
    dt = datetime.date.fromisoformat(x); return (dt - datetime.timedelta(days=dt.weekday())).isoformat()
week_key = [monday(days[t]) for t in idx]
def weekly_stats(nav):
    r = np.empty(len(nav)); r[0] = nav[0]-1; r[1:] = nav[1:]/nav[:-1]-1
    wk = {}
    for k, x in zip(week_key, r): wk.setdefault(k, []).append(x)
    wr = np.array([np.prod(1+np.array(v))-1 for k, v in sorted(wk.items())])
    keys = sorted(wk.keys())
    def tt(a): return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a) > 1 and a.std(ddof=1) > 0 else float('nan')
    seg1 = np.array([k <= '2023-12-25' for k in keys])
    return wr, tt(wr), tt(wr[seg1]), tt(wr[~seg1]), int(seg1.sum()), int((~seg1).sum())
# week boundaries for fast per-rep weekly t
wk_starts = [0] + [i for i in range(1, len(idx)) if week_key[i] != week_key[i-1]]
wk_seg1 = np.array([week_key[i] <= '2023-12-25' for i in wk_starts])
def weekly_t_fast(nav):
    r = np.empty(len(nav)); r[0] = nav[0]-1; r[1:] = nav[1:]/nav[:-1]-1
    wr = np.exp(np.add.reduceat(np.log1p(r), wk_starts)) - 1
    def tt(a): return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a))))
    return tt(wr), tt(wr[wk_seg1]), tt(wr[~wk_seg1])
def run_one(cands, rng, cost=0.005, Hd=10):
    K = 8
    cap = np.full(K, 1.0/K); holdv = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); ntr = 0
    for t in range(s, e+1):
        for j in range(K):
            i = holdv[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                cap[j] *= (P[t, i]/P[ent[j], i] - cost); holdv[j] = -1; ntr += 1
        if t < e and t in cands:
            free = [j for j in range(K) if holdv[j] < 0]
            if free:
                held = {h for h in holdv if h >= 0}; cl = [i for i in cands[t] if i not in held]
                if cl:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): holdv[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if holdv[j] >= 0: v[j] = cap[j]*P[t, holdv[j]]/P[ent[j], holdv[j]]
        eq[t-s] = v.sum()
    return eq, ntr
seg_end = max(i for i, t in enumerate(idx) if days[t] <= '2023-12-31')
# 62 anchor, 30 seeds (4405口径)
eqs = np.array([run_one(strat_cands, np.random.default_rng(sd))[0] for sd in range(30)])
nav = np.median(eqs, axis=0); term62 = float(np.median(eqs[:, -1]))
wr, wt, wt1, wt2, nw1, nw2 = weekly_stats(nav)
dd = float(np.min(nav/np.maximum.accumulate(nav)-1))
print(f"BASE62_ALL entry_cand={int(sum(len(v) for v in strat_cands.values()))} entry_days={len(strat_cands)} hold=10 "
      f"terminal_median={term62:.4f} p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} "
      f"seg2021_2023={nav[seg_end]:.4f} seg2024_2026={nav[-1]/nav[seg_end]:.4f} weekly_t={wt:+.3f} weekly_t_seg1={wt1:+.3f} "
      f"weekly_t_seg2={wt2:+.3f} n_weeks={len(wr)}({nw1}/{nw2}) maxdd_medianNAV={dd*100:.2f}%")
assert abs(term62 - 2.7307) < 0.0001, '62 anchor failed'
print('ANCHOR62 terminal_median=2.7307 diff=%+.4f' % (term62-2.7307))
# random same-day same-count x1000
t0 = time.time()
terms = np.empty(1000); seg1s = np.empty(1000); seg2s = np.empty(1000)
wts = np.empty(1000); wt1s = np.empty(1000); wt2s = np.empty(1000); ntrs = np.empty(1000); dds = np.empty(1000)
for rep in range(1000):
    rng = np.random.default_rng(4408000 + rep)
    rcands = {}
    for t in entry_days:
        src = pool[t]; k = len(strat_cands[t]); pick = []
        while len(pick) < k:
            c = int(src[rng.integers(len(src))])
            if c not in pick: pick.append(c)
        rcands[t] = pick
    eq, ntr = run_one(rcands, rng)
    terms[rep] = eq[-1]; seg1s[rep] = eq[seg_end]; seg2s[rep] = eq[-1]/eq[seg_end]
    wts[rep], wt1s[rep], wt2s[rep] = weekly_t_fast(eq)
    ntrs[rep] = ntr; dds[rep] = float(np.min(eq/np.maximum.accumulate(eq)-1))
nge = int((terms >= term62).sum())
print(f'RAND1000 seeds=4408000..4408999 same_day_same_count pool=elig62&traded&~sealedLU cost=0.005 '
      f'term_mean={terms.mean():.4f} term_median={np.median(terms):.4f} sd={terms.std(ddof=1):.4f} '
      f'p1={np.percentile(terms,1):.4f} p5={np.percentile(terms,5):.4f} p10={np.percentile(terms,10):.4f} '
      f'p25={np.percentile(terms,25):.4f} p75={np.percentile(terms,75):.4f} p90={np.percentile(terms,90):.4f} '
      f'p95={np.percentile(terms,95):.4f} p99={np.percentile(terms,99):.4f} max={terms.max():.4f} min={terms.min():.4f} '
      f'share_gt1={(terms>1).mean():.4f} trades_median={np.median(ntrs):.0f}')
print(f'RANK62 term62={term62:.4f} n_rand_ge_62={nge}/1000 pct_rank={(terms<term62).mean()*100:.2f} '
      f'empirical_p={(1+nge)/1001:.4f} z={(term62-terms.mean())/terms.std(ddof=1):+.3f} '
      f'increment_vs_rand_median={term62-np.median(terms):+.4f} ratio_vs_rand_median={term62/np.median(terms):.4f}')
ranks30 = [(terms < x).mean()*100 for x in eqs[:, -1]]
print(f'RANK62_30seeds pct_rank_min={min(ranks30):.2f} pct_rank_median={np.median(ranks30):.2f} pct_rank_max={max(ranks30):.2f}')
print(f'RAND1000_SEG seg2021_2023_median={np.median(seg1s):.4f} p10={np.percentile(seg1s,10):.4f} p90={np.percentile(seg1s,90):.4f} '
      f'seg2024_2026_median={np.median(seg2s):.4f} p10={np.percentile(seg2s,10):.4f} p90={np.percentile(seg2s,90):.4f} '
      f'maxdd_median={np.median(dds)*100:.2f}%')
print(f'RAND1000_WEEKLY_T median={np.median(wts):+.3f} p10={np.percentile(wts,10):+.3f} p90={np.percentile(wts,90):+.3f} '
      f'seg1_median={np.median(wt1s):+.3f} seg2_median={np.median(wt2s):+.3f} share_abs_ge_62wt={(np.abs(wts)>=abs(wt)).mean():.4f}')
print(f'elapsed_rand1000_sec={time.time()-t0:.1f}')
print('NOTE in-sample random-control audit only, multiple-testing not adjusted, formal_pass=0, not a passing candidate')
