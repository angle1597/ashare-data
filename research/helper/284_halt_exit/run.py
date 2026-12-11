#!/usr/bin/env python3
"""Item 284: halt/resume deferred-exit logic audit for cold-pool rule 62 (D+gate lag1).
Ref item 246: exit delay>0 share 0.34%, max 4d, trapped 0. This item audits the
deferral mechanism itself: why exits defer (halt vs limit-down-sealed), the return
distribution over the deferral window, and the terminal-value impact via counterfactual
exit logics rerun through the full engine (slot occupancy + RNG knock-on included):
  V0 baseline      : exit first t>=exd with traded & not dnS (dnS: R<=-9.5% & close~low), forced t=e
  V1 sched_frozen  : exit exactly at exd at P[exd] (frozen last price if halted; dnS close if sealed)
                     -- INFEASIBLE diagnostic, isolates total deferral effect
  V2 first_traded  : exit first t>=exd with traded (allow selling dnS close) -- removes only
                     limit-down deferral, keeps halt deferral (feasibility of dnS close sale doubtful)
Selection identical across variants (mask/gate/eligibility unchanged); only exit timing/price
and consequent slot availability differ. Engine otherwise identical to 246/62: 8 slots, hold 10d,
T signal T+1 close buy, gate entry-day main EQW>20dMA, r20 top40% & amt20 lowest20% &
off60 deepest20%, real daily isST excluded at entry, price>=3, listed>=120d.
Also audits edge cases: ST during hold (5% limit not in dnS), |R|>25% clipping in P (resume jumps),
same-day sell+rebuy, end-of-window truncated holds, halt resumed before exd.
Trials: 3 exit logics x (full+2 segments+4 rolling years) x 30 seeds x 3 costs + baseline random
control; no parameter search.
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from collections import Counter

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
print(f"prefix counter: {dict(Counter(s[:5] for s in syms))}")
for f in ["data/cache_full5_v2.npz", "bs_aligned_v2.npz", "data/meta.csv"]:
    print(f"dep {f}: exists={os.path.exists(os.path.join(W, f))}")

main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
dnS5 = traded & (R <= -0.045) & (Cf <= Lf*1.001)  # approx ST 5% sealed (audit only)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base_common = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig = base_common & main & (Cf >= 3) & (~ISST)

def make_mask(elig_):
    def pct(x):
        P_ = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig_[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
        return P_
    return elig_ & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

mask = make_mask(elig)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")

def run(mask_, elig_, mode="baseline", K=8, Hd=10, lag=1, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, record=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        mm_ = mask_[t-lag] & traded[t] & elig_[t] & ~luS[t]
        idx = np.where(mm_)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin_ = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim); curves = []
    trades = []; entries = []
    def can_exit(t, i, exd):
        if t < exd: return False  # 246 form: t>=exd and (traded and not dnS or t==e)
        if t == e: return True
        if mode == "sched_frozen": return t >= exd
        if mode == "first_traded": return bool(traded[t, i])
        return bool(traded[t, i] and not dnS[t, i])  # baseline; 246 form (A and B) or t==e, same precedence
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and can_exit(t, i, exd[j]):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(costs)); hold[j] = -1; ntl += 1
                    if record: trades.append((k, j, i, ent[j], exd[j], t))
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                        if record: entries.append((k, int(i), t))
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-s] = v.sum(0)
        fin_[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl
        if curve: curves.append(eq)
    out = dict(fin=fin_, mdd=mdd, ntr=ntr, s=s, e=e, trades=trades, entries=entries)
    if curve: out["curves"] = np.array(curves)
    return out

def summ(o, ci):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]
    return dict(med=round(float(np.median(f)), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3), mdd_med=round(float(np.median(md)), 3),
                ntr=int(np.median(o["ntr"])))

base = run(mask, elig, "baseline", curve=True, record=True)
tr = base["trades"]  # (seed, slot, sym, ent, exd, exit)
print(f"TRADES pooled_30seeds={len(tr)} per_seed_median={int(np.median(base['ntr']))} unique_syms={len(set(i for _,_,i,*_ in tr))}")

delayed = [x for x in tr if x[5] > x[4]]
print(f"DELAY delayed={len(delayed)} share={len(delayed)/len(tr):.5f} delay_days_dist={dict(sorted(Counter(x[5]-x[4] for x in delayed).items()))}")
def reason(x):
    k, j, i, ent, exd, t = x
    halt_days = sum(1 for u in range(exd, t) if not traded[u, i])
    dn_days = sum(1 for u in range(exd, t) if traded[u, i] and dnS[u, i])
    return halt_days, dn_days, (t-exd)-halt_days-dn_days
rc = Counter()
for x in delayed:
    h, dn, oth = reason(x)
    rc["halt_only" if dn == 0 and oth == 0 else "dn_only" if h == 0 and oth == 0 else "mixed" if oth == 0 else "OTHER"] += 1
print(f"DELAY reason_counts={dict(rc)} total_halt_defer_days={sum(reason(x)[0] for x in delayed)} total_dn_defer_days={sum(reason(x)[1] for x in delayed)}")
uniq = {}
for x in delayed: uniq.setdefault((x[2], x[3]), []).append(x)
print(f"DELAY unique_events_sym_entry={len(uniq)}")
for (i, ent), xs in sorted(uniq.items(), key=lambda kv: -len(kv[1])):
    x = xs[0]; h, dn, oth = reason(x)
    print(f"  EVENT {syms[i]} entry={days[ent]} sched={days[x[4]]} exit={days[x[5]]} delay={x[5]-x[4]} "
          f"halt_days={h} dn_days={dn} seeds={len(xs)} defer_ret={P[x[5],i]/P[x[4],i]-1:+.4f} "
          f"sched_day_ret={R[x[4],i]:+.4f} exit_day_ret={R[x[5],i]:+.4f} hold_ret={P[x[5],i]/P[ent,i]-1:+.4f}")
if delayed:
    dret = np.array([P[t, i]/P[exd, i]-1 for _, _, i, _, exd, t in delayed])
    dret_pre = np.array([P[t, i]/P[exd-1, i]-1 for _, _, i, _, exd, t in delayed])
    for nm, a in (("defer_ret_sched_to_exit", dret), ("ret_presched_to_exit", dret_pre)):
        print(f"DELAY {nm}: n={len(a)} mean={a.mean():+.4f} median={np.median(a):+.4f} p10={np.percentile(a,10):+.4f} "
              f"p90={np.percentile(a,90):+.4f} min={a.min():+.4f} max={a.max():+.4f} share_neg={float((a<0).mean()):.3f} "
              f"share_le_-5pct={float((a<=-0.05).mean()):.3f} share_le_-10pct={float((a<=-0.10).mean()):.3f}")
    u = np.array([P[xs[0][5], i]/P[xs[0][4], i]-1 for (i, ent), xs in uniq.items()])
    print(f"DELAY defer_ret_unique_events: n={len(u)} mean={u.mean():+.4f} median={np.median(u):+.4f} min={u.min():+.4f} max={u.max():+.4f} share_neg={float((u<0).mean()):.3f}")
    for lab, sel in (("halt_only", [x for x in delayed if reason(x)[1] == 0]),
                     ("dn_involved", [x for x in delayed if reason(x)[1] > 0])):
        if sel:
            a = np.array([P[t, i]/P[exd, i]-1 for _, _, i, _, exd, t in sel])
            print(f"DELAY {lab}: n={len(a)} mean={a.mean():+.4f} median={np.median(a):+.4f} min={a.min():+.4f} max={a.max():+.4f}")
    gaps = []
    for _, _, i, _, exd, t in delayed:
        if not traded[exd, i]:
            prev = max(u for u in range(exd) if traded[u, i])
            gaps.append(P[t, i]/P[prev, i]-1)
    if gaps:
        g = np.array(gaps)
        print(f"DELAY halt prehalt_close_to_exit: n={len(g)} mean={g.mean():+.4f} median={np.median(g):+.4f} min={g.min():+.4f} max={g.max():+.4f}")
    drag = np.zeros(30)
    for k, _, i, _, exd, t in delayed: drag[k] += (P[t, i]/P[exd, i]-1)/8
    print(f"DELAY per_seed_sum_defer_ret_over_8: median={np.median(drag):+.5f} min={drag.min():+.5f} max={drag.max():+.5f} "
          f"seeds_with_delay={sum(1 for k in range(30) if any(x[0]==k for x in delayed))}/30")

exit_dn = sum(1 for _, _, i, _, _, t in tr if dnS[t, i] and t < e0)
exit_halt = sum(1 for _, _, i, _, _, t in tr if not traded[t, i] and t < e0)
forced_end = [x for x in tr if x[5] == e0]
trunc = [x for x in tr if x[4] > e0]
print(f"AUDIT exits_on_dnS_before_end={exit_dn} exits_not_traded_before_end={exit_halt} forced_at_end={len(forced_end)} sched_beyond_end_truncated={len(trunc)}")
st_hold = [x for x in tr if ISST[x[3]+1:x[5]+1, x[2]].any()]
st_exit_dn5 = [x for x in tr if ISST[x[5], x[2]] and dnS5[x[5], x[2]] and x[5] < e0]
print(f"AUDIT st_any_day_during_hold={len(st_hold)} share={len(st_hold)/len(tr):.5f} exit_day_ST_and_approx5pct_sealed_sold_anyway={len(st_exit_dn5)}")
for x in st_exit_dn5[:10]:
    print(f"  STEXIT seed={x[0]} {syms[x[2]]} entry={days[x[3]]} exit={days[x[5]]} exit_ret={R[x[5],x[2]]:+.4f}")
big = [x for x in tr if bad[x[3]+1:x[5]+1, x[2]].any()]
print(f"AUDIT trades_with_absR_gt25pct_day_during_hold_clipped_in_P={len(big)}")
for x in big[:10]:
    u = x[3]+1+int(np.argmax(bad[x[3]+1:x[5]+1, x[2]]))
    print(f"  BIGMOVE seed={x[0]} {syms[x[2]]} entry={days[x[3]]} exit={days[x[5]]} day={days[u]} raw_R={R[u,x[2]]:+.4f} traded={bool(traded[u,x[2]])}")
def max_halt(i, a, b):
    cur = mx = 0
    for u in range(a, b+1):
        cur = 0 if traded[u, i] else cur+1; mx = max(mx, cur)
    return mx
halt_no_delay = [x for x in tr if x[5] == x[4] and max_halt(x[2], x[3]+1, x[5]) >= 1]
print(f"AUDIT halt_during_hold_but_exit_on_schedule={len(halt_no_delay)} share={len(halt_no_delay)/len(tr):.5f} "
      f"max_halt_ge5={sum(1 for x in halt_no_delay if max_halt(x[2],x[3]+1,x[5])>=5)}")
ent_set = set(base["entries"]); exit_set = set((k, i, t) for k, _, i, _, _, t in tr)
print(f"AUDIT same_day_sell_and_rebuy_same_sym={len(ent_set & exit_set)}")
print(f"AUDIT entries_not_traded={sum(1 for k,i,t in base['entries'] if not traded[t,i])} entries_luS={sum(1 for k,i,t in base['entries'] if luS[t,i])} "
      f"entries_ST={sum(1 for k,i,t in base['entries'] if ISST[t,i])} total_entries={len(base['entries'])}")

# fixed-trade-set replay: same seed/slot/trade sequence & entry dates as baseline, only exit
# day/price replaced; cash idle between alt exit and next baseline entry. Isolates pure
# deferral price effect from slot/RNG knock-on that contaminates full-engine reruns.
def replay(alt):
    fins = np.zeros(30)
    for k in range(30):
        tot = 0.0
        for j in range(8):
            cap = 1.0/8
            for kk, jj, i, ent, exd, t in sorted([x for x in tr if x[0] == k and x[1] == j], key=lambda x: x[3]):
                if alt == "baseline": xt = t
                elif alt == "sched_frozen": xt = exd
                else: xt = next(u for u in range(exd, T) if traded[u, i])
                cap *= (1 + P[xt, i]/P[ent, i] - 1 - 0.005)
            tot += cap
        fins[k] = tot
    return fins
rep_base = replay("baseline")
print(f"REPLAY baseline_terminal_0.5%: median={np.median(rep_base):.3f} p10={np.percentile(rep_base,10):.3f} p90={np.percentile(rep_base,90):.3f} (engine check, should match MODE baseline)")
for alt in ("sched_frozen", "first_traded"):
    f = replay(alt); diff = f - rep_base
    print(f"REPLAY {alt}_terminal_0.5%: median={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
          f"paired_diff_vs_baseline median={np.median(diff):+.4f} mean={diff.mean():+.4f} min={diff.min():+.4f} max={diff.max():+.4f} seeds_higher={int((diff>0).sum())}/30")

base_fin = None
for mode in ("baseline", "sched_frozen", "first_traded"):
    o = base if mode == "baseline" else run(mask, elig, mode, curve=True, record=True)
    if mode != "baseline":
        dly = np.array([x[5]-x[4] for x in o["trades"]])
        print(f"MODE {mode} pooled_trades={len(o['trades'])} delayed_share={float((dly>0).mean()):.5f} max_delay={int(dly.max())}")
    seg1 = summ(run(mask, elig, mode, end="2023-12-29"), 1)
    seg2 = summ(run(mask, elig, mode, start="2024-01-02"), 1)
    print(f"MODE {mode} costs={{ {', '.join(f'cost{c}: {summ(o,ci)}' for ci,c in enumerate((0.0025,0.005,0.01)))} }} seg2021_23={seg1} seg2024_26={seg2}")
    cur = o["curves"][:, :, 1]; dts = np.array(days[o["s"]:o["e"]+1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dts])[0]; i0 = max(idx[0]-1, 0); i1 = idx[-1]
        rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    print(f"MODE {mode} yearly_0.5% med/p10: {yr}")
    lr = np.diff(np.log(np.maximum(np.median(cur, axis=0), 1e-12))); br = mret[o["s"]+1:o["e"]+1]; wk = {}
    for ii, dd in enumerate(dts[1:]):
        key = dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[ii]; wk[key][1] += br[ii]
    keys = sorted(wk); a = np.array([wk[k][0] for k in keys]); b = np.array([wk[k][1] for k in keys])
    tt, pp = stats.ttest_rel(a, b)
    print(f"MODE {mode} weekly t vs mainEQW: n_weeks={len(keys)} mean_wk_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f}")
    cum = 1.0; parts = {}
    for y in range(2023, 2027):
        oy = run(mask, elig, mode, start=f"{y}-01-01", end=f"{y}-12-31" if y < 2026 else "2026-11-30")
        sy = summ(oy, 1); parts[y] = sy; cum *= sy["med"]
    print(f"MODE {mode} ROLLING fixed-param yearly standalone 0.5%: {parts} cum_product_of_medians={cum:.3f}")
    if mode == "baseline":
        o_rc = run(elig, elig, mode)
        print(f"MODE baseline RANDOM control gated: {{ {', '.join(f'cost{c}: {summ(o_rc,ci)}' for ci,c in enumerate((0.0025,0.005,0.01)))} }}")
        print(f"MODE baseline SELECTION contribution 0.5% med diff: {summ(o,1)['med']-summ(o_rc,1)['med']:.3f}")
        base_fin = o["fin"][:, 1].copy()
    else:
        diff = o["fin"][:, 1] - base_fin
        print(f"MODE {mode} paired_terminal_diff_vs_baseline_0.5%: median={np.median(diff):+.4f} mean={diff.mean():+.4f} "
              f"min={diff.min():+.4f} max={diff.max():+.4f} seeds_higher={int((diff>0).sum())}/30 seeds_equal={int((diff==0).sum())}/30")

bench = float(lvl[e0]/lvl[s0-1]); bpk = np.maximum.accumulate(lvl[s0:e0+1]); bmdd = float((lvl[s0:e0+1]/bpk-1).min())
print(f"BENCH mainEQW terminal={bench:.3f} mdd={bmdd:.3f} alt lvl[e]/lvl[s]={lvl[e0]/lvl[s0]:.3f}")
cand_per_day = mask[s0:e0+1].sum(1)
print(f"CAND mean={cand_per_day.mean():.2f} median={np.median(cand_per_day):.0f} zero_days={int((cand_per_day==0).sum())} window_days={e0-s0+1} elig_mean={elig[s0:e0+1].sum(1).mean():.1f}")
print("TRIALS: 3 exit logics (baseline/sched_frozen-infeasible/first_traded) x (full+2 segments+4 rolling years) x 30 seeds x 3 costs + baseline random control; no parameter search; selection identical, slot/RNG knock-on included")
