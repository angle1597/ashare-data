#!/usr/bin/env python3
"""2376: cold-pool buy-slippage stress (next-day OPEN entry).

Canonical engine (2026-12-14 correction): signal day s (elig + percentiles + gate above[s]),
entry t=s+1 at open, executable = traded & O>0 & open gain <9.5%;
8 slots, seeds 0-29, hold 10 trading days, sell t+10 close
(limit-down/suspension deferred, forced at window end).
Round-trip base cost 0.5% deducted at sale. Buy slippage x:
net return = (1+r_gross)/(1+x)-1-0.005, r_gross = exit close /
entry open - 1 (adjustment-consistent via cumprod price P and
entry_open_adj = P[t-1]*O[t]/Cf[t-1]).
Daily mark-to-market uses UNSLIPPED market price; slippage+cost
settle only at sale (equity steps down on exit day).
Slippage tiers: main 0/0.3/0.6/1.0%; grid 0..2.0% step 0.1% (21 tiers)
for breakeven (median terminal=1) and vs equal-weight, linear interp.
Baseline (0 slippage) also costs 0.25/0.5/1%, weekly t vs EQW and vs
random control (mask:=elig, 0 slippage, 0.5% cost).
Selection/trades identical across slippage tiers (slippage does not
change picks). No split-half run: NOT a passing candidate claim.
Real slippage unverified; this is stress only.
Trials: 21 slippage tiers (pre-set grid, no search) + 2 extra baseline
costs + 1 random control.
"""
import os, json, hashlib, warnings, csv
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1, F2 = f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"
for f in (F1, F2):
    print(f"INPUT {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()}")
d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"eval={days[s0]}..{days[e0]} ndays={e0-s0+1}")

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
       & main & (~ISST) & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig_):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig_[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
       & (pct_within(off60, elig) <= 0.2)

# entry-day candidate lists: signal s=t-1, gate above[s]=above[t-1] (canonical)
open_gain = np.full_like(C, np.nan); open_gain[1:] = O[1:]/Cf[:-1]-1
exec_ok = traded & np.isfinite(O) & (O > 0) & (open_gain < 0.095)
def cands_of(mask_):
    cands = [None]*T; funnel = dict(sig_stockdays=0, gate_open_days=0,
        exec_stockdays=0, blocked_notexec=0, days_with_cands=0)
    for t in range(s0, e0):  # entry t; last entry e0-1, exit may force at e0
        s = t-1
        if not above[s]: continue
        funnel["gate_open_days"] += 1
        sig = np.where(mask_[s])[0]
        funnel["sig_stockdays"] += len(sig)
        idx = sig[exec_ok[t, sig]]
        funnel["exec_stockdays"] += len(idx)
        funnel["blocked_notexec"] += len(sig)-len(idx)
        if len(idx): cands[t] = idx; funnel["days_with_cands"] += 1
    return cands, funnel
cand_s, fun_s = cands_of(mask)
cand_r, fun_r = cands_of(elig)
print(f"FUNNEL_POOL elig_days_med={np.median(elig[s0:e0].sum(1)):.0f} "
      f"mask_days_med={np.median(mask[s0:e0].sum(1)):.0f} gate_days_above_s={fun_s['gate_open_days']}/{e0-s0}")
for nm, f in (("STRAT", fun_s), ("RAND", fun_r)):
    print(f"FUNNEL {nm} gate_open_days={f['gate_open_days']} sig_stockdays={f['sig_stockdays']} "
          f"exec_stockdays={f['exec_stockdays']} blocked_notexec={f['blocked_notexec']} "
          f"days_with_cands={f['days_with_cands']}")

# configs: (slippage, cost). 21 slip tiers @0.5% + baseline extra costs.
SLIPS = [round(0.001*i, 4) for i in range(21)]
CONFIGS = [(x, 0.005) for x in SLIPS] + [(0.0, 0.0025), (0.0, 0.01)]
def run(cands, configs, K=8, Hd=10, nsim=30):
    nc = len(configs); slip = np.array([c[0] for c in configs]); cost = np.array([c[1] for c in configs])
    curves = []; st = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = entries = deferred = 0
        for t in range(s0, e0+1):
            # 1) entries at open t (slots free before today; exit-today slots still busy)
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; entries += 1
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            # 2) exits at close t
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j]:
                    if (traded[t, i] and not dnS[t, i]) or t == e0:
                        r_gross = P[t, i]/ent_adj[j]-1
                        cap[j] *= 1+((1+r_gross)/(1+slip)-1-cost)
                        hold[j] = -1; ntr += 1
                    else:
                        deferred += 1
            # 3) mark at close, unslipped market price
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        curves.append(eq); st.append(dict(ntr=ntr, entries=entries, deferred=deferred))
    return np.array(curves), st

cur_s, st_s = run(cand_s, CONFIGS)
cur_r, st_r = run(cand_r, [(0.0, 0.005)])
trades_med = int(np.median([x["ntr"] for x in st_s]))
print(f"TRADES strat entries_med={np.median([x['entries'] for x in st_s]):.0f} "
      f"trades_med={trades_med} trades_min={min(x['ntr'] for x in st_s)} "
      f"trades_max={max(x['ntr'] for x in st_s)} deferred_slotdays_med={np.median([x['deferred'] for x in st_s]):.0f}")
print(f"TRADES rand entries_med={np.median([x['entries'] for x in st_r]):.0f} "
      f"trades_med={np.median([x['ntr'] for x in st_r]):.0f}")

dts = days[s0:e0+1]
eqw = np.cumprod(1+mret[s0:e0+1]); eqw_term = float(eqw[-1])
eqw_ext = np.concatenate([[1.0], eqw])
eqw_mdd = float((eqw_ext/np.maximum.accumulate(eqw_ext)-1).min())
print(f"EQW terminal={eqw_term:.4f} mdd={eqw_mdd:.4f}")

def seg_year(cur):
    segs, yrs = [], []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs.append(float(np.median(cur[:, idx[-1]]/base)))
    return segs, yrs
def summ(cur):
    fin = cur[:, -1]
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    segs, yrs = seg_year(cur)
    return dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                mdd_worst=float(mdd.min()), segs=segs, yrs=yrs)
def fmt(nm, s, tr=None):
    print(f"{nm} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
          f"mdd_med={s['mdd_med']:.4f} mdd_worst={s['mdd_worst']:.4f} trades_med={trades_med if tr is None else tr}")
    print(f"SEG {nm} 2021-23={s['segs'][0]:.4f} 2024-26={s['segs'][1]:.4f} " +
          " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(s['yrs'])))

# baseline three costs (0 slippage)
base = {}
for ci, (x, c) in enumerate(CONFIGS):
    if x == 0.0:
        base[c] = summ(cur_s[:, :, ci]); fmt(f"BASE slip=0 cost={c}", base[c])
rand = summ(cur_r[:, :, 0]); fmt("RAND slip=0 cost=0.005", rand, tr=int(np.median([x["ntr"] for x in st_r])))

# weekly t, baseline 0.5%
def wk_groups():
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
def weekly(curves):
    groups = wk_groups(); out = []
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    for k in range(len(curves)):
        out.append([ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups])
    return np.array(out), len(groups)
w, nwk = weekly(cur_s[:, :, 0]); we, _ = weekly(eqw[None, :]); we = we[0]
wr, _ = weekly(cur_r[:, :, 0])
t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(w))]
te = [stats.ttest_rel(w[k], we).statistic for k in range(len(w))]
tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(w))]
print(f"WEEKLY base nweeks={nwk} wk_mean_med={np.median(w.mean(1)):.5f} "
      f"wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} "
      f"wk_t_vsEQW_p10={np.percentile(te,10):.3f} wk_t_vsEQW_p90={np.percentile(te,90):.3f} "
      f"wk_t_vsRAND_med={np.median(tr):.3f} wk_t_vsRAND_p10={np.percentile(tr,10):.3f} "
      f"wk_t_vsRAND_p90={np.percentile(tr,90):.3f}")
print(f"DIFF base med_minus_rand={base[0.005]['med']-rand['med']:+.4f} "
      f"med_minus_eqw={base[0.005]['med']-eqw_term:+.4f}")

# slippage grid
rows = []
for i, x in enumerate(SLIPS):
    s = summ(cur_s[:, :, i]); s["slip"] = x; rows.append(s)
    print(f"SLIP {x*100:.1f}% med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
          f"mdd_med={s['mdd_med']:.4f} seg21-23={s['segs'][0]:.4f} seg24-26={s['segs'][1]:.4f} "
          f"trades_med={trades_med}")
for x in (0.0, 0.003, 0.006, 0.01):
    s = rows[SLIPS.index(x)]; fmt(f"MAIN_SLIP {x*100:.1f}%", s)

def breakeven(target):
    meds = [r["med"] for r in rows]
    for i in range(len(SLIPS)-1):
        if (meds[i]-target) >= 0 >= (meds[i+1]-target) and meds[i] != meds[i+1]:
            x = SLIPS[i] + (SLIPS[i+1]-SLIPS[i])*(meds[i]-target)/(meds[i]-meds[i+1])
            return x, f"interp between {SLIPS[i]*100:.1f}% (med={meds[i]:.4f}) and {SLIPS[i+1]*100:.1f}% (med={meds[i+1]:.4f})"
    if meds[0] < target: return None, f"already below target at 0% (med={meds[0]:.4f} target={target:.4f})"
    return None, f"still above target at 2.0% (med={meds[-1]:.4f} target={target:.4f}), breakeven >2.0% not interpolated"
be1, be1_note = breakeven(1.0)
be_eqw, be_eqw_note = breakeven(eqw_term)
print(f"BREAKEVEN terminal_med=1 slip={('%.4f%%' % (be1*100)) if be1 is not None else 'NONE_IN_GRID'} {be1_note}")
print(f"BREAKEVEN terminal_med=EQW({eqw_term:.4f}) slip={('%.4f%%' % (be_eqw*100)) if be_eqw is not None else 'NONE_IN_GRID'} {be_eqw_note}")
# also p10=1 breakeven for context (same grid, no extra trials)
meds_p10 = [r["p10"] for r in rows]
be_p10 = None
for i in range(len(SLIPS)-1):
    if meds_p10[i] >= 1 >= meds_p10[i+1] and meds_p10[i] != meds_p10[i+1]:
        be_p10 = SLIPS[i] + 0.001*(meds_p10[i]-1)/(meds_p10[i]-meds_p10[i+1]); break
print(f"BREAKEVEN_P10 p10=1 slip={('%.4f%%' % (be_p10*100)) if be_p10 is not None else 'NONE_IN_GRID'} "
      f"p10_at_0={meds_p10[0]:.4f} p10_at_2pct={meds_p10[-1]:.4f}")

with open(f"{HERE}/slippage.csv", "w", newline="") as f:
    wr_ = csv.writer(f)
    wr_.writerow(["slip_pct","med","p10","p90","mdd_med","mdd_worst","seg_2021_23","seg_2024_26",
                  "y2021","y2022","y2023","y2024","y2025","y2026","trades_med"])
    for r in rows:
        wr_.writerow([f"{r['slip']*100:.1f}", f"{r['med']:.4f}", f"{r['p10']:.4f}", f"{r['p90']:.4f}",
                      f"{r['mdd_med']:.4f}", f"{r['mdd_worst']:.4f}", f"{r['segs'][0]:.4f}",
                      f"{r['segs'][1]:.4f}"] + [f"{y:.4f}" for y in r["yrs"]] + [trades_med])
res = dict(panel=dict(T=T, N=N, main=int(main.sum()), eval=[days[s0], days[e0]], ndays=e0-s0+1),
           funnel_strat=fun_s, funnel_rand=fun_r, trades_med=trades_med,
           eqw=dict(terminal=eqw_term, mdd=eqw_mdd),
           baseline={str(c): base[c] for c in base}, rand=rand,
           weekly=dict(nweeks=nwk, t_vs0_med=float(np.median(t0)), t_vs_eqw_med=float(np.median(te)),
                       t_vs_eqw_p10=float(np.percentile(te,10)), t_vs_eqw_p90=float(np.percentile(te,90)),
                       t_vs_rand_med=float(np.median(tr)), t_vs_rand_p10=float(np.percentile(tr,10)),
                       t_vs_rand_p90=float(np.percentile(tr,90)), wk_mean_med=float(np.median(w.mean(1)))),
           slippage_grid=rows,
           breakeven=dict(terminal1=be1, terminal1_note=be1_note, vs_eqw=be_eqw,
                          vs_eqw_note=be_eqw_note, p10_1=be_p10),
           trials="21 slippage tiers pre-set grid + 2 extra baseline costs + 1 random control; no search")
json.dump(res, open(f"{HERE}/results.json", "w"), indent=1, ensure_ascii=False)
print("NOTE mark-to-market unslipped, slippage+cost settle at sale; trades identical across tiers")
print("NOTE no split-half: not a passing-candidate claim; real slippage unverified, stress only")
print("NOTE trials=21 slippage tiers (0..2.0% step 0.1%) + 2 extra baseline costs + 1 random control")
print("NOTE canonical: gate above[s]; open entry before close exit (exit-day slot not reused same day); "
      "P=cumprod(1+Rc) clipped, ent_adj=P[t-1]*O[t]/Cf[t-1], r_gross=P[exit]/ent_adj-1, "
      "net=(1+r_gross)/(1+s)-1-cost, mark unslipped settle at sale; 8 fixed slots, executable-filter first, "
      "rng=default_rng((seed,t)) shuffle seeds 0-29, hold 10d")
print("DONE")
