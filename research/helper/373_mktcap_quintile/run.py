#!/usr/bin/env python3
"""Item 373: strategy-62 split by float-cap-proxy quintile (Q1 smallest..Q5 largest).

62 engine/data identical to items 317/341/351 (same-calibre comparability):
cold picks signal t-1 (G1 r20 pct>0.6 & G2 amt20 pct<=0.2 & G3 off60 pct<=0.2
among eligible) + G4 gate (main-board EQW level above 20d MA on entry day t),
entry t close (eligible/traded/not sealed limit-up), hold 10 trading days close
sell (sealed limit-down/suspension defer), 8 slots equal weight, seeds 0..29
paired, round-trip costs 0.25/0.5/1%, window 2021-01-04..2026-11-30.
Universe: main board incl delisted, PIT isST excluded daily, listed>=120d,
close>=3, no |R|>25% prior 60d.
WARNING (item 348): this legacy calibre contains same-day misalignment --
G4 gate and elig[t] use entry-day t close information while buying at t close;
NOT executable as-is. Legacy anchor 2.535 (0.5%) is inflated; clean-calibre
entry finals were 1.722-1.965 (348). Kept only for same-calibre comparison
across quintiles; do not read any final here as attainable.

Market cap: NO point-in-time total/float cap or share-count field in any local
npz under ~/workspace/18w-work (checked 2026-12-12 in 351). Proxy frozen from
317/351: float cap ~= amt/(turn/100), amt=daily_bs amount CNY, turn=daily_bs
turnover %, both on SIGNAL day t-1. Official float cap UNVERIFIED; do NOT read
proxy as true market cap. Quintile = proxy percentile within signal-day
eligible main-board universe (elig & cap_ok that day) -- point-in-time, no
full-sample/future quantiles. Q1: pct<=0.2, Q2: 0.2<pct<=0.4, Q3: 0.4-0.6,
Q4: 0.6-0.8, Q5: pct>0.8.
Arms: base_all + Q1..Q5 (main); variants V1 bottom10, V2 band10-20,
V3 Q1+Q2(<=0.4), V4 Q3-Q5(>0.4), V5 Q1 with K=4 slots; control RAND_ELIG =
random picks from entry-day eligible main board (same gate/slots/hold/seeds);
plus event-level (all candidate-days, no slot limit) by quintile.
Trials: 12 portfolio arms x 3 costs = 36 cells, no parameter search.
Paper only, no orders.
"""
import hashlib, os, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
FILES = [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/turn_aligned_v2.npz"]
for f in FILES:
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}", flush=True)
d = np.load(FILES[0], allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(FILES[1], allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
tu = np.load(FILES[2], allow_pickle=True)
assert list(tu["days"]) == days and list(tu["syms"]) == syms
TURN = tu["turn"].astype(float)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
pr20, pamt, poff = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
mask = elig & (pr20 > 0.6) & (pamt <= 0.2) & (poff <= 0.2)
cap_ok = np.isfinite(AMT_BS) & (AMT_BS > 0) & np.isfinite(TURN) & (TURN > 0)
FCAP = np.where(cap_ok, AMT_BS/(TURN/100.0), np.nan)
cap_pct = pct(np.log(np.where(cap_ok, FCAP, np.nan)), elig & cap_ok)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) gate_open_entry_days={int(above[S:E].sum())}/{(E-S)}")
print(f"FUNNEL main={int(main.sum())}/{N} elig_stockdays_window={int(elig[S:E].sum())} "
      f"cold_mask_stockdays_window={int(mask[S:E].sum())} isST_stockdays_main_window={int((ISST[S:E] & main).sum())}")

# arm = (tag, lo, hi, K) keep candidates with lo < cap_pct[t-1] <= hi; base lo=-1,hi=2
ARMS = [("base_all", -1, 2, 8),
        ("Q1_le20", -1, 0.2, 8), ("Q2_20_40", 0.2, 0.4, 8), ("Q3_40_60", 0.4, 0.6, 8),
        ("Q4_60_80", 0.6, 0.8, 8), ("Q5_gt80", 0.8, 2, 8),
        ("V1_bottom10", -1, 0.1, 8), ("V2_band10_20", 0.1, 0.2, 8),
        ("V3_Q1Q2_le40", -1, 0.4, 8), ("V4_Q3Q5_gt40", 0.4, 2, 8),
        ("V5_Q1_K4", -1, 0.2, 4)]
cand_counts = {tag: 0 for tag, *_ in ARMS}; cand_missing = 0; cand_tot = 0
cand_fcap = {tag: [] for tag, *_ in ARMS}
events = []  # (t_entry, i, quintile, gross_ret_10d_deferred)
for t in range(S, E):
    if not above[t]: continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    cand_tot += len(idx)
    for i in idx:
        cp = cap_pct[t-1, i]
        if not np.isfinite(cp): cand_missing += 1
        for tag, lo, hi, K in ARMS:
            if lo < (cp if np.isfinite(cp) else -9) <= hi or (tag == "base_all"):
                cand_counts[tag] += 1
                if np.isfinite(FCAP[t-1, i]): cand_fcap[tag].append(FCAP[t-1, i])
        if np.isfinite(cp):
            q = min(int(cp*5)+1, 5)
            ex = t+10
            while ex < E and not (traded[ex, i] and not dnS[ex, i]): ex += 1
            events.append((t, int(i), q, P[ex, i]/P[t, i]-1, ex))
for tag, lo, hi, K in ARMS:
    v = np.array(cand_fcap[tag])
    print(f"CAND {tag} n={cand_counts[tag]} share_of_base={cand_counts[tag]/max(cand_tot,1):.4f} "
          f"fcap_proxy_med={np.median(v):.3g} p10={np.percentile(v,10):.3g} p90={np.percentile(v,90):.3g}" if len(v)
          else f"CAND {tag} n={cand_counts[tag]} fcap=NA")
print(f"CAND total_base={cand_tot} cap_missing={cand_missing}")
v = FCAP[S:E][elig[S:E] & cap_ok[S:E]]
print(f"FCAP_PROXY eligible main-board stock-days: n={len(v)} p10={np.percentile(v,10):.3g} med={np.median(v):.3g} p90={np.percentile(v,90):.3g}")
# quintile cut values (proxy CNY) at window start/mid/end signal days, PIT universe
for lab, tt in (("2021-mid", S+130), ("2024-01", days.index(next(x for x in days if x >= "2024-01-02"))), ("2026-11", E-1)):
    vv = FCAP[tt][elig[tt] & cap_ok[tt]]
    print(f"QUINTILE_CUTS {lab} day={days[tt]} n_elig={len(vv)} cuts20/40/60/80=" +
          "/".join(f"{np.percentile(vv,q):.3g}" for q in (20,40,60,80)))

def run(lo=-1, hi=2, K=8, Hd=10, costs=(0.0025, 0.005, 0.01), nsim=30, start=S, end=E, rand_elig=False):
    cold = [None]*T
    for t in range(start, end):
        if rand_elig:
            idx = np.where(elig[t] & traded[t] & ~luS[t])[0]
        else:
            idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
            if not (lo == -1 and hi == 2):
                idx = np.array([i for i in idx if np.isfinite(cap_pct[t-1, i]) and lo < cap_pct[t-1, i] <= hi], dtype=int)
        if len(idx): cold[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; occ = np.zeros((nsim, end-start+1))
    for k in range(nsim):
        rngc = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1+r-np.array(costs)); hold[j] = -1; tl += 1
            if t < end and above[t] and cold[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cold[t] if i not in held]
                    if cl:
                        pick = list(rngc.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            vv = cap.copy()
            for j in range(K):
                if hold[j] >= 0: vv[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = vv.sum(0); occ[k, t-start] = sum(1 for h in hold if h >= 0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = tl
        curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ)

def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")

res = {}
for tag, lo, hi, K in ARMS:
    o = run(lo, hi, K); res[tag] = o
    for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
        print(f"FULL {tag} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}", flush=True)
o = run(rand_elig=True); res["RAND_ELIG"] = o
for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
    print(f"FULL RAND_ELIG cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}", flush=True)

dd = np.array(days[S:E+1])
for tag in [a[0] for a in ARMS] + ["RAND_ELIG"]:
    cur = res[tag]['curves'][:, :, 1]; yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        i0 = max(idx[0]-1, 0); rr = cur[:, idx[-1]]/cur[:, i0]-1 if y > 2021 else cur[:, idx[-1]]-1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    print(f"YEARLY {tag} 0.5% med/p10: {yr}")

for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    for tag, lo, hi, K in ARMS[:6]:
        o = run(lo, hi, K, start=s0, end=e0)
        print(f"SEGMENT {seg} {tag} standalone: " +
              " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"])) +
              f" occ_mean={o['occ'].mean():.2f}", flush=True)

# rolling 2y standalone windows (pseudo-OOS: params full-sample, no refit)
for a, b in (("2021-01-04","2022-12-30"),("2022-01-04","2023-12-29"),("2023-01-03","2024-12-31"),
             ("2024-01-02","2025-12-31"),("2025-01-02","2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    for tag, lo, hi, K in (ARMS[0], ARMS[1], ARMS[2]):
        o = run(lo, hi, K, start=s0, end=e0)
        print(f"ROLL2Y {days[s0]}..{days[e0]} {tag} 0.5%: {summ(o,1)} occ_mean={o['occ'].mean():.2f}", flush=True)

def weekly(o, ci=1):
    cur = o['curves'][:, :, ci]; out = {}
    lr = np.diff(np.log(np.maximum(cur, 1e-12)), axis=1)
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        out[key] = out.get(key, 0)+lr[:, i]
    return np.array([out[k] for k in sorted(out)])
wb = weekly(res["base_all"]); wr = weekly(res["RAND_ELIG"])
wk = {}
for i, x in enumerate(dd[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]; wk[key] = wk.get(key, 0)+mret[S+1+i]
br = np.array([wk[k] for k in sorted(wk)])
for tag in [a[0] for a in ARMS] + ["RAND_ELIG"]:
    w = weekly(res[tag])
    t1, p1 = stats.ttest_1samp(w.mean(1)-br, 0)
    line = f"WEEKLY {tag} vs EQW: n={len(br)} mean_diff={np.mean(w.mean(1)-br):.5f} t={t1:.2f} p={p1:.4f}"
    if tag != "base_all":
        t2, p2 = stats.ttest_1samp(w.mean(1)-wb.mean(1), 0)
        line += f" | vs base: mean_diff={np.mean(w.mean(1)-wb.mean(1)):.5f} t={t2:.2f} p={p2:.4f}"
        if tag != "RAND_ELIG":
            t3, p3 = stats.ttest_1samp(w.mean(1)-wr.mean(1), 0)
            line += f" | vs RAND_ELIG: mean_diff={np.mean(w.mean(1)-wr.mean(1)):.5f} t={t3:.2f} p={p3:.4f}"
    print(line)
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")

# event layer: all candidate-days, 10d deferred exit, net of 0.5%
ev = pd.DataFrame(events, columns=["t", "i", "q", "gross", "ex"])
ev["net"] = ev["gross"] - 0.005
ev["year"] = [int(days[t][:4]) for t in ev["t"]]
for q in range(1, 6):
    g = ev[ev.q == q]["net"]
    if len(g) == 0:
        print(f"EVENT Q{q} n=0"); continue
    tstat, pval = stats.ttest_1samp(g, 0)
    print(f"EVENT Q{q} n={len(g)} mean_net={g.mean():.4f} med={g.median():.4f} win={(g>0).mean():.3f} "
          f"p10={g.quantile(.1):.4f} p90={g.quantile(.9):.4f} t_vs0={tstat:.2f} p={pval:.4f} "
          f"seg21_23_mean={ev[(ev.q==q)&(ev.year<=2023)]['net'].mean():.4f} n21_23={int(((ev.q==q)&(ev.year<=2023)).sum())} "
          f"seg24_26_mean={ev[(ev.q==q)&(ev.year>=2024)]['net'].mean():.4f} n24_26={int(((ev.q==q)&(ev.year>=2024)).sum())}")
for q in range(1, 6):
    g = ev[ev.q == q]
    if len(g):
        print(f"EVENT_YEAR Q{q} mean_net by year: " +
              str({int(y): (round(float(x['net'].mean()),4), len(x)) for y, x in g.groupby('year')}))
def show(row, lab):
    t, i, q = int(row.t), int(row.i), int(row.q)
    print(f"{lab} entry={days[t]} sym={syms[i]} Q{q} cap_pct={cap_pct[t-1,i]:.3f} "
          f"fcap_proxy={FCAP[t-1,i]:.3g} entry_close={Cf[t,i]:.2f} exit={days[int(row.ex)]} "
          f"gross={row.gross:.4f} net05={row.net:.4f} pr20={pr20[t-1,i]:.3f} pamt20={pamt[t-1,i]:.3f} poff60={poff[t-1,i]:.3f}")
print("BEST10 event candidate-days (net 0.5%):")
for _, r in ev.nlargest(10, "net").iterrows(): show(r, "BEST")
print("WORST10 event candidate-days (net 0.5%):")
for _, r in ev.nsmallest(10, "net").iterrows(): show(r, "WORST")
# de-duplicated best/worst (one per symbol, first occurrence of extreme)
evd = ev.sort_values("net", ascending=False).drop_duplicates("i")
print("BEST10 dedup-by-symbol:")
for _, r in evd.head(10).iterrows(): show(r, "BESTD")
print("WORST10 dedup-by-symbol:")
evw = ev.sort_values("net").drop_duplicates("i")
for _, r in evw.head(10).iterrows(): show(r, "WORSTD")
print(f"TRIALS 12 portfolio arms (base+Q1-5+V1-5+RAND_ELIG) x 3 costs = 36 cells + event layer 5 quintiles, "
      f"no search. Elapsed {time.time()-t0:.0f}s. NOTE: legacy calibre contains 348 same-day misalignment "
      f"(gate/elig use t close, buy t close) -- finals NOT attainable, quintile comparison only; "
      f"float-cap proxy amt/(turn/100) signal-day PIT quintile, official cap 未核实; "
      f"thin quintiles differ in occupancy (cash drag); close-fill slippage 未核实; "
      f"weekly/event t has 10d-hold overlap, significance optimistic; paper only.")
