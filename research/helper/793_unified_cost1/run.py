#!/usr/bin/env python3
"""793 unified-bench 1%-cost excess disappearance decomposition (descriptive only).
Extends 788 verbatim rules; costs 0/0.25/0.5/1% only, no parameter search.
No new data, no parameter search. Panel cache_full5_v2 (1500x3446) + bs_aligned_v2.
Window 2021-01-04..2026-11-30. Paper only.
W4 rule: 28_borrowed_methods.py build_signals('W4') verbatim logic on v2 panel.
Cold rule: 04_cold.py Cold D (8 slots, lag1, hold10) + real isST gate in elig
  (labelled D+gate; identity with the 2.535x anchor version is 未核实).
Bench: 771 PIT规范 t-1 valid&~isST&Cf>=3, t valid, daily EW, gross.
Weekly: ISO week log-return sums; excess t = paired weekly log diff t (303 wk).
"""
import os, json
import numpy as np
from datetime import date

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
d = np.load(f'{BASE}/data/cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(x) for x in d['syms']]
T, N = C.shape
bs = np.load(f'{BASE}/bs_aligned_v2.npz', allow_pickle=False)
ISST = bs['isST'].astype(bool)
assert list(bs['days']) == days and list(bs['syms']) == syms
s = days.index('2021-01-04'); e = days.index('2026-11-30')
yrs = np.array([int(x[:4]) for x in days])
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
valid = np.isfinite(C) & ~bad
LU = valid & (R >= 0.095)

# ---------- PIT benchmark (771) ----------
bench_r = np.zeros(e-s+1)
for k, t in enumerate(range(s, e+1)):
    pool = valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & valid[t]
    bench_r[k] = R[t, pool].mean()
bench_eq = np.cumprod(1+bench_r)
print(f'BENCH793 pit_terminal={bench_eq[-1]:.4f} anchor771=1.3380 days={len(bench_r)} '
      f'pool_mean={np.mean([ (valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&valid[t]).sum() for t in range(s,e+1)]):.1f}')

def weekly_log(eq_daily_r):
    """eq_daily_r: daily simple returns aligned days[s:e+1] -> ISO week log sums."""
    wk = {}
    for k, t in enumerate(range(s, e+1)):
        y, w, _ = date.fromisoformat(days[t]).isocalendar()
        wk.setdefault((y, w), 0.0); wk[(y, w)] += np.log1p(eq_daily_r[k])
    keys = sorted(wk); return keys, np.array([wk[k] for k in keys])

bk, bw = weekly_log(bench_r)
def tstat(x): return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else float('nan')
print(f'BENCH793 weeks={len(bw)} weekly_mean={bw.mean():.5f} weekly_t={tstat(bw):.2f} anchor771_t=0.58')

def summarize(name, eqs, ntrades):
    """eqs: list of daily equity arrays len e-s+1 (eq[0] at day s close-ish)."""
    terms = np.array([eq[-1] for eq in eqs])
    dds = []
    for eq in eqs:
        peak = np.maximum.accumulate(eq); dds.append(float((eq/peak-1).min()))
    # segments / yearly from daily eq: factor between year boundaries
    def factor(eq, y0, y1):
        idx = [k for k, t in enumerate(range(s, e+1)) if y0 <= yrs[t] <= y1]
        start = eq[idx[0]-1] if idx[0] > 0 else 1.0
        return eq[idx[-1]]/start
    seg1 = np.median([factor(eq, 2021, 2023) for eq in eqs])
    seg2 = np.median([factor(eq, 2024, 2026) for eq in eqs])
    yearly = {y: round(float(np.median([factor(eq, y, y) for eq in eqs])), 4) for y in range(2021, 2027)}
    roll = {}
    for y0 in range(2021, 2025):
        roll[f'{y0}-{y0+1}'] = round(float(np.median([factor(eq, y0, y0+1) for eq in eqs])), 4)
    # weekly excess t per seed
    ts, wmeans = [], []
    for eq in eqs:
        dr = np.empty_like(eq); dr[0] = eq[0]-1; dr[1:] = eq[1:]/eq[:-1]-1
        _, w = weekly_log(dr); diff = w-bw
        ts.append(tstat(diff)); wmeans.append(diff.mean())
    out = dict(name=name, terminal_median=round(float(np.median(terms)),4),
               p10=round(float(np.percentile(terms,10)),4), p90=round(float(np.percentile(terms,90)),4),
               excess_vs_pit_gross=round(float(np.median(terms)/bench_eq[-1]),4),
               maxdd_median=round(float(np.median(dds)),4), seg21_23=round(float(seg1),4),
               seg24_26=round(float(seg2),4), yearly=yearly, rolling24m=roll,
               weekly_excess_mean_median=round(float(np.median(wmeans)),5),
               weekly_excess_t_median=round(float(np.median(ts)),2),
               weekly_excess_t_p10=round(float(np.percentile(ts,10)),2),
               weekly_excess_t_p90=round(float(np.percentile(ts,90)),2),
               n_trades_median=int(np.median(ntrades)))
    print('RES793', json.dumps(out, ensure_ascii=False)); return out

# ---------- W4 ----------
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf-L60)/(H60-L60)
sig = {}
for t in range(s+1, e):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand) == 0: continue
    op = O[t, cand]/Cf[t-1, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep): sig[t] = [int(i) for i in keep]
print(f'W4793 signal_days={len(sig)} signals={sum(len(v) for v in sig.values())} anchor_event_n=247')

def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def run_w4(cost, seeds=range(30)):
    eqs, nts, grs, fs = [], [], [], []
    for sd in seeds:
        rng = np.random.default_rng(sd); eq = np.ones(e-s+1); cur = 1.0; free = s; nt = 0
        events = {}
        for en in sorted(sig):
            if en < free or en >= e: continue
            idx = [i for i in sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_defer(en, i, en+1)
            if x is None or x <= en: continue
            sh = int(10000 // (O[en, i]*100))*100
            f = sh*O[en, i]/10000 if sh > 0 else 0.0
            if f <= 0: continue
            r = float(C[x, i]/O[en, i]-1)
            events[x] = events.get(x, 1.0)*(1+f*(r-cost)); nt += 1; free = x+1; grs.append(r); fs.append(f)
        for k, t in enumerate(range(s, e+1)):
            if t in events: cur *= events[t]
            eq[k] = cur
        eqs.append(eq); nts.append(nt)
    return eqs, nts, grs, fs

# ---------- Cold D + real-isST gate ----------
Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
lu = traded & (R >= 0.095)
st5 = traded & (np.abs(R) >= 0.048) & (np.abs(R) <= 0.052) & (((R > 0) & (Cf >= Hf*0.999)) | ((R < 0) & (Cf <= Lf*1.001)))
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
st_cnt = rsum(st5, 250); bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (st_cnt < 3) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0) & ~ISST
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
cands = [None]*T
for t in range(s, e):
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cands[t] = idx
print(f'COLD793 cand_per_day_median={np.median([len(c) for c in cands[s:e] if c is not None]):.0f}')

def run_cold(cost, seeds=range(30)):
    eqs, nts, grs = [], [], []
    for sd in seeds:
        rng = np.random.default_rng(sd); K, Hd = 8, 10
        cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros(e-s+1); nt = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1; nt += 1; grs.append(r)
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum()
        eqs.append(eq); nts.append(nt)
    return eqs, nts, grs

COSTS=(0.0,0.0025,0.005,0.01)
res={}
for cost in COSTS:
    eqs,nts,grs,fs=run_w4(cost); res[('W4',cost)]=summarize(f'W4 cost{cost}',eqs,nts)
    if cost==0.0: print(f"W4793 gross_per_trade_mean={np.mean(grs):.5f} median={np.median(grs):.5f} pooled_n={len(grs)} mean_invested_frac={np.mean(fs):.4f}")
for cost in COSTS:
    eqs,nts,grs=run_cold(cost); res[('COLD',cost)]=summarize(f'COLD_D_GATE cost{cost}',eqs,nts)
    if cost==0.0: print(f"COLD793 gross_per_trade_mean={np.mean(grs):.5f} median={np.median(grs):.5f} pooled_n={len(grs)} slot_frac=0.125")
# decomposition: log drag per cost step vs n_eff*dcost identity; breakevens by log-linear interp
bench=float(bench_eq[-1]); years=(e-s+1)/252
for name,slots in (('W4',1),('COLD',8)):
    n=res[(name,0.005)]['n_trades_median']; neff=n/slots
    print(f"DECOMP793 {name} n_trades_median={n} slots={slots} n_eff_fullcap={neff:.1f} eff_trades_per_year={neff/years:.1f} eff_trades_per_week={neff/303:.3f}")
    for c0,c1 in zip(COSTS[:-1],COSTS[1:]):
        t0,t1=res[(name,c0)]['terminal_median'],res[(name,c1)]['terminal_median']
        drag=float(np.log(t0/t1)); pred=neff*(c1-c0)
        wm0,wm1=res[(name,c0)]['weekly_excess_mean_median'],res[(name,c1)]['weekly_excess_mean_median']
        print(f"DECOMP793 {name} cost{c0}->{c1} log_drag={drag:.4f} identity_neff_dcost={pred:.4f} ratio={drag/pred:.3f} weekly_excess_mean {wm0:.5f}->{wm1:.5f} drop={wm0-wm1:.5f} pred_drop_per_week={pred/303:.5f}")
    for c in COSTS:
        r=res[(name,c)]; print(f"DECOMP793 {name} cost{c} excess_vs_grossbench={r['excess_vs_pit_gross']:.4f} log_excess={np.log(r['excess_vs_pit_gross']):.4f} weekly_t={r['weekly_excess_t_median']:.2f}")
    t0=res[(name,0.0)]['terminal_median']
    print(f"DECOMP793 {name} gross_terminal={t0:.4f} gross_log_excess_per_eff_trade={np.log(t0/bench)/neff:.5f} gross_log_abs_per_eff_trade={np.log(t0)/neff:.5f}")
    # excess log retained 0.5%->1%
    l5=np.log(res[(name,0.005)]['excess_vs_pit_gross']); l1=np.log(res[(name,0.01)]['excess_vs_pit_gross'])
    print(f"DECOMP793 {name} log_excess_0.5={l5:.4f} log_excess_1={l1:.4f} erased_share={(l5-l1)/l5:.3f}")
    slope=(l5-l1)/0.005  # log-excess erased per unit cost, 0.5->1% segment
    print(f"DECOMP793 {name} breakeven_cost_vs_grossbench_extrap={0.01+l1/slope:.5f} cost_erasing_half_log_excess_from0={ (np.log(res[(name,0.0)]['excess_vs_pit_gross'])/2)/ (np.log(res[(name,0.0)]['excess_vs_pit_gross'])-l1)*0.01:.5f}")
# same-cost bench excess using 771 bench cost terminals cited in 788 report (not recomputed here)
for name in ('W4','COLD'):
    for c,bt in ((0.0025,1.2899),(0.005,1.2435),(0.01,1.1556)):
        print(f"SAMECOST793 {name} cost{c} excess_vs_samecost_bench_cited771={res[(name,c)]['terminal_median']/bt:.4f} bench_cited={bt}")
print('DONE793 trials=0 new params; predefined variants=2 strategies x 4 costs (0 added for decomposition)')
