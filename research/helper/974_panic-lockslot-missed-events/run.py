#!/usr/bin/env python3
"""974 panic-leg lock-slot missed events, full history, descriptive only, trials=1.
Reuses 969/970 exactly: panel helper942 ext to 2026-12-11; panic event =
965 dn (main&traded&~ISST&R<=-0.095&~bad count>=50) == 964 nDN>=50 on every
day in window (asserted, 79 events); panic leg 964 (945 P1 frozen): next-day
CLOSE entry, 3 slots, hold10 close exit (LD delay), picks lowest
(r20 pct + vr pct) among main&valid&~ISST&Cf>=3 at trigger day, filtered
finite C / R<0.095 at entry, not already held. Engine order per day: exits
first, then entry attempt, so a slot freed that day can refill same close.
Missed (lock-slot) := free slots == 0 at the entry attempt (t+1);
taken := free>=1 (full=3, partial=1-2 reported separately).
Basket hypothetical (same composition as 965 basket-A: main&traded[t]&~ISST[t]
&Cf>=3&nhist>=120&traded[t+1]&finite O[t+1]&O[t+1]<Cf[t]*1.095, EW) but
aligned to panic-leg timing: entry t+1 CLOSE, exit t+11 CLOSE (entry+10
trading days, Cf ffill, no basket-level LD delay). 965 original open->t+5
gross also printed for alignment (969: 2026-10-29/30 missed, free=0).
Event-compound products ignore overlap/capital lock: descriptive only,
not an executable portfolio. Zero new params, zero search. Paper only."""
import os, hashlib, warnings, datetime as dt
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats
H = os.path.expanduser('~/workspace/helper942')
MAIN3 = ("600", "601", "603", "605", "000", "001", "002", "003")
COSTS = [0.0025, 0.005, 0.01]
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

d = np.load(f"{H}/cache_full5_v3_ext.npz")
O, C, V = (d[k].astype(float) for k in "OCV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
ISST = np.load(f"{H}/bs_aligned_v3_ext.npz")["isST"].astype(bool)
main = np.array([s[-6:][:3] in MAIN3 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
LD = valid & (R <= -0.095)
nDN = (LD & ~ISST & valid).sum(1)
dn965 = np.sum(main & traded & ~ISST & (R <= -0.095) & ~bad, axis=1)
nhist = np.cumsum(traded, 0)
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
csV = np.cumsum(np.where(valid, V, 0.), axis=0); cnA = np.cumsum(valid.astype(float), axis=0)
V5 = np.full_like(C, np.nan); V60 = np.full_like(C, np.nan)
V5[5:] = (csV[5:]-csV[:-5])/np.maximum(cnA[5:]-cnA[:-5], 1)
V60[60:] = (csV[60:]-csV[:-60])/np.maximum(cnA[60:]-cnA[:-60], 1)
vr = V5/V60
A, B = di["2021-01-04"], di["2026-12-11"]
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(main.sum())} window={days[A]}..{days[B]}")
for f in (f"{H}/cache_full5_v3_ext.npz", f"{H}/bs_aligned_v3_ext.npz"):
    print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
div = [(days[t], int(nDN[t]), int(dn965[t])) for t in range(A, B) if (nDN[t] >= 50) != (dn965[t] >= 50)]
print(f"TRIGDEF974 divergent_days={div} nDN_events={sum(nDN[t]>=50 for t in range(A,B))} dn965_events={sum(dn965[t]>=50 for t in range(A,B))}")
print("CONV974 event=dn965>=50(==nDN>=50 asserted); missed=free_slots==0 at entry t+1 after same-day exits; taken=free>=1(full3/partial1-2); "
      "basket=965 composition EW, hypo entry t+1 close exit t+11 close (entry+10, Cf ffill, no LD delay); basketA965=open t+1->close t+5 reference; "
      "event_compound=prod(1+gross-cost) over events ignoring overlap, descriptive not executable; cost main 0.5%")

# ---- 964 panic leg verbatim (969) + attempt log ----
def panic_picks(t):
    U = main & valid[t] & ~ISST[t] & (Cf[t] >= 3) & np.isfinite(r20[t]) & np.isfinite(vr[t])
    def qr(X):
        out = np.full(N, np.nan); idx = np.where(U & np.isfinite(X))[0]
        if len(idx): out[idx] = (np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
        return out
    score = np.where(U, qr(r20[t])+qr(vr[t]), np.inf)
    return [int(i) for i in np.argsort(score) if np.isfinite(score[i])]

def run_panic(cost):
    K = 3; cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(B-A+1); trades = []; attempts = []
    for t in range(A, B+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((valid[t, i] and R[t, i] > -0.095) or t == B):
                r = Cf[t, i]/Cf[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < B and t-1 >= 0 and nDN[t-1] >= 50:
            free = [j for j in range(K) if hold[j] < 0]
            pool = [i for i in panic_picks(t-1) if np.isfinite(C[t, i]) and R[t, i] < 0.095
                    and i not in {h for h in hold if h >= 0}]
            pick = pool[:len(free)]
            attempts.append(dict(trig=t-1, entry=t, free=len(free), picks=list(pick),
                                 held=[syms[h] for h in hold if h >= 0]))
            for j, i in zip(free, pick):
                hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Cf[t, hold[j]]/Cf[ent[j], hold[j]]
        eq[t-A] = v.sum()
    return eq, trades, attempts

leg_eq, leg_trades, attempts = {}, None, None
for cost in COSTS:
    eq, tr, at = run_panic(cost); leg_eq[cost] = eq
    if cost == 0.005: leg_trades, attempts = tr, at

# ---- events + basket hypothetical ----
att_by_trig = {a["trig"]: a for a in attempts}
events = []
for t in range(A, B):
    if dn965[t] < 50: continue
    en, x5, x11 = t+1, t+5, t+11
    a = att_by_trig.get(t)
    assert a is not None and a["entry"] == en, (days[t], a)
    rec = dict(t=t, date=days[t], dn=int(dn965[t]), nDN=int(nDN[t]), en=days[en],
               free=a["free"], npick=len(a["picks"]), held=a["held"],
               exit11=days[x11] if x11 <= B else None, nb=None, gross10=None, gross5=None)
    rec["missed"] = a["free"] == 0
    idx = np.where(main & traded[t] & ~ISST[t] & (Cf[t] >= 3) & (nhist[t] >= 120)
                   & traded[en] & np.isfinite(O[en]) & (O[en] < Cf[t]*1.095))[0]
    if len(idx) >= 50:
        rec["nb"] = int(len(idx))
        if x5 <= B: rec["gross5"] = float(np.nanmean(C[x5, idx]/O[en, idx]-1))
        if x11 <= B: rec["gross10"] = float(np.mean(Cf[x11, idx]/Cf[en, idx]-1))
    events.append(rec)
taken = [r for r in events if not r["missed"]]
missed = [r for r in events if r["missed"]]
full = [r for r in taken if r["free"] == 3]; partial = [r for r in taken if r["free"] < 3]

def iso_wk(ds): return dt.date.fromisoformat(ds).isocalendar()[:2]
print(f"EVENTS974 total={len(events)} taken={len(taken)} full3={len(full)} partial={len(partial)} missed_free0={len(missed)} "
      f"missed_share={len(missed)/len(events):.4f} indep_iso_weeks_total={len({iso_wk(r['date']) for r in events})} "
      f"taken_weeks={len({iso_wk(r['date']) for r in taken})} missed_weeks={len({iso_wk(r['date']) for r in missed})} "
      f"with_gross10={sum(r['gross10'] is not None for r in events)} taken_with={sum(r['gross10'] is not None for r in taken)} "
      f"missed_with={sum(r['gross10'] is not None for r in missed)} no_gross10={[r['date'] for r in events if r['gross10'] is None]} "
      f"picks_lt_free={[(r['date'],r['free'],r['npick']) for r in events if r['npick']<r['free']]} leg_trades={len(leg_trades)}")

def gvals(recs, key="gross10"): return np.array([r[key] for r in recs if r[key] is not None], float)
def stat_line(label, recs):
    g = gvals(recs); g5 = gvals(recs, "gross5")
    if len(g) == 0:
        print(f"STAT974 {label} n_events={len(recs)} n_ret=0"); return
    t_self = stats.ttest_1samp(g-0.005, 0).statistic if len(g) > 1 else float('nan')
    print(f"STAT974 {label} n_events={len(recs)} n_ret={len(g)} gross10_mean={g.mean():.4f} gross10_med={np.median(g):.4f} "
          f"gross10_p10={np.percentile(g,10):.4f} gross10_p90={np.percentile(g,90):.4f} gross10_min={g.min():.4f} gross10_max={g.max():.4f} "
          f"net05_mean={g.mean()-0.005:.4f} net05_med={np.median(g)-0.005:.4f} win_net05={(g>0.005).mean():.4f} t_net05_self={t_self:.3f} "
          f"gross5_n={len(g5)} gross5_mean={g5.mean():.4f} gross5_med={np.median(g5):.4f} dn_mean={np.mean([r['dn'] for r in recs]):.1f} nb_mean={np.mean([r['nb'] for r in recs if r['nb']]):.1f}")
def compound(recs, cost):
    g = gvals(recs)
    if len(g) == 0: return None, None
    curve = np.concatenate([[1.0], np.cumprod(1+g-cost)])
    return float(curve[-1]), float((curve/np.maximum.accumulate(curve)-1).min())
def diff_line(label, a, b):  # a=missed b=taken
    ga, gb = gvals(a), gvals(b)
    if len(ga) < 2 or len(gb) < 2:
        print(f"DIFF974 {label} missed_minus_taken NA n_missed_ret={len(ga)} n_taken_ret={len(gb)}"); return
    w = stats.ttest_ind(ga, gb, equal_var=False)
    print(f"DIFF974 {label} missed_minus_taken gross10_mean_diff={ga.mean()-gb.mean():.4f} med_diff={np.median(ga)-np.median(gb):.4f} "
          f"welch_t={w.statistic:.3f} welch_p={w.pvalue:.4f} n_missed_ret={len(ga)} n_taken_ret={len(gb)}")

for label, recs in [("all", events), ("taken", taken), ("taken_full3", full),
                    ("taken_partial", partial), ("missed", missed)]:
    stat_line(label, recs)
diff_line("all", missed, taken)
for label, recs in [("all", events), ("taken", taken), ("missed", missed)]:
    for cost in COSTS:
        term, mdd_c = compound(recs, cost); g = gvals(recs)
        print(f"COMPOUND974 {label} cost={cost:.3%} event_compound_term={term:.4f} step_mdd={mdd_c:.4f} n_ret={len(g)} "
              f"per_event_net_med={np.median(g)-cost:.4f} p10={np.percentile(g,10)-cost:.4f} p90={np.percentile(g,90)-cost:.4f}")

# yearly + segments
def slice_line(label, recs_all):
    tk = [r for r in recs_all if not r["missed"]]; ms = [r for r in recs_all if r["missed"]]
    fu = [r for r in tk if r["free"] == 3]; pa = [r for r in tk if r["free"] < 3]
    def fmt(recs):
        g = gvals(recs)
        if len(g) == 0: return "n_ret=0 gross10_mean=NA med=NA net05_mean=NA win=NA compound05=NA"
        term, _ = compound(recs, 0.005)
        return (f"n_ret={len(g)} gross10_mean={g.mean():.4f} med={np.median(g):.4f} net05_mean={g.mean()-0.005:.4f} "
                f"win_net05={(g>0.005).mean():.4f} compound05={term:.4f}")
    ga, gb = gvals(ms), gvals(tk)
    diff = f"{ga.mean()-gb.mean():.4f}" if len(ga) and len(gb) else "NA"
    print(f"SLICE974 {label} total={len(recs_all)} taken={len(tk)} full3={len(fu)} partial={len(pa)} missed={len(ms)} "
          f"missed_share={(len(ms)/len(recs_all) if recs_all else float('nan')):.4f} taken[{fmt(tk)}] missed[{fmt(ms)}] mean_diff_missed_minus_taken={diff}")
    return tk, ms
for y in range(2021, 2027):
    slice_line(f"yr{y}", [r for r in events if r["date"][:4] == str(y)])
for label, yrs in [("seg2021-23", (2021, 2023)), ("seg2024-26", (2024, 2026))]:
    recs = [r for r in events if yrs[0] <= int(r["date"][:4]) <= yrs[1]]
    tk, ms = slice_line(label, recs)
    stat_line(label+"_taken", tk); stat_line(label+"_missed", ms); diff_line(label, ms, tk)

# per-event lines
for r in events:
    g10 = f"{r['gross10']:.4f}" if r["gross10"] is not None else "NA"
    n05 = f"{r['gross10']-0.005:.4f}" if r["gross10"] is not None else "NA"
    g5 = f"{r['gross5']:.4f}" if r["gross5"] is not None else "NA"
    print(f"EV974 {r['date']} dn={r['dn']} nDN={r['nDN']} entry={r['en']} free={r['free']} npick={r['npick']} "
          f"class={'missed' if r['missed'] else ('full3' if r['free']==3 else 'partial')} nb={r['nb']} "
          f"exit11={r['exit11']} gross10={g10} net05_10={n05} gross5_965={g5} held_before={r['held']}")

# 969 alignment: Oct 29/30
for ds in ("2026-10-22", "2026-10-29", "2026-10-30"):
    r = [x for x in events if x["date"] == ds][0]
    print(f"ALIGN974 {ds} free={r['free']} class={'missed' if r['missed'] else 'taken'} gross5_965={r['gross5']:.4f} "
          f"gross10={r['gross10']:.4f} net05_10={r['gross10']-0.005:.4f} held_before={r['held']}")

# ---- P2 leg reconciliation + EW bench (969 verbatim) ----
m_ = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew = np.concatenate([[1.0], np.cumprod(1+mret[A+1:B+1])])
dates = days[A:B+1]; ret_dates = dates[1:]; ret_yrs = np.array([int(x[:4]) for x in ret_dates])
def mdd(eq): return float((eq/np.maximum.accumulate(eq)-1).min())
def weekly_wfri(eq):
    s = pd.Series(np.log(np.maximum(eq, 1e-12)), index=pd.to_datetime(dates))
    return s.resample('W-FRI').last().diff().dropna()
def tstat(v): v = np.asarray(v, float); return float(v.mean()/(v.std(ddof=1)/np.sqrt(len(v))))
ew_w = weekly_wfri(ew)
print(f"EW974 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks_wfri={len(ew_w)}")
for cost in COSTS:
    eq = leg_eq[cost]; rets = eq[1:]/eq[:-1]-1
    seg = [float(np.prod(1+rets[ret_yrs <= 2023])), float(np.prod(1+rets[ret_yrs >= 2024]))]
    yrs = [float(np.prod(1+rets[ret_yrs == y])) for y in range(2021, 2027)]
    lw = weekly_wfri(eq); df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
    print(f"LEG974 panic cost={cost:.3%} term={eq[-1]:.4f} mdd={mdd(eq):.4f} ntrades={len(leg_trades)} "
          f"seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} " + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), yrs)) +
          f" weekly_t_self_wfri={tstat(lw.values):.2f} vsEW_t_wfri={tstat((df.iloc[:,0]-df.iloc[:,1]).values):.2f} nweeks={len(lw)}")
eq05 = leg_eq[0.005]; r05 = eq05[1:]/eq05[:-1]-1
roll = {f"{y}-{y+1}": float(np.prod(1+r05[(ret_yrs >= y) & (ret_yrs <= y+1)])) for y in range(2021, 2025)}
print("ROLL974 panic24m " + " ".join(f"{k}={v:.4f}" for k, v in roll.items()) + " pseudo_oos_true_oos_unverified")

def approx(x, y): assert abs(x-y) < 6e-5, (x, y)
assert div == [] and len(events) == 79 and len(attempts) == 79
assert len(leg_trades) == 120
approx(leg_eq[0.0025][-1], 2.4369); approx(leg_eq[0.005][-1], 2.2082); approx(leg_eq[0.01][-1], 1.8118)
approx(mdd(eq05), -0.3672); approx(ew[-1], 1.3572)
oct_missed = [r["date"] for r in missed if r["date"][:7] == "2026-10"]
assert oct_missed == ["2026-10-29", "2026-10-30"], oct_missed
r29 = [r for r in events if r["date"] == "2026-10-29"][0]
r30 = [r for r in events if r["date"] == "2026-10-30"][0]
approx(r29["gross5"], 0.0449); approx(r30["gross5"], 0.0388)
assert r29["free"] == 0 and r30["free"] == 0
assert sum(r["npick"] for r in events) == 123  # 120 closed trades + 3 open at B (2026-12-04 batch, exd beyond panel)
print(f"ASSERT974 all passed: events79 attempts79 trigdef_divergent0 leg_trades120 term2.4369/2.2082/1.8118 mdd05=-0.3672 EW=1.3572 "
      f"oct2026_missed={oct_missed} gross5_1029=0.0449 gross5_1030=0.0388 free0/0 (969 aligned) taken={len(taken)} missed={len(missed)}")
print("TRIALS974 trials=1 descriptive lock-slot classification only, 0 new parameters, 0 search, slot/hold unchanged; "
      "legs/basket inherited 964/965 (945/942), panel 942 ext; hist ~15000 param sets selection bias not removed")
print("NOTE974 basket hypo close->close+10 differs from 965 open->t+5 (both printed); event-compound ignores overlap/capital lock, not executable; "
      "events clustered in time, per-event t/Welch t descriptive only, not independent-sample inference; "
      "2026-12-09..11 isST placeholder False/amount NaN unverified; delisted final-crash completeness unverified; "
      "dividend adjustment unverified; slippage beyond fixed cost unverified; basket ~2865 EW real impact unverified; "
      "panic-leg picks are paper backtest names, not holdings. Paper only, no orders.")
print("DONE974")
