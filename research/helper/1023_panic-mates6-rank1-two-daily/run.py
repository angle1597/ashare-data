#!/usr/bin/env python3
"""1023 panic mates6 rank1 mates2 daily composition: sh603037/sz001306 d1-d10 contrib vs same-batch sh605086, rest4 mates and three-batch mates means, two share of mates6 daily (extends 1018; descriptive only, trials=1, zero new params). Inherited 1018 panic worst3 same-batch mates6 composition: mates6 d9/d10 increment distribution and within-batch ranking of target-minus-mate diffs (extends 1013; mates sh603037/sz001306/sz002951/sh603803/sz000912/sh603113). Descriptive only, trials=1, zero new params. Inherited 1013: panic d9+d10 worst3 picks daily composition vs same-batch mates (extends 1008; worst3 sh605086/sh603171/sh600227). Inherited 1008: panic worst5 d9+d10 gap formation composition (extends 1003; 1003 d9+d10=-0.1930, 80.10% of d6-d10 increment sum -0.2409). Per-batch/per-pick split of d9, d10 and d9+d10 only, descriptive, trials=1, zero new params. Original 1003 doc: panic worst5 holding-days6-10 gap formation, descriptive only, trials=1.
Reuses 998 engine/report verbatim for reconciliation (79 events taken42/
missed37, 41 closed batches, worst5, origin basket 965 EW hypo, panel
helper942 ext to 2026-12-11; 998 final gaps -0.1168/-0.0188/-0.0639/
-0.0146/-0.0451 and d6-d10 increments -0.0881/-0.0100/-0.0906/-0.0197/
-0.0326 asserted). 1003 focus only: daily path d5..d10 of batch EW cum
gross vs fixed origin-basket EW cum gross (entry-close base, simple
cum points), daily gap increments d6..d10, per-pick contribution to the
d6-d10 increment ((pick cum change - basket cum change)/3, sums to
increment), rebased d5close->d10close returns for picks vs basket-member
distribution, and all-39-batch d6-d10 increment context. Cost cancels in
gap (both net05). Descriptive only, post-hoc worst5, 3 names vs ~2800 EW,
overlapping windows, not executable, no new params/search/rule/hold
change. Paper only, no orders."""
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
print(f"TRIGDEF998 divergent_days={div} nDN_events={sum(nDN[t]>=50 for t in range(A,B))} dn965_events={sum(dn965[t]>=50 for t in range(A,B))}")
print("CONV998 inherited 993: event=dn965>=50(==nDN>=50 asserted); batch=closed entry batch by entry day (41=39 full3+2 partial, open excluded); worst5=batch net05 mean ascending 1..5; origin basket=965 EW hypo t+1 close->t+11 close net05=gross10-0.005; gap=batch gross mean-basket gross mean == net05 gap (cost cancels); per-pick contrib=dev/3 sums to gap; pct_in_basket=frac basket members gross10 below pick; score=r20pct+vrpct in trigger U; path=cum gross entry+d batch EW vs fixed basket EW; descriptive only, post-hoc worst5, overlapping, not executable; cost main 0.5%")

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
               exit11=days[x11] if x11 <= B else None, nb=None, gross10=None, gross5=None, bidx=None)
    rec["missed"] = a["free"] == 0
    idx = np.where(main & traded[t] & ~ISST[t] & (Cf[t] >= 3) & (nhist[t] >= 120)
                   & traded[en] & np.isfinite(O[en]) & (O[en] < Cf[t]*1.095))[0]
    if len(idx) >= 50:
        rec["nb"] = int(len(idx)); rec["bidx"] = idx
        if x5 <= B: rec["gross5"] = float(np.nanmean(C[x5, idx]/O[en, idx]-1))
        if x11 <= B: rec["gross10"] = float(np.mean(Cf[x11, idx]/Cf[en, idx]-1))
    events.append(rec)
taken = [r for r in events if not r["missed"]]
missed = [r for r in events if r["missed"]]
print(f"EVENTS998 total={len(events)} taken={len(taken)} missed_free0={len(missed)} leg_trades_closed={len(leg_trades)} "
      f"picks_total={sum(len(r['picks']) for r in events)}")

# ---- 998: closed entry batches, worst5, missed-chain alignment ----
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
print(f"CHAINS998 n_chains={len(chains)} missed={len(missed)} lendist={dict(sorted(Counter(len(c) for c in chains).items()))} max_len={max(len(c) for c in chains)}")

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
print(f"BATCHES998 closed_batches={len(batches)} full3={sum(b['n']==3 for b in batches)} partial={sum(b['n']<3 for b in batches)} "
      f"partial_detail={[(b['entry'],b['n'],b['free']) for b in batches if b['n']<3]} taken_events={len(taken)} "
      f"open_taken={[(r['date'],r['en'],r['free'],r['picks']) for r in open_taken]} closed_trades={len(leg_trades)} picks_total={sum(len(r['picks']) for r in events)}")
bm=np.array([b["net05_mean"] for b in batches_sorted],float)
print(f"BATCHDIST998 n=41 net05_mean_of_batch_means={bm.mean():.4f} med={np.median(bm):.4f} p10={np.percentile(bm,10):.4f} p90={np.percentile(bm,90):.4f} "
      f"min={bm.min():.4f} max={bm.max():.4f} neg_batches={int((bm<0).sum())} pos_batches={int((bm>=0).sum())} "
      f"worst5_net05={ [round(float(v),4) for v in bm[:5]] } best3_net05={ [round(float(v),4) for v in bm[-3:]] }")
for b in batches_sorted:
    print(f"RANK998 rank={b['rank']} trig={b['trig']} entry={b['entry']} exits={b['exits']} dn={b['dn']} free={b['free']} n={b['n']} "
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
    print(f"WORST998 rank={b['rank']} trig={b['trig']} dn={b['dn']} entry={b['entry']} exits={b['exits']} free={b['free']} n={b['n']} picks={b['picks']} "
          f"per_trade_net05={[round(float(v-0.005),4) for v in b['gross']]} gross_mean={b['gross_mean']:.4f} net05_mean={b['net05_mean']:.4f} "
          f"net05_med={np.median(b['gross'])-0.005:.4f} net05_min={b['gross'].min()-0.005:.4f} net05_max={b['gross'].max()-0.005:.4f} "
          f"range={b['gross'].max()-b['gross'].min():.4f} win_net05={(b['gross']>0.005).mean():.4f} "
          f"origin_nb={b['origin']['nb']} origin_basket_net05={(b['origin']['gross10']-0.005) if b['origin']['gross10'] is not None else float('nan'):.4f} "
          f"batch_minus_origin_net05={(b['net05_mean']-(b['origin']['gross10']-0.005)) if b['origin']['gross10'] is not None else float('nan'):.4f} "
          f"aligned_missed_n={len(al)} aligned_chains={ch_ids} "
          f"aligned_basket_net05_mean={(mg.mean()-0.005) if len(mg) else float('nan'):.4f} aligned_basket_nret={len(mg)}")
    for x in b["trades"]:
        i=x["idx"]
        print(f"WORSTTRADE998 rank={b['rank']} slot={x['slot']} sym={syms[i]} entry={days[x['ent']]} entry_close={Cf[x['ent'],i]:.4f} "
              f"sched_exit={days[x['ent']+10]} actual_exit={days[x['exit']]} exit_close={Cf[x['exit'],i]:.4f} hold_td={x['exit']-x['ent']} "
              f"ld_delay_td={x['exit']-(x['ent']+10)} gross={x['gross']:.4f} net025={x['gross']-0.0025:.4f} net05={x['gross']-0.005:.4f} net10={x['gross']-0.01:.4f} entcap_slot={x['entcap']:.4f}")
    for r,mine,others in al:
        ci,clen,pos=chain_of[r["date"]]
        print(f"ALIGN998 rank={b['rank']} missed_date={r['date']} dn={r['dn']} entry_attempt={r['en']} chain=#{ci} chain_len={clen} chain_pos={pos} "
              f"chain_dates={[x['date'] for x in chains[ci-1]]} basket_nb={r['nb']} basket_net05={(r['gross10']-0.005) if r['gross10'] is not None else float('nan'):.4f} "
              f"my_slots={[(h['slot'],h['sym']) for h in mine]} other_locking={[(h['slot'],h['sym'],days[h['ent']]) for h in others]} sole_lock={len(others)==0} "
              f"batch_age_td={(r['t']+1)-b['ent']}")
    if not al:
        print(f"ALIGN998 rank={b['rank']} aligned_missed_n=0 no_missed_event_locked_by_this_batch")

# worst5 aggregate vs rest / all, costs
for cost in COSTS:
    w=np.array([b["gross_mean"]-cost for b in worst5]); rr=np.array([b["gross_mean"]-cost for b in rest])
    wt=np.concatenate([b["gross"]-cost for b in worst5])
    print(f"WORSTAGG998 cost={cost:.3%} worst5_batch_net_mean={w.mean():.4f} med={np.median(w):.4f} min={w.min():.4f} max={w.max():.4f} "
          f"sum_batch_net={w.sum():.4f} worst5_trades_n={len(wt)} trade_net_mean={wt.mean():.4f} trade_net_med={np.median(wt):.4f} win={(wt>0).mean():.4f} "
          f"rest36_batch_net_mean={rr.mean():.4f} med={np.median(rr):.4f} min={rr.min():.4f} max={rr.max():.4f} neg_rest={int((rr<0).sum())}")
w5y=Counter(b["entry"][:4] for b in worst5); ally=Counter(b["entry"][:4] for b in batches)
print(f"WORSTYEAR998 worst5_by_entry_year={dict(sorted(w5y.items()))} all41_by_entry_year={dict(sorted(ally.items()))} "
      f"worst5_trig_dates={[b['trig'] for b in worst5]} worst5_entry_dates={[b['entry'] for b in worst5]}")
# aligned missed union across worst5 (dedup by date; a missed event may align to >1 worst batch if slots split)
union={}
for b in worst5:
    for r,_,_ in batch_align(b): union.setdefault(r["date"],[]).append(b["rank"])
umg=np.array([r["gross10"] for r in missed if r["date"] in union and r["gross10"] is not None],float)
print(f"ALIGNUNION998 worst5_aligned_missed_unique={len(union)} of_missed37={len(union)/37:.4f} dates={sorted(union)} rank_map={ {k:union[k] for k in sorted(union)} } "
      f"chains_touched={sorted({chain_of[d][0] for d in union})} basket_nret={len(umg)} basket_net05_mean={(umg.mean()-0.005) if len(umg) else float('nan'):.4f} "
      f"basket_net05_med={(np.median(umg)-0.005) if len(umg) else float('nan'):.4f} win_net05={(umg>0.005).mean() if len(umg) else float('nan'):.4f}")
# per-chain alignment summary for touched chains
for ci in sorted({chain_of[d][0] for d in union}):
    ch=chains[ci-1]; cg=np.array([r["gross10"] for r in ch if r["gross10"] is not None],float)
    print(f"CHAINALIGN998 chain=#{ci} len={len(ch)} dates={[r['date'] for r in ch]} aligned_to_worst5={[r['date'] for r in ch if r['date'] in union]} "
          f"basket_net05_mean={(cg.mean()-0.005) if len(cg) else float('nan'):.4f} nret={len(cg)}")
# contrast worst5 batch mean vs aligned basket (descriptive)
w=np.array([b["net05_mean"] for b in worst5])
if len(umg):
    tt=stats.ttest_ind(umg-0.005,w,equal_var=False)
    print(f"CONTRAST998 worst5_batch_net05_mean={w.mean():.4f} aligned_missed_basket_net05_mean={umg.mean()-0.005:.4f} "
          f"diff={(umg.mean()-0.005)-w.mean():.4f} welch_t={tt.statistic:.3f} p={tt.pvalue:.4f} n_basket={len(umg)} n_batch=5 descriptive_only_overlapping_not_independent")
allg=np.array([x["gross"] for x in leg_trades],float)
print(f"ALLTRADES998 n_closed={len(allg)} gross_mean={allg.mean():.4f} gross_med={np.median(allg):.4f} net05_mean={allg.mean()-0.005:.4f} "
      f"net05_med={np.median(allg)-0.005:.4f} win_net05={(allg>0.005).mean():.4f} gross_min={allg.min():.4f} gross_max={allg.max():.4f}")

# ---- 998: worst5 batch-minus-origin-basket gap decomposition ----
def trigger_scores(t):
    """r20 pct, vr pct, score in panic_picks universe U at trigger t (993 def)."""
    U = main & valid[t] & ~ISST[t] & (Cf[t] >= 3) & np.isfinite(r20[t]) & np.isfinite(vr[t])
    def qr(X):
        out = np.full(N, np.nan); idx = np.where(U & np.isfinite(X))[0]
        if len(idx): out[idx] = (np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
        return out
    p_r20, p_vr = qr(r20[t]), qr(vr[t])
    return U, p_r20, p_vr, p_r20+p_vr

gap_rows = []
for b in worst5:
    ev = b["origin"]; t = ev["t"]; en = t+1; x11 = t+11
    idx = ev["bidx"]; assert idx is not None and len(idx) == ev["nb"]
    bg = Cf[x11, idx]/Cf[en, idx]-1          # basket member gross10
    bmean = float(bg.mean()); assert abs(bmean-ev["gross10"]) < 1e-12
    gap = b["gross_mean"]-bmean              # == net05 gap, cost cancels
    pick_idx = [x["idx"] for x in b["trades"]]
    in_basket = [bool(i in set(idx.tolist())) for i in pick_idx]
    ex_mask = ~np.isin(idx, pick_idx)
    bg_ex = bg[ex_mask]
    gap_ex = b["gross_mean"]-float(bg_ex.mean()) if len(bg_ex) else float("nan")
    qs = {q: float(np.percentile(bg, q)) for q in (5,10,25,50,75,90,95)}
    bsd = float(bg.std(ddof=1))
    devs = b["gross"]-bmean                  # per-pick deviation
    contrib = devs/len(devs)                 # sums to gap
    share = contrib/gap if gap != 0 else np.full_like(contrib, np.nan)
    # leave-one-out (ex each pick, esp. worst) gap vs same basket
    loo = []
    for k in range(len(b["gross"])):
        rest = np.delete(b["gross"], k)
        loo.append(float(rest.mean()-bmean))
    worst_k = int(np.argmin(b["gross"]))
    pct_in_basket = [float((bg < g).mean()) for g in b["gross"]]
    frac_basket_below_batchmean = float((bg < b["gross_mean"]).mean())
    gap_rows.append(dict(rank=b["rank"], gap=gap, bmean=bmean, bg=bg))
    print(f"GAP998 rank={b['rank']} trig={b['trig']} entry={b['entry']} exit11={days[x11]} dn={b['dn']} "
          f"batch_gross_mean={b['gross_mean']:.4f} batch_net05={b['net05_mean']:.4f} "
          f"basket_nb={ev['nb']} basket_gross_mean={bmean:.4f} basket_net05={bmean-0.005:.4f} "
          f"gap_batch_minus_basket={gap:.4f} gap_ex_picks_basket={gap_ex:.4f} basket_ex_n={int(ex_mask.sum())} "
          f"picks_in_basket={in_basket} basket_sd={bsd:.4f} gap_over_basket_sd={gap/bsd:.4f} "
          f"basket_q05={qs[5]:.4f} q10={qs[10]:.4f} q25={qs[25]:.4f} med={qs[50]:.4f} q75={qs[75]:.4f} q90={qs[90]:.4f} q95={qs[95]:.4f} "
          f"basket_min={bg.min():.4f} basket_max={bg.max():.4f} basket_win_gross={(bg>0).mean():.4f} "
          f"frac_basket_below_batch_mean={frac_basket_below_batchmean:.4f} "
          f"loo_gap_ex_each={[round(v,4) for v in loo]} loo_gap_ex_worst_pick={loo[worst_k]:.4f} worst_pick={b['picks'][worst_k]}")
    U, p_r20, p_vr, score = trigger_scores(t)
    # basket-member score/characteristic reference (members may be outside U -> nan pct)
    b_score = score[idx]; b_pr20 = p_r20[idx]; b_pvr = p_vr[idx]
    print(f"BASKETSCORE998 rank={b['rank']} trig={b['trig']} U_n={int(U.sum())} basket_with_score_n={int(np.isfinite(b_score).sum())}/{ev['nb']} "
          f"basket_score_mean={np.nanmean(b_score):.4f} basket_score_med={np.nanmedian(b_score):.4f} "
          f"basket_r20pct_mean={np.nanmean(b_pr20):.4f} basket_vrpct_mean={np.nanmean(b_pvr):.4f} "
          f"basket_trigR_med={np.median(R[t,idx]):.4f} basket_r20_med={np.nanmedian(r20[t,idx]):.4f} "
          f"basket_vr_med={np.nanmedian(vr[t,idx]):.4f} basket_price_med={np.median(Cf[t,idx]):.4f} "
          f"basket_entry_nextday_R_med={np.median(R[en,idx]):.4f}")
    for k, x in enumerate(b["trades"]):
        i = x["idx"]
        print(f"PICKGAP998 rank={b['rank']} slot={x['slot']} sym={syms[i]} gross={x['gross']:.4f} net05={x['gross']-0.005:.4f} "
              f"dev_vs_basket_mean={devs[k]:.4f} contrib_to_gap={contrib[k]:.4f} share_of_gap={share[k]:.4f} "
              f"pct_in_basket_gross10={pct_in_basket[k]:.4f} in_basket={in_basket[k]} "
              f"score={score[i]:.4f} r20pct={p_r20[i]:.4f} vrpct={p_vr[i]:.4f} "
              f"score_minus_basket_score_mean={score[i]-np.nanmean(b_score):.4f} "
              f"trigR={R[t,i]:.4f} r20={r20[t,i]:.4f} vr={vr[t,i]:.4f} trig_price={Cf[t,i]:.4f} entry_price={Cf[en,i]:.4f} "
              f"entry_nextday_R={R[en,i]:.4f} ld_days_hold={int(LD[en+1:x11+1,i].sum())}")
    # path: cumulative gross entry->entry+d, batch EW (3 picks) vs basket EW (fixed members)
    bpath, kpath = [], []
    for dd in range(1, 11):
        bpath.append(float(np.mean(Cf[en+dd, pick_idx]/Cf[en, pick_idx]-1)))
        kpath.append(float(np.mean(Cf[en+dd, idx]/Cf[en, idx]-1)))
    gpath = [bp-kp for bp, kp in zip(bpath, kpath)]
    print(f"PATH998 rank={b['rank']} entry={b['entry']} days={[days[en+dd] for dd in range(1,11)]} "
          f"batch_cum_gross={[round(v,4) for v in bpath]} basket_cum_gross={[round(v,4) for v in kpath]} "
          f"gap_cum={[round(v,4) for v in gpath]} gap_at_d5={gpath[4]:.4f} gap_final_d10={gpath[9]:.4f} "
          f"gap_increment_d6_d10={gpath[9]-gpath[4]:.4f} share_gap_by_d5={(gpath[4]/gpath[9] if gpath[9]!=0 else float('nan')):.4f} "
          f"batch_cum_d5={bpath[4]:.4f} basket_cum_d5={kpath[4]:.4f} "
          f"note=batch_path_uses_sched_exit_window_no_ld_delay_worst5_ld_delay_all0_asserted_below")
    assert all(x["exit"] == en+10 for x in b["trades"])

gaps5 = np.array([r["gap"] for r in gap_rows])
print(f"GAPAGG998 worst5_gaps={[round(float(v),4) for v in gaps5]} mean={gaps5.mean():.4f} med={np.median(gaps5):.4f} "
      f"min={gaps5.min():.4f} max={gaps5.max():.4f} sum={gaps5.sum():.4f} "
      f"rank1_share_of_sum={gaps5[0]/gaps5.sum():.4f} rank1_plus_rank3_share={(gaps5[0]+gaps5[2])/gaps5.sum():.4f} "
      f"batch_net05_mean5={np.mean([b['net05_mean'] for b in worst5]):.4f} "
      f"basket_net05_mean5={np.mean([r['bmean']-0.005 for r in gap_rows]):.4f} "
      f"check_mean_gap={np.mean([b['net05_mean'] for b in worst5])-np.mean([r['bmean']-0.005 for r in gap_rows]):.4f}")

# all-41 batch gap context (only batches whose origin basket gross10 exists)
allgap = []
for b in batches_sorted:
    ev = b["origin"]
    if ev["gross10"] is None: continue
    allgap.append((b["rank"], b["entry"], b["net05_mean"], ev["gross10"]-0.005,
                   b["gross_mean"]-ev["gross10"], ev["nb"]))
ag = np.array([r[4] for r in allgap], float)
order = np.argsort(ag)
print(f"ALLGAP998 n_batches_with_basket={len(allgap)}/41 gap_mean={ag.mean():.4f} med={np.median(ag):.4f} "
      f"p10={np.percentile(ag,10):.4f} p90={np.percentile(ag,90):.4f} min={ag.min():.4f} max={ag.max():.4f} "
      f"neg_gap_batches={int((ag<0).sum())} pos_gap_batches={int((ag>=0).sum())}")
print(f"ALLGAPORDER998 gap_ascending_(batch_rank,entry,gap)={[(allgap[i][0],allgap[i][1],round(float(allgap[i][4]),4)) for i in order]}")
for r in allgap:
    if r[0] <= 5:
        grank = int((ag < r[4]).sum())+1
        print(f"WORSTGAPRANK998 batch_rank={r[0]} entry={r[1]} batch_net05={r[2]:.4f} basket_net05={r[3]:.4f} "
              f"gap={r[4]:.4f} gap_rank_ascending_among_{len(allgap)}={grank} basket_nb={r[5]}")
rest_gap = np.array([r[4] for r in allgap if r[0] > 5], float)
print(f"RESTGAP998 rest_n={len(rest_gap)} gap_mean={rest_gap.mean():.4f} med={np.median(rest_gap):.4f} "
      f"neg={int((rest_gap<0).sum())} min={rest_gap.min():.4f} max={rest_gap.max():.4f}")
# per-pick deviation pool worst5
alldev = np.concatenate([b["gross"]-(b["origin"]["gross10"]) for b in worst5])
print(f"PICKDEV998 n=15 dev_mean={alldev.mean():.4f} dev_med={np.median(alldev):.4f} dev_min={alldev.min():.4f} "
      f"dev_max={alldev.max():.4f} neg_dev_picks={int((alldev<0).sum())}/15 "
      f"devs_sorted={[round(float(v),4) for v in np.sort(alldev)]}")



# ---- 1003: worst5 d6-d10 gap formation daily path vs origin basket ----
print("CONV1003 primary=998 cum-points: cum_d=EW mean(Cf[entry+d]/Cf[entry]-1) batch picks vs fixed origin-basket members; "
      "gap_d=batch_cum_d-basket_cum_d; daily gap_inc_d=gap_d-gap_{d-1} for d=6..10, sum=gap_d10-gap_d5=998 increment; "
      "per-pick contrib=(pick cum change d5->d10 - basket cum change d5->d10)/3 sums to increment; "
      "rebased_d5_d10=mean(Cf[entry+10]/Cf[entry+5]-1) separate base, not additive to cum-points; descriptive only")
inc_rows=[]
for b in worst5:
    ev=b["origin"]; en=ev["t"]+1; idx=ev["bidx"]; pick_idx=[x["idx"] for x in b["trades"]]
    # cum paths d=0..10 (d0=0)
    bcum=np.array([0.0]+[float(np.mean(Cf[en+dd,pick_idx]/Cf[en,pick_idx]-1)) for dd in range(1,11)])
    kcum=np.array([0.0]+[float(np.mean(Cf[en+dd,idx]/Cf[en,idx]-1)) for dd in range(1,11)])
    g=bcum-kcum
    binc=np.diff(bcum); kinc=np.diff(kcum); ginc=np.diff(g)  # index d-1 for day d
    inc=float(g[10]-g[5])
    # rebased d5->d10
    pick_reb=Cf[en+10,pick_idx]/Cf[en+5,pick_idx]-1
    bask_reb=Cf[en+10,idx]/Cf[en+5,idx]-1
    # member cum-point change d5->d10 distribution
    bask_cumchg=(Cf[en+10,idx]-Cf[en+5,idx])/Cf[en,idx]
    pick_cumchg=(Cf[en+10,pick_idx]-Cf[en+5,pick_idx])/Cf[en,pick_idx]
    contrib=(pick_cumchg-float(kcum[10]-kcum[5]))/len(pick_idx)
    assert abs(contrib.sum()-inc)<1e-12 and abs(ginc[5:10].sum()-inc)<1e-12
    assert abs(g[10]-(b["gross_mean"]-ev["gross10"]))<1e-9
    worst_day=int(6+np.argmin(ginc[5:10])); best_day=int(6+np.argmax(ginc[5:10]))
    inc_rows.append(dict(rank=b["rank"],entry=b["entry"],g=g,bcum=bcum,kcum=kcum,ginc=ginc,binc=binc,kinc=kinc,inc=inc,
                         contrib=contrib,pick_reb=pick_reb,bask_reb=bask_reb))
    print(f"PATH1003 rank={b['rank']} trig={b['trig']} entry={b['entry']} d5_date={days[en+5]} d10_date={days[en+10]} "
          f"dates_d5_d10={[days[en+dd] for dd in range(5,11)]} "
          f"batch_cum_d5_d10={[round(float(v),4) for v in bcum[5:11]]} basket_cum_d5_d10={[round(float(v),4) for v in kcum[5:11]]} "
          f"gap_cum_d5_d10={[round(float(v),4) for v in g[5:11]]} "
          f"batch_daily_inc_d6_d10={[round(float(v),4) for v in binc[5:10]]} basket_daily_inc_d6_d10={[round(float(v),4) for v in kinc[5:10]]} "
          f"gap_daily_inc_d6_d10={[round(float(v),4) for v in ginc[5:10]]} "
          f"gap_d5={g[5]:.4f} gap_d10={g[10]:.4f} increment_d6_d10={inc:.4f} "
          f"batch_cumchg_d5_d10={bcum[10]-bcum[5]:.4f} basket_cumchg_d5_d10={kcum[10]-kcum[5]:.4f} "
          f"neg_gap_inc_days={int((ginc[5:10]<0).sum())}/5 worst_gap_inc_day=d{worst_day}({days[en+worst_day]},{ginc[worst_day-1]:.4f}) "
          f"best_gap_inc_day=d{best_day}({days[en+best_day]},{ginc[best_day-1]:.4f}) "
          f"daily_share_of_increment={[round(float(v/inc),4) if inc!=0 else float('nan') for v in ginc[5:10]]} "
          f"cum_increment_by_day={[round(float(v),4) for v in np.cumsum(ginc[5:10])]}")
    print(f"REBASE1003 rank={b['rank']} entry={b['entry']} batch_rebased_d5_d10_EW={pick_reb.mean():.4f} "
          f"basket_rebased_d5_d10_EW={bask_reb.mean():.4f} rebased_diff={pick_reb.mean()-bask_reb.mean():.4f} "
          f"batch_portfolio_rebased={(1+bcum[10])/(1+bcum[5])-1:.4f} basket_portfolio_rebased={(1+kcum[10])/(1+kcum[5])-1:.4f} "
          f"basket_member_rebased_med={np.median(bask_reb):.4f} q25={np.percentile(bask_reb,25):.4f} q75={np.percentile(bask_reb,75):.4f} "
          f"sd={bask_reb.std(ddof=1):.4f} win={(bask_reb>0).mean():.4f} nb={len(idx)} "
          f"basket_member_cumchg_mean={bask_cumchg.mean():.4f} med={np.median(bask_cumchg):.4f} sd={bask_cumchg.std(ddof=1):.4f} "
          f"increment_over_basket_cumchg_sd={inc/bask_cumchg.std(ddof=1):.4f}")
    for k,x in enumerate(b["trades"]):
        i=x["idx"]
        pcum=np.array([0.0]+[float(Cf[en+dd,i]/Cf[en,i]-1) for dd in range(1,11)])
        pgap=pcum-kcum; pginc=np.diff(pgap)
        print(f"PICKPATH1003 rank={b['rank']} slot={x['slot']} sym={syms[i]} cum_d5={pcum[5]:.4f} cum_d10={pcum[10]:.4f} "
              f"cumchg_d5_d10={pick_cumchg[k]:.4f} basket_cumchg={kcum[10]-kcum[5]:.4f} dev_cumchg={pick_cumchg[k]-(kcum[10]-kcum[5]):.4f} "
              f"contrib_to_increment={contrib[k]:.4f} share_of_increment={contrib[k]/inc if inc!=0 else float('nan'):.4f} "
              f"rebased_d5_d10={pick_reb[k]:.4f} pct_in_basket_rebased={float((bask_reb<pick_reb[k]).mean()):.4f} "
              f"gap_vs_basket_d5={pgap[5]:.4f} gap_vs_basket_d10={pgap[10]:.4f} "
              f"daily_gap_inc_d6_d10={[round(float(v),4) for v in pginc[5:10]]} neg_days={int((pginc[5:10]<0).sum())}/5 "
              f"ld_days_d6_d10={int(LD[en+6:en+11,i].sum())}")
incs=np.array([r["inc"] for r in inc_rows]); gaps_d5=np.array([r["g"][5] for r in inc_rows]); gaps_d10=np.array([r["g"][10] for r in inc_rows])
print(f"INCAGG1003 worst5_increments={[round(float(v),4) for v in incs]} mean={incs.mean():.4f} med={np.median(incs):.4f} "
      f"min={incs.min():.4f} max={incs.max():.4f} sum={incs.sum():.4f} neg={int((incs<0).sum())}/5 "
      f"gap_d5_list={[round(float(v),4) for v in gaps_d5]} gap_d5_sum={gaps_d5.sum():.4f} gap_d5_mean={gaps_d5.mean():.4f} "
      f"gap_d10_sum={gaps_d10.sum():.4f} gap_d10_mean={gaps_d10.mean():.4f} increment_sum_share_of_final_gap_sum={incs.sum()/gaps_d10.sum():.4f} "
      f"rank3_plus_rank1_increment_share={(incs[2]+incs[0])/incs.sum():.4f} "
      f"batch_cumchg_mean={np.mean([r['bcum'][10]-r['bcum'][5] for r in inc_rows]):.4f} "
      f"basket_cumchg_mean={np.mean([r['kcum'][10]-r['kcum'][5] for r in inc_rows]):.4f} "
      f"rebased_diff_mean={np.mean([r['pick_reb'].mean()-r['bask_reb'].mean() for r in inc_rows]):.4f} "
      f"rebased_diffs={[round(float(r['pick_reb'].mean()-r['bask_reb'].mean()),4) for r in inc_rows]}")
for dd in range(6,11):
    vals=np.array([r["ginc"][dd-1] for r in inc_rows]); bv=np.array([r["binc"][dd-1] for r in inc_rows]); kv=np.array([r["kinc"][dd-1] for r in inc_rows])
    print(f"DAYAGG1003 holding_day=d{dd} gap_inc_mean5={vals.mean():.4f} med5={np.median(vals):.4f} sum5={vals.sum():.4f} "
          f"neg_batches={int((vals<0).sum())}/5 batch_inc_mean5={bv.mean():.4f} basket_inc_mean5={kv.mean():.4f} "
          f"gap_incs_by_rank={[round(float(v),4) for v in vals]} share_of_increment_sum={vals.sum()/incs.sum():.4f}")
_d={dd:float(np.sum([r["ginc"][dd-1] for r in inc_rows])) for dd in range(6,11)}
print(f"DAYCONC1003 d9_plus_d10_sum={_d[9]+_d[10]:.4f} share_of_increment_sum={(_d[9]+_d[10])/incs.sum():.4f} "
      f"d7_plus_d9_plus_d10_sum={_d[7]+_d[9]+_d[10]:.4f} share={(_d[7]+_d[9]+_d[10])/incs.sum():.4f} "
      f"rank1_d9_d10={inc_rows[0]['ginc'][8]+inc_rows[0]['ginc'][9]:.4f} share_rank1_increment={(inc_rows[0]['ginc'][8]+inc_rows[0]['ginc'][9])/incs[0]:.4f} "
      f"rank3_d7_d8={inc_rows[2]['ginc'][6]+inc_rows[2]['ginc'][7]:.4f} share_rank3_increment={(inc_rows[2]['ginc'][6]+inc_rows[2]['ginc'][7])/incs[2]:.4f} "
      f"neg_gap_inc_batch_days={int(sum((r['ginc'][5:10]<0).sum() for r in inc_rows))}/25")
allcontrib=np.concatenate([r["contrib"] for r in inc_rows])
print(f"PICKINC1003 n=15 contrib_mean={allcontrib.mean():.4f} med={np.median(allcontrib):.4f} min={allcontrib.min():.4f} max={allcontrib.max():.4f} "
      f"neg_contrib_picks={int((allcontrib<0).sum())}/15 contribs_sorted={[round(float(v),4) for v in np.sort(allcontrib)]}")
# all-39 context: batches with origin basket gross10
allinc=[]
for b in batches_sorted:
    ev=b["origin"]
    if ev["gross10"] is None or ev["bidx"] is None: continue
    en=ev["t"]+1; idx=ev["bidx"]; pick_idx=[x["idx"] for x in b["trades"]]
    bc=np.array([float(np.mean(Cf[en+dd,pick_idx]/Cf[en,pick_idx]-1)) for dd in (5,10)])
    kc=np.array([float(np.mean(Cf[en+dd,idx]/Cf[en,idx]-1)) for dd in (5,10)])
    gg=bc-kc
    allinc.append((b["rank"],b["entry"],b["n"],float(gg[0]),float(gg[1]),float(gg[1]-gg[0])))
ai=np.array([r[5] for r in allinc],float); ag5=np.array([r[3] for r in allinc],float); ag10=np.array([r[4] for r in allinc],float)
print(f"ALLINC1003 n_batches_with_basket={len(allinc)}/41 increment_d6_d10_mean={ai.mean():.4f} med={np.median(ai):.4f} "
      f"p10={np.percentile(ai,10):.4f} p90={np.percentile(ai,90):.4f} min={ai.min():.4f} max={ai.max():.4f} neg={int((ai<0).sum())} pos={int((ai>=0).sum())} "
      f"gap_d5_mean={ag5.mean():.4f} med={np.median(ag5):.4f} gap_d10_mean={ag10.mean():.4f} med={np.median(ag10):.4f}")
print(f"ALLINCORDER1003 increment_ascending_(batch_rank,entry,n,gap_d5,gap_d10,increment)="
      f"{[(allinc[i][0],allinc[i][1],allinc[i][2],round(allinc[i][3],4),round(allinc[i][4],4),round(allinc[i][5],4)) for i in np.argsort(ai)]}")
for r in allinc:
    if r[0]<=5:
        print(f"WORSTINCRANK1003 batch_rank={r[0]} entry={r[1]} gap_d5={r[3]:.4f} gap_d10={r[4]:.4f} increment={r[5]:.4f} "
              f"increment_rank_ascending_among_{len(allinc)}={int((ai<r[5]).sum())+1}")
rest_inc=np.array([r[5] for r in allinc if r[0]>5],float)
print(f"RESTINC1003 rest_n={len(rest_inc)} increment_mean={rest_inc.mean():.4f} med={np.median(rest_inc):.4f} "
      f"neg={int((rest_inc<0).sum())} min={rest_inc.min():.4f} max={rest_inc.max():.4f} "
      f"worst5_increment_mean={incs.mean():.4f} diff_worst5_minus_rest={incs.mean()-rest_inc.mean():.4f}")


# ---- 1008: worst5 d9+d10 formation composition, per-batch/per-pick ----
def _approx1008(x,y): assert abs(x-y)<6e-5,(x,y)
print("CONV1008 primary=1003 cum-points: gap_inc_d=batch_cum_inc_d-basket_cum_inc_d (entry-capital points); "
      "per-pick contrib_d=(pick cum_inc_d-basket cum_inc_d)/3, 3 picks sum to batch gap_inc_d, d9+d10 sums likewise; "
      "rebased_d8_d10=mean(Cf[entry+10]/Cf[entry+8]-1) separate base, not additive; descriptive only, post-hoc worst5")
d910_rows=[]; pick910=[]
for b,r in zip(worst5,inc_rows):
    ev=b["origin"]; en=ev["t"]+1; idx=ev["bidx"]; pick_idx=[x["idx"] for x in b["trades"]]
    g9,g10=float(r["ginc"][8]),float(r["ginc"][9]); g910=g9+g10
    b9,b10=float(r["binc"][8]),float(r["binc"][9]); k9,k10=float(r["kinc"][8]),float(r["kinc"][9])
    # rebased d8->d10 (and each day raw EW return for context)
    pick_reb910=Cf[en+10,pick_idx]/Cf[en+8,pick_idx]-1
    bask_reb910=Cf[en+10,idx]/Cf[en+8,idx]-1
    bask_cumchg910=(Cf[en+10,idx]-Cf[en+8,idx])/Cf[en,idx]
    d910_rows.append(dict(rank=b["rank"],entry=b["entry"],g9=g9,g10=g10,g910=g910,b9=b9,b10=b10,k9=k9,k10=k10,inc=r["inc"]))
    print(f"BATCH910_1008 rank={b['rank']} trig={b['trig']} entry={b['entry']} d8_date={days[en+8]} d9_date={days[en+9]} d10_date={days[en+10]} "
          f"gap_d8={r['g'][8]:.4f} gap_d9={r['g'][9]:.4f} gap_d10={r['g'][10]:.4f} "
          f"batch_inc_d9={b9:.4f} basket_inc_d9={k9:.4f} gap_inc_d9={g9:.4f} "
          f"batch_inc_d10={b10:.4f} basket_inc_d10={k10:.4f} gap_inc_d10={g10:.4f} "
          f"batch_inc_d9d10={b9+b10:.4f} basket_inc_d9d10={k9+k10:.4f} gap_inc_d9d10={g910:.4f} "
          f"increment_d6_d10={r['inc']:.4f} d9_share_of_batch_increment={g9/r['inc']:.4f} d10_share_of_batch_increment={g10/r['inc']:.4f} "
          f"d9d10_share_of_batch_increment={g910/r['inc']:.4f} d6_d8_gap_inc={r['inc']-g910:.4f} "
          f"batch_cum_d8={r['bcum'][8]:.4f} batch_cum_d10={r['bcum'][10]:.4f} basket_cum_d8={r['kcum'][8]:.4f} basket_cum_d10={r['kcum'][10]:.4f} "
          f"rebased_d8_d10_batch_EW={pick_reb910.mean():.4f} basket_EW={bask_reb910.mean():.4f} rebased_diff={pick_reb910.mean()-bask_reb910.mean():.4f} "
          f"basket_member_rebased_med={np.median(bask_reb910):.4f} q25={np.percentile(bask_reb910,25):.4f} q75={np.percentile(bask_reb910,75):.4f} "
          f"sd={bask_reb910.std(ddof=1):.4f} win={(bask_reb910>0).mean():.4f} nb={len(idx)} "
          f"basket_member_cumchg_d8_d10_sd={bask_cumchg910.std(ddof=1):.4f} gap910_over_sd={g910/bask_cumchg910.std(ddof=1):.4f}")
    for kk,x in enumerate(b["trades"]):
        i=x["idx"]
        pcum=np.array([0.0]+[float(Cf[en+dd,i]/Cf[en,i]-1) for dd in range(1,11)])
        pinc=np.diff(pcum); pginc=pinc-r["kinc"]
        c9,c10=float(pginc[8]/3),float(pginc[9]/3); c910=c9+c10
        pick910.append(dict(rank=b["rank"],sym=syms[i],c9=c9,c10=c10,c910=c910))
        print(f"PICK910_1008 rank={b['rank']} slot={x['slot']} sym={syms[i]} cum_d8={pcum[8]:.4f} cum_d9={pcum[9]:.4f} cum_d10={pcum[10]:.4f} "
              f"pick_inc_d9={pinc[8]:.4f} basket_inc_d9={k9:.4f} contrib_d9={c9:.4f} "
              f"pick_inc_d10={pinc[9]:.4f} basket_inc_d10={k10:.4f} contrib_d10={c10:.4f} contrib_d9d10={c910:.4f} "
              f"share_of_batch_d9d10={(c910/g910 if g910!=0 else float('nan')):.4f} share_of_batch_increment_d6_d10={c910/r['inc']:.4f} "
              f"raw_ret_d9={Cf[en+9,i]/Cf[en+8,i]-1:.4f} raw_ret_d10={Cf[en+10,i]/Cf[en+9,i]-1:.4f} "
              f"rebased_d8_d10={pick_reb910[kk]:.4f} pct_in_basket_rebased_d8_d10={float((bask_reb910<pick_reb910[kk]).mean()):.4f} "
              f"ld_days_d9_d10={int(LD[en+9:en+11,i].sum())} neg_contrib_days={int(c9<0)+int(c10<0)}/2")
    _cs=[q for q in pick910 if q["rank"]==b["rank"]]
    assert abs(sum(q["c9"] for q in _cs)-g9)<1e-12 and abs(sum(q["c10"] for q in _cs)-g10)<1e-12
_g9=np.array([r["g9"] for r in d910_rows]); _g10=np.array([r["g10"] for r in d910_rows]); _g910=_g9+_g10
_inc=np.array([r["inc"] for r in d910_rows])
print(f"AGG910_1008 d9_sum={_g9.sum():.4f} d9_mean={_g9.mean():.4f} d9_med={np.median(_g9):.4f} d9_neg_batches={int((_g9<0).sum())}/5 "
      f"d10_sum={_g10.sum():.4f} d10_mean={_g10.mean():.4f} d10_med={np.median(_g10):.4f} d10_neg_batches={int((_g10<0).sum())}/5 "
      f"d9d10_sum={_g910.sum():.4f} d9d10_mean={_g910.mean():.4f} d9d10_med={np.median(_g910):.4f} d9d10_neg_batches={int((_g910<0).sum())}/5 "
      f"increment_d6_d10_sum={_inc.sum():.4f} d9_share={_g9.sum()/_inc.sum():.4f} d10_share={_g10.sum()/_inc.sum():.4f} "
      f"d9d10_share={_g910.sum()/_inc.sum():.4f} d6_d8_sum={_inc.sum()-_g910.sum():.4f} "
      f"batch_inc_d9_sum={sum(r['b9'] for r in d910_rows):.4f} basket_inc_d9_sum={sum(r['k9'] for r in d910_rows):.4f} "
      f"batch_inc_d10_sum={sum(r['b10'] for r in d910_rows):.4f} basket_inc_d10_sum={sum(r['k10'] for r in d910_rows):.4f} "
      f"batch_inc_d9d10_sum={sum(r['b9']+r['b10'] for r in d910_rows):.4f} basket_inc_d9d10_sum={sum(r['k9']+r['k10'] for r in d910_rows):.4f} "
      f"neg_batch_days_d9_d10={int((_g9<0).sum()+(_g10<0).sum())}/10")
for r in d910_rows:
    print(f"BATCHSHARE910_1008 rank={r['rank']} entry={r['entry']} gap_inc_d9={r['g9']:.4f} share_of_d9_sum={r['g9']/_g9.sum():.4f} "
          f"gap_inc_d10={r['g10']:.4f} share_of_d10_sum={r['g10']/_g10.sum():.4f} gap_inc_d9d10={r['g910']:.4f} "
          f"share_of_d9d10_sum={r['g910']/_g910.sum():.4f} share_of_increment_sum={r['g910']/_inc.sum():.4f}")
_o=np.argsort(_g910)
print(f"BATCHORDER910_1008 d9d10_ascending_(rank,entry,gap_inc_d9d10,share_of_d9d10_sum)="
      f"{[(d910_rows[i]['rank'],d910_rows[i]['entry'],round(float(_g910[i]),4),round(float(_g910[i]/_g910.sum()),4)) for i in _o]} "
      f"top2_neg_share={(_g910[_o[0]]+_g910[_o[1]])/_g910.sum():.4f} rank1_share={_g910[0]/_g910.sum():.4f}")
_c910=np.array([q["c910"] for q in pick910]); _c9=np.array([q["c9"] for q in pick910]); _c10=np.array([q["c10"] for q in pick910])
print(f"PICKAGG910_1008 n=15 contrib_d9_mean={_c9.mean():.4f} med={np.median(_c9):.4f} neg={int((_c9<0).sum())}/15 "
      f"contrib_d10_mean={_c10.mean():.4f} med={np.median(_c10):.4f} neg={int((_c10<0).sum())}/15 "
      f"contrib_d9d10_mean={_c910.mean():.4f} med={np.median(_c910):.4f} min={_c910.min():.4f} max={_c910.max():.4f} "
      f"neg={int((_c910<0).sum())}/15 both_days_neg={int(((_c9<0)&(_c10<0)).sum())}/15 "
      f"contrib_d9d10_sorted={[round(float(v),4) for v in np.sort(_c910)]}")
_po=np.argsort(_c910)
print(f"PICKORDER910_1008 contrib_d9d10_ascending_(rank,sym,contrib_d9,contrib_d10,contrib_d9d10,share_of_d9d10_sum)="
      f"{[(pick910[i]['rank'],pick910[i]['sym'],round(pick910[i]['c9'],4),round(pick910[i]['c10'],4),round(pick910[i]['c910'],4),round(float(_c910[i]/_g910.sum()),4)) for i in _po]} "
      f"worst3_share={_c910[_po[:3]].sum()/_g910.sum():.4f} worst5_share={_c910[_po[:5]].sum()/_g910.sum():.4f}")
# all-39 context for d9, d10, d9+d10 (same cum-points definition)
all910=[]
for b in batches_sorted:
    ev=b["origin"]
    if ev["gross10"] is None or ev["bidx"] is None: continue
    en=ev["t"]+1; idx=ev["bidx"]; pick_idx=[x["idx"] for x in b["trades"]]
    bc=np.array([float(np.mean(Cf[en+dd,pick_idx]/Cf[en,pick_idx]-1)) for dd in (8,9,10)])
    kc=np.array([float(np.mean(Cf[en+dd,idx]/Cf[en,idx]-1)) for dd in (8,9,10)])
    gg=bc-kc
    all910.append((b["rank"],b["entry"],b["n"],float(gg[1]-gg[0]),float(gg[2]-gg[1]),float(gg[2]-gg[0])))
for _lab,_j in [("d9",3),("d10",4),("d9d10",5)]:
    _a=np.array([r[_j] for r in all910],float); _w=np.array([r[_j] for r in all910 if r[0]<=5],float); _rest=np.array([r[_j] for r in all910 if r[0]>5],float)
    print(f"ALL910_1008 window={_lab} n={len(all910)} mean={_a.mean():.4f} med={np.median(_a):.4f} p10={np.percentile(_a,10):.4f} "
          f"p90={np.percentile(_a,90):.4f} min={_a.min():.4f} max={_a.max():.4f} neg={int((_a<0).sum())} pos={int((_a>=0).sum())} "
          f"worst5_mean={_w.mean():.4f} rest34_mean={_rest.mean():.4f} rest34_med={np.median(_rest):.4f} rest34_neg={int((_rest<0).sum())} "
          f"diff_worst5_minus_rest={_w.mean()-_rest.mean():.4f}")
_a910=np.array([r[5] for r in all910],float)
print(f"ALLORDER910_1008 d9d10_ascending_(batch_rank,entry,n,gap_inc_d9,gap_inc_d10,gap_inc_d9d10)="
      f"{[(all910[i][0],all910[i][1],all910[i][2],round(all910[i][3],4),round(all910[i][4],4),round(all910[i][5],4)) for i in np.argsort(_a910)]}")
for r in all910:
    if r[0]<=5:
        print(f"WORST910RANK_1008 batch_rank={r[0]} entry={r[1]} gap_inc_d9={r[3]:.4f} rank_asc={int((np.array([q[3] for q in all910])<r[3]).sum())+1} "
              f"gap_inc_d10={r[4]:.4f} rank_asc={int((np.array([q[4] for q in all910])<r[4]).sum())+1} "
              f"gap_inc_d9d10={r[5]:.4f} rank_asc={int((_a910<r[5]).sum())+1} of_{len(all910)}")
assert len(all910)==39
_approx1008(_g910.sum(),-0.1930); _approx1008(_g910.sum()/_inc.sum(),0.8010); _approx1008(_inc.sum(),-0.2409)
_approx1008(_g9.sum(),-0.0840); _approx1008(_g10.sum(),-0.1090)
assert abs(_c910.sum()-_g910.sum())<1e-12


# ---- 1013: d9+d10 worst3 picks, daily increments vs same-batch mates ----
print("CONV1013 primary=1008 cum-points contrib_d=(pick cum_inc_d-basket cum_inc_d)/3; targets=1008 worst3 by contrib_d9d10 "
      "(sh605086 rank1, sh603171 rank2, sh600227 rank5, asserted); mates=other 2 picks in same batch; "
      "raw_ret_d=Cf[entry+d]/Cf[entry+d-1]-1 separate base; pct_in_basket_raw_d=frac basket members raw_ret_d below pick; "
      "descriptive only, post-hoc worst3, no new params/rule")
_detail1013={}
for b,r in zip(worst5,inc_rows):
    ev=b["origin"]; en=ev["t"]+1; idx=ev["bidx"]
    bask_raw={9:Cf[en+9,idx]/Cf[en+8,idx]-1, 10:Cf[en+10,idx]/Cf[en+9,idx]-1}
    for x in b["trades"]:
        i=x["idx"]; sym=syms[i]
        pcum=np.array([0.0]+[float(Cf[en+dd,i]/Cf[en,i]-1) for dd in range(1,11)])
        pinc=np.diff(pcum)
        rec=dict(rank=b["rank"],entry=b["entry"],trig=b["trig"],sym=sym,slot=x["slot"],
                 d9_date=days[en+9],d10_date=days[en+10],cum8=float(pcum[8]),cum9=float(pcum[9]),cum10=float(pcum[10]),
                 basket_inc9=float(r["kinc"][8]),basket_inc10=float(r["kinc"][9]),
                 batch_inc9=float(r["binc"][8]),batch_inc10=float(r["binc"][9]),
                 gap_inc9=float(r["ginc"][8]),gap_inc10=float(r["ginc"][9]))
        for dd in (9,10):
            rec[f"pick_inc{dd}"]=float(pinc[dd-1])
            rec[f"contrib{dd}"]=float((pinc[dd-1]-r["kinc"][dd-1])/3)
            rec[f"raw{dd}"]=float(Cf[en+dd,i]/Cf[en+dd-1,i]-1)
            rec[f"pct_basket_raw{dd}"]=float((bask_raw[dd]<rec[f"raw{dd}"]).mean())
            rec[f"ld{dd}"]=int(LD[en+dd,i])
        rec["contrib910"]=rec["contrib9"]+rec["contrib10"]
        rec["pick_inc910"]=rec["pick_inc9"]+rec["pick_inc10"]
        rec["rebased810"]=float(Cf[en+10,i]/Cf[en+8,i]-1)
        _detail1013[(b["rank"],sym)]=rec
_all1013=list(_detail1013.values())
_order1013=sorted(_all1013,key=lambda q:q["contrib910"])
_targets1013=[_detail1013[(1,"sh605086")],_detail1013[(2,"sh603171")],_detail1013[(5,"sh600227")]]
assert [(q["rank"],q["sym"]) for q in _order1013[:3]]==[(q["rank"],q["sym"]) for q in _targets1013]
for _q,_exp in zip(_targets1013,[-0.0320,-0.0302,-0.0250]): _approx1008(_q["contrib910"],_exp)
_tot9=sum(q["contrib9"] for q in _all1013); _tot10=sum(q["contrib10"] for q in _all1013); _tot910=_tot9+_tot10
_approx1008(_tot9,-0.0840); _approx1008(_tot10,-0.1090); _approx1008(_tot910,-0.1930)
_rank9={ (q["rank"],q["sym"]):int(sum(o["contrib9"]<q["contrib9"] for o in _all1013))+1 for q in _all1013}
_rank10={ (q["rank"],q["sym"]):int(sum(o["contrib10"]<q["contrib10"] for o in _all1013))+1 for q in _all1013}
_rank910={ (q["rank"],q["sym"]):int(sum(o["contrib910"]<q["contrib910"] for o in _all1013))+1 for q in _all1013}
_mates1013=[]
for q in _targets1013:
    mates=[o for o in _all1013 if o["rank"]==q["rank"] and o["sym"]!=q["sym"]]
    _mates1013.extend(mates)
    print(f"TARGET1013 rank={q['rank']} trig={q['trig']} entry={q['entry']} sym={q['sym']} slot={q['slot']} "
          f"d9_date={q['d9_date']} d10_date={q['d10_date']} cum_d8={q['cum8']:.4f} cum_d9={q['cum9']:.4f} cum_d10={q['cum10']:.4f} "
          f"pick_inc_d9={q['pick_inc9']:.4f} basket_inc_d9={q['basket_inc9']:.4f} contrib_d9={q['contrib9']:.4f} raw_ret_d9={q['raw9']:.4f} pct_basket_raw_d9={q['pct_basket_raw9']:.4f} ld_d9={q['ld9']} "
          f"pick_inc_d10={q['pick_inc10']:.4f} basket_inc_d10={q['basket_inc10']:.4f} contrib_d10={q['contrib10']:.4f} raw_ret_d10={q['raw10']:.4f} pct_basket_raw_d10={q['pct_basket_raw10']:.4f} ld_d10={q['ld10']} "
          f"contrib_d9d10={q['contrib910']:.4f} d9_share_of_own_d9d10={q['contrib9']/q['contrib910']:.4f} d10_share_of_own_d9d10={q['contrib10']/q['contrib910']:.4f} "
          f"share_of_15_d9={q['contrib9']/_tot9:.4f} share_of_15_d10={q['contrib10']/_tot10:.4f} share_of_15_d9d10={q['contrib910']/_tot910:.4f} "
          f"contrib_rank_asc_among15_d9={_rank9[(q['rank'],q['sym'])]} d10={_rank10[(q['rank'],q['sym'])]} d9d10={_rank910[(q['rank'],q['sym'])]} "
          f"rebased_d8_d10={q['rebased810']:.4f}")
    for m in mates:
        print(f"MATE1013 target={q['sym']} rank={m['rank']} entry={m['entry']} sym={m['sym']} slot={m['slot']} "
              f"cum_d8={m['cum8']:.4f} cum_d9={m['cum9']:.4f} cum_d10={m['cum10']:.4f} "
              f"pick_inc_d9={m['pick_inc9']:.4f} contrib_d9={m['contrib9']:.4f} raw_ret_d9={m['raw9']:.4f} pct_basket_raw_d9={m['pct_basket_raw9']:.4f} ld_d9={m['ld9']} "
              f"pick_inc_d10={m['pick_inc10']:.4f} contrib_d10={m['contrib10']:.4f} raw_ret_d10={m['raw10']:.4f} pct_basket_raw_d10={m['pct_basket_raw10']:.4f} ld_d10={m['ld10']} "
              f"contrib_d9d10={m['contrib910']:.4f} rebased_d8_d10={m['rebased810']:.4f} "
              f"contrib_rank_asc_among15_d9={_rank9[(m['rank'],m['sym'])]} d10={_rank10[(m['rank'],m['sym'])]} d9d10={_rank910[(m['rank'],m['sym'])]}")
    for lab,key,tot,batchgap in [("d9","contrib9",_tot9,q["gap_inc9"]),("d10","contrib10",_tot10,q["gap_inc10"]),
                                  ("d9d10","contrib910",_tot910,q["gap_inc9"]+q["gap_inc10"])]:
        mv=np.array([m[key] for m in mates],float)
        rawkey="raw9" if lab=="d9" else ("raw10" if lab=="d10" else "rebased810")
        traw=q[rawkey]; mraw=np.array([m[rawkey] for m in mates],float)
        print(f"COMPARE1013 target={q['sym']} rank={q['rank']} window={lab} target_contrib={q[key]:.4f} "
              f"mates_contrib={[round(float(v),4) for v in mv]} mates_sum={mv.sum():.4f} mates_mean={mv.mean():.4f} "
              f"target_minus_mates_mean={q[key]-mv.mean():.4f} target_share_of_batch_gap={(q[key]/batchgap if batchgap!=0 else float('nan')):.4f} "
              f"mates_share_of_batch_gap={(mv.sum()/batchgap if batchgap!=0 else float('nan')):.4f} batch_gap_inc={batchgap:.4f} "
              f"target_share_of_15={q[key]/tot:.4f} mates_sum_share_of_15={mv.sum()/tot:.4f} "
              f"target_raw_or_rebased={traw:.4f} mates_raw_or_rebased={[round(float(v),4) for v in mraw]} mates_mean_raw_or_rebased={mraw.mean():.4f} "
              f"target_minus_mates_mean_raw_or_rebased={traw-mraw.mean():.4f}")
    assert abs(q["contrib9"]+sum(m["contrib9"] for m in mates)-q["gap_inc9"])<1e-12
    assert abs(q["contrib10"]+sum(m["contrib10"] for m in mates)-q["gap_inc10"])<1e-12
_other1013=[q for q in _all1013 if q not in _targets1013 and q not in _mates1013]
_rest1013=[q for q in _all1013 if q not in _targets1013]
for lab,grp in [("target3",_targets1013),("mates6",_mates1013),("other6_rank34batches",_other1013),("rest12",_rest1013),("all15",_all1013)]:
    c9=np.array([q["contrib9"] for q in grp]); c10=np.array([q["contrib10"] for q in grp]); c910=c9+c10
    print(f"AGG1013 group={lab} n={len(grp)} syms={[q['sym'] for q in grp]} "
          f"contrib_d9_sum={c9.sum():.4f} mean={c9.mean():.4f} med={np.median(c9):.4f} neg={int((c9<0).sum())}/{len(grp)} share_of_15_d9={c9.sum()/_tot9:.4f} "
          f"contrib_d10_sum={c10.sum():.4f} mean={c10.mean():.4f} med={np.median(c10):.4f} neg={int((c10<0).sum())}/{len(grp)} share_of_15_d10={c10.sum()/_tot10:.4f} "
          f"contrib_d9d10_sum={c910.sum():.4f} mean={c910.mean():.4f} med={np.median(c910):.4f} neg={int((c910<0).sum())}/{len(grp)} share_of_15_d9d10={c910.sum()/_tot910:.4f} "
          f"d9_share_of_group_d9d10={(c9.sum()/c910.sum() if c910.sum()!=0 else float('nan')):.4f} d10_share_of_group_d9d10={(c10.sum()/c910.sum() if c910.sum()!=0 else float('nan')):.4f}")
assert len(_mates1013)==6 and len(_other1013)==6 and len(_rest1013)==12
_approx1008(sum(q["contrib910"] for q in _targets1013)/_tot910,0.4518)
print(f"DAYORDER1013 contrib_d9_ascending={[(q['rank'],q['sym'],round(q['contrib9'],4)) for q in sorted(_all1013,key=lambda q:q['contrib9'])]}")
print(f"DAYORDER1013 contrib_d10_ascending={[(q['rank'],q['sym'],round(q['contrib10'],4)) for q in sorted(_all1013,key=lambda q:q['contrib10'])]}")



# ---- 1018: mates6 d9/d10 distribution + within-batch ranking of target diffs ----
print("CONV1018 primary=1013 cum-points contrib_d=(pick cum_inc_d-basket cum_inc_d)/3; mates6=other 2 picks in each of the 3 target batches "
      "(rank1/rank2/rank5); pairwise diff=target contrib - mate contrib (negative=target more negative than that mate); "
      "within-batch rank ascending contrib among the batch 3 picks (1=most negative); mates6 rank ascending among 6; "
      "raw/rebased separate bases; descriptive only, post-hoc worst3, no new params/rule")
_mates_by_target1018={}
for q in _targets1013:
    _mates_by_target1018[q["sym"]]=[o for o in _all1013 if o["rank"]==q["rank"] and o["sym"]!=q["sym"]]
assert [m["sym"] for q in _targets1013 for m in _mates_by_target1018[q["sym"]]]==[m["sym"] for m in _mates1013]
def _rank_asc1018(vals,v): return int(sum(x<v for x in vals))+1
for q in _targets1013:
    mates=_mates_by_target1018[q["sym"]]
    batch3=[q]+mates
    for lab,key in [("d9","contrib9"),("d10","contrib10"),("d9d10","contrib910")]:
        order=sorted(batch3,key=lambda o:o[key])
        print(f"BATCHORDER1018 target={q['sym']} rank={q['rank']} entry={q['entry']} window={lab} "
              f"ascending={[(o['sym'],round(o[key],4),'target' if o is q else 'mate') for o in order]} "
              f"target_within_batch_rank_asc={_rank_asc1018([o[key] for o in batch3],q[key])}/3 "
              f"batch_gap_inc={(q['gap_inc9'] if lab=='d9' else q['gap_inc10'] if lab=='d10' else q['gap_inc9']+q['gap_inc10']):.4f} "
              f"target_contrib={q[key]:.4f} mates_sum={sum(m[key] for m in mates):.4f} mates_mean={np.mean([m[key] for m in mates]):.4f} "
              f"mates_spread_max_minus_min={max(m[key] for m in mates)-min(m[key] for m in mates):.4f} "
              f"target_minus_mates_mean={q[key]-np.mean([m[key] for m in mates]):.4f}")
    for m in mates:
        print(f"MATE1018 target={q['sym']} rank={m['rank']} entry={m['entry']} sym={m['sym']} slot={m['slot']} "
              f"cum_d8={m['cum8']:.4f} cum_d9={m['cum9']:.4f} cum_d10={m['cum10']:.4f} "
              f"pick_inc_d9={m['pick_inc9']:.4f} contrib_d9={m['contrib9']:.4f} raw_ret_d9={m['raw9']:.4f} ld_d9={m['ld9']} "
              f"pick_inc_d10={m['pick_inc10']:.4f} contrib_d10={m['contrib10']:.4f} raw_ret_d10={m['raw10']:.4f} ld_d10={m['ld10']} "
              f"contrib_d9d10={m['contrib910']:.4f} rebased_d8_d10={m['rebased810']:.4f} "
              f"d9_share_of_own_d9d10={(m['contrib9']/m['contrib910'] if m['contrib910']!=0 else float('nan')):.4f} "
              f"share_of_mates6_d9={m['contrib9']/sum(o['contrib9'] for o in _mates1013):.4f} share_of_mates6_d10={m['contrib10']/sum(o['contrib10'] for o in _mates1013):.4f} "
              f"share_of_mates6_d9d10={m['contrib910']/sum(o['contrib910'] for o in _mates1013):.4f} "
              f"share_of_15_d9d10={m['contrib910']/_tot910:.4f} "
              f"mates6_rank_asc_d9={_rank_asc1018([o['contrib9'] for o in _mates1013],m['contrib9'])}/6 "
              f"d10={_rank_asc1018([o['contrib10'] for o in _mates1013],m['contrib10'])}/6 "
              f"d9d10={_rank_asc1018([o['contrib910'] for o in _mates1013],m['contrib910'])}/6 "
              f"among15_rank_asc_d9={_rank9[(m['rank'],m['sym'])]} d10={_rank10[(m['rank'],m['sym'])]} d9d10={_rank910[(m['rank'],m['sym'])]} "
              f"within_batch_rank_asc_d9={_rank_asc1018([o['contrib9'] for o in batch3],m['contrib9'])}/3 "
              f"d10={_rank_asc1018([o['contrib10'] for o in batch3],m['contrib10'])}/3 "
              f"d9d10={_rank_asc1018([o['contrib910'] for o in batch3],m['contrib910'])}/3 "
              f"target_minus_this_mate_d9={q['contrib9']-m['contrib9']:.4f} d10={q['contrib10']-m['contrib10']:.4f} d9d10={q['contrib910']-m['contrib910']:.4f}")
for lab,key,tot in [("d9","contrib9",_tot9),("d10","contrib10",_tot10),("d9d10","contrib910",_tot910)]:
    v=np.array([m[key] for m in _mates1013],float); tv=np.array([q[key] for q in _targets1013],float)
    order=sorted(_mates1013,key=lambda o:o[key])
    print(f"MATESDIST1018 window={lab} n=6 sum={v.sum():.4f} mean={v.mean():.4f} med={np.median(v):.4f} "
          f"min={v.min():.4f} max={v.max():.4f} range={v.max()-v.min():.4f} sd={v.std(ddof=1):.4f} "
          f"q25={np.percentile(v,25):.4f} q75={np.percentile(v,75):.4f} neg={int((v<0).sum())}/6 pos={int((v>0).sum())}/6 "
          f"share_of_15={v.sum()/tot:.4f} ascending={[(o['rank'],o['sym'],round(o[key],4)) for o in order]} "
          f"most_neg2_sum={sum(o[key] for o in order[:2]):.4f} most_neg2_share_of_mates6={sum(o[key] for o in order[:2])/v.sum():.4f} "
          f"most_neg3_share_of_mates6={sum(o[key] for o in order[:3])/v.sum():.4f} "
          f"target3_sum={tv.sum():.4f} target3_mean={tv.mean():.4f} target3_med={np.median(tv):.4f} "
          f"target_mean_minus_mates_mean={tv.mean()-v.mean():.4f} mates_mean_over_target_mean_abs={abs(v.mean()/tv.mean()):.4f}")
    for q in _targets1013:
        mv=np.array([m[key] for m in _mates_by_target1018[q["sym"]]],float)
        print(f"MATESBATCH1018 target={q['sym']} rank={q['rank']} window={lab} mates={[m['sym'] for m in _mates_by_target1018[q['sym']]]} "
              f"mates_sum={mv.sum():.4f} mates_mean={mv.mean():.4f} share_of_mates6_sum={mv.sum()/v.sum():.4f} share_of_15={mv.sum()/tot:.4f} "
              f"target_contrib={q[key]:.4f} target_share_of_batch3={(q[key]/(q[key]+mv.sum())):.4f} "
              f"target_minus_mates_mean={q[key]-mv.mean():.4f}")
# pairwise target-minus-mate diffs: 6 pairs per window, ranked
for lab,key in [("d9","contrib9"),("d10","contrib10"),("d9d10","contrib910")]:
    pairs=[(q,m,q[key]-m[key]) for q in _targets1013 for m in _mates_by_target1018[q["sym"]]]
    dv=np.array([d for _,_,d in pairs],float); order=sorted(pairs,key=lambda x:x[2])
    print(f"DIFFDIST1018 window={lab} n_pairs=6 mean={dv.mean():.4f} med={np.median(dv):.4f} min={dv.min():.4f} max={dv.max():.4f} "
          f"range={dv.max()-dv.min():.4f} sd={dv.std(ddof=1):.4f} neg_target_more_negative={int((dv<0).sum())}/6 "
          f"pos_target_less_negative={int((dv>0).sum())}/6 "
          f"ascending_target_minus_mate={[(q['sym'],m['sym'],round(d,4)) for q,m,d in order]}")
    for q in _targets1013:
        pp=[(m,q[key]-m[key]) for m in _mates_by_target1018[q["sym"]]]
        print(f"DIFFBATCH1018 target={q['sym']} rank={q['rank']} window={lab} "
              f"diffs_vs_each_mate={[(m['sym'],round(d,4)) for m,d in pp]} mean_diff={np.mean([d for _,d in pp]):.4f} "
              f"neg={int(sum(d<0 for _,d in pp))}/2 within_batch_target_rank_asc={_rank_asc1018([o[key] for o in [q]+_mates_by_target1018[q['sym']]],q[key])}/3")
# sign pattern per mate across days + concentration checks
print(f"MATESIGN1018 both_days_neg={int(sum(m['contrib9']<0 and m['contrib10']<0 for m in _mates1013))}/6 "
      f"d9_only_neg={int(sum(m['contrib9']<0 and m['contrib10']>=0 for m in _mates1013))}/6 "
      f"d10_only_neg={int(sum(m['contrib9']>=0 and m['contrib10']<0 for m in _mates1013))}/6 "
      f"neither_neg={int(sum(m['contrib9']>=0 and m['contrib10']>=0 for m in _mates1013))}/6 "
      f"mates_d9d10_all_neg={int(sum(m['contrib910']<0 for m in _mates1013))}/6 "
      f"ld_mate_days_d9={int(sum(m['ld9'] for m in _mates1013))}/6 ld_mate_days_d10={int(sum(m['ld10'] for m in _mates1013))}/6")
_approx1008(sum(m["contrib9"] for m in _mates1013),-0.0342)
_approx1008(sum(m["contrib10"] for m in _mates1013),-0.0341)
_approx1008(sum(m["contrib910"] for m in _mates1013),-0.0683)
_approx1008(sum(q["contrib910"] for q in _targets1013),-0.0872)
_approx1008(sum(q["contrib910"] for q in _targets1013)/_tot910,0.4518)
assert abs(sum(m["contrib910"] for m in _mates1013)+sum(q["contrib910"] for q in _targets1013)
           -sum((q["gap_inc9"]+q["gap_inc10"]) for q in _targets1013))<1e-12
print(f"ASSERT1018 mates6 anchors ok: mates6_d9={sum(m['contrib9'] for m in _mates1013):.4f} mates6_d10={sum(m['contrib10'] for m in _mates1013):.4f} "
      f"mates6_d9d10={sum(m['contrib910'] for m in _mates1013):.4f} target3_d9d10={sum(q['contrib910'] for q in _targets1013):.4f} "
      f"target3_share_of_15={sum(q['contrib910'] for q in _targets1013)/_tot910:.4f}")



# ---- 1023: rank1 mates2 (sh603037/sz001306) daily d1-d10 composition ----
print("CONV1023 primary=1018 cum-points contrib_d=(pick cum_inc_d-basket cum_inc_d)/3 for d=1..10 (entry-close base, entry-capital points); "
      "focus=rank1 mates2 sh603037/sz001306; same-batch target=sh605086; mates6=1018 mates6 (rank1/2/5 batches, 2 each); "
      "rest4=mates6 minus rank1 mates2; three-batch mates means=per-batch mates2 mean for rank1/rank2/rank5 and their mean (=mates6 mean, 2 each); "
      "share_d=rank1 mates2 contrib sum_d / mates6 contrib sum_d (sign-sensitive when denominator near 0); "
      "raw_ret_d separate base; descriptive only, post-hoc, trials=1, zero new params, no rule")
_inc_by_rank1023={r["rank"]:r for r in inc_rows}
_daily1023={}  # (rank,sym) -> dict with contrib[1..10], cum, raw, ld, dates
for b in worst5:
    if b["rank"] not in (1,2,5): continue
    ev=b["origin"]; en=ev["t"]+1; r=_inc_by_rank1023[b["rank"]]
    for x in b["trades"]:
        i=x["idx"]; sym=syms[i]
        pcum=np.array([0.0]+[float(Cf[en+dd,i]/Cf[en,i]-1) for dd in range(1,11)])
        pinc=np.diff(pcum)
        contrib=np.array([(pinc[dd-1]-r["kinc"][dd-1])/3 for dd in range(1,11)])
        _daily1023[(b["rank"],sym)]=dict(rank=b["rank"],sym=sym,entry=b["entry"],trig=b["trig"],slot=x["slot"],
            dates=[days[en+dd] for dd in range(1,11)],cum=pcum[1:],contrib=contrib,
            pick_inc=pinc,basket_inc=r["kinc"].copy(),batch_gap_inc=r["ginc"].copy(),
            raw=np.array([float(Cf[en+dd,i]/Cf[en+dd-1,i]-1) for dd in range(1,11)]),
            ld=np.array([int(LD[en+dd,i]) for dd in range(1,11)]),gross=float(x["gross"]))
_mates6_1023=[_daily1023[(m["rank"],m["sym"])] for m in _mates1013]
_two1023=[_daily1023[(1,"sh603037")],_daily1023[(1,"sz001306")]]
_tgt1023=_daily1023[(1,"sh605086")]
_rest4_1023=[q for q in _mates6_1023 if q["rank"]!=1]
_targets3_1023=[_daily1023[(q["rank"],q["sym"])] for q in _targets1013]
assert [q["sym"] for q in _mates6_1023]==["sh603037","sz001306","sz002951","sh603803","sz000912","sh603113"]
assert [q["sym"] for q in _rest4_1023]==["sz002951","sh603803","sz000912","sh603113"]
def _sum1023(grp): return np.sum([q["contrib"] for q in grp],axis=0)
def _mean1023(grp): return np.mean([q["contrib"] for q in grp],axis=0)
_two_sum=_sum1023(_two1023); _mates6_sum=_sum1023(_mates6_1023); _rest4_sum=_sum1023(_rest4_1023)
_batch_mates_mean1023={rk:_mean1023([q for q in _mates6_1023 if q["rank"]==rk]) for rk in (1,2,5)}
_three_batch_mean1023=np.mean([_batch_mates_mean1023[rk] for rk in (1,2,5)],axis=0)
assert np.allclose(_two_sum+_rest4_sum,_mates6_sum)
assert np.allclose(_three_batch_mean1023,_mean1023(_mates6_1023))
assert np.allclose(_two_sum+_tgt1023["contrib"],_tgt1023["batch_gap_inc"])
# exact identity: sum_d contrib = (gross - basket cum_d10)/3
for b in worst5:
    if b["rank"] not in (1,2,5): continue
    for x in b["trades"]:
        q=_daily1023[(b["rank"],syms[x["idx"]])]
        assert abs(q["contrib"].sum()-(x["gross"]-float(_inc_by_rank1023[b["rank"]]["kcum"][10]))/3)<1e-12
for q in _two1023+[_tgt1023]:
    print(f"PICK1023 rank={q['rank']} trig={q['trig']} entry={q['entry']} sym={q['sym']} slot={q['slot']} dates_d1_d10={q['dates']} "
          f"cum_d1_d10={[round(float(v),4) for v in q['cum']]} contrib_d1_d10={[round(float(v),4) for v in q['contrib']]} "
          f"pick_inc_d1_d10={[round(float(v),4) for v in q['pick_inc']]} basket_inc_d1_d10={[round(float(v),4) for v in q['basket_inc']]} "
          f"raw_ret_d1_d10={[round(float(v),4) for v in q['raw']]} ld_d1_d10={[int(v) for v in q['ld']]} ld_days={int(q['ld'].sum())}/10 "
          f"contrib_sum_d1_d10={q['contrib'].sum():.4f} contrib_d1_d5={q['contrib'][:5].sum():.4f} contrib_d6_d10={q['contrib'][5:].sum():.4f} "
          f"contrib_d9={q['contrib'][8]:.4f} contrib_d10={q['contrib'][9]:.4f} contrib_d9d10={q['contrib'][8:].sum():.4f} "
          f"neg_contrib_days={int((q['contrib']<0).sum())}/10 worst_contrib_day=d{int(np.argmin(q['contrib']))+1}({q['contrib'].min():.4f}) "
          f"best_contrib_day=d{int(np.argmax(q['contrib']))+1}({q['contrib'].max():.4f}) gross10={q['gross']:.4f}")
for dd in range(1,11):
    j=dd-1; a,b2=_two1023[0]["contrib"][j],_two1023[1]["contrib"][j]; t=_tgt1023["contrib"][j]
    print(f"DAY1023 d={dd} date_rank1={_two1023[0]['dates'][j]} sh603037_contrib={a:.4f} sz001306_contrib={b2:.4f} "
          f"two_sum={_two_sum[j]:.4f} two_mean={_two_sum[j]/2:.4f} two_spread_abs={abs(a-b2):.4f} "
          f"sh605086_contrib={t:.4f} two_mean_minus_sh605086={_two_sum[j]/2-t:.4f} "
          f"sh603037_minus_sh605086={a-t:.4f} sz001306_minus_sh605086={b2-t:.4f} "
          f"rank1_batch_gap_inc={_tgt1023['batch_gap_inc'][j]:.4f} two_share_of_rank1_batch_gap={(_two_sum[j]/_tgt1023['batch_gap_inc'][j] if _tgt1023['batch_gap_inc'][j]!=0 else float('nan')):.4f} "
          f"mates6_sum={_mates6_sum[j]:.4f} mates6_mean={_mates6_sum[j]/6:.4f} two_share_of_mates6_sum={(_two_sum[j]/_mates6_sum[j] if _mates6_sum[j]!=0 else float('nan')):.4f} "
          f"rest4_sum={_rest4_sum[j]:.4f} rest4_mean={_rest4_sum[j]/4:.4f} two_mean_minus_rest4_mean={_two_sum[j]/2-_rest4_sum[j]/4:.4f} "
          f"batch_mates_mean_rank1={_batch_mates_mean1023[1][j]:.4f} rank2={_batch_mates_mean1023[2][j]:.4f} rank5={_batch_mates_mean1023[5][j]:.4f} "
          f"three_batch_mates_mean={_three_batch_mean1023[j]:.4f} two_mean_minus_three_batch_mean={_two_sum[j]/2-_three_batch_mean1023[j]:.4f} "
          f"target3_mean={_mean1023(_targets3_1023)[j]:.4f} two_mean_minus_target3_mean={_two_sum[j]/2-_mean1023(_targets3_1023)[j]:.4f} "
          f"mates6_contribs_ascending={[(q['rank'],q['sym'],round(float(q['contrib'][j]),4)) for q in sorted(_mates6_1023,key=lambda q:q['contrib'][j])]} "
          f"two_ranks_asc_in_mates6={[int(sum(o['contrib'][j]<q['contrib'][j] for o in _mates6_1023))+1 for q in _two1023]} "
          f"neg_mates6={int(sum(q['contrib'][j]<0 for q in _mates6_1023))}/6")
for lab,sl in [("d1_d5",slice(0,5)),("d6_d8",slice(5,8)),("d9",slice(8,9)),("d10",slice(9,10)),("d9d10",slice(8,10)),("d6_d10",slice(5,10)),("d1_d10",slice(0,10))]:
    two=float(_two_sum[sl].sum()); m6=float(_mates6_sum[sl].sum()); r4=float(_rest4_sum[sl].sum()); t=float(_tgt1023["contrib"][sl].sum())
    print(f"WINDOW1023 window={lab} sh603037={float(_two1023[0]['contrib'][sl].sum()):.4f} sz001306={float(_two1023[1]['contrib'][sl].sum()):.4f} "
          f"two_sum={two:.4f} two_mean={two/2:.4f} sh605086={t:.4f} two_mean_minus_sh605086={two/2-t:.4f} "
          f"sh603037_minus_sh605086={float(_two1023[0]['contrib'][sl].sum())-t:.4f} sz001306_minus_sh605086={float(_two1023[1]['contrib'][sl].sum())-t:.4f} "
          f"rank1_batch_gap_inc={float(_tgt1023['batch_gap_inc'][sl].sum()):.4f} two_share_of_rank1_batch={(two/float(_tgt1023['batch_gap_inc'][sl].sum()) if float(_tgt1023['batch_gap_inc'][sl].sum())!=0 else float('nan')):.4f} "
          f"mates6_sum={m6:.4f} mates6_mean={m6/6:.4f} two_share_of_mates6={(two/m6 if m6!=0 else float('nan')):.4f} "
          f"rest4_sum={r4:.4f} rest4_mean={r4/4:.4f} two_mean_minus_rest4_mean={two/2-r4/4:.4f} "
          f"batch_mates_mean_rank1={float(_batch_mates_mean1023[1][sl].sum()):.4f} rank2={float(_batch_mates_mean1023[2][sl].sum()):.4f} rank5={float(_batch_mates_mean1023[5][sl].sum()):.4f} "
          f"three_batch_mates_mean={float(_three_batch_mean1023[sl].sum()):.4f} two_mean_minus_three_batch_mean={two/2-float(_three_batch_mean1023[sl].sum()):.4f} "
          f"target3_mean={float(_mean1023(_targets3_1023)[sl].sum()):.4f} mates6_by_pick={[(q['rank'],q['sym'],round(float(q['contrib'][sl].sum()),4)) for q in _mates6_1023]}")
print(f"AGG1023 two_contrib_d1_d10={[round(float(v),4) for v in _two_sum]} mates6_contrib_d1_d10={[round(float(v),4) for v in _mates6_sum]} "
      f"two_share_of_mates6_d1_d10={[round(float(_two_sum[j]/_mates6_sum[j]),4) if _mates6_sum[j]!=0 else float('nan') for j in range(10)]} "
      f"two_neg_sum_days={int((_two_sum<0).sum())}/10 mates6_neg_sum_days={int((_mates6_sum<0).sum())}/10 "
      f"two_mean_minus_sh605086_d1_d10={[round(float(_two_sum[j]/2-_tgt1023['contrib'][j]),4) for j in range(10)]} "
      f"two_mean_more_negative_than_sh605086_days={int(sum(_two_sum[j]/2<_tgt1023['contrib'][j] for j in range(10)))}/10 "
      f"sh603037_more_negative_than_sh605086_days={int(sum(_two1023[0]['contrib'][j]<_tgt1023['contrib'][j] for j in range(10)))}/10 "
      f"sz001306_more_negative_than_sh605086_days={int(sum(_two1023[1]['contrib'][j]<_tgt1023['contrib'][j] for j in range(10)))}/10 "
      f"two_mean_more_negative_than_rest4_mean_days={int(sum(_two_sum[j]/2<_rest4_sum[j]/4 for j in range(10)))}/10 "
      f"two_mean_more_negative_than_three_batch_mean_days={int(sum(_two_sum[j]/2<_three_batch_mean1023[j] for j in range(10)))}/10 "
      f"worst_two_sum_day=d{int(np.argmin(_two_sum))+1}({_two_sum.min():.4f}) best_two_sum_day=d{int(np.argmax(_two_sum))+1}({_two_sum.max():.4f})")
_approx1008(float(_two_sum[8]),-0.0173); _approx1008(float(_two_sum[9]),-0.0190); _approx1008(float(_two_sum[8:].sum()),-0.0363)
_approx1008(float(_mates6_sum[8:].sum()),-0.0683); _approx1008(float(_two_sum[8:].sum()/_mates6_sum[8:].sum()),0.5306)
_approx1008(float(_two1023[0]["contrib"].sum()),-0.0298); _approx1008(float(_two1023[1]["contrib"].sum()),-0.0406)
_approx1008(float(_tgt1023["contrib"].sum()),-0.0464)
print(f"ASSERT1023 rank1 mates2 anchors ok: two_d9={_two_sum[8]:.4f} two_d10={_two_sum[9]:.4f} two_d9d10={_two_sum[8:].sum():.4f} "
      f"mates6_d9d10={_mates6_sum[8:].sum():.4f} two_share_d9d10={_two_sum[8:].sum()/_mates6_sum[8:].sum():.4f} "
      f"two_d1_d10={_two_sum.sum():.4f} mates6_d1_d10={_mates6_sum.sum():.4f} two_share_d1_d10={_two_sum.sum()/_mates6_sum.sum():.4f} "
      f"sh603037_sum={_two1023[0]['contrib'].sum():.4f} sz001306_sum={_two1023[1]['contrib'].sum():.4f} sh605086_sum={_tgt1023['contrib'].sum():.4f}")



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
print(f"EW998 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks_wfri={len(ew_w)}")
for cost in COSTS:
    eq = leg_eq[cost]; rets = eq[1:]/eq[:-1]-1
    seg = [float(np.prod(1+rets[ret_yrs <= 2023])), float(np.prod(1+rets[ret_yrs >= 2024]))]
    yrs = [float(np.prod(1+rets[ret_yrs == y])) for y in range(2021, 2027)]
    lw = weekly_wfri(eq); df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
    print(f"LEG998 panic cost={cost:.3%} term={eq[-1]:.4f} mdd={mdd(eq):.4f} ntrades={len(leg_trades)} "
          f"seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} " + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), yrs)) +
          f" weekly_t_self_wfri={tstat(lw.values):.2f} vsEW_t_wfri={tstat((df.iloc[:,0]-df.iloc[:,1]).values):.2f} nweeks={len(lw)}")
eq05 = leg_eq[0.005]; r05 = eq05[1:]/eq05[:-1]-1
roll = {f"{y}-{y+1}": float(np.prod(1+r05[(ret_yrs >= y) & (ret_yrs <= y+1)])) for y in range(2021, 2025)}
print("ROLL998 panic24m " + " ".join(f"{k}={v:.4f}" for k, v in roll.items()) + " pseudo_oos_true_oos_unverified")
def gvals(recs): return np.array([r["gross10"] for r in recs if r["gross10"] is not None], float)
for lab, recs in [("taken", taken), ("missed", missed),
                  ("seg21-23_taken", [r for r in taken if int(r["date"][:4]) <= 2023]),
                  ("seg24-26_taken", [r for r in taken if int(r["date"][:4]) >= 2024]),
                  ("seg21-23_missed", [r for r in missed if int(r["date"][:4]) <= 2023]),
                  ("seg24-26_missed", [r for r in missed if int(r["date"][:4]) >= 2024])]:
    g = gvals(recs); curve = np.concatenate([[1.0], np.cumprod(1+g-0.005)]) if len(g) else np.array([np.nan])
    print(f"CTX998 {lab} n_events={len(recs)} n_ret={len(g)} basket_net05_mean={(g.mean()-0.005 if len(g) else float('nan')):.4f} "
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
for _r, _exp in zip(gap_rows, [-0.1168,-0.0188,-0.0639,-0.0146,-0.0451]):
    approx(_r["gap"], _exp)
assert len(allgap) >= 39
print(f"ASSERT998 all passed: events79 taken42 missed37 leg_trades120 closed_batches41 full3=39 chains20 term2.4369/2.2082/1.8118 mdd05=-0.3672 EW=1.3572 "
      f"worst5_entry={[b['entry'] for b in worst5]} worst5_net05_mean={[round(b['net05_mean'],4) for b in worst5]} aligned_unique={len(union)}")
print("TRIALS998 trials=1 descriptive worst5 batch-minus-origin-basket gap decomposition only, "
      "0 new parameters, 0 search, no rule proposed, slot/hold unchanged; legs/basket inherited 993/988/983/979/964/965, panel 942 ext; "
      "hist ~15000 param sets selection bias not removed")
print("NOTE998 batch equal-slot mean vs ~2800-name EW basket: different capital/concentration, windows overlap, "
      "diffs are not executable add-slot/switch returns; gap decomposition is accounting identity, not causal attribution to score; "
      "event-compound ignores overlap/capital lock; 2026-12-09..11 isST placeholder False/amount NaN unverified; "
      "delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; "
      "basket EW real impact unverified; codes are paper backtest names, not holdings. Paper only, no orders.")
for _r,_exp in zip(inc_rows,[-0.0881,-0.0100,-0.0906,-0.0197,-0.0326]):
    approx(_r["inc"],_exp)
assert len(allinc)==39 and int((incs<0).sum())==5
print(f"ASSERT1003 all passed: 998 reconciliation above; worst5 increments={[round(float(v),4) for v in incs]} all39_context_n={len(allinc)}")
print("TRIALS1003 trials=1 descriptive worst5 d6-d10 gap-formation path only, 0 new parameters, 0 search, no hold/rule change; "
      "engine/basket inherited 998/993/988/983/979/964/965, panel 942 ext; hist ~15000 param sets selection bias not removed")
print("NOTE1003 cum-points increments are entry-capital points, rebased d5-d10 is a different base; batch 3 names vs ~2800 EW basket, "
      "diffs not executable switch/hold returns; post-hoc worst5; 2026-12-09..11 isST placeholder/amount unverified; delisted final-crash, "
      "dividend, slippage, basket impact unverified; codes are paper backtest names, not holdings. Paper only, no orders.")
print(f"ASSERT1008 all passed: 1003 reconciliation above; d9_sum={_g9.sum():.4f} d10_sum={_g10.sum():.4f} d9d10_sum={_g910.sum():.4f} share_of_increment_sum={_g910.sum()/_inc.sum():.4f} all39_context_n={len(all910)} pick_contrib_sum={_c910.sum():.4f}")
print("TRIALS1008 trials=1 descriptive worst5 d9+d10 formation composition only, 0 new parameters, 0 search, no hold/rule change; engine/basket inherited 1003/998/993/988/983/979/964/965, panel 942 ext; hist ~15000 param sets selection bias not removed")
print("NOTE1008 cum-points increments are entry-capital points, rebased d8-d10 is a different base; batch 3 names vs ~2800 EW basket, diffs not executable switch/hold returns; post-hoc worst5; 2026-12-09..11 isST placeholder/amount unverified; delisted final-crash, dividend, slippage, basket impact unverified; codes are paper backtest names, not holdings. Paper only, no orders.")
print(f"ASSERT1013 all passed: 1008 reconciliation above; targets={[q['sym'] for q in _targets1013]} contrib_d9d10={[round(q['contrib910'],4) for q in _targets1013]} target3_sum={sum(q['contrib910'] for q in _targets1013):.4f} share_of_15={sum(q['contrib910'] for q in _targets1013)/_tot910:.4f} mates_n={len(_mates1013)} all15_d9={_tot9:.4f} d10={_tot10:.4f} d9d10={_tot910:.4f}")
print("TRIALS1013 trials=1 descriptive worst3 d9/d10 daily composition vs same-batch mates only, 0 new parameters, 0 search, no hold/rule change; engine/basket inherited 1008/1003/998/993/988/983/979/964/965, panel 942 ext; hist ~15000 param sets selection bias not removed")
print("NOTE1013 cum-points contrib are entry-capital points, raw/rebased are different bases; 3 post-hoc worst picks vs mates, diffs not executable switch/hold returns; 2026-12-09..11 isST placeholder/amount unverified; delisted final-crash, dividend, slippage, basket impact unverified; codes are paper backtest names, not holdings. Paper only, no orders.")
print("TRIALS1018 trials=1 descriptive mates6 d9/d10 distribution + within-batch diff ranking only, 0 new parameters, 0 search, no hold/rule change; engine/basket inherited 1013/1008/1003/998/993/988/983/979/964/965, panel 942 ext; hist ~15000 param sets selection bias not removed")
print("NOTE1018 cum-points contrib are entry-capital points, raw/rebased are different bases; mates6 are same-batch paper picks, diffs not executable switch/hold returns; 2026-12-09..11 isST placeholder/amount unverified; delisted final-crash, dividend, slippage, basket impact unverified; codes are paper backtest names, not holdings. Paper only, no orders.")
print("TRIALS1023 trials=1 descriptive rank1 mates2 daily d1-d10 composition only, 0 new parameters, 0 search, no hold/rule change; engine/basket inherited 1018/1013/1008/1003/998/993/988/983/979/964/965, panel 942 ext; hist ~15000 param sets selection bias not removed")
print("NOTE1023 cum-points contrib are entry-capital points, raw returns are a different base; shares sign-sensitive when mates6 daily sum near 0 or positive; post-hoc mates2 vs mates6/target, diffs not executable switch/hold returns; 2026-12-09..11 isST placeholder/amount unverified; delisted final-crash, dividend, slippage, basket impact unverified; codes are paper backtest names, not holdings. Paper only, no orders.")
print("DONE1023")
