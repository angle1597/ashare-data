#!/usr/bin/env python3
"""Item 355: 62 delisting exposure within 60 trading days after entry.

MANIFEST (frozen before run):
- 62 baseline identical to 341/334: universe main board incl delisted, PIT
  isST excluded, listed>=120d, close>=3, no |R|>25% prior 60d; G1 r20 pct>0.6,
  G2 amt20 pct<=0.2, G3 off60 pct<=0.2 (signal t-1); G4 main-board EW level
  >20d MA on entry day t; t close buy, hold 10d, 8 slots, seeds 0..29,
  costs 0.25/0.5/1% round trip, window 2021-01-04..2026-11-30.
  Data cache_full5_v2.npz + bs_aligned_v2.npz, SHA256 printed.
- Delisting calibre (337): meta.csv status=0 & outDate non-empty, main-board
  prefix, outDate>=2021-01-01 -> 176 names; announcement-level verification
  NOT done (meta/Baostock calibre, marked unverified in report).
  Secondary calibre: last traded day in panel (traded=finite C & V>0) with no
  trade afterwards to panel end.
- Exposure: entry day t (candidate layer = candidate-days on G4-open days;
  selected layer = actual trades, 30-seed union + median seed) such that
  outDate trading-day index in (t, t+60], resp. last-trade index in (t, t+60]
  (and also [t, t+60) variants printed). List code/entry/last-trade/return.
- Loss contribution: sum of log(1+ret-cost) of exposed trades / sum over all
  trades (0.5% cost), per seed median + union. Exit-price sensitivity:
  f in {0,0.5,1} x last close applied from day after last trade (246 method),
  rerun 30 seeds x 3 costs; selection unchanged.
- Trial count: 1 rule, no parameter search. Paper only, no orders.
"""
import os, hashlib, datetime as dt, time, csv
import numpy as np, pandas as pd
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/data/meta.csv"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}", flush=True)
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
G = [elig & (pr > 0.6), elig & (pa <= 0.2), elig & (po <= 0.2)]
mask = G[0] & G[1] & G[2]
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) above={int(above[S:E].sum())} below={int((~above[S:E]).sum())}")
for i, nm in enumerate(["G1_r20>0.6", "G2_amt20<=0.2", "G3_off60<=0.2"]):
    base = elig[S-1:E-1].sum(); pas = G[i][S-1:E-1].sum()
    print(f"FUNNEL {nm}: pass={int(pas)}/{int(base)} share={pas/base:.4f} per_day={pas/(E-S-1):.1f}")
exec_t = traded & ~luS & elig
cand62 = [None]*T
for t in range(S, E):
    idx = np.where(mask[t-1] & exec_t[t])[0]
    if len(idx): cand62[t] = idx
cand_days_above = [(t, int(i)) for t in range(S, E) if above[t] and cand62[t] is not None for i in cand62[t]]
print(f"FUNNEL cand62_above_canddays={len(cand_days_above)} cand62_alldays={sum(len(c) for c in cand62 if c is not None)}")

# --- delisting calibre (337) ---
meta = list(csv.DictReader(open(f"{W}/data/meta.csv")))
sym_idx = {s: i for i, s in enumerate(syms)}
def code6(c): return c.split(".")[-1]
delist = {}  # sym index -> dict
n_status0 = n_main = n_2021 = 0
for r in meta:
    if r["status"] != "0" or not r["outDate"]: continue
    n_status0 += 1
    if code6(r["code"])[:3] not in ("600","601","603","605","000","001","002","003"): continue
    n_main += 1
    if r["outDate"] < "2021-01-01": continue
    n_2021 += 1
    # find panel sym matching code6
    for s in syms:
        if s[-6:] == code6(r["code"]):
            delist[sym_idx[s]] = dict(code=r["code"], name=r["name"], outDate=r["outDate"])
            break
print(f"FUNNEL delist meta status0_outDate={n_status0} main={n_main} outDate>=2021={n_2021} in_panel={len(delist)}")
last_trade = np.full(N, -1)
for i in range(N):
    idx = np.where(traded[:, i])[0]
    if len(idx): last_trade[i] = idx[-1]
for i, dd in delist.items():
    lt = last_trade[i]
    dd["last_trade_idx"] = int(lt); dd["last_trade_day"] = days[lt] if lt >= 0 else "none"
    dd["last_close"] = float(Cf[lt, i]) if lt >= 0 else float("nan")
    # outDate -> trading index: first day >= outDate
    dd["out_idx"] = next((t for t in range(T) if days[t] >= dd["outDate"]), T)
gaps = [dd["out_idx"]-dd["last_trade_idx"] for dd in delist.values() if dd["last_trade_idx"] >= 0]
print(f"DELIST last_trade_gap_to_outDate_tradingdays n={len(gaps)} med={np.median(gaps):.0f} p90={np.percentile(gaps,90):.0f} max={max(gaps)}")

def run_port(cand, gate, seeds, start=S, end=E, K=8, Hd=10, costs=(0.0025,0.005,0.01), Pmat=None, record=False):
    Pm = P if Pmat is None else Pmat
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    all_trades = []
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0; trades = []
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    g = Pm[t, i]/Pm[ent[j], i]-1
                    cap[j] *= (1 + g - costs); tl += 1
                    trades.append((seed, i, ent[j], t, float(g)))
                    hold[j] = -1
            if t < end and gate[t] and cand[t] is not None and len(cand[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*Pm[t, hold[j]]/Pm[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0)
        ntr[si] = tl; all_trades.append(trades)
    return dict(fin=fin, mdd=mdd, ntr=ntr, trades=all_trades)

def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")

base = run_port(cand62, above, range(30))
for ci, c in enumerate(["0.25%","0.5%","1%"]):
    print(f"BASELINE62 FULL cost={c}: {summ(base, ci)}")
for seg, a, b in (("2021-23","2021-01-04","2023-12-29"), ("2024-26","2024-01-02","2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i,x in enumerate(days) if x <= b)
    o = run_port(cand62, above, range(30), start=s0, end=e0)
    print(f"SEGMENT {seg} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(["0.25%","0.5%","1%"])))
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")

# --- exposure: candidate layer ---
def exposed(t, i, horizon=60):
    """return (out_in, last_in) booleans for delisted i, else (False,False)"""
    if i not in delist: return False, False
    dd = delist[i]
    return (t < dd["out_idx"] <= t+horizon), (t < dd["last_trade_idx"] <= t+horizon)

cand_delist = [(t,i) for t,i in cand_days_above if i in delist]
cand_exp_out = [(t,i) for t,i in cand_days_above if exposed(t,i)[0]]
cand_exp_last = [(t,i) for t,i in cand_days_above if exposed(t,i)[1]]
# also any horizon diagnostics for candidate layer
for hz in (10, 60, 120, 250):
    eo = sum(1 for t,i in cand_days_above if exposed(t,i,hz)[0])
    el = sum(1 for t,i in cand_days_above if exposed(t,i,hz)[1])
    print(f"CAND_EXPOSURE horizon={hz}d canddays={len(cand_days_above)} delist_canddays={len(cand_delist)} "
          f"share={len(cand_delist)/len(cand_days_above):.4f} uniq_delist={len(set(i for t,i in cand_delist))} "
          f"exp_outDate={eo} exp_lastTrade={el}")
# closest candidate approach to delisting
if cand_delist:
    dists = sorted((delist[i]["out_idx"]-t, delist[i]["last_trade_idx"]-t, t, i) for t,i in cand_delist)
    for do, dl_, t, i in dists[:10]:
        dd = delist[i]
        print(f"CAND_CLOSEST {syms[i]} {dd['name']} cand_day={days[t]} outDate={dd['outDate']} dist_out_td={do} "
              f"last_trade={dd['last_trade_day']} dist_last_td={dl_} fwd10_gross={P[min(t+10,E),i]/P[t,i]-1:.4f}")
    print(f"CAND_DIST_OUT min={dists[0][0]} med={np.median([x[0] for x in dists]):.0f} "
          f"DIST_LAST min={min(x[1] for x in dists)} med={np.median([x[1] for x in dists]):.0f}")

# --- exposure: selected layer ---
all_tr = [tr for trades in base["trades"] for tr in trades]
med_seed = int(np.argsort(base["fin"][:,1])[15])  # upper-median seed at 0.5%
print(f"SELECTED total_trades_30seeds={len(all_tr)} per_seed_med={int(np.median(base['ntr']))} median_seed={med_seed} "
      f"median_seed_fin0.5={base['fin'][med_seed,1]:.4f}")
for label, trs in (("UNION30", all_tr), (f"MEDSEED{med_seed}", base["trades"][med_seed])):
    dl_tr = [tr for tr in trs if tr[1] in delist]
    for hz in (10, 60, 120, 250):
        eo = [tr for tr in trs if exposed(tr[2], tr[1], hz)[0]]
        el = [tr for tr in trs if exposed(tr[2], tr[1], hz)[1]]
        print(f"SELECTED {label} horizon={hz}d ntr={len(trs)} delist_trades={len(dl_tr)} share={len(dl_tr)/len(trs):.4f} "
              f"uniq_delist={len(set(tr[1] for tr in dl_tr))} exp_outDate={len(eo)} exp_lastTrade={len(el)}")
    if dl_tr:
        dists = sorted((delist[tr[1]]["out_idx"]-tr[2], delist[tr[1]]["last_trade_idx"]-tr[2], tr) for tr in dl_tr)
        for do, dl_, tr in dists[:10]:
            seed,i,ent,ex,g = tr; dd = delist[i]
            print(f"SELECTED_CLOSEST {label} seed={seed} {syms[i]} {dd['name']} entry={days[ent]} exit={days[ex]} "
                  f"outDate={dd['outDate']} dist_out_td={do} last_trade={dd['last_trade_day']} dist_last_td={dl_} gross_ret={g:.4f}")
        print(f"SELECTED_DIST {label} dist_out min={dists[0][0]} med={np.median([x[0] for x in dists]):.0f} "
              f"dist_last min={min(x[1] for x in dists)} med={np.median([x[1] for x in dists]):.0f} "
              f"delist_trade_gross_mean={np.mean([tr[4] for tr in dl_tr]):.4f} med={np.median([tr[4] for tr in dl_tr]):.4f}")
    # exposed list (60d) - full
    eo60 = [tr for tr in trs if exposed(tr[2], tr[1], 60)[0] or exposed(tr[2], tr[1], 60)[1]]
    print(f"EXPOSED60_LIST {label} n={len(eo60)}")
    for seed,i,ent,ex,g in eo60:
        dd = delist[i]
        print(f"EXPOSED60 {label} seed={seed} {syms[i]} {dd['name']} entry={days[ent]} exit={days[ex]} "
              f"last_trade={dd['last_trade_day']} outDate={dd['outDate']} gross_ret={g:.4f}")
    # loss contribution (log, 0.5% cost): exposed60 and all-delist trades
    tot_log = sum(np.log(max(1+tr[4]-0.005, 1e-9)) for tr in trs)
    for nm, sub in (("exp60", eo60), ("all_delist", dl_tr)):
        sub_log = sum(np.log(max(1+tr[4]-0.005, 1e-9)) for tr in sub)
        print(f"LOSS_CONTRIB {label} {nm}: n={len(sub)} log_sum={sub_log:.4f} total_log={tot_log:.4f} "
              f"share_of_total_log={sub_log/tot_log if tot_log else float('nan'):.4f} "
              f"neg_log_sum={sum(min(np.log(max(1+tr[4]-0.005,1e-9)),0) for tr in sub):.4f} "
              f"total_neg_log={sum(min(np.log(max(1+tr[4]-0.005,1e-9)),0) for tr in trs):.4f}")
# per-seed exposed counts
per_seed_exp = [sum(1 for tr in base["trades"][s] if exposed(tr[2],tr[1],60)[0] or exposed(tr[2],tr[1],60)[1]) for s in range(30)]
per_seed_dl = [sum(1 for tr in base["trades"][s] if tr[1] in delist) for s in range(30)]
print(f"PER_SEED exp60 min={min(per_seed_exp)} med={np.median(per_seed_exp):.0f} max={max(per_seed_exp)} "
      f"delist_trades min={min(per_seed_dl)} med={np.median(per_seed_dl):.0f} max={max(per_seed_dl)}")

# trapped positions: exit forced at E with no trade that day, or holding crosses last trade
trapped = [tr for tr in all_tr if tr[3] == E and not traded[E, tr[1]]]
cross = [tr for tr in all_tr if tr[1] in delist and tr[2] <= delist[tr[1]]["last_trade_idx"] < tr[3]]
print(f"TRAPPED forced_exit_no_trade={len(trapped)} holding_crosses_last_trade={len(cross)}")

# --- exit-price sensitivity f x last close (246 method) ---
for f in (1.0, 0.5, 0.0):
    Pf = P.copy()
    for i, dd in delist.items():
        lt = dd["last_trade_idx"]
        if 0 <= lt < T-1:
            # scale price path after last trade: P level *= f (f=0 -> 0)
            Pf[lt+1:, i] = P[lt, i]*f if f > 0 else 0.0
    o = run_port(cand62, above, range(30), Pmat=Pf)
    print(f"EXIT_SENS f={f}: " + " | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(["0.25%","0.5%","1%"])))
print(f"TRIALS 1 rule, horizons 10/60/120/250 diagnostic, exit f 3 levels, no search. "
      f"Elapsed {time.time()-t0:.0f}s. NOTE meta outDate未公告核实; close slippage未核实; paper only.")
