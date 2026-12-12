#!/usr/bin/env python3
"""988 panic 2024-01-22 batch three-slot per-trade composition, descriptive
only, trials=1. Reuses helper983 engine exactly (79 events = taken42 +
missed37; panel helper942 ext to 2026-12-11; panic dn965>=50 == nDN>=50
asserted; leg 964/945 P1 frozen: next-day CLOSE entry, 3 slots, hold10
close exit with LD delay, picks lowest (r20 pct + vr pct) among
main&valid&~ISST&Cf>=3 at trigger, filtered finite C / R<0.095 at entry,
not already held; exits before entry attempt each day).
988 focus inverts 983: the locking batch itself (trigger 2024-01-22,
entry 2024-01-23, picks sh603037/sz001306/sh605086 asserted, exit
2024-02-06, single net05 approx -0.2303/-0.2629/-0.2801 asserted) --
per-trade entry/exit closes, trigger-day score components, daily close
path, batch equal-slot aggregates, rank among closed entry batches /
closed trades -- contrasted with (a) its own origin basket (965
composition EW, t+1 close -> t+11 close, same window as the batch) and
(b) the 5 missed events it locked out (2024-01-29..02-02, basket hypo
same timing, net05=gross10-0.005). Basket/event-compound figures ignore
overlap and capital lock: descriptive only, not executable, and batch
vs missed-basket differences are NOT an add-slot/switch opportunity
return (different capital, overlapping windows). Zero new params, zero
search, no rule proposed. Paper only, no orders."""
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
print(f"TRIGDEF988 divergent_days={div} nDN_events={sum(nDN[t]>=50 for t in range(A,B))} dn965_events={sum(dn965[t]>=50 for t in range(A,B))}")
print("CONV988 event=dn965>=50(==nDN>=50 asserted); batch=2024-01-22 trigger taken full3, entry 2024-01-23 close, "
      "3 slots hold10 close exit LD-delay; missed5=2024-01-29..02-02 free0 events locked by this batch (983); "
      "basket=965 composition EW hypo t+1 close->t+11 close (Cf ffill, no basket LD delay), net05=gross10-0.005; "
      "batch_vs_basket diffs descriptive only, different capital/overlapping windows, not executable opportunity return; cost main 0.5%")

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
print(f"EVENTS988 total={len(events)} taken={len(taken)} missed_free0={len(missed)} leg_trades_closed={len(leg_trades)} "
      f"picks_total={sum(len(r['picks']) for r in events)}")

# ---- 988 focus batch ----
trig = di["2024-01-22"]; en = trig+1
origin = [r for r in events if r["date"] == "2024-01-22"][0]
batch_syms = ["sh603037", "sz001306", "sh605086"]
assert origin["picks"] == batch_syms and origin["free"] == 3 and not origin["missed"], origin
assert origin["en"] == "2024-01-23" and origin["dn"] == 107 and origin["nb"] == 2821
btr = sorted([x for x in leg_trades if x["ent"] == en and syms[x["idx"]] in batch_syms], key=lambda x: x["slot"])
assert [syms[x["idx"]] for x in btr] == batch_syms and len(btr) == 3
assert all(days[x["exit"]] == "2024-02-06" and x["exit"]-x["ent"] == 10 for x in btr)
exp_net05 = [-0.2303, -0.2629, -0.2801]
for x, e in zip(btr, exp_net05):
    assert abs((x["gross"]-0.005)-e) < 6e-5, (syms[x["idx"]], x["gross"]-0.005, e)

# trigger-day score components (same U/qr as panic_picks)
U = main & valid[trig] & ~ISST[trig] & (Cf[trig] >= 3) & np.isfinite(r20[trig]) & np.isfinite(vr[trig])
def qr988(X):
    out = np.full(N, np.nan); idx = np.where(U & np.isfinite(X))[0]
    out[idx] = (np.argsort(np.argsort(X[idx]))+0.5)/len(idx); return out, len(idx)
qr_r, nU = qr988(r20[trig]); qr_v, _ = qr988(vr[trig])
score = qr_r+qr_v
rank_all = {int(i): k+1 for k, i in enumerate(np.argsort(np.where(U, score, np.inf)))}
pool_order = panic_picks(trig)
print(f"BATCH988 trigger=2024-01-22 dn={origin['dn']} entry={origin['en']} free=3 picks={batch_syms} "
      f"origin_nb={origin['nb']} origin_basket_gross10={origin['gross10']:.4f} origin_basket_net05={origin['gross10']-0.005:.4f} "
      f"origin_basket_gross5_965={origin['gross5']:.4f} origin_basket_exit11={origin['exit11']} score_universe_n={nU}")
for x in btr:
    i = x["idx"]; s = syms[i]
    print(f"TRADE988 slot={x['slot']} sym={s} trig_close={Cf[trig,i]:.4f} entry={days[x['ent']]} entry_close={Cf[x['ent'],i]:.4f} "
          f"entry_day_R={R[x['ent'],i]:.4f} sched_exit={days[x['ent']+10]} actual_exit={days[x['exit']]} exit_close={Cf[x['exit'],i]:.4f} "
          f"hold_td={x['exit']-x['ent']} ld_delay_td={x['exit']-(x['ent']+10)} gross={x['gross']:.4f} "
          f"net025={x['gross']-0.0025:.4f} net05={x['gross']-0.005:.4f} net10={x['gross']-0.01:.4f} "
          f"vs_origin_basket_gross_diff={x['gross']-origin['gross10']:.4f} entcap_slot={x['entcap']:.4f} "
          f"trig_r20={r20[trig,i]:.4f} trig_r20_pct={qr_r[i]:.4f} trig_vr={vr[trig,i]:.4f} trig_vr_pct={qr_v[i]:.4f} "
          f"trig_score={score[i]:.4f} score_rank_in_U={rank_all[i]} pool_pos={pool_order.index(i)+1} "
          f"trig_isST={bool(ISST[trig,i])} entry_isST={bool(ISST[x['ent'],i])} exit_isST={bool(ISST[x['exit'],i])} "
          f"nhist_trig={int(nhist[trig,i])}")
bg = np.array([x["gross"] for x in btr], float)
for cost in COSTS:
    print(f"BATCHAGG988 cost={cost:.3%} n=3 gross_mean={bg.mean():.4f} gross_med={np.median(bg):.4f} gross_min={bg.min():.4f} "
          f"gross_max={bg.max():.4f} gross_range={bg.max()-bg.min():.4f} net_mean={bg.mean()-cost:.4f} net_med={np.median(bg)-cost:.4f} "
          f"net_min={bg.min()-cost:.4f} net_max={bg.max()-cost:.4f} win_net={(bg>cost).mean():.4f} "
          f"equal_slot_batch_factor={1+bg.mean()-cost:.4f} sum_net={float((bg-cost).sum()):.4f} "
          f"p10_net={np.percentile(bg,10)-cost:.4f} p90_net={np.percentile(bg,90)-cost:.4f}")
print(f"BATCHVSORIGIN988 batch_gross_mean={bg.mean():.4f} origin_basket_gross10={origin['gross10']:.4f} "
      f"mean_diff={bg.mean()-origin['gross10']:.4f} per_trade_diffs={[round(float(v-origin['gross10']),4) for v in bg]} "
      f"same_window=2024-01-23..2024-02-06 basket_nb={origin['nb']} descriptive_only")
# daily close path entry..exit
for t in range(en, btr[0]["exit"]+1):
    cum = [Cf[t, x["idx"]]/Cf[en, x["idx"]]-1 for x in btr]
    dayr = [R[t, x["idx"]] if t > en else float('nan') for x in btr]
    print(f"PATH988 date={days[t]} age_td={t-en} closes={[round(float(Cf[t,x['idx']]),4) for x in btr]} "
          f"day_R={[round(float(v),4) for v in dayr]} cum_gross={[round(float(v),4) for v in cum]} "
          f"batch_ew_cum_gross={float(np.mean(cum)):.4f} batch_ew_cum_net05={float(np.mean(cum))-0.005:.4f} "
          f"any_LD={bool(any(LD[t,x['idx']] for x in btr))} any_valid_false={bool(any(not valid[t,x['idx']] for x in btr))}")
path_ew = np.array([np.mean([Cf[t, x["idx"]]/Cf[en, x["idx"]]-1 for x in btr]) for t in range(en, btr[0]["exit"]+1)])
print(f"PATHAGG988 batch_ew_cum_gross_min={path_ew.min():.4f} at={days[en+int(np.argmin(path_ew))]} "
      f"max={path_ew.max():.4f} at={days[en+int(np.argmax(path_ew))]} final={path_ew[-1]:.4f} "
      f"neg_days_of_11={(path_ew<0).sum()} worst_single_cum={min(float(Cf[t,x['idx']]/Cf[en,x['idx']]-1) for t in range(en,btr[0]['exit']+1) for x in btr):.4f}")
for x in btr:
    i = x["idx"]; cum = np.array([Cf[t,i]/Cf[en,i]-1 for t in range(en, x["exit"]+1)])
    print(f"TRADEPATH988 sym={syms[i]} cum_min={cum.min():.4f} at={days[en+int(np.argmin(cum))]} cum_max={cum.max():.4f} "
          f"at={days[en+int(np.argmax(cum))]} final={cum[-1]:.4f} ld_days_in_hold={int(sum(LD[t,i] for t in range(en+1,x['exit']+1)))} "
          f"worst_day_R={float(np.min([R[t,i] for t in range(en+1,x['exit']+1)])):.4f} "
          f"best_day_R={float(np.max([R[t,i] for t in range(en+1,x['exit']+1)])):.4f}")

# rank among closed trades and closed entry batches (descriptive)
allg = np.array([x["gross"] for x in leg_trades], float)
for x in btr:
    rk = int((allg < x["gross"]).sum())+1
    print(f"TRADERANK988 sym={syms[x['idx']]} gross={x['gross']:.4f} rank_ascending_of_{len(allg)}={rk} "
          f"pct_ascending={rk/len(allg):.4f} n_worse={int((allg<x['gross']).sum())} n_better={int((allg>x['gross']).sum())}")
from collections import defaultdict
by_ent = defaultdict(list)
for x in leg_trades: by_ent[x["ent"]].append(x)
batch_means = sorted((float(np.mean([x["gross"] for x in v])), days[k], len(v)) for k, v in by_ent.items())
full_batches = [b for b in batch_means if b[2] == 3]
for lab, lst in [("all_closed_entry_batches", batch_means), ("full3_closed_batches", full_batches)]:
    rk = [j+1 for j, b in enumerate(lst) if b[1] == "2024-01-23"][0]
    print(f"BATCHRANK988 {lab} n={len(lst)} batch_gross_mean={bg.mean():.4f} rank_ascending={rk} pct_ascending={rk/len(lst):.4f} "
          f"worst3={[(d,round(m,4),n) for m,d,n in lst[:3]]} best3={[(d,round(m,4),n) for m,d,n in lst[-3:]]} "
          f"median_batch_mean={float(np.median([b[0] for b in lst])):.4f}")
print(f"ALLTRADES988 n_closed={len(allg)} gross_mean={allg.mean():.4f} gross_med={np.median(allg):.4f} "
      f"net05_mean={allg.mean()-0.005:.4f} net05_med={np.median(allg)-0.005:.4f} win_net05={(allg>0.005).mean():.4f} "
      f"gross_min={allg.min():.4f} gross_max={allg.max():.4f}")

# ---- missed 5 contrast ----
c5dates = ["2024-01-29", "2024-01-30", "2024-01-31", "2024-02-01", "2024-02-02"]
c5 = [r for r in events if r["date"] in c5dates]
assert [r["date"] for r in c5] == c5dates and all(r["missed"] and r["free"] == 0 for r in c5)
assert [r["dn"] for r in c5] == [64, 74, 144, 53, 56]
assert all(r["held"] == batch_syms for r in c5)
for pos, r in enumerate(c5, 1):
    att = r["t"]+1
    cum = [Cf[att, x["idx"]]/Cf[en, x["idx"]]-1 for x in btr]
    print(f"MISS988 pos={pos} date={r['date']} dn={r['dn']} entry_attempt={r['en']} free={r['free']} nb={r['nb']} "
          f"basket_exit11={r['exit11']} basket_gross10={r['gross10']:.4f} basket_net05={r['gross10']-0.005:.4f} "
          f"basket_net025={r['gross10']-0.0025:.4f} basket_net10={r['gross10']-0.01:.4f} gross5_965={r['gross5']:.4f} "
          f"batch_age_td={att-en} batch_remain_td={(en+10)-att} batch_ew_cum_gross_at_attempt={float(np.mean(cum)):.4f} "
          f"batch_cum_gross={[round(float(v),4) for v in cum]} held={r['held']}")
mg = np.array([r["gross10"] for r in c5], float)
for cost in COSTS:
    curve = np.concatenate([[1.0], np.cumprod(1+mg-cost)])
    print(f"MISSAGG988 cost={cost:.3%} n=5 basket_gross_mean={mg.mean():.4f} gross_med={np.median(mg):.4f} "
          f"net_mean={mg.mean()-cost:.4f} net_med={np.median(mg)-cost:.4f} net_min={mg.min()-cost:.4f} net_max={mg.max()-cost:.4f} "
          f"win_net={(mg>cost).mean():.4f} sum_net={float((mg-cost).sum()):.4f} event_compound_term={curve[-1]:.4f} "
          f"step_mdd={float((curve/np.maximum.accumulate(curve)-1).min()):.4f} p10_net={np.percentile(mg,10)-cost:.4f} p90_net={np.percentile(mg,90)-cost:.4f}")
print(f"CONTRAST988 batch_net05_mean={bg.mean()-0.005:.4f} missed5_basket_net05_mean={mg.mean()-0.005:.4f} "
      f"missed_minus_batch_net05_mean={(mg.mean()-0.005)-(bg.mean()-0.005):.4f} "
      f"batch_net05_med={np.median(bg)-0.005:.4f} missed5_net05_med={np.median(mg)-0.005:.4f} "
      f"med_diff={(np.median(mg)-0.005)-(np.median(bg)-0.005):.4f} origin_basket_net05={origin['gross10']-0.005:.4f} "
      f"missed_minus_origin_net05_mean={(mg.mean()-0.005)-(origin['gross10']-0.005):.4f} "
      f"max_missed_share_of_missed_net05_sum={(mg.max()-0.005)/(mg-0.005).sum():.4f} "
      f"windows_batch=2024-01-23..2024-02-06 windows_missed_baskets=2024-01-30..2024-02-27 overlapping_descriptive_not_additive")
w = stats.ttest_ind(mg, bg, equal_var=False)
print(f"CONTRASTT988 missed5_basket_vs_batch3 Welch_t={w.statistic:.3f} p={w.pvalue:.4f} n_missed=5 n_batch=3 "
      f"descriptive_only_overlapping_windows_not_independent")
# refill context (next taken, brief)
nxt = [r for r in events if r["date"] == "2024-02-05"][0]
rtr = sorted([x for x in leg_trades if x["ent"] == di["2024-02-06"]], key=lambda x: x["slot"])
print(f"REFILL988 date={nxt['date']} dn={nxt['dn']} entry={nxt['en']} free={nxt['free']} picks={nxt['picks']} "
      f"basket_net05={nxt['gross10']-0.005:.4f} trades={[(syms[x['idx']],days[x['exit']],round(x['gross']-0.005,4)) for x in rtr]}")

# ---- P2 leg reconciliation + EW bench (983 verbatim) ----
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
print(f"EW988 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks_wfri={len(ew_w)}")
for cost in COSTS:
    eq = leg_eq[cost]; rets = eq[1:]/eq[:-1]-1
    seg = [float(np.prod(1+rets[ret_yrs <= 2023])), float(np.prod(1+rets[ret_yrs >= 2024]))]
    yrs = [float(np.prod(1+rets[ret_yrs == y])) for y in range(2021, 2027)]
    lw = weekly_wfri(eq); df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
    print(f"LEG988 panic cost={cost:.3%} term={eq[-1]:.4f} mdd={mdd(eq):.4f} ntrades={len(leg_trades)} "
          f"seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} " + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), yrs)) +
          f" weekly_t_self_wfri={tstat(lw.values):.2f} vsEW_t_wfri={tstat((df.iloc[:,0]-df.iloc[:,1]).values):.2f} nweeks={len(lw)}")
eq05 = leg_eq[0.005]; r05 = eq05[1:]/eq05[:-1]-1
roll = {f"{y}-{y+1}": float(np.prod(1+r05[(ret_yrs >= y) & (ret_yrs <= y+1)])) for y in range(2021, 2025)}
print("ROLL988 panic24m " + " ".join(f"{k}={v:.4f}" for k, v in roll.items()) + " pseudo_oos_true_oos_unverified")
# segment/year basket context for P2 contrast column (983 numbers recomputed)
def gvals(recs): return np.array([r["gross10"] for r in recs if r["gross10"] is not None], float)
for lab, recs in [("taken", taken), ("missed", missed),
                  ("seg21-23_taken", [r for r in taken if int(r["date"][:4]) <= 2023]),
                  ("seg24-26_taken", [r for r in taken if int(r["date"][:4]) >= 2024]),
                  ("seg21-23_missed", [r for r in missed if int(r["date"][:4]) <= 2023]),
                  ("seg24-26_missed", [r for r in missed if int(r["date"][:4]) >= 2024]),
                  ("yr2024_taken", [r for r in taken if r["date"][:4] == "2024"]),
                  ("yr2024_missed", [r for r in missed if r["date"][:4] == "2024"])]:
    g = gvals(recs); curve = np.concatenate([[1.0], np.cumprod(1+g-0.005)]) if len(g) else np.array([np.nan])
    print(f"CTX988 {lab} n_events={len(recs)} n_ret={len(g)} basket_net05_mean={(g.mean()-0.005 if len(g) else float('nan')):.4f} "
          f"net05_med={(np.median(g)-0.005 if len(g) else float('nan')):.4f} compound05={curve[-1]:.4f}")

def approx(x, y): assert abs(x-y) < 6e-5, (x, y)
assert div == [] and len(events) == 79 and len(attempts) == 79
assert len(taken) == 42 and len(missed) == 37 and len(leg_trades) == 120
approx(leg_eq[0.0025][-1], 2.4369); approx(leg_eq[0.005][-1], 2.2082); approx(leg_eq[0.01][-1], 1.8118)
approx(mdd(eq05), -0.3672); approx(ew[-1], 1.3572)
assert [syms[x["idx"]] for x in btr] == batch_syms
assert all(days[x["ent"]] == "2024-01-23" and days[x["exit"]] == "2024-02-06" for x in btr)
for x, e in zip(btr, exp_net05): approx(x["gross"]-0.005, e)
approx(float(mg.mean()-0.005), 0.0647); approx(float(origin["gross10"]-0.005), -0.1410)
print(f"ASSERT988 all passed: events79 taken42 missed37 leg_trades120 term2.4369/2.2082/1.8118 mdd05=-0.3672 EW=1.3572 "
      f"batch={batch_syms} entry=2024-01-23 exit=2024-02-06 net05={[round(float(x['gross']-0.005),4) for x in btr]} "
      f"missed5={c5dates} dn={[r['dn'] for r in c5]} missed5_basket_net05_mean={mg.mean()-0.005:.4f}")
print("TRIALS988 trials=1 descriptive 2024-01-22 batch three-slot per-trade composition vs missed5 basket only, "
      "0 new parameters, 0 search, no rule proposed, slot/hold unchanged; legs/basket inherited 983/964/965, panel 942 ext; "
      "hist ~15000 param sets selection bias not removed")
print("NOTE988 batch 3 single names vs ~2800-name EW basket: different capital/concentration, windows overlap, "
      "diffs are not executable add-slot/switch returns; event-compound ignores overlap/capital lock; "
      "2026-12-09..11 isST placeholder False/amount NaN unverified; delisted final-crash completeness unverified; "
      "dividend adjustment unverified; slippage beyond fixed cost unverified; basket EW real impact unverified; "
      "codes are paper backtest names, not holdings. Paper only, no orders.")
print("DONE988")
