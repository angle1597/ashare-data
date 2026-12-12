#!/usr/bin/env python3
"""993 panic closed entry batches worst5 composition, descriptive only,
trials=1. Reuses helper988/983 engine exactly (79 events = taken42 +
missed37; panel helper942 ext to 2026-12-11; panic dn965>=50 == nDN>=50
asserted; leg 964/945 P1 frozen: next-day CLOSE entry, 3 slots, hold10
close exit with LD delay, picks lowest (r20 pct + vr pct) among
main&valid&~ISST&Cf>=3 at trigger, filtered finite C / R<0.095 at entry,
not already held; exits before entry attempt each day).
993 focus: the 41 closed entry batches of 988 (grouped by entry day,
39 full3 + 2 partial, open batch excluded) ranked by equal-slot batch
net05 mean ascending; worst5 per-batch trigger/entry/exit dates, picks,
per-trade net05, origin basket, and alignment to 979 missed chains
(maximal consecutive missed in event sequence; a missed event aligns to
a batch if its held_detail contains >=1 trade of that batch -- shared
locking when slots are split, not sole attribution). Basket = 965
composition EW hypo t+1 close -> t+11 close, net05=gross10-0.005.
Diffs descriptive only, overlapping windows, not executable. Zero new
params, zero search, no rule proposed. Paper only, no orders."""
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
T, N = C.shape; di = {x: i for i, x in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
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
print(f"TRIGDEF993 divergent_days={div} nDN_events={sum(nDN[t]>=50 for t in range(A,B))} dn965_events={sum(dn965[t]>=50 for t in range(A,B))}")
print("CONV993 event=dn965>=50(==nDN>=50 asserted); batch=closed entry batch grouped by entry day (988 BATCHRANK口径, 41 batches=39 full3+2 partial, open batch excluded); batch_net05=mean(per-trade gross-0.005) equal-slot; worst5=rank ascending 1..5; missed chain=979 maximal consecutive missed in event sequence; alignment=missed event whose held_detail contains >=1 trade of this batch (shared locking noted, not sole attribution unless all 3 slots); basket=965 EW hypo t+1 close->t+11 close net05=gross10-0.005; diffs descriptive only, overlapping windows, not executable; cost main 0.5%")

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
                trades.append(dict(slot=j, ent=ent[j], exit=t, idx=i, gross=float(r), entcap=float(entcap[j])))
                hold[j] = -1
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

att_by_trig = {a["trig"]: a for a in attempts}
events = []
for t in range(A, B):
    if dn965[t] < 50: continue
    en, x5, x11 = t+1, t+5, t+11
    a = att_by_trig.get(t)
    assert a is not None and a["entry"] == en, (days[t], a)
    rec = dict(t=t, date=days[t], dn=int(dn965[t]), en=days[en], free=a["free"],
               held=a["held"], held_detail=a["held_detail"], picks=[syms[i] for i in a["picks"]],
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
print(f"EVENTS993 total={len(events)} taken={len(taken)} missed_free0={len(missed)} leg_trades_closed={len(leg_trades)} "
      f"picks_total={sum(len(r['picks']) for r in events)}")

# ---- 993: closed entry batches, worst5, missed-chain alignment ----
from collections import defaultdict, Counter
# chains (979 def): maximal consecutive missed in event sequence
chains=[]; cur=[]
for r in events:
    if r["missed"]: cur.append(r)
    elif cur: chains.append(cur); cur=[]
if cur: chains.append(cur)
chain_of={}
for ci,ch in enumerate(chains,1):
    for pos,r in enumerate(ch,1):
        chain_of[r["date"]]=(ci,len(ch),pos)
print(f"CHAINS993 n_chains={len(chains)} missed={len(missed)} lendist={dict(sorted(Counter(len(c) for c in chains).items()))} max_len={max(len(c) for c in chains)}")

# batches grouped by entry day among closed trades (988 BATCHRANK口径)
by_ent=defaultdict(list)
for x in leg_trades: by_ent[x["ent"]].append(x)
ev_by_en={r["en"]:r for r in taken}
batches=[]
for ent,tr in by_ent.items():
    tr=sorted(tr,key=lambda x:x["slot"])
    ev=ev_by_en[days[ent]]
    g=np.array([x["gross"] for x in tr],float)
    batches.append(dict(ent=ent,entry=days[ent],trig=ev["date"],dn=ev["dn"],free=ev["free"],
        n=len(tr),trades=tr,picks=[syms[x["idx"]] for x in tr],gross=g,
        gross_mean=float(g.mean()),net05_mean=float(g.mean()-0.005),
        exits=[days[x["exit"]] for x in tr],origin=ev))
batches_sorted=sorted(batches,key=lambda b:b["net05_mean"])
for rk,b in enumerate(batches_sorted,1): b["rank"]=rk
# open/unclosed taken batches
closed_ents={b["entry"] for b in batches}
open_taken=[r for r in taken if r["en"] not in closed_ents]
print(f"BATCHES993 closed_batches={len(batches)} full3={sum(b['n']==3 for b in batches)} partial={sum(b['n']<3 for b in batches)} "
      f"partial_detail={[(b['entry'],b['n'],b['free']) for b in batches if b['n']<3]} taken_events={len(taken)} "
      f"open_taken={[(r['date'],r['en'],r['free'],r['picks']) for r in open_taken]} closed_trades={len(leg_trades)} picks_total={sum(len(r['picks']) for r in events)}")
bm=np.array([b["net05_mean"] for b in batches_sorted],float)
print(f"BATCHDIST993 n=41 net05_mean_of_batch_means={bm.mean():.4f} med={np.median(bm):.4f} p10={np.percentile(bm,10):.4f} p90={np.percentile(bm,90):.4f} "
      f"min={bm.min():.4f} max={bm.max():.4f} neg_batches={int((bm<0).sum())} pos_batches={int((bm>=0).sum())} "
      f"worst5_net05={ [round(float(v),4) for v in bm[:5]] } best3_net05={ [round(float(v),4) for v in bm[-3:]] }")
for b in batches_sorted:
    print(f"RANK993 rank={b['rank']} trig={b['trig']} entry={b['entry']} exits={b['exits']} dn={b['dn']} free={b['free']} n={b['n']} "
          f"picks={b['picks']} gross_mean={b['gross_mean']:.4f} net05_mean={b['net05_mean']:.4f} net05_med={np.median(b['gross'])-0.005:.4f} "
          f"net05_min={b['gross'].min()-0.005:.4f} net05_max={b['gross'].max()-0.005:.4f} win_net05={(b['gross']>0.005).mean():.4f} "
          f"origin_basket_net05={(b['origin']['gross10']-0.005) if b['origin']['gross10'] is not None else float('nan'):.4f}")

worst5=batches_sorted[:5]; rest=batches_sorted[5:]
def batch_align(b):
    """missed events whose held_detail contains >=1 trade of this batch"""
    out=[]
    pickset=set(b["picks"])
    for r in missed:
        mine=[h for h in r["held_detail"] if h["ent"]==b["ent"] and h["sym"] in pickset]
        if mine:
            others=[h for h in r["held_detail"] if not (h["ent"]==b["ent"] and h["sym"] in pickset)]
            out.append((r,mine,others))
    return out

for b in worst5:
    al=batch_align(b)
    mg=np.array([r["gross10"] for r,_,_ in al if r["gross10"] is not None],float)
    ch_ids=sorted({chain_of[r["date"]][0] for r,_,_ in al})
    print(f"WORST993 rank={b['rank']} trig={b['trig']} dn={b['dn']} entry={b['entry']} exits={b['exits']} free={b['free']} n={b['n']} picks={b['picks']} "
          f"per_trade_net05={[round(float(v-0.005),4) for v in b['gross']]} gross_mean={b['gross_mean']:.4f} net05_mean={b['net05_mean']:.4f} "
          f"net05_med={np.median(b['gross'])-0.005:.4f} net05_min={b['gross'].min()-0.005:.4f} net05_max={b['gross'].max()-0.005:.4f} "
          f"range={b['gross'].max()-b['gross'].min():.4f} win_net05={(b['gross']>0.005).mean():.4f} "
          f"origin_nb={b['origin']['nb']} origin_basket_net05={(b['origin']['gross10']-0.005) if b['origin']['gross10'] is not None else float('nan'):.4f} "
          f"batch_minus_origin_net05={(b['net05_mean']-(b['origin']['gross10']-0.005)) if b['origin']['gross10'] is not None else float('nan'):.4f} "
          f"aligned_missed_n={len(al)} aligned_chains={ch_ids} "
          f"aligned_basket_net05_mean={(mg.mean()-0.005) if len(mg) else float('nan'):.4f} aligned_basket_nret={len(mg)}")
    for x in b["trades"]:
        i=x["idx"]
        print(f"WORSTTRADE993 rank={b['rank']} slot={x['slot']} sym={syms[i]} entry={days[x['ent']]} entry_close={Cf[x['ent'],i]:.4f} "
              f"sched_exit={days[x['ent']+10]} actual_exit={days[x['exit']]} exit_close={Cf[x['exit'],i]:.4f} hold_td={x['exit']-x['ent']} "
              f"ld_delay_td={x['exit']-(x['ent']+10)} gross={x['gross']:.4f} net025={x['gross']-0.0025:.4f} net05={x['gross']-0.005:.4f} net10={x['gross']-0.01:.4f} entcap_slot={x['entcap']:.4f}")
    for r,mine,others in al:
        ci,clen,pos=chain_of[r["date"]]
        print(f"ALIGN993 rank={b['rank']} missed_date={r['date']} dn={r['dn']} entry_attempt={r['en']} chain=#{ci} chain_len={clen} chain_pos={pos} "
              f"chain_dates={[x['date'] for x in chains[ci-1]]} basket_nb={r['nb']} basket_net05={(r['gross10']-0.005) if r['gross10'] is not None else float('nan'):.4f} "
              f"my_slots={[(h['slot'],h['sym']) for h in mine]} other_locking={[(h['slot'],h['sym'],days[h['ent']]) for h in others]} sole_lock={len(others)==0} "
              f"batch_age_td={(r['t']+1)-b['ent']}")
    if not al:
        print(f"ALIGN993 rank={b['rank']} aligned_missed_n=0 no_missed_event_locked_by_this_batch")

# worst5 aggregate vs rest / all, costs
for cost in COSTS:
    w=np.array([b["gross_mean"]-cost for b in worst5]); rr=np.array([b["gross_mean"]-cost for b in rest])
    wt=np.concatenate([b["gross"]-cost for b in worst5])
    print(f"WORSTAGG993 cost={cost:.3%} worst5_batch_net_mean={w.mean():.4f} med={np.median(w):.4f} min={w.min():.4f} max={w.max():.4f} "
          f"sum_batch_net={w.sum():.4f} worst5_trades_n={len(wt)} trade_net_mean={wt.mean():.4f} trade_net_med={np.median(wt):.4f} win={(wt>0).mean():.4f} "
          f"rest36_batch_net_mean={rr.mean():.4f} med={np.median(rr):.4f} min={rr.min():.4f} max={rr.max():.4f} neg_rest={int((rr<0).sum())}")
w5y=Counter(b["entry"][:4] for b in worst5); ally=Counter(b["entry"][:4] for b in batches)
print(f"WORSTYEAR993 worst5_by_entry_year={dict(sorted(w5y.items()))} all41_by_entry_year={dict(sorted(ally.items()))} "
      f"worst5_trig_dates={[b['trig'] for b in worst5]} worst5_entry_dates={[b['entry'] for b in worst5]}")
# aligned missed union across worst5 (dedup by date; a missed event may align to >1 worst batch if slots split)
union={}
for b in worst5:
    for r,_,_ in batch_align(b): union.setdefault(r["date"],[]).append(b["rank"])
umg=np.array([r["gross10"] for r in missed if r["date"] in union and r["gross10"] is not None],float)
print(f"ALIGNUNION993 worst5_aligned_missed_unique={len(union)} of_missed37={len(union)/37:.4f} dates={sorted(union)} rank_map={ {k:union[k] for k in sorted(union)} } "
      f"chains_touched={sorted({chain_of[d][0] for d in union})} basket_nret={len(umg)} basket_net05_mean={(umg.mean()-0.005) if len(umg) else float('nan'):.4f} "
      f"basket_net05_med={(np.median(umg)-0.005) if len(umg) else float('nan'):.4f} win_net05={(umg>0.005).mean() if len(umg) else float('nan'):.4f}")
# per-chain alignment summary for touched chains
for ci in sorted({chain_of[d][0] for d in union}):
    ch=chains[ci-1]; cg=np.array([r["gross10"] for r in ch if r["gross10"] is not None],float)
    print(f"CHAINALIGN993 chain=#{ci} len={len(ch)} dates={[r['date'] for r in ch]} aligned_to_worst5={[r['date'] for r in ch if r['date'] in union]} "
          f"basket_net05_mean={(cg.mean()-0.005) if len(cg) else float('nan'):.4f} nret={len(cg)}")
# contrast worst5 batch mean vs aligned basket (descriptive)
w=np.array([b["net05_mean"] for b in worst5])
if len(umg):
    tt=stats.ttest_ind(umg-0.005,w,equal_var=False)
    print(f"CONTRAST993 worst5_batch_net05_mean={w.mean():.4f} aligned_missed_basket_net05_mean={umg.mean()-0.005:.4f} "
          f"diff={(umg.mean()-0.005)-w.mean():.4f} welch_t={tt.statistic:.3f} p={tt.pvalue:.4f} n_basket={len(umg)} n_batch=5 descriptive_only_overlapping_not_independent")
allg=np.array([x["gross"] for x in leg_trades],float)
print(f"ALLTRADES993 n_closed={len(allg)} gross_mean={allg.mean():.4f} gross_med={np.median(allg):.4f} net05_mean={allg.mean()-0.005:.4f} "
      f"net05_med={np.median(allg)-0.005:.4f} win_net05={(allg>0.005).mean():.4f} gross_min={allg.min():.4f} gross_max={allg.max():.4f}")

# ---- P2 leg reconciliation + EW bench (988 verbatim, renamed) ----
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
print(f"EW993 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks_wfri={len(ew_w)}")
for cost in COSTS:
    eq = leg_eq[cost]; rets = eq[1:]/eq[:-1]-1
    seg = [float(np.prod(1+rets[ret_yrs <= 2023])), float(np.prod(1+rets[ret_yrs >= 2024]))]
    yrs = [float(np.prod(1+rets[ret_yrs == y])) for y in range(2021, 2027)]
    lw = weekly_wfri(eq); df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
    print(f"LEG993 panic cost={cost:.3%} term={eq[-1]:.4f} mdd={mdd(eq):.4f} ntrades={len(leg_trades)} "
          f"seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} " + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), yrs)) +
          f" weekly_t_self_wfri={tstat(lw.values):.2f} vsEW_t_wfri={tstat((df.iloc[:,0]-df.iloc[:,1]).values):.2f} nweeks={len(lw)}")
eq05 = leg_eq[0.005]; r05 = eq05[1:]/eq05[:-1]-1
roll = {f"{y}-{y+1}": float(np.prod(1+r05[(ret_yrs >= y) & (ret_yrs <= y+1)])) for y in range(2021, 2025)}
print("ROLL993 panic24m " + " ".join(f"{k}={v:.4f}" for k, v in roll.items()) + " pseudo_oos_true_oos_unverified")
def gvals(recs): return np.array([r["gross10"] for r in recs if r["gross10"] is not None], float)
for lab, recs in [("taken", taken), ("missed", missed),
                  ("seg21-23_taken", [r for r in taken if int(r["date"][:4]) <= 2023]),
                  ("seg24-26_taken", [r for r in taken if int(r["date"][:4]) >= 2024]),
                  ("seg21-23_missed", [r for r in missed if int(r["date"][:4]) <= 2023]),
                  ("seg24-26_missed", [r for r in missed if int(r["date"][:4]) >= 2024])]:
    g = gvals(recs); curve = np.concatenate([[1.0], np.cumprod(1+g-0.005)]) if len(g) else np.array([np.nan])
    print(f"CTX993 {lab} n_events={len(recs)} n_ret={len(g)} basket_net05_mean={(g.mean()-0.005 if len(g) else float('nan')):.4f} "
          f"net05_med={(np.median(g)-0.005 if len(g) else float('nan')):.4f} compound05={curve[-1]:.4f}")

def approx(x, y): assert abs(x-y) < 6e-5, (x, y)
assert div == [] and len(events) == 79 and len(attempts) == 79
assert len(taken) == 42 and len(missed) == 37 and len(leg_trades) == 120
assert len(batches) == 41 and sum(b['n']==3 for b in batches) == 39
approx(leg_eq[0.0025][-1], 2.4369); approx(leg_eq[0.005][-1], 2.2082); approx(leg_eq[0.01][-1], 1.8118)
approx(mdd(eq05), -0.3672); approx(ew[-1], 1.3572)
assert worst5[0]["entry"] == "2024-01-23" and worst5[0]["trig"] == "2024-01-22"
approx(worst5[0]["net05_mean"], -0.2578); approx(worst5[1]["gross_mean"], -0.1824); approx(worst5[2]["gross_mean"], -0.1163)
assert len(chains) == 20 and max(len(c) for c in chains) == 5
print(f"ASSERT993 all passed: events79 taken42 missed37 leg_trades120 closed_batches41 full3=39 chains20 term2.4369/2.2082/1.8118 mdd05=-0.3672 EW=1.3572 "
      f"worst5_entry={[b['entry'] for b in worst5]} worst5_net05_mean={[round(b['net05_mean'],4) for b in worst5]} aligned_unique={len(union)}")
print("TRIALS993 trials=1 descriptive closed-batch worst5 composition + missed-chain alignment only, "
      "0 new parameters, 0 search, no rule proposed, slot/hold unchanged; legs/basket inherited 988/983/979/964/965, panel 942 ext; "
      "hist ~15000 param sets selection bias not removed")
print("NOTE993 batch equal-slot mean vs ~2800-name EW basket: different capital/concentration, windows overlap, "
      "diffs are not executable add-slot/switch returns; alignment is shared locking when slots split across batches, not sole attribution; "
      "event-compound ignores overlap/capital lock; 2026-12-09..11 isST placeholder False/amount NaN unverified; "
      "delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; "
      "basket EW real impact unverified; codes are paper backtest names, not holdings. Paper only, no orders.")
print("DONE993")
