#!/usr/bin/env python3
"""969 three-leg panic-leg Jun/Oct-2026 overlap vs 965 panic basket-A clustered
months: execution-layer overlap composition, descriptive only, trials=1.
964 panic leg (945 P1 frozen): LD>=50 trigger (nDN = valid&~ISST&R<=-0.095
count), next-day CLOSE entry, 3 slots, hold10 close exit (LD delay), picks =
lowest (r20 pct + vr pct) score among main&valid&~ISST&Cf>=3 at trigger day,
filtered finite C / R<0.095 at entry, not already held; deterministic.
965 basket-A (942): dn = main&traded&~ISST&R<=-0.095&~bad count>=50, basket
~2865 EW main&traded&~ISST&Cf>=3&nhist>=120, entry t+1 OPEN, exit t+5 close
(5 trading days incl entry), sequential non-overlap executed subset.
This item only aligns the two: 964 overlapping trades in 2026-06 (6) and
2026-10 (6) vs 965 events/executed (Jun 1/1, Oct 3/2 by event month), plus
adjacent-month source events that create legacy positions. Zero new params,
zero search. Panel helper942 ext npz to 2026-12-11 (12-09..11 isST placeholder
False, amount/turnover NaN, unverified). Paper only, no orders, offline."""
import os, hashlib, warnings, datetime as dt
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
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
nDN = (LD & ~ISST & valid).sum(1)                      # 964 trigger count
dn965 = np.sum(main & traded & ~ISST & (R <= -0.095) & ~bad, axis=1)  # 965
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
print("CONV969 leg964=LD>=50(nDN valid&~ISST&R<=-0.095) next-close entry 3slots hold10 picks=lowest(r20pct+vrpct) single names; "
      "basket965=dn>=50(main&traded&~ISST&R<=-0.095&~bad) EW~2865 next-open entry t+5 close exit sequential-nonoverlap exec; "
      "overlap trade=entry<=month_end&exit>=month_start (964); basket counted by event month (965), adjacent-month source events listed separately; cost main 0.5%")

# ---- 964 panic leg, verbatim logic + trigger attempt log ----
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

# ---- 965 basket-A events, verbatim logic + basket membership ----
events = []
for t in range(A, B):
    if dn965[t] < 50: continue
    en, x = t+1, t+5
    rec = dict(t=t, date=days[t], dn=int(dn965[t]), en=days[en], exit=days[x] if x <= B else None,
               nb=None, gross=None, idx=None)
    if x <= B:
        idx = np.where(main & traded[t] & ~ISST[t] & (Cf[t] >= 3) & (nhist[t] >= 120)
                       & traded[en] & np.isfinite(O[en]) & (O[en] < Cf[t]*1.095))[0]
        if len(idx) >= 50:
            rec["nb"] = int(len(idx)); rec["gross"] = float(np.nanmean(C[x, idx]/O[en, idx]-1)); rec["idx"] = idx
    events.append(rec)
free, exec_dates = A, []
for rec in events:
    en, x = rec["t"]+1, rec["t"]+5
    if en < free or x > B or rec["gross"] is None: continue
    exec_dates.append(rec["date"]); free = x+1
for rec in events: rec["exec"] = rec["date"] in exec_dates
ev_by_date = {r["date"]: r for r in events}

# ---- P2 curves: panic leg (daily MTM) + basket exec (step at exit) + EW bench ----
m_ = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew = np.concatenate([[1.0], np.cumprod(1+mret[A+1:B+1])])
dates = days[A:B+1]; ret_dates = dates[1:]; ret_yrs = np.array([int(x[:4]) for x in ret_dates])
def mdd(eq): return float((eq/np.maximum.accumulate(eq)-1).min())
def weekly_wfri(eq):
    s = pd.Series(np.log(np.maximum(eq, 1e-12)), index=pd.to_datetime(dates))
    return s.resample('W-FRI').last().diff().dropna()
def weekly_iso(eq):
    lr = np.diff(np.log(np.maximum(eq, 1e-12))); out = {}
    for i, ds in enumerate(dates[1:]):
        k = dt.date.fromisoformat(ds).isocalendar()[:2]; out[k] = out.get(k, 0)+lr[i]
    return out
def tstat(v): v = np.asarray(v, float); return float(v.mean()/(v.std(ddof=1)/np.sqrt(len(v))))
ew_w = weekly_wfri(ew); ew_iso = weekly_iso(ew)
print(f"EW969 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks_wfri={len(ew_w)}")
leg_eq, leg_trades, attempts = {}, None, None
for cost in COSTS:
    eq, tr, at = run_panic(cost); leg_eq[cost] = eq
    if cost == 0.005: leg_trades, attempts = tr, at
    rets = eq[1:]/eq[:-1]-1
    seg = [float(np.prod(1+rets[ret_yrs <= 2023])), float(np.prod(1+rets[ret_yrs >= 2024]))]
    yrs = [float(np.prod(1+rets[ret_yrs == y])) for y in range(2021, 2027)]
    lw = weekly_wfri(eq); df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
    print(f"LEG969 panic cost={cost:.3%} term={eq[-1]:.4f} mdd={mdd(eq):.4f} ntrades={len(tr)} "
          f"seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} " + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), yrs)) +
          f" weekly_t_self_wfri={tstat(lw.values):.2f} vsEW_t_wfri={tstat((df.iloc[:,0]-df.iloc[:,1]).values):.2f} nweeks={len(lw)}")
ex = [r for r in events if r["exec"]]
basket_curve05 = None
for cost in COSTS:
    eqv, curve, ui = 1.0, np.ones(B-A+1), 0
    exits = [(r["t"]+5, r["gross"]) for r in ex]
    for t in range(A, B+1):
        while ui < len(exits) and exits[ui][0] == t: eqv *= 1+exits[ui][1]-cost; ui += 1
        curve[t-A] = eqv
    if cost == 0.005: basket_curve05 = curve
    print(f"BASKET969 exec cost={cost:.3%} term={curve[-1]:.4f} mdd_step={mdd(curve):.4f} n={len(ex)}")
dd = np.array(dates)
seg1 = basket_curve05[[i for i, x in enumerate(dd) if x <= "2023-12-31"][-1]]
yr = {}
for y in range(2021, 2027):
    idx = np.where([x[:4] == str(y) for x in dd])[0]
    yr[y] = round(float(basket_curve05[idx[-1]]/(basket_curve05[max(idx[0]-1, 0)] if y > 2021 else 1.0)), 4)
bk_iso = weekly_iso(basket_curve05); keys = sorted(set(bk_iso) & set(ew_iso))
print(f"BASKET969 seg05 2021-23={seg1:.4f} 2024-26_ratio={basket_curve05[-1]/seg1:.4f} yearly05={yr} "
      f"weekly_iso_n={len(keys)} t_self={tstat([bk_iso[k] for k in keys]):.3f} t_vsEW={tstat([bk_iso[k]-ew_iso[k] for k in keys]):.3f}")
print(f"EVENTS969 total={len(events)} with_ret={sum(r['gross'] is not None for r in events)} exec={len(ex)} "
      f"ev2026={sum(r['date'][:4]=='2026' for r in events)} exec2026={sum(r['exec'] and r['date'][:4]=='2026' for r in events)} "
      f"indep_iso_weeks={len({dt.date.fromisoformat(r['date']).isocalendar()[:2] for r in events})}")
# rolling 24m pseudo-OOS, panic leg median=itself (964 convention, descriptive)
eq05 = leg_eq[0.005]; r05 = eq05[1:]/eq05[:-1]-1
roll = {f"{y}-{y+1}": float(np.prod(1+r05[(ret_yrs >= y) & (ret_yrs <= y+1)])) for y in range(2021, 2025)}
print("ROLL969 panic24m " + " ".join(f"{k}={v:.4f}" for k, v in roll.items()) + " pseudo_oos_true_oos_unverified")

# ---- alignment Jun/Oct ----
def month_bounds(mo):
    idx = [t for t, x in enumerate(ret_dates) if x[:7] == mo]
    return A+idx[0]+1, A+idx[-1]+1, idx  # m_start, m_end, ret idx
summary = {}
for mo in ("2026-06", "2026-10"):
    ms, me, idx = month_bounds(mo); prior = ms-1
    ov = [tr for tr in leg_trades if tr[0] <= me and tr[1] >= ms]
    entered = [tr for tr in leg_trades if ms <= tr[0] <= me]
    exited = [tr for tr in leg_trades if ms <= tr[1] <= me]
    leg_eq0 = float(eq05[idx[0]]); leg_eq1 = float(eq05[idx[-1]+1]); factor = leg_eq1/leg_eq0
    rows = []
    for tr in sorted(ov):
        en, x, i, r, capb = tr
        base = capb*Cf[prior, i]/Cf[en, i] if en < ms else capb
        endv = capb*(1+r-0.005) if x <= me else capb*Cf[me, i]/Cf[en, i]
        trig = days[en-1]; ev = ev_by_date.get(trig)
        in_basket = bool(ev is not None and ev["idx"] is not None and i in set(ev["idx"].tolist()))
        rows.append(dict(tr=tr, trig=trig, pnl=endv-base, legc=(endv-base)/leg_eq0, in_basket=in_basket))
    tot = sum(r["pnl"] for r in rows)
    assert abs(tot-(leg_eq1-leg_eq0)) < 1e-9, (mo, tot, leg_eq1-leg_eq0)
    pos = [r for r in rows if r["legc"] > 0]; neg = [r for r in rows if r["legc"] < 0]
    worst = min(rows, key=lambda r: r["legc"])
    print(f"LEGMONTH969 {mo} {days[ms]}..{days[me]} ndays={len(idx)} factor={factor:.4f} overlap={len(ov)} entered={len(entered)} exited={len(exited)} "
          f"pos={len(pos)} neg={len(neg)} sum_pos_legc={sum(r['legc'] for r in pos):.4f} sum_neg_legc={sum(r['legc'] for r in neg):.4f} "
          f"worst_sym={syms[worst['tr'][2]]} worst_legc={worst['legc']:.4f} worst_combo_approx={worst['legc']/3:.4f}")
    for r in rows:
        en, x, i, gr, capb = r["tr"]
        print(f"TRADE969 {mo} trig={r['trig']} nDN964={int(nDN[en-1])} dn965={int(dn965[en-1])} entry_close={days[en]} exit={days[x]} sym={syms[i]} "
              f"full_gross={gr:.4f} month_leg_contrib={r['legc']:.4f} month_combo_approx={r['legc']/3:.4f} "
              f"legacy_entry={int(en<ms)} trig_prior_month={int(r['trig'][:7]!=mo)} in_source_basket={int(r['in_basket'])}")
    # basket events: counted in month (965) + overlapping window + source events of leg trades
    src_trigs = sorted({r["trig"] for r in rows})
    inmonth = [e for e in events if e["date"][:7] == mo]
    relevant_dates = sorted(set(src_trigs) | {e["date"] for e in inmonth} |
                            {e["date"] for e in events if e["t"]+1 <= me and e["t"]+5 >= ms})
    for dstr in relevant_dates:
        e = ev_by_date[dstr]
        leg_from = [r for r in rows if r["trig"] == dstr]
        all_leg_from = [tr for tr in leg_trades if days[tr[0]-1] == dstr]
        att = [a for a in attempts if days[a["trig"]] == dstr]
        print(f"BASKETEV969 {mo} event={dstr} dn={e['dn']} nb={e['nb']} entry_open={e['en']} exit={e['exit']} gross={e['gross']:.4f} net05={e['gross']-0.005:.4f} "
              f"exec965={int(e['exec'])} counted_month={dstr[:7]} window_overlap={int(e['t']+1<=me and e['t']+5>=ms)} "
              f"leg_trades_from_event_overlap={len(leg_from)} leg_trades_from_event_all={len(all_leg_from)} "
              f"leg_mean_full_gross={np.mean([r['tr'][3] for r in leg_from]):.4f}" if leg_from else
              f"BASKETEV969 {mo} event={dstr} dn={e['dn']} nb={e['nb']} entry_open={e['en']} exit={e['exit']} gross={e['gross']:.4f} net05={e['gross']-0.005:.4f} "
              f"exec965={int(e['exec'])} counted_month={dstr[:7]} window_overlap={int(e['t']+1<=me and e['t']+5>=ms)} "
              f"leg_trades_from_event_overlap=0 leg_trades_from_event_all={len(all_leg_from)} leg_mean_full_gross=NA")
        if att:
            a = att[0]
            print(f"ATTEMPT969 {mo} trig={dstr} entry={days[a['entry']]} free_slots={a['free']} picks={[syms[i] for i in a['picks']]} held_before={a['held']}")
    # exit-date gap for common source events
    for dstr in src_trigs:
        e = ev_by_date[dstr]; leg_exits = sorted({days[tr[1]] for tr in leg_trades if days[tr[0]-1] == dstr})
        print(f"GAP969 {mo} event={dstr} basket_entry_open={e['en']} basket_exit={e['exit']} leg_entry_close={days[e['t']+1]} leg_exits={leg_exits} "
              f"leg_exit_minus_basket_exit_trading_days={[di[x]-(e['t']+5) for x in leg_exits]}")
        # descriptive return-gap decomposition, same source event, EW of the 3 leg names
        names = [tr[2] for tr in leg_trades if days[tr[0]-1] == dstr]
        en, bx = e['t']+1, e['t']+5
        leg_open_basketwin = float(np.mean(C[bx, names]/O[en, names]-1))
        leg_close_basketwin = float(np.mean(C[bx, names]/Cf[en, names]-1))
        leg_full = float(np.mean([tr[3] for tr in leg_trades if days[tr[0]-1] == dstr]))
        print(f"DECOMP969 {mo} event={dstr} basket_gross_open_t5={e['gross']:.4f} leg3names_ew_open_t5={leg_open_basketwin:.4f} "
              f"leg3names_ew_close_t5={leg_close_basketwin:.4f} leg3names_ew_close_fullhold={leg_full:.4f} "
              f"name_concentration_gap={leg_open_basketwin-e['gross']:.4f} entry_close_vs_open_gap={leg_close_basketwin-leg_open_basketwin:.4f} "
              f"hold_extension_gap={leg_full-leg_close_basketwin:.4f}")
    inmonth_dates = {e["date"] for e in inmonth}
    exec_inmonth = [e for e in inmonth if e["exec"]]
    taken = [dstr for dstr in inmonth_dates if any(days[tr[0]-1] == dstr for tr in leg_trades)]
    missed = sorted(inmonth_dates - set(taken))
    summary[mo] = dict(rows=rows, src=src_trigs, inmonth=inmonth, exec_inmonth=exec_inmonth,
                       taken=taken, missed=missed, factor=factor)
    print(f"ALIGN969 {mo} leg_overlap_trades={len(rows)} distinct_source_events={len(src_trigs)} source_events={src_trigs} "
          f"trades_per_source={[sum(1 for r in rows if r['trig']==s) for s in src_trigs]} "
          f"same_source_as_965event_trades={sum(1 for r in rows if r['trig'] in ev_by_date)}/{len(rows)} "
          f"legacy_entry_trades={sum(1 for r in rows if r['tr'][0]<ms)}/{len(rows)} legacy_entry_share={np.mean([r['tr'][0]<ms for r in rows]):.4f} "
          f"trig_prior_month_trades={sum(1 for r in rows if r['trig'][:7]!=mo)}/{len(rows)} trig_prior_month_share={np.mean([r['trig'][:7]!=mo for r in rows]):.4f} "
          f"in_source_basket_trades={sum(r['in_basket'] for r in rows)}/{len(rows)} "
          f"events965_inmonth={len(inmonth)} exec965_inmonth={len(exec_inmonth)} inmonth_events_taken_by_leg={len(taken)} missed_by_leg={missed} "
          f"source_intersect_inmonth={sorted(set(src_trigs)&inmonth_dates)} jaccard_source_vs_inmonth={len(set(src_trigs)&inmonth_dates)/len(set(src_trigs)|inmonth_dates):.4f} "
          f"month_leg_contrib_sum={sum(r['legc'] for r in rows):.4f}")
# trigger-definition divergence in May-Oct 2026
may_oct = [t for t in range(T) if "2026-05-01" <= days[t] <= "2026-10-31"]
div = [(days[t], int(nDN[t]), int(dn965[t])) for t in may_oct
       if (nDN[t] >= 50) != (dn965[t] >= 50)]
print(f"TRIGDEF969 may_oct2026_divergent_days={div} nDN_ge50_days={[(days[t], int(nDN[t]), int(dn965[t])) for t in may_oct if nDN[t]>=50]}")
tot_rows = summary["2026-06"]["rows"] + summary["2026-10"]["rows"]
print(f"ALIGN969 total leg_overlap_trades={len(tot_rows)} distinct_source_events={len(set(summary['2026-06']['src']+summary['2026-10']['src']))} "
      f"same_source_share={np.mean([r['trig'] in ev_by_date for r in tot_rows]):.4f} "
      f"legacy_entry_share={np.mean([r['tr'][0]<di['2026-06-01'] if r['trig']<'2026-07' else r['tr'][0]<di['2026-10-08'] for r in tot_rows]):.4f} "
      f"trig_prior_month_share={np.mean([r['trig'][:7] not in ('2026-06',) if r['trig']<'2026-07' else r['trig'][:7]!='2026-10' for r in tot_rows]):.4f}")

# ---- asserts vs 964/965 known counts/numbers ----
def approx(x, y): assert abs(x-y) < 6e-5, (x, y)
assert len(events) == 79 and len(ex) == 48
assert sum(r['date'][:4] == '2026' for r in events) == 27
assert sum(r['exec'] and r['date'][:4] == '2026' for r in events) == 17
assert len(summary["2026-06"]["inmonth"]) == 1 and len(summary["2026-06"]["exec_inmonth"]) == 1
assert len(summary["2026-10"]["inmonth"]) == 3 and len(summary["2026-10"]["exec_inmonth"]) == 2
assert len(leg_trades) == 120
approx(leg_eq[0.0025][-1], 2.4369); approx(leg_eq[0.005][-1], 2.2082); approx(leg_eq[0.01][-1], 1.8118)
approx(mdd(eq05), -0.3672); approx(summary["2026-06"]["factor"], 0.9009); approx(summary["2026-10"]["factor"], 0.8229)
approx(basket_curve05[-1], 1.4791); approx(ew[-1], 1.3572)
assert len(summary["2026-06"]["rows"]) == 6 and len(summary["2026-10"]["rows"]) == 6
print("ASSERT969 all passed: 965 events79/exec48/2026 27/17, Jun1/1 Oct3/2; 964 panic trades120, term2.4369/2.2082/1.8118, mdd05=-0.3672, Jun factor0.9009 Oct0.8229, overlap6+6; basket exec term05=1.4791; EW=1.3572; per-trade month pnl identity asserted")
print("TRIALS969 trials=1 descriptive alignment only, 0 new parameters, 0 search; legs/basket inherited 964/965 (945/942), panel 942 ext; hist ~15000 param sets selection bias not removed")
print("NOTE969 combo contrib approx=leg_contrib/3 (964 exact sleeve scale (1+median rebal cost)/3, diff<0.0001, labelled approx); "
      "2026-12-09..11 isST placeholder False/amount NaN unverified (does not affect Jun/Oct); delisted final-crash completeness unverified; "
      "dividend adjustment unverified; slippage beyond fixed cost unverified; basket ~2865 EW real impact unverified; "
      "panic-leg picks are paper backtest names, not holdings. Paper only, no orders.")
print("DONE969")
