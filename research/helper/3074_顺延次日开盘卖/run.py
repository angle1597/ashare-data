#!/usr/bin/env python3
"""3074 出场顺延次日开盘卖对照 (paper only, attribution only, no rule change).

Engine verbatim 3069/3064/3061/3037 (cold v2 D lag1): main-board, listed>=120d,
price>=3, PIT isST excluded, no |ret|>25% prior 60d, candidate pct rules,
T signal T+1 close buy, 8 slots, hold 10d, sell close, dnS/not-traded defer,
|R|>25%->0, cost 0.5% pooled trades, window 2021-01-04..2026-11-30, seeds 0-29.
Replica gate: coarse med 2.3811, deferred 175, first-blocked-day b=128 c=47 a=0.
Mismatch -> stop exit 2.

Subset: b = volume close-at-limit-down on scheduled exit day (3069 def).
A (actual rule): sell at actual exit day close, factor P[ext]/P[sched]-1.
B (counterfactual): sell at open of sched+1; if that day not traded
(suspension) or one-word limit-down (R<=-9.5% & OHLC spread_rel<=0.001,
open unfillable assumed) or O missing, roll to next day open until first
fillable open (cap at window end e; if still unfillable at e, use P[e]
close factor and flag). B price factor = P[tB-1]*(O[tB]/Cf[tB-1]);
gap |O/Cf_prev-1|>25% flagged (coarse caliber).
Diff = retB-retA in pp relative to sched close; also ratio B/A-1.
Portfolio approx: same trade sequence/entry timing, per-slot terminal scaled
by prod (1+rB_entry-cost)/(1+rA_entry-cost) over b trades in slot; earlier
slot freeing / extra reinvestment NOT modeled (unverified). Intraday seal,
auction queue, open fillability beyond one-word/suspension unverified.
formal_pass=0, trials=1 diagnostic, no threshold scan.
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
                trades.append((ent[j], exd[j], t, int(i), r, j))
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
    return eq, trades, open_at_end, cap.copy()

def stats(seeds, cost, s, e, cands):
    terms, dds, ntr, curves = [], [], [], []
    for sd in seeds:
        eq, tr, _, _cap = run(sd, cost, s, e, cands); terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr))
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

# ---------- pooled trades + replica gate ----------
per_seed=[]; rows=[]; seed_final_cap=[]; seed_eq_term=[]
for sd in seeds:
    eq,tr,open_end,capf = run(sd,0.005,s,e,cand)
    per_seed.append((len(tr),open_end)); seed_final_cap.append(capf); seed_eq_term.append(eq[-1])
    for (t0,sched,t1,i,r,j) in tr:
        trunc=sched>e; defer=0 if trunc else t1-sched
        rows.append((t0,sched,t1,i,r,defer,trunc,sd,j))
n=len(rows)
ent=np.array([x[0] for x in rows]); sched=np.array([x[1] for x in rows])
ext=np.array([x[2] for x in rows]); stk=np.array([x[3] for x in rows])
ret=np.array([x[4] for x in rows]); defer=np.array([x[5] for x in rows])
trunc=np.array([x[6] for x in rows]); seed_of=np.array([x[7] for x in rows]); slot_of=np.array([x[8] for x in rows])
is_def=defer>0
def classify(t,i):
    if not traded[t,i]: return 'c'
    o,h,l,c=O[t,i],H[t,i],L[t,i],C[t,i]
    if not (np.isfinite(o) and np.isfinite(h) and np.isfinite(l) and np.isfinite(c)) or c<=0: return 'd'
    spread=(max(o,h,l,c)-min(o,h,l,c))/c
    if R[t,i]<=-0.095 and spread<=0.001: return 'a'
    if R[t,i]<=-0.095 and Cf[t,i]<=Lf[t,i]*1.001: return 'b'
    return 'd'
trade_cat=np.array([classify(sched[k],stk[k]) if is_def[k] else '-' for k in range(n)])
cnt_cat={c:int(np.sum(is_def&(trade_cat==c))) for c in 'abcd'}
print(f"TRADES pooled30 n={n} deferred={int(is_def.sum())} cats_first_blocked={cnt_cat}")
med4=round(res[0.005]['med'],4)
replica_ok=(med4==2.3811) and int(is_def.sum())==175 and cnt_cat['b']==128 and cnt_cat['c']==47 and cnt_cat['a']==0
print(f"REPLICA coarse_med={res[0.005]['med']:.4f} target=2.3811 deferred={int(is_def.sum())}/175 b={cnt_cat['b']}/128 c={cnt_cat['c']}/47 a={cnt_cat['a']}/0 match={int(replica_ok)}")
if not replica_ok:
    print("REPLICA_MISMATCH stop"); sys.exit(2)

# ---------- B counterfactual for b trades ----------
b_idx=np.where(is_def&(trade_cat=='b'))[0]
print(f"FUNNEL pooled={n} deferred={int(is_def.sum())} b_subset={len(b_idx)} share_deferred={len(b_idx)/is_def.sum():.4f}")
recs=[]
for k in b_idx:
    i=stk[k]; tB=None; blocked=[]
    t=sched[k]+1
    while t<=e:
        cat=classify(t,i)
        if (not traded[t,i]) or cat=='a' or not np.isfinite(O[t,i]) or O[t,i]<=0:
            blocked.append((t,'c_suspension' if not traded[t,i] else ('a_oneword' if cat=='a' else 'o_missing')))
            t+=1; continue
        tB=t; break
    forced_end = tB is None
    if forced_end:
        tB=e; b_factor=P[e,i]  # close factor fallback
        gap=np.nan
    else:
        gap=O[tB,i]/Cf[tB-1,i]-1
        b_factor=P[tB-1,i]*(O[tB,i]/Cf[tB-1,i])
    a_factor=P[ext[k],i]
    retA=a_factor/P[sched[k],i]-1; retB=b_factor/P[sched[k],i]-1
    # entry-basis returns
    rA_entry=ret[k]; rB_entry=b_factor/P[ent[k],i]-1
    open_ld = bool(np.isfinite(O[tB,i]) and O[tB,i]/Cf[tB-1,i]-1<=-0.095) if not forced_end else False
    recs.append(dict(k=int(k),sym=syms[i],seed=int(seed_of[k]),slot=int(slot_of[k]),
        sched=int(sched[k]),ext=int(ext[k]),tB=int(tB),defer=int(defer[k]),
        b_delay=int(tB-sched[k]),blocked=blocked,forced_end=forced_end,
        retA=retA,retB=retB,diff=retB-retA,ratio=b_factor/a_factor-1,
        rA_entry=rA_entry,rB_entry=rB_entry,gap=gap,open_ld=open_ld,
        year=int(days[sched[k]][:4])))
diff=np.array([r['diff'] for r in recs]); ratio=np.array([r['ratio'] for r in recs])
retA=np.array([r['retA'] for r in recs]); retB=np.array([r['retB'] for r in recs])
def dist(lab,arr):
    print(f"{lab} n={len(arr)} mean={arr.mean():+.6f} med={np.median(arr):+.6f} p10={np.percentile(arr,10):+.6f} p90={np.percentile(arr,90):+.6f} min={arr.min():+.6f} max={arr.max():+.6f} pos_share={np.mean(arr>0):.4f} neg_share={np.mean(arr<0):.4f} zero_n={int(np.sum(arr==0))}")
dist('DIFF_BminusA_pp_vs_schedclose',diff)
dist('RATIO_BdivA_minus1',ratio)
dist('RET_A_sched_to_actualclose',retA)
dist('RET_B_sched_to_nextopen',retB)
print(f"B_FILL delay_hist={dict(sorted(Counter(r['b_delay'] for r in recs).items()))} "
      f"nextday_fillable_n={sum(r['b_delay']==1 for r in recs)} rolled_n={sum(r['b_delay']>1 for r in recs)} forced_end_n={sum(r['forced_end'] for r in recs)}")
bc=Counter(x[1] for r in recs for x in r['blocked'])
print(f"B_BLOCKED_DAYS total={sum(bc.values())} by={dict(bc)} trades_with_blocked={sum(len(r['blocked'])>0 for r in recs)}")
print(f"B_OPEN open_at_limitdown_not_oneword_n={sum(r['open_ld'] for r in recs)} gap_abs_gt25_n={sum(1 for r in recs if np.isfinite(r['gap']) and abs(r['gap'])>0.25)}")
print(f"DEFER_LEN hist={dict(sorted(Counter(r['defer'] for r in recs).items()))}")
for dl in sorted(set(r['defer'] for r in recs)):
    arr=np.array([r['diff'] for r in recs if r['defer']==dl])
    print(f"BY_DEFER defer={dl} n={len(arr)} diff_mean={arr.mean():+.6f} diff_med={np.median(arr):+.6f} B_better_share={np.mean(arr>0):.4f}")
for y in range(2021,2027):
    rr=[r for r in recs if r['year']==y]
    if rr:
        arr=np.array([r['diff'] for r in rr])
        print(f"YEAR {y} n={len(rr)} diff_mean={arr.mean():+.6f} diff_med={np.median(arr):+.6f} B_better_share={np.mean(arr>0):.4f} retA_mean={np.mean([r['retA'] for r in rr]):+.6f} retB_mean={np.mean([r['retB'] for r in rr]):+.6f} rolled_n={sum(r['b_delay']>1 for r in rr)}")
    else:
        print(f"YEAR {y} n=0")
# unique view
seen=set(); urecs=[]
for r in recs:
    key=(r['sym'],ent[r['k']],r['ext'])
    if key not in seen: seen.add(key); urecs.append(r)
ud=np.array([r['diff'] for r in urecs])
print(f"UNIQUE b_unique_n={len(urecs)} diff_mean={ud.mean():+.6f} diff_med={np.median(ud):+.6f} B_better_share={np.mean(ud>0):.4f} rolled_n={sum(r['b_delay']>1 for r in urecs)}")
for y in range(2021,2027):
    arr=np.array([r['diff'] for r in urecs if r['year']==y])
    if len(arr): print(f"UNIQUE_YEAR {y} n={len(arr)} diff_mean={arr.mean():+.6f} diff_med={np.median(arr):+.6f} B_better_share={np.mean(arr>0):.4f}")
# portfolio approx per seed
cost=0.005; cf_terms=[]; a_terms=[]
for sd in seeds:
    capf=seed_final_cap[sd].copy(); cf=capf.copy()
    for r in recs:
        if r['seed']==sd:
            cf[r['slot']]*=(1+r['rB_entry']-cost)/(1+r['rA_entry']-cost)
    a_terms.append(capf.sum()); cf_terms.append(cf.sum())
a_terms=np.array(a_terms); cf_terms=np.array(cf_terms); pr=cf_terms/a_terms-1
print(f"PORT_APPROX A_term_med={np.median(a_terms):.4f} B_term_med={np.median(cf_terms):.4f} ratio_med={np.median(pr):+.6f} ratio_mean={pr.mean():+.6f} ratio_min={pr.min():+.6f} ratio_max={pr.max():+.6f} B_better_seeds={int(np.sum(pr>0))}/30")
print(f"PORT_CHECK eq_term_med={np.median(seed_eq_term):.4f} cap_sum_med={np.median(a_terms):.4f} (eq marks open holdings, cap is realized slots; approx uses cap)")
print("NOTE approx holds trade sequence fixed; earlier slot freeing/reinvestment not modeled, unverified")
print("NOTE open fillability: only suspension/one-word rolled; auction queue & seal at open unverified, open_ld count printed")
for r in sorted(recs,key=lambda x:x['diff'])[:5]+sorted(recs,key=lambda x:-x['diff'])[:5]:
    print(f"EXAMPLE sym={r['sym']} sched={days[r['sched']]} actual_exit={days[r['ext']]} B_day={days[r['tB']]} defer={r['defer']} b_delay={r['b_delay']} retA={r['retA']:+.4f} retB={r['retB']:+.4f} diff={r['diff']:+.4f}")
for r in sorted(urecs,key=lambda x:days[x['sched']]):
    print(f"UNIQUE_EVENT sym={r['sym']} sched={days[r['sched']]} actual_exit={days[r['ext']]} B_day={days[r['tB']]} defer={r['defer']} b_delay={r['b_delay']} retA={r['retA']:+.4f} retB={r['retB']:+.4f} diff={r['diff']:+.4f}")
print("TRIALS configs=1 diagnostic counterfactual; no rule change, no threshold scan")
print(f"ELAPSED_SEC {time.time()-t_start:.1f}")
print("formal_pass=0")
