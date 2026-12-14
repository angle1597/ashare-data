#!/usr/bin/env python3
"""3069 出场顺延真封板识别: 一字跌停 vs 放量收跌停 vs 停牌/无成交 分开计数与顺延收益.
Paper only, diagnostic attribution only, no rule change, no threshold scan.

Engine verbatim 3064/3061/3037 (cold v2 D lag1): main-board prefixes,
listed>=120d, price>=3, PIT daily isST excluded, no |daily ret|>25% in prior
60d, candidate = 20d return pct>0.6 + 20d mean amount (C*V) pct<=0.2 +
drawdown-from-60d-high pct<=0.2; T signal, T+1 close buy (recheck
eligibility/traded/not sealed limit-up), 8 equal slots, hold 10 trading days,
sell at close, sealed-limit-down proxy dnS (traded & R<=-9.5% & close at low)
or not-traded days defer the exit, |R|>25% counted as 0, fixed round-trip
cost per slot. Window 2021-01-04..2026-11-30, 30 seeds (0-29), trades pooled
over seeds at cost 0.5% (picks are cost-independent in this engine); unique
(stock, entry, exit) view printed as secondary.

Replica gate first: coarse baseline full median 2.3811 and 3064 deferred
trades = 175 (pooled 30 seeds). Mismatch -> print counts and stop (exit 2).

Classification of each BLOCKED day (scheduled exit day .. day before actual
exit), raw cache OHLCV only (intraday seal/order-book unverified):
 (a) one-word limit-down: traded (V>0), R<=-9.5% (engine coarse R), raw
     O/H/L/C all finite and (max-min)/C <= 0.001 (0.1% tolerance, ~1 tick);
     exact-equality (spread==0) subcount printed.
 (b) volume close-at-limit-down: traded, R<=-9.5%, close at low
     (Cf<=Lf*1.001, i.e. dnS), not (a). Task definition is V>0 only;
     V vs prior-20d mean V printed to check the word "volume" (unverified).
 (c) suspension / no trade: not traded (C non-finite or V<=0/NaN).
 (d) other: traded but none of above (incl. raw OHL missing).
Trade-level category = category of the scheduled exit day (first blocked
day), so trade counts sum to deferred trades; blocked-day counts and
any/mixed composition printed separately. Deferral return =
P[actual exit]/P[scheduled exit]-1 on coarse cumulative P (Rc, |R|>25% -> 0);
the scheduled day's own drop is already in its close, not in this return.
Exit forced at window end even if blocked; entries whose scheduled exit
falls past window end are truncated (defer=0), counted separately.
formal_pass=0. Trials=1 diagnostic classification, no rule change.
"""
import numpy as np, hashlib, math, datetime, sys, time
from collections import Counter

t_start = time.time()
W = '/home/hatch/workspace'
for p in (f'{W}/18w-work/data/cache_full5_v2.npz', f'{W}/18w-work/bs_aligned_v2.npz'):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    print(f"MANIFEST file={p} sha256={h.hexdigest()}")
print("MANIFEST diagnostic=deferral_morphology a=oneword_R<=-9.5%_spread_rel<=0.001 "
      "b=dnS_not_a_V>0 c=not_traded d=other seeds=0-29 costs=0.0025/0.005/0.01 "
      "trials=1_diagnostic_no_rule_change")

d = np.load(f'{W}/18w-work/data/cache_full5_v2.npz', allow_pickle=True)
bs = np.load(f'{W}/18w-work/bs_aligned_v2.npz', allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
AMT_YUAN = np.where(traded, Cf*np.nan_to_num(V)*100.0, np.nan)
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P[t, ii] = (o + 0.5)/len(ii)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1 + Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")

def cand_lists(s, e):
    out = {}
    for t in range(s, e):
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out
cand = cand_lists(s, e)
cn = [int(mask[t].sum()) for t in range(s, e)]
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} "
      f"zero_days={sum(c==0 for c in cn)}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in range(s,e)]):.0f}")

def run(seed, cost, s, e, cands):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P[t, i]/P[ent[j], i] - 1; cap[j] *= (1 + r - cost); hold[j] = -1
                trades.append((ent[j], exd[j], t, int(i), r))
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [i for i in cands[t] if i not in held]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
        eq[t-s] = v.sum()
    open_at_end = int(np.sum(hold >= 0))
    return eq, trades, open_at_end

def stats(seeds, cost, s, e, cands):
    terms, dds, ntr, curves = [], [], [], []
    for sd in seeds:
        eq, tr, _ = run(sd, cost, s, e, cands); terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)), ntr_min=int(min(ntr)), ntr_max=int(max(ntr)),
                curve=np.median(curves, axis=0))

seeds = list(range(30)); res = {}
for cost in (0.0025, 0.005, 0.01):
    res[cost] = stats(seeds, cost, s, e, cand); r = res[cost]
    print(f"COST {cost:.4f} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} "
          f"dd_med={r['dd']:.4f} trades_med={r['ntr']:.0f} trades_min={r['ntr_min']} trades_max={r['ntr_max']}")
def seg(a, b):
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    return stats(seeds, 0.005, ss, ee, cand_lists(ss, ee)), ss, ee
seg1, _, _ = seg('2021-01-04', '2023-12-31'); seg2, _, _ = seg('2024-01-01', '2026-11-30')
print(f"SEG 2021-23 med={seg1['med']:.4f} p10={seg1['p10']:.4f} dd={seg1['dd']:.4f} | "
      f"2024-26 med={seg2['med']:.4f} p10={seg2['p10']:.4f} dd={seg2['dd']:.4f}")
years = {}
for y in range(2021, 2027):
    r, ss, ee = seg(f'{y}-01-01', f'{y}-12-31' if y < 2026 else '2026-11-30'); years[y] = (r, ss, ee)
    print(f"YEAR {y} {days[ss]}..{days[ee]} med={r['med']:.4f} p10={r['p10']:.4f} dd={r['dd']:.4f}")
roll = [years[y][0]['med'] for y in range(2023, 2027)]
print(f"ROLL fixed-param cum2023-26={np.prod(roll):.4f} years={[f'{x:.4f}' for x in roll]}")

ret_raw = np.full_like(C, np.nan); ret_raw[1:] = C[1:]/C[:-1]-1
ew_old = np.zeros(T)
for t in range(1, T):
    m = main & (ISST[t-1] < 0.5) & (C[t-1] >= 3) & np.isfinite(ret_raw[t])
    ew_old[t] = np.nanmean(ret_raw[t, m]) if m.sum() > 50 else 0.0
bench = float(np.prod(1+ew_old[s:e+1]))
print(f"BENCH cache-EW terminal={bench:.4f} cold_med={res[0.005]['med']:.4f} "
      f"excess_ratio={res[0.005]['med']/bench-1:+.4f} diff={res[0.005]['med']-bench:+.4f}")
def weekly_vals(curve_at_t, ss, ee):
    wk = {}
    for t in range(ss, ee+1):
        key = datetime.date.fromisoformat(days[t]).isocalendar()[:2]; wk[key] = curve_at_t(t)
    return np.diff(np.log(np.array([wk[k] for k in sorted(wk)])))
curve_cold = res[0.005]['curve']
w_strat = weekly_vals(lambda t: curve_cold[t-s], s, e)
cum = np.cumprod(1+ew_old)
w_b = weekly_vals(lambda t: cum[t]/cum[s-1], s, e)
m = min(len(w_strat), len(w_b)); diff = w_strat[:m]-w_b[:m]
tstat = diff.mean()/(diff.std(ddof=1)/math.sqrt(m)); pval = math.erfc(abs(tstat)/math.sqrt(2))
print(f"WEEKLY cache-EW n={m} strat_mean={w_strat[:m].mean():.5f} bench_mean={w_b[:m].mean():.5f} "
      f"excess={diff.mean():.5f} t={tstat:.4f} p~{pval:.4f}")

# ---------- pooled trades + replica gate ----------
per_seed = []; rows = []
for sd in seeds:
    _, tr, open_end = run(sd, 0.005, s, e, cand)
    per_seed.append((len(tr), open_end))
    for (t0, sched, t1, i, r) in tr:
        trunc = sched > e
        defer = 0 if trunc else t1 - sched
        rows.append((t0, sched, t1, i, r, defer, trunc))
n = len(rows)
ent = np.array([x[0] for x in rows]); sched = np.array([x[1] for x in rows])
ext = np.array([x[2] for x in rows]); stk = np.array([x[3] for x in rows])
ret = np.array([x[4] for x in rows]); defer = np.array([x[5] for x in rows])
trunc = np.array([x[6] for x in rows])
is_def = defer > 0
print(f"TRADES pooled30 n={n} per_seed_med={np.median([a for a,_ in per_seed]):.0f} "
      f"open_at_end_per_seed_med={np.median([b for _,b in per_seed]):.0f} "
      f"truncated_sched_past_end={int(trunc.sum())}")
print(f"DEFER n_deferred={int(is_def.sum())} share={is_def.mean():.6f} n_on_time={int((~is_def).sum())} "
      f"total_defer_days={int(defer.sum())} defer_days_per_trade_all={defer.mean():.4f}")
med4 = round(res[0.005]['med'], 4)
replica_ok = (med4 == 2.3811) and (int(is_def.sum()) == 175)
print(f"REPLICA coarse_med={res[0.005]['med']:.4f} target=2.3811 deferred_pooled={int(is_def.sum())} "
      f"target_deferred=175 match={int(replica_ok)}")
if not replica_ok:
    print("REPLICA_MISMATCH stop: caliber differs from 3064/3061, classification not run")
    sys.exit(2)

# ---------- morphology classification ----------
def classify(t, i):
    """Return (cat, spread_rel, exact) for one blocked day, raw OHLCV."""
    if not traded[t, i]:
        return 'c', np.nan, False
    o, h, l, c = O[t, i], H[t, i], L[t, i], C[t, i]
    if not (np.isfinite(o) and np.isfinite(h) and np.isfinite(l) and np.isfinite(c)) or c <= 0:
        return 'd', np.nan, False
    spread = (max(o, h, l, c) - min(o, h, l, c)) / c
    if R[t, i] <= -0.095 and spread <= 0.001:
        return 'a', spread, bool(spread == 0.0)
    if R[t, i] <= -0.095 and Cf[t, i] <= Lf[t, i]*1.001:
        return 'b', spread, False
    return 'd', spread, False

def vol_ratio(t, i):
    prev = V[max(0, t-20):t, i]; prev = prev[np.isfinite(prev) & (prev > 0)]
    if len(prev) < 5 or not np.isfinite(V[t, i]):
        return np.nan
    return V[t, i] / prev.mean()

CATS = ('a', 'b', 'c', 'd')
CATNAME = {'a': 'oneword_limitdown', 'b': 'volume_close_limitdown',
           'c': 'suspension_notraded', 'd': 'other'}
# per deferred trade: blocked-day category sequence
seqs = {}
for k in np.where(is_def)[0]:
    seqs[k] = [classify(t, stk[k])[0] for t in range(sched[k], ext[k])]
trade_cat = np.array([seqs[k][0] if k in seqs else '-' for k in range(n)])
defer_ret = np.full(n, np.nan)
for k in np.where(is_def)[0]:
    defer_ret[k] = P[ext[k], stk[k]] / P[sched[k], stk[k]] - 1

# blocked-day level
day_cat = [c for k in seqs for c in seqs[k]]
day_cnt = Counter(day_cat); n_days = len(day_cat)
print(f"FUNNEL pooled_trades={n} on_time={int((~is_def).sum())} deferred={int(is_def.sum())} "
      f"blocked_days={n_days} check_blocked_eq_total_defer_days={int(n_days == int(defer.sum()))}")
for c in CATS:
    print(f"BLOCKEDDAY cat={c}_{CATNAME[c]} n={day_cnt.get(c,0)} share_blocked={day_cnt.get(c,0)/max(n_days,1):.6f}")
# exact-equality subcount + a-not-dnS check + dnS partition check
a_exact = a_tol_only = a_not_dns = dns_days = dns_a = dns_b = 0
b_volr, a_amt, b_amt, b_range, b_openret, a_volr = [], [], [], [], [], []
for k in seqs:
    for j, t in enumerate(range(sched[k], ext[k])):
        cat, spread, exact = classify(t, stk[k]); i = stk[k]
        if dnS[t, i]:
            dns_days += 1
            if cat == 'a': dns_a += 1
            elif cat == 'b': dns_b += 1
        if cat == 'a':
            a_exact += int(exact); a_tol_only += int(not exact)
            a_not_dns += int(not dnS[t, i]); a_amt.append(AMT_YUAN[t, i]); a_volr.append(vol_ratio(t, i))
        if cat == 'b':
            b_amt.append(AMT_YUAN[t, i]); b_volr.append(vol_ratio(t, i))
            b_range.append((H[t, i]-L[t, i])/C[t, i] if np.isfinite(H[t, i]) and np.isfinite(L[t, i]) else np.nan)
            b_openret.append(O[t, i]/Cf[t-1, i]-1 if t > 0 and np.isfinite(O[t, i]) else np.nan)
print(f"ONEWORD_DETAIL a_days={day_cnt.get('a',0)} exact_spread0={a_exact} tolerance_only={a_tol_only} "
      f"a_not_dnS={a_not_dns} tol_rel=0.001")
print(f"DNS_PARTITION dnS_blocked_days={dns_days} dnS_as_a={dns_a} dnS_as_b={dns_b} "
      f"dnS_other={dns_days-dns_a-dns_b} nottraded_blocked_days={day_cnt.get('c',0)}")
def qstats(lab, arr):
    a = np.array([x for x in arr if np.isfinite(x)], dtype=float)
    if len(a) == 0:
        print(f"{lab} n=0"); return
    print(f"{lab} n={len(a)} min={a.min():.6f} p10={np.percentile(a,10):.6f} med={np.median(a):.6f} "
          f"mean={a.mean():.6f} p90={np.percentile(a,90):.6f} max={a.max():.6f}")
qstats('A_AMT_YUAN', a_amt); qstats('B_AMT_YUAN', b_amt)
qstats('A_VOLRATIO_vs_prev20', a_volr); qstats('B_VOLRATIO_vs_prev20', b_volr)
print(f"B_VOLRATIO gt1_share={np.mean(np.array([x for x in b_volr if np.isfinite(x)])>1):.6f} "
      f"gt2_share={np.mean(np.array([x for x in b_volr if np.isfinite(x)])>2):.6f} "
      f"lt05_share={np.mean(np.array([x for x in b_volr if np.isfinite(x)])<0.5):.6f}")
qstats('B_INTRADAY_RANGE_rel', b_range); qstats('B_OPENRET_vs_prevclose', b_openret)

# trade level (first blocked day = scheduled exit day morphology)
def defer_stats(lab, msk):
    kk = np.where(msk)[0]
    if len(kk) == 0:
        print(f"CAT {lab} n=0"); return
    dd = defer[kk]; dr = defer_ret[kk]; gr = ret[kk]
    hist = {h: int(np.sum(dd == h)) for h in (1, 2, 3, 4)}
    print(f"CAT {lab} n={len(kk)} share_deferred={len(kk)/max(is_def.sum(),1):.6f} "
          f"share_all_trades={len(kk)/n:.6f} defer_days_mean={dd.mean():.4f} defer_days_med={np.median(dd):.1f} "
          f"defer_days_p90={np.percentile(dd,90):.1f} defer_days_max={int(dd.max())} "
          f"hist1={hist[1]} hist2={hist[2]} hist3={hist[3]} hist4={hist[4]} hist5plus={int(np.sum(dd>=5))} "
          f"defer_ret_mean={dr.mean():+.6f} defer_ret_med={np.median(dr):+.6f} "
          f"defer_ret_p10={np.percentile(dr,10):+.6f} defer_ret_p5={np.percentile(dr,5):+.6f} "
          f"defer_ret_min={dr.min():+.6f} defer_ret_max={dr.max():+.6f} "
          f"defer_ret_neg_share={np.mean(dr<0):.6f} defer_ret_le_-9.5pct_n={int(np.sum(dr<=-0.095))} "
          f"defer_ret_le_-20pct_n={int(np.sum(dr<=-0.20))} gross_trade_ret_mean={gr.mean():+.6f} "
          f"gross_trade_ret_med={np.median(gr):+.6f}")
for c in CATS:
    defer_stats(f"{c}_{CATNAME[c]}", is_def & (trade_cat == c))
defer_stats('ALL_deferred', is_def)
# composition across whole deferral (any / mixed)
for c in CATS:
    any_n = sum(1 for k in seqs if c in seqs[k])
    only_n = sum(1 for k in seqs if all(x == c for x in seqs[k]))
    print(f"COMPOSITION cat={c} trades_any={any_n} trades_only_this={only_n}")
mixed = sum(1 for k in seqs if len(set(seqs[k])) > 1)
seq_counter = Counter(''.join(seqs[k]) for k in seqs)
print(f"COMPOSITION mixed_category_trades={mixed} distinct_sequences={len(seq_counter)} "
      f"top_sequences={seq_counter.most_common(8)}")
# per-seed deferred (pooled seeds share candidates; not independent)
idx = 0; seed_def = []
for a_, _ in per_seed:
    seed_def.append(int(is_def[idx:idx+a_].sum())); idx += a_
print(f"DEFER_PERSEED med={np.median(seed_def):.0f} min={min(seed_def)} max={max(seed_def)} "
      f"share_med={np.median([d_/a_ for d_,(a_,_) in zip(seed_def, per_seed)]):.6f}")

# unique-event view
key = list(zip(stk.tolist(), ent.tolist(), ext.tolist()))
cnt = Counter(key); uniq_idx = []; seen = set()
for k_i, k in enumerate(key):
    if k not in seen:
        seen.add(k); uniq_idx.append(k_i)
u = np.array(uniq_idx); u_def = u[is_def[u]]
print(f"UNIQUE n_unique_trades={len(u)} pooled={n} max_seed_repeats={max(cnt.values())} "
      f"unique_deferred={len(u_def)} unique_deferred_share={len(u_def)/max(len(u),1):.6f}")
for c in CATS:
    kk = u_def[trade_cat[u_def] == c]
    if len(kk):
        print(f"UNIQUE_CAT cat={c}_{CATNAME[c]} n={len(kk)} share_unique_deferred={len(kk)/max(len(u_def),1):.6f} "
              f"defer_days_mean={defer[kk].mean():.4f} defer_days_max={int(defer[kk].max())} "
              f"defer_ret_mean={defer_ret[kk].mean():+.6f} defer_ret_med={np.median(defer_ret[kk]):+.6f} "
              f"defer_ret_min={defer_ret[kk].min():+.6f}")
    else:
        print(f"UNIQUE_CAT cat={c}_{CATNAME[c]} n=0")
u_day_cnt = Counter(c for k in u_def for c in seqs[k])
print(f"UNIQUE_BLOCKEDDAY total={sum(u_day_cnt.values())} " +
      ' '.join(f"{c}={u_day_cnt.get(c,0)}" for c in CATS))

# by scheduled-exit year (pooled; denominator = pooled trades scheduled that year)
sched_year = np.array([int(days[min(t, e)][:4]) if t <= e else 9999 for t in sched])
for y in range(2021, 2027):
    msk = sched_year == y; dm = msk & is_def
    print(f"SCHEDYEAR {y} pooled_trades_sched={int(msk.sum())} deferred_n={int(dm.sum())} "
          f"deferred_share={dm.sum()/max(msk.sum(),1):.6f} " +
          ' '.join(f"{c}_n={int(np.sum(dm & (trade_cat==c)))}" for c in CATS) +
          f" defer_ret_mean={defer_ret[dm].mean():+.6f}" if dm.sum() else
          f"SCHEDYEAR {y} pooled_trades_sched={int(msk.sum())} deferred_n=0")
print(f"SCHEDYEAR trunc_sched_past_end={int(trunc.sum())} (excluded from year rows)")
for y in range(2021, 2027):
    kk = u_def[sched_year[u_def] == y]
    print(f"UNIQUE_SCHEDYEAR {y} unique_deferred={len(kk)} " +
          ' '.join(f"{c}_n={int(np.sum(trade_cat[kk]==c))}" for c in CATS))
any_a = np.array([k for k in seqs if 'a' in seqs[k]])
any_a_u = np.array([k for k in u_def if 'a' in seqs[k]])
print(f"ANY_A pooled_trades={len(any_a)} unique_trades={len(any_a_u)} "
      f"pooled_defer_ret_mean={defer_ret[any_a].mean():+.6f} pooled_defer_ret_med={np.median(defer_ret[any_a]):+.6f} "
      f"unique_defer_ret_mean={defer_ret[any_a_u].mean():+.6f} unique_defer_days={sorted(defer[any_a_u].tolist())}")

# evidence: longest and worst unique deferral events
du = list(u_def)
du.sort(key=lambda k: (-defer[k], defer_ret[k]))
for k in du[:8]:
    print(f"DEFEREVENT_LONG sym={syms[stk[k]]} entry={days[ent[k]]} sched_exit={days[sched[k]]} "
          f"actual_exit={days[ext[k]]} defer_days={int(defer[k])} seq={''.join(seqs[k])} "
          f"seed_repeats={cnt[key[k]]} defer_ret={defer_ret[k]:+.6f} gross_r={ret[k]:+.6f}")
du.sort(key=lambda k: defer_ret[k])
for k in du[:8]:
    print(f"DEFEREVENT_WORST sym={syms[stk[k]]} entry={days[ent[k]]} sched_exit={days[sched[k]]} "
          f"actual_exit={days[ext[k]]} defer_days={int(defer[k])} seq={''.join(seqs[k])} "
          f"seed_repeats={cnt[key[k]]} defer_ret={defer_ret[k]:+.6f} gross_r={ret[k]:+.6f}")
# actual exit day morphology sanity: exit day itself should be traded & not dnS (except forced at e)
forced = np.array([(ext[k] == e) and (dnS[ext[k], stk[k]] or not traded[ext[k], stk[k]]) and not trunc[k]
                   for k in range(n)])
print(f"EXITDAY forced_blocked_at_end={int(forced.sum())} "
      f"deferred_exit_day_dnS={int(sum(1 for k in np.where(is_def)[0] if dnS[ext[k], stk[k]]))} "
      f"deferred_exit_day_nottraded={int(sum(1 for k in np.where(is_def)[0] if not traded[ext[k], stk[k]]))}")
print("NOTE pooled 30 seeds share candidate pool: pooled n overstates independent trades; unique view printed")
print("NOTE morphology from daily OHLCV only: intraday seal, queue, fillability unverified; "
      "b defined by V>0 per task, relative volume printed separately")
print("NOTE defer_ret uses coarse P (Rc, |R|>25%->0); scheduled-day drop already in sched close, excluded")
print("TRIALS configs=1 diagnostic classification (tolerance 0.1% pre-set in task caliber); "
      "no skip rule, no threshold scan, attribution only")
print(f"ELAPSED_SEC {time.time()-t_start:.1f}")
print("formal_pass=0")
