#!/usr/bin/env python3
"""3064 冷门出场侧容量: exit-day participation (slot 100k/1m yuan) x sealed
limit-down / suspension deferral overlap. Paper only, diagnostic, no new rule.

Engine verbatim 3058/3053/3037: cold v2 D lag1, main-board prefixes,
listed>=120d, price>=3, PIT daily isST excluded, no |daily ret|>25% in prior
60d, candidate = 20d return pct>0.6 + 20d mean amount (C*V) pct<=0.2 +
drawdown-from-60d-high pct<=0.2; T signal, T+1 close buy (recheck
eligibility/traded/not sealed limit-up), 8 equal slots, hold 10 trading days,
sell at close, sealed limit-down (dnS) / not-traded days defer the exit,
|R|>25% counted as 0, fixed round-trip cost per slot.
Window 2021-01-04..2026-11-30, 30 seeds (0-29). Trades pooled over seeds at
cost 0.5% (picks are cost-independent in this engine).

Exit amount AMT_YUAN = C*V*100 on the ACTUAL exit day (V in lots; close-price
proxy, 3053 verified amount/(C*V) median 98.83). Participation = fixed
nominal slot size / exit amount, sizes 100k and 1m yuan (3053 convention);
proceeds-adjusted size*(1+r) printed as sensitivity only.
Deferral days = actual exit index - scheduled exit index (entry+10), each
intermediate day classified dnS (sealed limit-down, traded) vs not-traded
(suspension/no volume; disjoint by construction). Exit forced at window end
even if blocked that day; entries whose scheduled exit falls past window end
are truncated, counted separately. No skip rule added, no parameter tuned.
formal_pass=0.
"""
import numpy as np, hashlib, math, datetime

W = '/home/hatch/workspace'
for p in (f'{W}/18w-work/data/cache_full5_v2.npz', f'{W}/18w-work/bs_aligned_v2.npz'):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    print(f"MANIFEST file={p} sha256={h.hexdigest()}")
print("MANIFEST diagnostic=exit_participation sizes=100000/1000000 deferral=dnS_or_nottraded "
      "seeds=0-29 costs=0.0025/0.005/0.01 trials=1_diagnostic_no_rule_change")

d = np.load(f'{W}/18w-work/data/cache_full5_v2.npz', allow_pickle=True)
bs = np.load(f'{W}/18w-work/bs_aligned_v2.npz', allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
print("AMT_YUAN=C*V*100 close-proxy (3053: amount/(C*V) med=98.83); true amount/impact unverified")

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
                trades.append((ent[j], exd[j], t, int(i), r))  # entry, scheduled exit, actual exit, stock, gross r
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
    # slots still open at e with exd>e never exited inside window (truncated holds)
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

# control: cache equal-weight (3037/3056 old anchor, same formula)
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

# ---------- core: pooled actual trades, exit side ----------
per_seed = []
rows = []  # ent, sched, exit, stock, r, defer_days, dn_days, nt_days, forced_blocked, truncated
for sd in seeds:
    _, tr, open_end = run(sd, 0.005, s, e, cand)
    per_seed.append((len(tr), open_end))
    for (t0, sched, t1, i, r) in tr:
        trunc = sched > e
        defer = 0 if trunc else t1 - sched
        dn_days = nt_days = 0
        if defer > 0:
            for t in range(sched, t1):
                if dnS[t, i]: dn_days += 1
                elif not traded[t, i]: nt_days += 1
                else: raise AssertionError(f"unblocked defer day {days[t]} {syms[i]}")
        forced_blocked = (t1 == e) and (dnS[t1, i] or not traded[t1, i]) and not trunc
        rows.append((t0, sched, t1, i, r, defer, dn_days, nt_days, forced_blocked, trunc))
n = len(rows)
ent = np.array([x[0] for x in rows]); sched = np.array([x[1] for x in rows])
ext = np.array([x[2] for x in rows]); stk = np.array([x[3] for x in rows])
ret = np.array([x[4] for x in rows]); defer = np.array([x[5] for x in rows])
dn_d = np.array([x[6] for x in rows]); nt_d = np.array([x[7] for x in rows])
forced = np.array([x[8] for x in rows]); trunc = np.array([x[9] for x in rows])
amt_exit = AMT_YUAN[ext, stk]; amt_ent = AMT_YUAN[ent, stk]
amt_sched = np.array([AMT_YUAN[min(x[1], e), x[3]] if x[1] <= e else np.nan for x in rows])
print(f"TRADES pooled30 n={n} per_seed_med={np.median([a for a,_ in per_seed]):.0f} "
      f"open_at_end_per_seed_med={np.median([b for _,b in per_seed]):.0f} "
      f"truncated_sched_past_end={int(trunc.sum())} forced_exit_blocked_at_end={int(forced.sum())} "
      f"exit_amt_nan={int(np.sum(~np.isfinite(amt_exit)))}")
q = np.nanpercentile(amt_exit, [0, 1, 10, 50, 90, 99, 100])
print(f"EXITAMT n={int(np.sum(np.isfinite(amt_exit)))} min={q[0]:.0f} p1={q[1]:.0f} p10={q[2]:.0f} "
      f"med={q[3]:.0f} p90={q[4]:.0f} p99={q[5]:.0f} max={q[6]:.0f}")

def part_stats(lab, amt, ret_sub=None):
    ok = np.isfinite(amt) & (amt > 0)
    for size in (100000.0, 1000000.0):
        p = size/amt[ok]
        print(f"EXITPART {lab} size={size:.0f} n={int(ok.sum())} med={np.median(p):.6f} "
              f"p90={np.percentile(p,90):.6f} p99={np.percentile(p,99):.6f} max={p.max():.6f} "
              f"gt1pct_n={int(np.sum(p>0.01))} gt1pct_share={np.mean(p>0.01):.6f} "
              f"gt5pct_n={int(np.sum(p>0.05))} gt5pct_share={np.mean(p>0.05):.6f} "
              f"gt10pct_n={int(np.sum(p>0.10))} gt10pct_share={np.mean(p>0.10):.6f}")
part_stats('ALL', amt_exit)
# entry side same trades, for contrast with 3058
for size in (100000.0, 1000000.0):
    p = size/amt_ent[np.isfinite(amt_ent)]
    print(f"ENTRYPART size={size:.0f} n={len(p)} med={np.median(p):.6f} p99={np.percentile(p,99):.6f} "
          f"max={p.max():.6f} gt5pct_n={int(np.sum(p>0.05))} gt5pct_share={np.mean(p>0.05):.6f}")
# proceeds-adjusted sensitivity: sell value = size*(1+r)
ok = np.isfinite(amt_exit)
for size in (100000.0, 1000000.0):
    p = size*(1+ret[ok])/amt_exit[ok]
    print(f"EXITPART_PROCEEDS size={size:.0f} med={np.median(p):.6f} p99={np.percentile(p,99):.6f} "
          f"max={p.max():.6f} gt5pct_n={int(np.sum(p>0.05))} gt5pct_share={np.mean(p>0.05):.6f}")

def ret_stats(lab, msk):
    r = ret[msk]
    if len(r) == 0:
        print(f"RET {lab} n=0"); return
    print(f"RET {lab} n={len(r)} gross_mean={r.mean():+.6f} gross_med={np.median(r):+.6f} "
          f"net05_mean={r.mean()-0.005:+.6f} net05_med={np.median(r)-0.005:+.6f} "
          f"win_gross={np.mean(r>0):.4f} p10={np.percentile(r,10):+.4f} p90={np.percentile(r,90):+.4f} min={r.min():+.4f}")

is_def = defer > 0
print(f"DEFER n_deferred={int(is_def.sum())} share={is_def.mean():.6f} n_on_time={int((~is_def).sum())} "
      f"total_defer_days={int(defer.sum())} defer_days_per_trade_all={defer.mean():.4f}")
dd = defer[is_def]
if len(dd):
    hist = {k: int(np.sum(dd == k)) for k in (1, 2, 3, 4)}
    print(f"DEFERDAYS among_deferred mean={dd.mean():.4f} med={np.median(dd):.1f} p90={np.percentile(dd,90):.1f} "
          f"p99={np.percentile(dd,99):.1f} max={int(dd.max())} hist1={hist[1]} hist2={hist[2]} hist3={hist[3]} "
          f"hist4={hist[4]} hist5plus={int(np.sum(dd>=5))}")
print(f"DEFERREASON dnS_days={int(dn_d.sum())} nottraded_days={int(nt_d.sum())} "
      f"trades_any_dnS={int(np.sum(dn_d>0))} trades_any_nottraded={int(np.sum(nt_d>0))} "
      f"trades_both={int(np.sum((dn_d>0)&(nt_d>0)))} trades_dnS_only={int(np.sum((dn_d>0)&(nt_d==0)))} "
      f"trades_nottraded_only={int(np.sum((nt_d>0)&(dn_d==0)))}")
# per-seed deferred counts (pooled seeds share candidates; not independent)
idx = 0; seed_def = []
for a, _ in per_seed:
    seed_def.append(int(is_def[idx:idx+a].sum())); idx += a
print(f"DEFER_PERSEED med={np.median(seed_def):.0f} min={min(seed_def)} max={max(seed_def)} "
      f"share_med={np.median([d/a for d,(a,_) in zip(seed_def, per_seed)]):.6f}")
part_stats('DEFERRED', amt_exit[is_def]); part_stats('ONTIME', amt_exit[~is_def])
for lab, msk in [('DEFERRED', is_def), ('ONTIME', ~is_def), ('ALL', np.ones(n, bool))]:
    a = amt_exit[msk & ok]
    print(f"EXITAMT_{lab} n={len(a)} min={a.min():.0f} p10={np.percentile(a,10):.0f} med={np.median(a):.0f}")
    ret_stats(lab, msk)
# scheduled-day liquidity of deferred trades vs actual exit day
ms = is_def & np.isfinite(amt_sched) & ok
print(f"DEFER_LIQ n={int(ms.sum())} sched_amt_med={np.median(amt_sched[ms]):.0f} "
      f"actual_amt_med={np.median(amt_exit[ms]):.0f} sched_amt_nan_deferred={int(np.sum(is_def & ~np.isfinite(amt_sched)))}")

# worst-case overlap: deferred AND high exit participation
for size in (100000.0, 1000000.0):
    p = size/amt_exit
    for thr in (0.01, 0.05, 0.10):
        msk = is_def & ok & (p > thr)
        print(f"OVERLAP size={size:.0f} thr={thr:.2f} n={int(msk.sum())} share_all={msk.mean():.6f} "
              f"share_of_deferred={msk.sum()/max(is_def.sum(),1):.6f} "
              f"ontime_same_thr_n={int(np.sum(~is_def & ok & (p>thr)))}")
        if msk.sum(): ret_stats(f'OVERLAP_size{size:.0f}_thr{thr:.2f}', msk)
# deferral length vs return / participation (100k)
for lab, msk in [('DEFER1', defer == 1), ('DEFER2', defer == 2), ('DEFER3PLUS', defer >= 3)]:
    if msk.sum():
        p = 100000.0/amt_exit[msk & ok]
        print(f"DEFERLEN {lab} n={int(msk.sum())} part100k_med={np.median(p):.6f} "
              f"part100k_gt5pct_n={int(np.sum(p>0.05))}")
        ret_stats(lab, msk)
# by exit year
ex_year = np.array([int(days[t][:4]) for t in ext])
for y in range(2021, 2027):
    msk = ex_year == y
    p1m = 1000000.0/amt_exit[msk & ok]; p100 = 100000.0/amt_exit[msk & ok]
    print(f"EXITYEAR {y} n={int(msk.sum())} deferred_n={int(np.sum(msk & is_def))} "
          f"deferred_share={np.mean(is_def[msk]):.6f} part100k_gt5pct_n={int(np.sum(p100>0.05))} "
          f"part1m_gt5pct_n={int(np.sum(p1m>0.05))} part1m_gt5pct_share={np.mean(p1m>0.05):.6f} "
          f"overlap1m_gt5pct_n={int(np.sum(msk & is_def & ok & (1000000.0/amt_exit>0.05)))}")
# top exit-participation trades (evidence, 100k)
order = np.argsort(-(100000.0/np.where(ok, amt_exit, np.inf)))[:5]
for k in order:
    print(f"TOPPART exit={days[ext[k]]} sym={syms[stk[k]]} amt_yuan={amt_exit[k]:.0f} "
          f"part100k={100000.0/amt_exit[k]:.6f} part1m={1000000.0/amt_exit[k]:.6f} "
          f"defer_days={int(defer[k])} dnS_days={int(dn_d[k])} nottraded_days={int(nt_d[k])} gross_r={ret[k]:+.4f}")
# unique-event view: same (stock, entry, exit) picked by many seeds counts once
from collections import Counter
key = list(zip(stk.tolist(), ent.tolist(), ext.tolist()))
cnt = Counter(key)
uniq_idx = []
seen = set()
for k_i, k in enumerate(key):
    if k not in seen:
        seen.add(k); uniq_idx.append(k_i)
u = np.array(uniq_idx)
print(f"UNIQUE n_unique_trades={len(u)} pooled={n} max_seed_repeats={max(cnt.values())} "
      f"unique_deferred={int(is_def[u].sum())} unique_deferred_share={is_def[u].mean():.6f}")
ud = defer[u][is_def[u]]
if len(ud):
    print(f"UNIQUE_DEFERDAYS mean={ud.mean():.4f} med={np.median(ud):.1f} max={int(ud.max())} "
          f"hist1={int(np.sum(ud==1))} hist2={int(np.sum(ud==2))} hist3={int(np.sum(ud==3))} "
          f"hist4plus={int(np.sum(ud>=4))}")
for size in (100000.0, 1000000.0):
    p = size/amt_exit[u]
    print(f"UNIQUE_EXITPART size={size:.0f} med={np.median(p):.6f} p99={np.percentile(p,99):.6f} "
          f"max={p.max():.6f} gt5pct_n={int(np.sum(p>0.05))} gt5pct_share={np.mean(p>0.05):.6f} "
          f"deferred_gt5pct_n={int(np.sum(is_def[u] & (p>0.05)))}")
ret_stats('UNIQUE_DEFERRED', np.isin(np.arange(n), u[is_def[u]]))
# amount on the blocked dnS days themselves (dnS = close at limit-down, not nec. sealed all day)
dn_amt = []
for k in np.where(dn_d > 0)[0]:
    for t in range(sched[k], ext[k]):
        if dnS[t, stk[k]]: dn_amt.append(AMT_YUAN[t, stk[k]])
dn_amt = np.array(dn_amt)
print(f"DNSDAY_AMT n_days_pooled={len(dn_amt)} min={dn_amt.min():.0f} p10={np.percentile(dn_amt,10):.0f} "
      f"med={np.median(dn_amt):.0f} share_amt_lt200wan={np.mean(dn_amt<2000000):.6f}")
# largest deferred unique events by defer days, then repeats
du = [k for k in u if is_def[k]]
du.sort(key=lambda k: (-defer[k], -cnt[key[k]]))
for k in du[:8]:
    print(f"DEFEREVENT sym={syms[stk[k]]} entry={days[ent[k]]} sched_exit={days[sched[k]]} "
          f"actual_exit={days[ext[k]]} defer_days={int(defer[k])} dnS_days={int(dn_d[k])} "
          f"nottraded_days={int(nt_d[k])} seed_repeats={cnt[key[k]]} exit_amt={amt_exit[k]:.0f} gross_r={ret[k]:+.4f}")
print("NOTE pooled 30 seeds share candidate pool: pooled n overstates independent trades; per-seed medians printed")
print("NOTE fixed nominal size ignores NAV compounding and proceeds growth except PROCEEDS sensitivity; "
      "amount is close-price proxy, order-book impact unverified")
print("TRIALS configs=1 diagnostic (exit side, sizes 100k/1m pre-set by task); no skip rule, no threshold scan")
print("formal_pass=0")
