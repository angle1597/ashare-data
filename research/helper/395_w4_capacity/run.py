#!/usr/bin/env python3
"""395: W4 capacity terminal values, capital 1/10/50/100 wan x participation
cap 1/2/5%, two denominators separated, partial-fill vs pure-skip, lot constraint.

W4 frozen (330/344/378): main board, PIT isST at t-1, t-1 limit-up >=9.5%,
t-2 not, rp60<=0.5, prev close>=3, open/prevclose in [0.96,0.97]; buy t open,
sell en+1 close (defer missing/limit-down), T+1 executable, single position.
Ticket = equity multiplier on 0.5%-cost track x capital (compounds, as 330/344);
100-share lot rounding on (adjusted) open price, same exposure all cost tracks;
costs 0.25/0.5/1% on invested fraction only. 5000 uniform-pick draws, seed
377002, same pick sequence every arm (paired); free=exit+1 only if filled.

Denominators (both ex-post at 09:25 auction, capacity diagnostic NOT executable
rule): (a) entry-day turnover amt (bs_aligned_v2, 247/247 present);
(b) first-minute turn1 (119 extract, 09:30 bar = auction+first minute,
214/247 covered; uncovered 33 all 2026-08-10..2026-11-26).
Modes: skip = pure skip, ticket>cap*denom -> no trade that day, NO same-day
replacement (344 pure-skip definition); partial = invest min(ticket,cap*denom)
lot-rounded, remainder idle, no replacement (344 partial definition).
Missing turn1 main treatment: cap amount = 0 (skip / zero fill, conservative);
sensitivity cap1% missing=uncapped (fill-optimistic; terminal effect sign depends on uncovered segment). Sell side uncapped.

Anchor: 378 exact engine (fixed 1wan lot fraction f, lot0 still blocks,
5000 draws seed377002) must reproduce 0.5% median 3.6645. Grid baseline is
NOT the anchor: full compounding ticket, lot0 does not block (330 convention).
Reconciliation: sequential 30-seed replica of 330/344 engine (rng seed=k,
replacement perm seed=20000+k) for 100wan entry-amt replace/skip/partial and
t-1-amt replace/partial; must match 330/344 printed medians exactly.
Trials: 1 anchor + 4 baselines + 4cap x 2denom x 3cap x 2mode = 48 grid
+ 8 missing-uncapped sensitivities = 61 vectorized arms; +13 sequential
replica arms. No parameter search; caps/capitals pre-set by task.
Paper only, no orders.
"""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats

t0 = time.time(); W = os.path.expanduser("~/workspace/18w-work")
NSIM = 5000
COSTS = np.array([0.0025, 0.005, 0.01]); CLAB = ["0.25%", "0.5%", "1%"]
CAPITALS = [10000, 100000, 500000, 1000000]
CAPS = [0.01, 0.02, 0.05]
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")

src119 = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-119/119_w4_slip/results/minute_extract.csv")
m119 = pd.read_csv(src119)
MIN119 = {(str(r.sym), str(r.date)[:10]): float(r.turn1) for r in m119.itertuples()}
print(f"MINUTE_SRC 119 rows={len(m119)} turn1=09:30 bar turnover (auction+first minute, inseparable)")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT = bs["amt"].astype(float)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} incl_delisted=panel_as_is")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} days={e0-s0}")
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)
elig = np.zeros_like(valid); elig[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig.sum(1); ew_r = np.where(cnt > 0, np.where(elig, R, 0).sum(1)/np.maximum(cnt, 1), 0.); ew_r[0] = 0
ew_term = float(np.prod(1+ew_r[s0:e0])); ew_eq = np.cumprod(1+ew_r[s0:e0])
print(f"BENCH main_EW terminal={ew_term:.4f} mdd={float((ew_eq/np.maximum.accumulate(ew_eq)-1).min()):.4f} (330/378: 1.3009)")
wk_key = {t: date(*map(int, days[t].split('-'))).isocalendar()[:2] for t in range(s0, e0)}
weeks = sorted(set(wk_key.values())); wk_idx = {k: i for i, k in enumerate(weeks)}
ew_wk = np.zeros(len(weeks))
for t in range(s0, e0): ew_wk[wk_idx[wk_key[t]]] += math.log1p(ew_r[t])

funnel = dict(days_scanned=0, lu_prev=0, not_lu_prev2=0, main_valid_nonst_price=0, rp60=0, band_96_97=0)
sig = {}
for t in range(2, T):
    if t < s0 or t >= e0: continue
    funnel["days_scanned"] += 1
    a = np.where(LU[t-1])[0]; funnel["lu_prev"] += len(a)
    a = a[~LU[t-2, a]]; funnel["not_lu_prev2"] += len(a)
    a = a[main[a] & valid[t-1, a] & ~ISST[t-1, a] & (Cf[t-1, a] >= 3)]; funnel["main_valid_nonst_price"] += len(a)
    a = a[np.isfinite(rp60[t-1, a]) & (rp60[t-1, a] <= 0.5)]; funnel["rp60"] += len(a)
    if len(a):
        op = O[t, a]/Cf[t-1, a]
        k = a[(op >= 0.96) & (op <= 0.97) & np.isfinite(O[t, a])]
        funnel["band_96_97"] += len(k)
        if len(k): sig[t] = k.astype(int)
print("FUNNEL " + " ".join(f"{k}={v}" for k, v in funnel.items()))
nsig = sum(len(v) for v in sig.values())
print(f"SIGNALS n={nsig} entry_days={len(sig)} indep_weeks={len({wk_key[t] for t in sig})} max_per_day={max(len(v) for v in sig.values())}")

# per-signal prep
PRE = {}
for en, idx in sig.items():
    x = np.full(len(idx), en+1, int)
    for _ in range(T):
        xc = np.minimum(x, T-1)
        bad = (x < T) & (~np.isfinite(C[xc, idx]) | (valid[xc, idx] & (R[xc, idx] <= -0.095)))
        if not bad.any(): break
        x = np.where(bad, x+1, x)
    ok = (x < T) & np.isfinite(C[np.minimum(x, T-1), idx]) & (x > en); xc = np.minimum(x, T-1)
    p = O[en, idx].copy()
    r = np.where(ok, C[xc, idx]/p-1, 0.)
    turn1 = np.array([MIN119.get((syms[i], days[en]), np.nan) for i in idx], float)
    PRE[en] = dict(idx=idx, x=x, r=r, ok=ok, p=p, amt=AMT[en, idx].astype(float),
                   amt_prev=AMT[en-1, idx].astype(float), turn1=turn1)
ev = [(en, j) for en in sorted(sig) for j in range(len(sig[en]))]
ev_amt = np.array([PRE[en]["amt"][j] for en, j in ev]); ev_t1 = np.array([PRE[en]["turn1"][j] for en, j in ev])
ev_r = np.array([PRE[en]["r"][j] for en, j in ev]); ev_p = np.array([PRE[en]["p"][j] for en, j in ev])
cov = np.isfinite(ev_t1)
print(f"POOL amt_entry n={len(ev_amt)} ok={int(np.isfinite(ev_amt).sum())} p10={np.percentile(ev_amt,10):.4g} med={np.median(ev_amt):.4g} p90={np.percentile(ev_amt,90):.4g}")
print(f"POOL turn1 covered={int(cov.sum())}/{len(ev_t1)}={cov.mean():.4f} p10={np.nanpercentile(ev_t1,10):.4g} med={np.nanmedian(ev_t1):.4g} p90={np.nanpercentile(ev_t1,90):.4g} ratio_med_amt_over_turn1={np.median(ev_amt)/np.nanmedian(ev_t1):.1f}")
print(f"EVENT all247 mean={ev_r.mean():.4f} med={np.median(ev_r):.4f} win={np.mean(ev_r>0):.3f} | turn1_cov214 mean={ev_r[cov].mean():.4f} | uncovered33 mean={ev_r[~cov].mean():.4f}")
f1 = np.where(ev_p > 0, (10000//(ev_p*100))*100*ev_p/10000, 0)
print(f"ANCHOR_F fixed1wan lot fraction: lot0={int((f1<=0).sum())}/247 med={np.median(f1):.4f} p10={np.percentile(f1,10):.4f} mean={f1.mean():.4f}")
for capital in CAPITALS:
    print(f"POOL_PASS fixed_ticket={capital} amt_entry " +
          " ".join(f"cap{int(c*100)}%={np.mean(capital<=c*ev_amt):.4f}" for c in CAPS) +
          " | turn1_cov214 " + " ".join(f"cap{int(c*100)}%={np.mean(capital<=c*ev_t1[cov]):.4f}" for c in CAPS) +
          " | turn1_all247_missing_fail " + " ".join(f"cap{int(c*100)}%={np.mean(capital<=c*np.nan_to_num(ev_t1)):.4f}" for c in CAPS))

def simulate_anchor():
    rng = np.random.default_rng(377002); n = NSIM; free = np.full(n, s0, int)
    logt = np.zeros((n, 3)); eq = np.ones((n, 3)); peak = np.ones((n, 3)); mdd = np.zeros((n, 3)); ntr = np.zeros(n, int)
    for en in sorted(sig):
        pr = PRE[en]; j = rng.integers(len(pr["idx"]), size=n)
        p = pr["p"][j]; sh = (10000//(p*100))*100; f = np.where(sh > 0, sh*p/10000., 0.)
        act = (en >= free) & pr["ok"][j]
        free = np.where(act, pr["x"][j]+1, free); rec = act & (f > 0)
        fac = np.where(rec[:, None], 1+f[:, None]*(pr["r"][j][:, None]-COSTS[None, :]), 1.)
        logt += np.log(fac); eq *= fac; peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq/peak-1); ntr += rec
    return np.exp(logt), mdd, ntr

at, am, an = simulate_anchor()
print(f"ANCHOR378 fixed1wan term_med 0.25%={np.median(at[:,0]):.4f} 0.5%={np.median(at[:,1]):.4f} "
      f"(p10={np.percentile(at[:,1],10):.4f} p90={np.percentile(at[:,1],90):.4f}) 1%={np.median(at[:,2]):.4f} "
      f"MDDmed05={np.median(am[:,1]):.4f} ntr_med={np.median(an):.0f} target_0.5%=3.6645")

def simulate(capital, denom=None, cap=None, mode="base", missing_uncapped=False,
             entry_days=None, want_wk=False, want_yr=False, record_part=False):
    ed = sorted(sig) if entry_days is None else entry_days
    rng = np.random.default_rng(377002); n = NSIM
    free = np.full(n, ed[0] if ed else s0, int)
    eq = np.ones((n, 3)); peak = np.ones((n, 3)); mdd = np.zeros((n, 3)); ntr = np.zeros(n, int)
    wk = np.zeros((n, len(weeks))) if want_wk else None
    yr = np.zeros((n, 6)) if want_yr else None
    att = capped = lot0 = miss_att = 0; expo_att_sum = 0.0; expo_fill = []
    part_amt = []; part_t1 = []
    for en in ed:
        pr = PRE[en]; j = rng.integers(len(pr["idx"]), size=n)
        p = pr["p"][j]; r = pr["r"][j]
        ticket = eq[:, 1]*capital
        attempt = (en >= free) & pr["ok"][j]
        if mode == "base":
            invest = ticket.copy()
        else:
            dv = pr[denom][j]; cap_amt = cap*dv
            miss = ~np.isfinite(cap_amt)
            if mode == "skip":
                fill_ok = np.where(miss, missing_uncapped, ticket <= cap_amt)
                invest = np.where(fill_ok, ticket, 0.)
            else:  # partial
                invest = np.where(miss, ticket if missing_uncapped else 0., np.minimum(ticket, cap_amt))
            capped += int((attempt & (invest < ticket)).sum())
            miss_att += int((attempt & miss).sum())
        shares = np.floor(invest/(p*100))*100
        invested = shares*p
        expo = np.where(ticket > 0, invested/np.maximum(ticket, 1e-12), 0.)
        lot0 += int((attempt & (invest > 0) & (shares <= 0)).sum())
        act = attempt & (expo > 0)
        att += int(attempt.sum()); expo_att_sum += float(expo[attempt].sum()) if attempt.any() else 0.
        if act.any():
            expo_fill.append(expo[act])
            if record_part:
                a = pr["amt"][j][act]; part_amt.append(ticket[act]/a)
                t1v = pr["turn1"][j][act]; ok1 = np.isfinite(t1v)
                if ok1.any(): part_t1.append(ticket[act][ok1]/t1v[ok1])
            fac = np.where(act[:, None], 1+expo[:, None]*(r[:, None]-COSTS[None, :]), 1.)
            eq = eq*fac; peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq/peak-1); ntr += act
            free = np.where(act, pr["x"][j]+1, free)
            if want_wk: wk[:, wk_idx[wk_key[en]]] += np.log(fac[:, 1])
            if want_yr: yr[:, yrs[en]-2021] += np.log(fac[:, 1])
    ef = np.concatenate(expo_fill) if expo_fill else np.array([np.nan])
    return dict(term=eq, mdd=mdd, ntr=ntr, wk=wk, yr=np.exp(yr) if want_yr else None,
                att_per_draw=att/n, capped_rate=(capped/att if att else 0.),
                miss_rate=(miss_att/att if att else 0.), lot0_per_draw=lot0/n,
                expo_att_mean=(expo_att_sum/att if att else 0.), expo_fill_med=float(np.median(ef)),
                part_amt=np.concatenate(part_amt) if part_amt else np.array([]),
                part_t1=np.concatenate(part_t1) if part_t1 else np.array([]))

def summ(tag, o, base=None):
    v = o["term"][:, 1]
    line = (f"ARM {tag} term05_med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} "
            f"term025_med={np.median(o['term'][:,0]):.4f} term1_med={np.median(o['term'][:,2]):.4f} "
            f"MDDmed05={np.median(o['mdd'][:,1]):.4f} ntr_med={np.median(o['ntr']):.0f} att/draw={o['att_per_draw']:.1f} "
            f"capped_rate={o['capped_rate']:.4f} miss_rate={o['miss_rate']:.4f} lot0/draw={o['lot0_per_draw']:.2f} "
            f"expo_att_mean={o['expo_att_mean']:.4f} expo_fill_med={o['expo_fill_med']:.4f}")
    if base is not None:
        ratio = v/base["term"][:, 1]
        line += f" ratio_vs_base_med={np.median(ratio):.4f} share_draws_above_base={np.mean(ratio>1):.3f}"
    print(line, flush=True)
    return line

print("TRIALS vectorized=61 (1 anchor + 4 base + 48 grid + 8 missing-uncapped sens) + 13 sequential replica; no search")
res = {}; bases = {}
for capital in CAPITALS:
    o = simulate(capital, want_wk=True, want_yr=True, record_part=True)
    bases[capital] = o; res[f"base_{capital//10000}wan"] = o
    summ(f"base_{capital//10000}wan", o)
    for nm, pp in (("amt_entry", o["part_amt"]), ("turn1_cov", o["part_t1"])):
        if len(pp):
            print(f"PARTICIPATION base_{capital//10000}wan {nm} n={len(pp)} med={np.median(pp):.5f} p90={np.percentile(pp,90):.5f} "
                  f"p99={np.percentile(pp,99):.5f} share>1%={np.mean(pp>0.01):.4f} share>2%={np.mean(pp>0.02):.4f} share>5%={np.mean(pp>0.05):.4f}")
for denom, dlab in (("amt", "amt"), ("turn1", "turn1")):
    for mode in ("skip", "partial"):
        for capital in CAPITALS:
            for cap in CAPS:
                tag = f"{dlab}_{mode}_{capital//10000}wan_{int(cap*100)}pct"
                o = simulate(capital, denom, cap, mode, want_wk=True, want_yr=True)
                res[tag] = o; summ(tag, o, bases[capital])
for mode in ("skip", "partial"):
    for capital in CAPITALS:
        tag = f"turn1_{mode}_{capital//10000}wan_1pct_missuncapped"
        o = simulate(capital, "turn1", 0.01, mode, missing_uncapped=True)
        res[tag] = o; summ(tag, o, bases[capital])

# grid compact (0.5% medians) for report transcription
for denom in ("amt", "turn1"):
    for mode in ("skip", "partial"):
        for capital in CAPITALS:
            cells = " ".join(f"cap{int(c*100)}%={np.median(res[f'{denom}_{mode}_{capital//10000}wan_{int(c*100)}pct']['term'][:,1]):.4f}"
                             f"(ntr{np.median(res[f'{denom}_{mode}_{capital//10000}wan_{int(c*100)}pct']['ntr']):.0f},"
                             f"caprate{res[f'{denom}_{mode}_{capital//10000}wan_{int(c*100)}pct']['capped_rate']:.3f})" for c in CAPS)
            print(f"GRID05 {denom} {mode} {capital//10000}wan base={np.median(bases[capital]['term'][:,1]):.4f} {cells}")

# weekly t (draw-mean weekly log, 0.5%) vs EW and vs same-capital base
for tag, o in res.items():
    if o["wk"] is None: continue
    w = o["wk"].mean(0)
    t1_, p1_ = stats.ttest_1samp(w-ew_wk, 0)
    line = f"WEEKLY {tag} vsEW t={t1_:.2f} p={p1_:.4f}"
    if not tag.startswith("base_"):
        capital = int(tag.split("_")[2].replace("wan", ""))*10000
        bw = bases[capital]["wk"].mean(0)
        t2_, p2_ = stats.ttest_1samp(w-bw, 0)
        line += f" vsbase t={t2_:.2f} p={p2_:.4f}"
    print(line)

# segments standalone + yearly continuous (selected + all grid segment medians)
segs = [("2021-23", [t for t in sorted(sig) if yrs[t] <= 2023]),
        ("2024-26", [t for t in sorted(sig) if yrs[t] >= 2024])]
for slab, ed in segs:
    for capital in CAPITALS:
        o = simulate(capital, entry_days=ed)
        print(f"SEGMENT {slab} base_{capital//10000}wan term05_med={np.median(o['term'][:,1]):.4f} ntr_med={np.median(o['ntr']):.0f}")
        for denom in ("amt", "turn1"):
            for mode in ("skip", "partial"):
                cells = " ".join(f"cap{int(c*100)}%={np.median(simulate(capital, denom, c, mode, entry_days=ed)['term'][:,1]):.4f}" for c in CAPS)
                print(f"SEGMENT {slab} {denom}_{mode}_{capital//10000}wan {cells}")
for tag in list(bases) and [f"base_{c//10000}wan" for c in CAPITALS] + \
        [f"{dn}_{md}_{c//10000}wan_{int(cp*100)}pct" for dn in ("amt", "turn1") for md in ("skip", "partial")
         for c in (100000, 1000000) for cp in CAPS]:
    o = res[tag]
    print(f"YEARLY {tag} " + " ".join(f"{y}={np.median(o['yr'][:,y-2021]):.4f}" for y in range(2021, 2027)))

# ---- sequential 30-seed replica of 330/344 (reconciliation) ----
def exit_day(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def run_seq(capital, cap_frac=None, mode="replace", amt_lag=0, seeds=range(30)):
    fin = []; ntrs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); rngr = np.random.default_rng(20000+sd)
        eq = np.ones(3); free = s0; ntr = 0
        for en in sorted(sig):
            if en < free: continue
            idx = [int(i) for i in sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            first = int(rng.choice(idx))
            ticket = float(eq[1]*capital)
            order = [first]
            if cap_frac is not None and mode == "replace":
                rest = [i for i in idx if i != first]
                if rest: order += [int(rest[q]) for q in rngr.permutation(len(rest))]
            filled = None
            for pos, i in enumerate(order):
                spend = ticket
                if cap_frac is not None:
                    a = AMT[en-amt_lag, i]
                    if not (np.isfinite(a) and a > 0): continue
                    if mode == "partial": spend = min(ticket, cap_frac*a)
                    elif ticket > cap_frac*a: continue
                sh = int(spend//(O[en, i]*100))*100
                if sh <= 0: continue
                x = exit_day(en, i)
                if x is None or x <= en: continue
                filled = (i, x, sh*O[en, i]/ticket); break
            if filled is None: continue
            i, x, f = filled
            eq = eq*(1+f*(float(C[x, i]/O[en, i]-1)-COSTS)); ntr += 1; free = x+1
        fin.append(eq); ntrs.append(ntr)
    fin = np.array(fin)
    return fin, np.array(ntrs)

print("RECON sequential 30-seed replica (330/344 engine) vs printed 330/344 medians:")
recon = [("base_100wan", dict(), 3.2831),
         ("entry_replace_100wan_1pct", dict(cap_frac=0.01, mode="replace"), 4.457),
         ("entry_replace_100wan_2pct", dict(cap_frac=0.02, mode="replace"), 6.2424),
         ("entry_replace_100wan_5pct", dict(cap_frac=0.05, mode="replace"), 3.6001),
         ("entry_skip_100wan_1pct", dict(cap_frac=0.01, mode="skip"), 3.8432),
         ("entry_skip_100wan_2pct", dict(cap_frac=0.02, mode="skip"), 3.7904),
         ("entry_skip_100wan_5pct", dict(cap_frac=0.05, mode="skip"), 3.298),
         ("entry_partial_100wan_1pct", dict(cap_frac=0.01, mode="partial"), 4.2031),
         ("entry_partial_100wan_2pct", dict(cap_frac=0.02, mode="partial"), 3.5111),
         ("entry_partial_100wan_5pct", dict(cap_frac=0.05, mode="partial"), 3.2343),
         ("tminus1_replace_100wan_1pct", dict(cap_frac=0.01, mode="replace", amt_lag=1), 2.3158),
         ("tminus1_replace_100wan_2pct", dict(cap_frac=0.02, mode="replace", amt_lag=1), 2.7974),
         ("tminus1_partial_100wan_1pct", dict(cap_frac=0.01, mode="partial", amt_lag=1), 3.2001)]
for tag, kw, printed in recon:
    fin, ntr = run_seq(1000000, **kw)
    print(f"RECON {tag} term05_med={np.median(fin[:,1]):.4f} printed330_344={printed} "
          f"diff={np.median(fin[:,1])-printed:+.4f} ntr_med={np.median(ntr):.0f}")
# bridge: 5000-draw pure skip/partial 100wan amt vs 30-seed same-mode (seed-count effect)
for mode in ("skip", "partial"):
    for cap in CAPS:
        o = res[f"amt_{mode}_100wan_{int(cap*100)}pct"]
        print(f"BRIDGE amt_{mode}_100wan_{int(cap*100)}pct draws5000_med={np.median(o['term'][:,1]):.4f} "
              f"ntr_med={np.median(o['ntr']):.0f} capped_rate={o['capped_rate']:.4f}")
print(f"BRIDGE base_100wan draws5000_med={np.median(bases[1000000]['term'][:,1]):.4f} vs 30seed 3.2831; "
      f"base_1wan draws5000_med={np.median(bases[10000]['term'][:,1]):.4f} ntr={np.median(bases[10000]['ntr']):.0f} "
      f"vs anchor378 3.6645 ntr150 vs 330 base_1wan 30seed 3.1073 ntr153")
print("NOTE both denominators ex-post at auction (entry amt & turn1 unknown 09:25); turn1 missing33 main=zero-fill, "
      "sens=uncapped; auction queue/own fill 未核实; lot rounding on adjusted price, raw-price lot 未核实; "
      "sell side uncapped; impact beyond cap 未核实; no true rolling OOS (W4 full-sample chosen). Paper only.")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("DONE 395")
