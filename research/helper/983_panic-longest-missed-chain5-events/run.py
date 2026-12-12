#!/usr/bin/env python3
"""983 panic longest missed chain (len5, 2024-01-29..02-02) per-event composition,
descriptive only, trials=1. Reuses helper979 (and 974) engine exactly
(79 events = taken42 + missed37, 20 chains, max len5 asserted below):
panel helper942 ext to 2026-12-11; panic event =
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
not an executable portfolio. Zero new params, zero search. Paper only.
983 chain := maximal run of consecutive MISSED events in event sequence
(no taken event between), regardless of calendar/trading-day gap; chain
year := year of first event. Contrast clustering := missed events linked
when successive missed-event trading-day gap <=5 (and <=10) regardless of
taken events between. Basket net05 = gross10-0.005. No rule is proposed.
983 focus: the unique len-5 chain, per event date/dn/nb/basket gross+net05
and lock-slot occupancy (held symbols, their entry/scheduled-exit, age and
remaining trading days at each attempt), contrasted with 2024 taken events
and full-period missed/taken. Occupancy detail is bookkeeping only; the
engine, picks and exits are unchanged from 979/974."""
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
print(f"TRIGDEF983 divergent_days={div} nDN_events={sum(nDN[t]>=50 for t in range(A,B))} dn965_events={sum(dn965[t]>=50 for t in range(A,B))}")
print("CONV983 event=dn965>=50(==nDN>=50 asserted); missed=free_slots==0 at entry t+1 after same-day exits; taken=free>=1(full3/partial1-2); "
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
                                 held=[syms[h] for h in hold if h >= 0],
                                 held_detail=[dict(slot=j, sym=syms[hold[j]], ent=ent[j], exd=exd[j])
                                              for j in range(K) if hold[j] >= 0]))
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
               free=a["free"], npick=len(a["picks"]), held=a["held"], held_detail=a["held_detail"],
               picks=[syms[i] for i in a["picks"]],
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
print(f"EVENTS983 total={len(events)} taken={len(taken)} full3={len(full)} partial={len(partial)} missed_free0={len(missed)} "
      f"missed_share={len(missed)/len(events):.4f} indep_iso_weeks_total={len({iso_wk(r['date']) for r in events})} "
      f"taken_weeks={len({iso_wk(r['date']) for r in taken})} missed_weeks={len({iso_wk(r['date']) for r in missed})} "
      f"with_gross10={sum(r['gross10'] is not None for r in events)} taken_with={sum(r['gross10'] is not None for r in taken)} "
      f"missed_with={sum(r['gross10'] is not None for r in missed)} no_gross10={[r['date'] for r in events if r['gross10'] is None]} "
      f"picks_lt_free={[(r['date'],r['free'],r['npick']) for r in events if r['npick']<r['free']]} leg_trades={len(leg_trades)}")

def gvals(recs, key="gross10"): return np.array([r[key] for r in recs if r[key] is not None], float)
def stat_line(label, recs):
    g = gvals(recs); g5 = gvals(recs, "gross5")
    if len(g) == 0:
        print(f"STAT983 {label} n_events={len(recs)} n_ret=0"); return
    t_self = stats.ttest_1samp(g-0.005, 0).statistic if len(g) > 1 else float('nan')
    print(f"STAT983 {label} n_events={len(recs)} n_ret={len(g)} gross10_mean={g.mean():.4f} gross10_med={np.median(g):.4f} "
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
        print(f"DIFF983 {label} missed_minus_taken NA n_missed_ret={len(ga)} n_taken_ret={len(gb)}"); return
    w = stats.ttest_ind(ga, gb, equal_var=False)
    print(f"DIFF983 {label} missed_minus_taken gross10_mean_diff={ga.mean()-gb.mean():.4f} med_diff={np.median(ga)-np.median(gb):.4f} "
          f"welch_t={w.statistic:.3f} welch_p={w.pvalue:.4f} n_missed_ret={len(ga)} n_taken_ret={len(gb)}")

for label, recs in [("all", events), ("taken", taken), ("taken_full3", full),
                    ("taken_partial", partial), ("missed", missed)]:
    stat_line(label, recs)
diff_line("all", missed, taken)
for label, recs in [("all", events), ("taken", taken), ("missed", missed)]:
    for cost in COSTS:
        term, mdd_c = compound(recs, cost); g = gvals(recs)
        print(f"COMPOUND983 {label} cost={cost:.3%} event_compound_term={term:.4f} step_mdd={mdd_c:.4f} n_ret={len(g)} "
              f"per_event_net_med={np.median(g)-cost:.4f} p10={np.percentile(g,10)-cost:.4f} p90={np.percentile(g,90)-cost:.4f}")

# ---- 983 missed-chain structure (event-sequence runs) + gap contrast ----
chains, cur = [], []
for r in events:
    if r["missed"]: cur.append(r)
    elif cur: chains.append(cur); cur = []
if cur: chains.append(cur)
from collections import Counter
lendist = Counter(len(c) for c in chains)
def net05(recs): return np.array([r["gross10"]-0.005 for r in recs if r["gross10"] is not None], float)
def fmt_net(recs):
    v = net05(recs)
    if len(v) == 0: return "n_ret=0 net05_mean=NA net05_med=NA win=NA"
    return f"n_ret={len(v)} net05_mean={v.mean():.4f} net05_med={np.median(v):.4f} win={(v>0).mean():.4f} min={v.min():.4f} max={v.max():.4f}"
print(f"CHAINDEF983 chain=maximal consecutive missed in event sequence (no taken between, gap ignored); "
      f"contrast=missed linked if successive missed trading-day gap<=5/<=10 regardless of taken between; net05=gross10-0.005")
print(f"CHAINS983 n_chains={len(chains)} missed={sum(len(c) for c in chains)} lendist={dict(sorted(lendist.items()))} "
      f"chains_len1={lendist[1]} chains_len_ge2={sum(v for k,v in lendist.items() if k>=2)} chains_len_ge3={sum(v for k,v in lendist.items() if k>=3)} "
      f"events_in_len1={lendist[1]} events_in_len_ge2={sum(k*v for k,v in lendist.items() if k>=2)} events_in_len_ge3={sum(k*v for k,v in lendist.items() if k>=3)} "
      f"max_len={max(len(c) for c in chains)} mean_len={np.mean([len(c) for c in chains]):.4f} med_len={np.median([len(c) for c in chains]):.1f}")
for i, ch in enumerate(chains, 1):
    gaps = [ch[j+1]["t"]-ch[j]["t"] for j in range(len(ch)-1)]
    span = ch[-1]["t"]-ch[0]["t"]
    print(f"CHAIN983 #{i} len={len(ch)} {ch[0]['date']}..{ch[-1]['date']} span_td={span} intra_gaps_td={gaps} "
          f"dates={[r['date'] for r in ch]} {fmt_net(ch)} dn={[r['dn'] for r in ch]}")
for y in range(2021, 2027):
    chs = [c for c in chains if int(c[0]["date"][:4]) == y]
    ev_y = [r for r in events if int(r["date"][:4]) == y]
    print(f"CHAINYEAR983 yr{y} events={len(ev_y)} taken={sum(not r['missed'] for r in ev_y)} missed={sum(r['missed'] for r in ev_y)} "
          f"n_chains={len(chs)} lens={[len(c) for c in chs]} max_len={(max(len(c) for c in chs) if chs else 0)} "
          f"missed_in_chains={sum(len(c) for c in chs)} {fmt_net([r for c in chs for r in c])}")
for lab, yrs in [("seg2021-23",(2021,2023)),("seg2024-26",(2024,2026))]:
    chs = [c for c in chains if yrs[0] <= int(c[0]["date"][:4]) <= yrs[1]]
    print(f"CHAINSEG983 {lab} n_chains={len(chs)} lens={sorted([len(c) for c in chs],reverse=True)} max_len={max(len(c) for c in chs)} "
          f"missed={sum(len(c) for c in chs)} {fmt_net([r for c in chs for r in c])}")
# basket net05 by chain length: event-weighted and chain-weighted (chain mean first)
for L in sorted(lendist):
    chs = [c for c in chains if len(c) == L]
    recs = [r for c in chs for r in c]
    cmeans = np.array([net05(c).mean() for c in chs if len(net05(c))], float)
    cm = f"chainmean_n={len(cmeans)} chainmean_mean={cmeans.mean():.4f} chainmean_med={np.median(cmeans):.4f}" if len(cmeans) else "chainmean_n=0 chainmean_mean=NA chainmean_med=NA"
    print(f"CHAINLENRET983 len={L} n_chains={len(chs)} n_events={len(recs)} event_weighted[{fmt_net(recs)}] {cm}")
for lab, pred in [("len1", lambda L: L==1), ("len2", lambda L: L==2), ("len_ge3", lambda L: L>=3), ("len_ge2", lambda L: L>=2)]:
    chs = [c for c in chains if pred(len(c))]; recs = [r for c in chs for r in c]
    cmeans = np.array([net05(c).mean() for c in chs if len(net05(c))], float)
    print(f"CHAINLENGRP983 {lab} n_chains={len(chs)} n_events={len(recs)} event_weighted[{fmt_net(recs)}] "
          f"chainmean_n={len(cmeans)} chainmean_mean={cmeans.mean():.4f} chainmean_med={np.median(cmeans):.4f}")
# position within chain
for pos in range(1, max(len(c) for c in chains)+1):
    recs = [c[pos-1] for c in chains if len(c) >= pos]
    print(f"CHAINPOS983 pos={pos} n_events={len(recs)} {fmt_net(recs)} dates={[r['date'] for r in recs]}")
# chain length vs chain-mean net05 correlation (descriptive, tiny n)
cl = np.array([len(c) for c in chains if len(net05(c))], float)
cmv = np.array([net05(c).mean() for c in chains if len(net05(c))], float)
print(f"CHAINCORR983 n_chains_with_ret={len(cl)} pearson_len_vs_chainmean_net05={np.corrcoef(cl,cmv)[0,1]:.4f} "
      f"spearman={stats.spearmanr(cl,cmv).statistic:.4f} spearman_p={stats.spearmanr(cl,cmv).pvalue:.4f} descriptive_only")
# taken contrast + taken runs (symmetry)
truns, cur = [], []
for r in events:
    if not r["missed"]: cur.append(r)
    elif cur: truns.append(cur); cur = []
if cur: truns.append(cur)
print(f"TAKEN983 taken={len(taken)} {fmt_net(taken)} missed={len(missed)} {fmt_net(missed)} "
      f"net05_mean_diff_missed_minus_taken={net05(missed).mean()-net05(taken).mean():.4f} "
      f"taken_runs={len(truns)} taken_run_lendist={dict(sorted(Counter(len(c) for c in truns).items()))} taken_run_max={max(len(c) for c in truns)}")
# trading-day gap contrast: successive missed gaps, within vs between chains
mgaps = [(missed[i+1]["t"]-missed[i]["t"], missed[i]["date"], missed[i+1]["date"]) for i in range(len(missed)-1)]
within = [ch[j+1]["t"]-ch[j]["t"] for ch in chains for j in range(len(ch)-1)]
between = []
for i in range(len(chains)-1): between.append(chains[i+1][0]["t"]-chains[i][-1]["t"])
def gapstat(lab, g):
    g = np.array(g, float)
    buckets = {"1":int((g==1).sum()),"2":int((g==2).sum()),"3":int((g==3).sum()),"4-5":int(((g>=4)&(g<=5)).sum()),
               "6-10":int(((g>=6)&(g<=10)).sum()),"11-20":int(((g>=11)&(g<=20)).sum()),">20":int((g>20).sum())}
    print(f"GAP983 {lab} n={len(g)} mean_td={g.mean():.2f} med_td={np.median(g):.1f} min_td={int(g.min())} max_td={int(g.max())} "
          f"p25={np.percentile(g,25):.1f} p75={np.percentile(g,75):.1f} buckets={buckets} sorted={sorted(int(x) for x in g)}")
gapstat("missed_to_next_missed_all", [g for g,_,_ in mgaps])
gapstat("within_chain", within)
gapstat("between_chains", between)
# all-event gaps for scale
gapstat("all_events_successive", [events[i+1]["t"]-events[i]["t"] for i in range(len(events)-1)])
print(f"GAPLIST983 missed_successive={[(a,b,g) for g,a,b in mgaps]}")
for thr in (5, 10):
    clusters, cur = [], [missed[0]]
    for i in range(1, len(missed)):
        if missed[i]["t"]-missed[i-1]["t"] <= thr: cur.append(missed[i])
        else: clusters.append(cur); cur = [missed[i]]
    clusters.append(cur)
    print(f"GAPCLUSTER983 thr_td<={thr} n_clusters={len(clusters)} lendist={dict(sorted(Counter(len(c) for c in clusters).items()))} "
          f"max_len={max(len(c) for c in clusters)} events_in_ge2={sum(len(c) for c in clusters if len(c)>=2)} "
          f"clusters={[(c[0]['date'],c[-1]['date'],len(c)) for c in clusters]}")
# chain-mean compound (descriptive, equal chain weight) at 3 costs, missed vs taken events already in COMPOUND983
for cost in COSTS:
    cms = np.array([np.mean([r["gross10"] for r in c if r["gross10"] is not None])-cost for c in chains if any(r["gross10"] is not None for r in c)], float)
    curve = np.concatenate([[1.0], np.cumprod(1+cms)])
    print(f"CHAINCOMPOUND983 cost={cost:.3%} n_chains_with_ret={len(cms)} chainmean_compound_term={curve[-1]:.4f} "
          f"step_mdd={float((curve/np.maximum.accumulate(curve)-1).min()):.4f} chainmean_med={np.median(cms):.4f} "
          f"p10={np.percentile(cms,10):.4f} p90={np.percentile(cms,90):.4f} descriptive_not_executable")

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
    print(f"SLICE983 {label} total={len(recs_all)} taken={len(tk)} full3={len(fu)} partial={len(pa)} missed={len(ms)} "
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
    print(f"EV983 {r['date']} dn={r['dn']} nDN={r['nDN']} entry={r['en']} free={r['free']} npick={r['npick']} "
          f"class={'missed' if r['missed'] else ('full3' if r['free']==3 else 'partial')} nb={r['nb']} "
          f"exit11={r['exit11']} gross10={g10} net05_10={n05} gross5_965={g5} held_before={r['held']}")

# ---- 983 focus: unique longest chain len5 2024-01-29..02-02, per-event + occupancy ----
longest = max(chains, key=len)
chain5 = [c for c in chains if len(c) == 5]
assert len(chain5) == 1 and longest is chain5[0]
c5 = chain5[0]
assert [r["date"] for r in c5] == ["2024-01-29", "2024-01-30", "2024-01-31", "2024-02-01", "2024-02-02"], [r["date"] for r in c5]
assert all(r["missed"] and r["free"] == 0 for r in c5)
# neighbouring taken events in event sequence (batch that locks, batch that refills)
i0 = events.index(c5[0]); i1 = events.index(c5[-1])
prev_ev, next_ev = events[i0-1], events[i1+1]
print(f"CHAIN5_983 unique_longest len=5 {c5[0]['date']}..{c5[-1]['date']} span_td={c5[-1]['t']-c5[0]['t']} "
      f"intra_gaps_td={[c5[j+1]['t']-c5[j]['t'] for j in range(4)]} prev_event={prev_ev['date']} prev_class={'missed' if prev_ev['missed'] else 'taken'} "
      f"prev_free={prev_ev['free']} prev_picks={prev_ev['picks']} next_event={next_ev['date']} next_class={'missed' if next_ev['missed'] else 'taken'} "
      f"next_free={next_ev['free']} next_picks={next_ev['picks']}")
for pos, r in enumerate(c5, 1):
    hd = ";".join(f"slot{d['slot']}:{d['sym']} ent={days[d['ent']]} sched_exd={days[d['exd']]} "
                  f"age_td={(r['t']+1)-d['ent']} remain_td={d['exd']-(r['t']+1)}" for d in r["held_detail"])
    print(f"C5EV983 pos={pos} date={r['date']} dn={r['dn']} nDN={r['nDN']} entry_attempt={r['en']} free={r['free']} "
          f"nb={r['nb']} exit11={r['exit11']} gross10={r['gross10']:.4f} net05={r['gross10']-0.005:.4f} "
          f"net025={r['gross10']-0.0025:.4f} net10={r['gross10']-0.01:.4f} gross5_965={r['gross5']:.4f} held=[{hd}]")
# occupancy composition: is it one unchanged batch across all five attempts?
held_sets = [tuple(r["held"]) for r in c5]
ent_sets = [tuple(d["ent"] for d in r["held_detail"]) for r in c5]
exd_sets = [tuple(d["exd"] for d in r["held_detail"]) for r in c5]
print(f"OCC983 held_sets_identical={len(set(held_sets))==1} held={list(held_sets[0])} "
      f"ent_dates={[days[x] for x in ent_sets[0]]} sched_exd_dates={[days[x] for x in exd_sets[0]]} "
      f"origin_trigger={prev_ev['date']} origin_entry={prev_ev['en']} origin_picks={prev_ev['picks']} "
      f"origin_dn={prev_ev['dn']} origin_nb={prev_ev['nb']} origin_gross10={prev_ev['gross10']:.4f} origin_net05={prev_ev['gross10']-0.005:.4f}")
# actual exits of the locking batch (leg trades at 0.5% cost run; gross r before cost)
lock_syms = set(held_sets[0])
for ent_t, exit_t, idx, r_gross, _ec in leg_trades:
    if syms[idx] in lock_syms and days[ent_t] == prev_ev["en"]:
        print(f"LOCKTRADE983 sym={syms[idx]} entry={days[ent_t]} actual_exit={days[exit_t]} hold_td={exit_t-ent_t} "
              f"gross={r_gross:.4f} net05={r_gross-0.005:.4f} ld_delay_td={exit_t-(ent_t+10)}")
for ent_t, exit_t, idx, r_gross, _ec in leg_trades:
    if days[ent_t] == next_ev["en"] and syms[idx] in set(next_ev["picks"]):
        print(f"REFILLTRADE983 sym={syms[idx]} entry={days[ent_t]} actual_exit={days[exit_t]} hold_td={exit_t-ent_t} "
              f"gross={r_gross:.4f} net05={r_gross-0.005:.4f} ld_delay_td={exit_t-(ent_t+10)}")
print(f"NEXT983 date={next_ev['date']} dn={next_ev['dn']} entry={next_ev['en']} free={next_ev['free']} nb={next_ev['nb']} "
      f"gross10={next_ev['gross10']:.4f} net05={next_ev['gross10']-0.005:.4f} gross5_965={next_ev['gross5']:.4f} picks={next_ev['picks']}")
# contrasts: chain5 vs 2024 taken / 2024 missed / 2024 missed ex-chain5 / full missed / full taken
ev24 = [r for r in events if r["date"][:4] == "2024"]
tk24 = [r for r in ev24 if not r["missed"]]; ms24 = [r for r in ev24 if r["missed"]]
ms24_ex5 = [r for r in ms24 if r not in c5]
for label, recs in [("chain5", c5), ("yr2024_taken", tk24), ("yr2024_missed", ms24),
                    ("yr2024_missed_ex_chain5", ms24_ex5), ("full_missed", missed), ("full_taken", taken),
                    ("full_missed_ex_chain5", [r for r in missed if r not in c5])]:
    stat_line("983_"+label, recs)
    for cost in COSTS:
        term, mdd_c = compound(recs, cost); g = gvals(recs)
        print(f"COMPOUND983 {label} cost={cost:.3%} event_compound_term={term:.4f} step_mdd={mdd_c:.4f} n_ret={len(g)} "
              f"per_event_net_med={np.median(g)-cost:.4f} p10={np.percentile(g,10)-cost:.4f} p90={np.percentile(g,90)-cost:.4f}")
    print(f"DN_NB983 {label} dn_list={[r['dn'] for r in recs]} dn_mean={np.mean([r['dn'] for r in recs]):.1f} "
          f"dn_med={np.median([r['dn'] for r in recs]):.1f} dn_min={min(r['dn'] for r in recs)} dn_max={max(r['dn'] for r in recs)} "
          f"nb_list={[r['nb'] for r in recs]} nb_mean={np.mean([r['nb'] for r in recs if r['nb']]):.1f}")
diff_line("983_chain5_vs_yr2024taken_as_missed_minus_taken", c5, tk24)
diff_line("983_yr2024", ms24, tk24)
# share / concentration arithmetic (descriptive)
g5v = gvals(c5)
print(f"SHARE983 chain5_events=5 of missed37 share={5/37:.4f} of yr2024_missed9 share={5/9:.4f} of yr2024_events19 share={5/19:.4f} "
      f"chain5_net05_sum={(g5v-0.005).sum():.4f} yr2024_missed_net05_sum={(gvals(ms24)-0.005).sum():.4f} "
      f"chain5_share_yr2024_missed_net05_sum={(g5v-0.005).sum()/(gvals(ms24)-0.005).sum():.4f} "
      f"full_missed_net05_sum={(gvals(missed)-0.005).sum():.4f} chain5_share_full_missed_net05_sum={(g5v-0.005).sum()/(gvals(missed)-0.005).sum():.4f} "
      f"max_event_share_chain5_net05_sum={(g5v.max()-0.005)/(g5v-0.005).sum():.4f} win_net05={(g5v>0.005).mean():.4f}")
# 2024 taken per-event lines (contrast table source)
for r in ev24:
    print(f"EV24_983 {r['date']} dn={r['dn']} entry={r['en']} free={r['free']} "
          f"class={'missed' if r['missed'] else ('full3' if r['free']==3 else 'partial')} nb={r['nb']} "
          f"gross10={r['gross10']:.4f} net05={r['gross10']-0.005:.4f} gross5_965={r['gross5']:.4f} "
          f"in_chain5={r in c5} held_before={r['held']} picks={r['picks']}")

# 969 alignment: Oct 29/30
for ds in ("2026-10-22", "2026-10-29", "2026-10-30"):
    r = [x for x in events if x["date"] == ds][0]
    print(f"ALIGN983 {ds} free={r['free']} class={'missed' if r['missed'] else 'taken'} gross5_965={r['gross5']:.4f} "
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
print(f"EW983 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks_wfri={len(ew_w)}")
for cost in COSTS:
    eq = leg_eq[cost]; rets = eq[1:]/eq[:-1]-1
    seg = [float(np.prod(1+rets[ret_yrs <= 2023])), float(np.prod(1+rets[ret_yrs >= 2024]))]
    yrs = [float(np.prod(1+rets[ret_yrs == y])) for y in range(2021, 2027)]
    lw = weekly_wfri(eq); df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
    print(f"LEG983 panic cost={cost:.3%} term={eq[-1]:.4f} mdd={mdd(eq):.4f} ntrades={len(leg_trades)} "
          f"seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} " + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), yrs)) +
          f" weekly_t_self_wfri={tstat(lw.values):.2f} vsEW_t_wfri={tstat((df.iloc[:,0]-df.iloc[:,1]).values):.2f} nweeks={len(lw)}")
eq05 = leg_eq[0.005]; r05 = eq05[1:]/eq05[:-1]-1
roll = {f"{y}-{y+1}": float(np.prod(1+r05[(ret_yrs >= y) & (ret_yrs <= y+1)])) for y in range(2021, 2025)}
print("ROLL983 panic24m " + " ".join(f"{k}={v:.4f}" for k, v in roll.items()) + " pseudo_oos_true_oos_unverified")

def approx(x, y): assert abs(x-y) < 6e-5, (x, y)
assert div == [] and len(events) == 79 and len(attempts) == 79
assert len(taken) == 42 and len(missed) == 37, (len(taken), len(missed))
assert len(chains) == 20 and sum(len(c) for c in chains) == 37
assert dict(sorted(lendist.items())) == {1: 10, 2: 6, 3: 2, 4: 1, 5: 1}, lendist
assert [len(c) for c in chains] == [2,1,3,1,1,2,1,5,2,1,1,2,1,2,1,1,3,1,2,4]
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
assert len(chain5) == 1 and [r["date"] for r in c5] == ["2024-01-29", "2024-01-30", "2024-01-31", "2024-02-01", "2024-02-02"]
assert [r["dn"] for r in c5] == [64, 74, 144, 53, 56] and len(set(held_sets)) == 1
assert prev_ev["date"] == "2024-01-22" and not prev_ev["missed"] and next_ev["date"] == "2024-02-05" and not next_ev["missed"]
approx(float(np.mean([r["gross10"]-0.005 for r in c5])), 0.0647)
print(f"ASSERT983 all passed: events79 attempts79 trigdef_divergent0 leg_trades120 term2.4369/2.2082/1.8118 mdd05=-0.3672 EW=1.3572 "
      f"oct2026_missed={oct_missed} gross5_1029=0.0449 gross5_1030=0.0388 free0/0 (969 aligned) taken={len(taken)} missed={len(missed)} "
      f"unique_longest_chain5={[r['date'] for r in c5]} dn={[r['dn'] for r in c5]} held_identical={len(set(held_sets))==1}")
print("TRIALS983 trials=1 descriptive longest-chain5 per-event composition only, 0 new parameters, 0 search, no rule proposed, slot/hold unchanged; "
      "legs/basket inherited 964/965 (945/942), panel 942 ext; hist ~15000 param sets selection bias not removed")
print("NOTE983 basket hypo close->close+10 differs from 965 open->t+5 (both printed); event-compound ignores overlap/capital lock, not executable; "
      "events clustered in time, per-event t/Welch t descriptive only, not independent-sample inference; "
      "2026-12-09..11 isST placeholder False/amount NaN unverified; delisted final-crash completeness unverified; "
      "dividend adjustment unverified; slippage beyond fixed cost unverified; basket ~2865 EW real impact unverified; "
      "panic-leg picks are paper backtest names, not holdings. Paper only, no orders.")
print("DONE983")
