#!/usr/bin/env python3
"""Item 426: 62 cold-pool limit-up unfillable exclusion before/after, clean T+1.
Signal s: mask (G1 r20 pct>0.6 & G2 amt20 pct<=0.2 & G3 off60 pct<=0.2) + gate[s];
buy s+1 open, hold 10 trading days close (defer if limit-down sealed/suspended),
8 slots equal weight, seeds 0..29, costs 0.25/0.5/1%.
Entry-day three-state unfillable split (338 three-state labelling):
  SUSP            not traded on entry day (suspended/no fill, no price)
  YIZI            open>=1.095*prev close & sealed close luS & (H-L)/prev close<=0.001
                  (338 D3 one-word: label unfillable)
  OPENLU_SEALED   open limit, sealed close, not one-word (338: unknown)
  OPENLU_OPENED   open limit, not sealed close (opened intraday; open fill unknown)
  FILL            rest (label fillable at open; queue/slippage unverified)
Arms: excl_all (FILL only, headline executable) / incl_fict (all traded incl
open-limit at open price, fictional bound NOT attainable) / excl_yizi_only
(unknown states assumed fillable at open, optimistic bound) / excl_yizi_sealed
(only OPENLU_OPENED assumed fillable) / RAND_OPEN (eligible random pool).
Random same-count control: from incl_fict pool randomly drop k=n_open_lu fillable
candidate-occurrences, 40 masks x seeds 0..9, paired vs incl_fict; event-layer
random-label permutation 10000 + random-drop 10000. Bias CI: cluster bootstrap
by entry date 2000 reps. Seal/queue truth unverified (no order-book data).
Universe main-board incl delisted, PIT isST. Paper only, no orders."""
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
bs = np.load(FILES[1], allow_pickle=True); assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
tu = np.load(FILES[2], allow_pickle=True); assert list(tu["days"]) == days and list(tu["syms"]) == syms
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20] - 1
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
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5)/len(idx)
    return P
pr20, pamt, poff = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
mask = elig & (pr20 > 0.6) & (pamt <= 0.2) & (poff <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW entry {days[S]}..{days[E]} ({E-S+1} trading days) gate_open_signal_days={int(above[S-1:E-1].sum())}/{E-S}")
print(f"FUNNEL main={int(main.sum())}/{N} elig_stockdays_window={int(elig[S:E].sum())} cold_mask_stockdays_window={int(mask[S:E].sum())} isST_stockdays_main_window={int((ISST[S:E]&main).sum())}")
open_lu = np.zeros_like(traded); open_lu[1:] = traded[1:] & np.isfinite(O[1:]) & (O[1:] >= Cf[:-1]*1.095)
amp = np.full_like(C, np.nan); amp[1:] = (Hf[1:] - Lf[1:])/Cf[:-1]
yizi = open_lu & luS & (amp <= 0.001)

def state_of(e, i):
    if not traded[e, i] or not (np.isfinite(O[e, i]) and O[e, i] > 0): return "SUSP"
    if yizi[e, i]: return "YIZI"
    if open_lu[e, i]: return "OPENLU_SEALED" if luS[e, i] else "OPENLU_OPENED"
    return "FILL"

def exit_day(e, i):
    ex = e + 10
    while ex < E and not (traded[ex, i] and not dnS[ex, i]): ex += 1
    return ex

# candidate pool (entry day e, signal s=e-1)
rows = []
pool = {}   # e -> list of (i, state)
for e in range(S, E):
    s = e - 1
    if not above[s]: continue
    lst = []
    for i in np.where(mask[s])[0]:
        i = int(i); st = state_of(e, i); lst.append((i, st))
        ex = exit_day(e, i)
        rows.append(dict(e=e, i=i, state=st, year=int(days[e][:4]), sealed=bool(luS[e, i]),
            net_open=(P[ex, i]/P[e, i]*(Cf[e, i]/O[e, i]) - 1 - 0.005) if st != "SUSP" else np.nan,
            gap=(O[e, i]/Cf[s, i] - 1) if np.isfinite(O[e, i]) else np.nan, ex=ex))
    if lst: pool[e] = lst
df = pd.DataFrame(rows)
print(f"POOL n={len(df)} entry_days_with_cand={len(pool)}")
for st in ["SUSP", "YIZI", "OPENLU_SEALED", "OPENLU_OPENED", "FILL"]:
    g = df[df.state == st]
    print(f"STATE {st} n={len(g)} share={len(g)/len(df):.4f} mean_net_open_hyp={g.net_open.mean():.4f} "
          f"med={g.net_open.median():.4f} win={(g.net_open>0).mean():.3f} med_gap={g.gap.median():.4f} "
          f"sealed_close_share={g.sealed.mean():.4f}")
unf = df[df.state.isin(["YIZI", "OPENLU_SEALED", "OPENLU_OPENED"])]  # traded open-limit
fill = df[df.state == "FILL"]; susp = df[df.state == "SUSP"]
tr = df[df.state != "SUSP"]
def wilson(k, n, z=1.959964):
    if n == 0: return (np.nan, np.nan)
    p = k/n; den = 1 + z*z/n; c = (p + z*z/(2*n))/den
    h = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n))/den
    return (c-h, c+h)
for lab, k, n in [("unfillable_incl_susp", len(unf)+len(susp), len(df)),
                  ("open_lu_of_traded", len(unf), len(tr)),
                  ("yizi_of_pool", int((df.state=="YIZI").sum()), len(df)),
                  ("susp_of_pool", len(susp), len(df))]:
    lo, hi = wilson(k, n)
    print(f"SHARE_CI {lab} k={k} n={n} share={k/n:.4f} wilson95=[{lo:.4f},{hi:.4f}]")
a, b = unf.net_open, fill.net_open
ts, pv = stats.ttest_ind(a, b, equal_var=False)
print(f"EVENT_BIAS unf_n={len(a)} unf_mean={a.mean():.4f} unf_med={a.median():.4f} fill_n={len(b)} "
      f"fill_mean={b.mean():.4f} fill_med={b.median():.4f} diff_unf_minus_fill={a.mean()-b.mean():.4f} "
      f"welch_t={ts:.2f} p={pv:.4f} exclusion_bias_alltraded_minus_fill={tr.net_open.mean()-b.mean():.4f} "
      f"identity_share_x_diff={(len(a)/len(tr))*(a.mean()-b.mean()):.4f}")
for seg, cond in [("2021-23", df.year <= 2023), ("2024-26", df.year >= 2024)]:
    g = df[cond]; gu = g[g.state.isin(["YIZI","OPENLU_SEALED","OPENLU_OPENED"])]; gf = g[g.state=="FILL"]
    print(f"EVENT_SEG {seg} n={len(g)} unf_n={len(gu)} unf_share_pool={len(gu)/len(g):.4f} "
          f"susp_n={int((g.state=='SUSP').sum())} yizi_n={int((g.state=='YIZI').sum())} "
          f"unf_mean={gu.net_open.mean():.4f} fill_mean={gf.net_open.mean():.4f} "
          f"exclusion_bias={g[g.state!='SUSP'].net_open.mean()-gf.net_open.mean():.4f}")
for y, g in df.groupby("year"):
    gu = g[g.state.isin(["YIZI","OPENLU_SEALED","OPENLU_OPENED"])]
    print(f"EVENT_YEAR {int(y)} n={len(g)} unf_n={len(gu)} unf_share={len(gu)/len(g):.4f} "
          f"yizi_n={int((g.state=='YIZI').sum())} susp_n={int((g.state=='SUSP').sum())} "
          f"unf_mean={gu.net_open.mean():.4f} fill_mean={g[g.state=='FILL'].net_open.mean():.4f}")

# cluster bootstrap by entry date (bias CI)
rng = np.random.default_rng(426)
by_date = {e: g for e, g in tr.groupby("e")}
dates_arr = np.array(sorted(by_date))
# pre-extract arrays per date: (is_unf, ret)
date_data = [( (g.state != "FILL").values, g.net_open.values) for g in (by_date[e] for e in dates_arr)]
B = 2000
boot = np.zeros((B, 4))  # share, diff, excl_bias, unf_mean
for bb in range(B):
    pick = rng.integers(0, len(dates_arr), len(dates_arr))
    uu = np.concatenate([date_data[j][0] for j in pick])
    rr = np.concatenate([date_data[j][1] for j in pick])
    if uu.sum() == 0 or (~uu).sum() == 0: boot[bb] = np.nan; continue
    boot[bb] = [uu.mean(), rr[uu].mean() - rr[~uu].mean(), rr.mean() - rr[~uu].mean(), rr[uu].mean()]
for j, lab in enumerate(["share_openlu_traded", "diff_unf_minus_fill", "exclusion_bias_per_trade", "unf_mean"]):
    v = boot[:, j]; v = v[np.isfinite(v)]
    print(f"BOOT_CLUSTER_DATE {lab} B={len(v)} med={np.median(v):.4f} ci95=[{np.percentile(v,2.5):.4f},{np.percentile(v,97.5):.4f}] "
          f"ci90=[{np.percentile(v,5):.4f},{np.percentile(v,95):.4f}] share_pos={(v>0).mean():.3f}")

# random-label permutation + random-drop same count (event layer)
k = len(unf); rets = tr.net_open.values; is_unf = (tr.state != "FILL").values
obs_diff = rets[is_unf].mean() - rets[~is_unf].mean()
obs_excl_eff = rets[~is_unf].mean() - rets.mean()   # excluding unf vs all
RREP = 10000
perm_diff = np.empty(RREP); rand_drop_eff = np.empty(RREP)
for r in range(RREP):
    idx = rng.choice(len(rets), k, replace=False)
    msk = np.zeros(len(rets), bool); msk[idx] = True
    perm_diff[r] = rets[msk].mean() - rets[~msk].mean()
    rand_drop_eff[r] = rets[~msk].mean() - rets.mean()
print(f"PERM_LABEL k={k} reps={RREP} obs_diff={obs_diff:.4f} perm_diff_med={np.median(perm_diff):.4f} "
      f"perm_ci95=[{np.percentile(perm_diff,2.5):.4f},{np.percentile(perm_diff,97.5):.4f}] "
      f"p_two_sided={(np.abs(perm_diff)>=abs(obs_diff)).mean():.4f} pctile_obs={(perm_diff<obs_diff).mean():.4f}")
print(f"RAND_DROP_EVENT k={k} reps={RREP} obs_excl_effect_fill_minus_all={obs_excl_eff:.4f} "
      f"rand_eff_med={np.median(rand_drop_eff):.4f} rand_ci95=[{np.percentile(rand_drop_eff,2.5):.4f},{np.percentile(rand_drop_eff,97.5):.4f}] "
      f"pctile_obs={(rand_drop_eff<obs_excl_eff).mean():.4f}")

# ---- portfolio ----
def cand_dict(keep_states, drop_set=None, start=S, end=E):
    out = {}
    for e in range(start, end):
        if e not in pool: continue
        lst = [i for i, st in pool[e] if st in keep_states and (drop_set is None or (e, i) not in drop_set)]
        if lst: out[e] = np.array(lst, dtype=int)
    return out
def rand_cand(start=S, end=E):
    out = {}
    for e in range(start, end):
        s = e - 1
        if not above[s]: continue
        idx = np.where(elig[s] & traded[e] & np.isfinite(O[e]) & (O[e] > 0) & ~open_lu[e])[0]
        if len(idx): out[e] = idx
    return out
openlu_set = set(zip(unf.e.astype(int), unf.i.astype(int)))
def run(cold, K=8, Hd=10, costs=(0.0025, 0.005, 0.01), nsim=30, start=S, end=E, seed0=0):
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; occ = np.zeros((nsim, end-start+1)); picks_unf = np.zeros(nsim)
    for kk in range(nsim):
        rngc = np.random.default_rng(seed0 + kk)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; ratio = [1.0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i]/P[ent[j], i]*ratio[j] - 1
                    cap[j] *= (1 + r - np.array(costs)); hold[j] = -1; tl += 1
            if t < end and t in cold and len(cold[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cold[t] if i not in held]
                    if cl:
                        pick = list(rngc.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
                            ratio[j] = Cf[t, i]/O[t, i]
                            if (t, int(i)) in openlu_set: picks_unf[kk] += 1
            vv = cap.copy()
            for j in range(K):
                if hold[j] >= 0: vv[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]*ratio[j]
            eq[t-start] = vv.sum(0); occ[kk, t-start] = sum(1 for h in hold if h >= 0)
        fin[kk] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[kk] = (eq/pk - 1).min(0); ntr[kk] = tl
        curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ, picks_unf=picks_unf)
def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")
ARMS = [("excl_all", cand_dict({"FILL"})),
        ("incl_fict", cand_dict({"FILL","YIZI","OPENLU_SEALED","OPENLU_OPENED"})),
        ("excl_yizi_only", cand_dict({"FILL","OPENLU_SEALED","OPENLU_OPENED"})),
        ("excl_yizi_sealed", cand_dict({"FILL","OPENLU_OPENED"})),
        ("RAND_OPEN", rand_cand())]
res = {}
for tag, cold in ARMS:
    o = run(cold); res[tag] = o
    for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
        print(f"FULL {tag} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f} picks_openlu_med={np.median(o['picks_unf']):.1f}", flush=True)
for pair in [("excl_all","incl_fict"), ("excl_yizi_only","incl_fict"), ("excl_yizi_sealed","incl_fict"), ("excl_all","excl_yizi_only")]:
    for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
        dlt = res[pair[0]]["fin"][:, ci] - res[pair[1]]["fin"][:, ci]
        # bootstrap CI of median delta over paired seeds
        bs_med = np.median(dlt[rng.integers(0, len(dlt), (2000, len(dlt)))], axis=1)
        print(f"PORT_DELTA {pair[0]}_minus_{pair[1]} cost={c} delta_med={np.median(dlt):.3f} "
              f"delta_p10={np.percentile(dlt,10):.3f} delta_p90={np.percentile(dlt,90):.3f} "
              f"ratio_med={np.median(res[pair[0]]['fin'][:,ci]/res[pair[1]]['fin'][:,ci]):.3f} "
              f"share_seeds_pos={(dlt>0).mean():.3f} boot_med_ci95=[{np.percentile(bs_med,2.5):.3f},{np.percentile(bs_med,97.5):.3f}]")

# random same-count portfolio control: drop k fillable from incl pool, 40 masks x seeds0..9
fill_occ = [(int(r.e), int(r.i)) for r in fill.itertuples()]
incl_cold = ARMS[1][1]
NMASK, NSEED_R = 40, 10
rand_delta_med = np.empty(NMASK); rand_fin_med = np.empty(NMASK)
for mm in range(NMASK):
    drop = set(fill_occ[j] for j in rng.choice(len(fill_occ), k, replace=False))
    o = run(cand_dict({"FILL","YIZI","OPENLU_SEALED","OPENLU_OPENED"}, drop_set=drop), nsim=NSEED_R)
    rand_delta_med[mm] = np.median(o["fin"][:, 1] - res["incl_fict"]["fin"][:NSEED_R, 1])
    rand_fin_med[mm] = np.median(o["fin"][:, 1])
    print(f"RAND_MASK {mm} fin_med_0.5={rand_fin_med[mm]:.3f} delta_med_vs_incl={rand_delta_med[mm]:.3f}", flush=True)
obs_delta10 = float(np.median(res["excl_all"]["fin"][:NSEED_R, 1] - res["incl_fict"]["fin"][:NSEED_R, 1]))
obs_delta30 = float(np.median(res["excl_all"]["fin"][:, 1] - res["incl_fict"]["fin"][:, 1]))
print(f"RAND_PORT k={k} masks={NMASK} seeds_per_mask={NSEED_R} rand_delta_med_of_meds={np.median(rand_delta_med):.3f} "
      f"rand_delta_p5={np.percentile(rand_delta_med,5):.3f} p25={np.percentile(rand_delta_med,25):.3f} "
      f"p75={np.percentile(rand_delta_med,75):.3f} p95={np.percentile(rand_delta_med,95):.3f} "
      f"rand_fin_med_med={np.median(rand_fin_med):.3f} obs_delta_med_seeds0_9={obs_delta10:.3f} "
      f"obs_delta_med_seeds0_29={obs_delta30:.3f} pctile_obs10_in_rand={(rand_delta_med<obs_delta10).mean():.3f} "
      f"share_rand_abs_ge_obs10={(np.abs(rand_delta_med)>=abs(obs_delta10)).mean():.3f}")

dd = np.array(days[S:E+1])
def yearly(tag, o):
    cur = o["curves"][:, :, 1]; yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        i0 = max(idx[0]-1, 0); rr = cur[:, idx[-1]]/cur[:, i0] - 1 if y > 2021 else cur[:, idx[-1]] - 1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    print(f"YEARLY {tag} 0.5% med/p10: {yr}")
for tag, _ in ARMS: yearly(tag, res[tag])
for seg, aa_, bb_ in [("2021-23","2021-01-04","2023-12-29"), ("2024-26","2024-01-02","2026-11-30")]:
    s0 = days.index(next(x for x in days if x >= aa_)); e0 = max(i for i, x in enumerate(days) if x <= bb_)
    for tag, keep in [("excl_all",{"FILL"}), ("incl_fict",{"FILL","YIZI","OPENLU_SEALED","OPENLU_OPENED"}),
                      ("excl_yizi_only",{"FILL","OPENLU_SEALED","OPENLU_OPENED"})]:
        o = run(cand_dict(keep, start=s0, end=e0), start=s0, end=e0)
        print(f"SEGMENT {seg} {tag} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"])) +
              f" occ_mean={o['occ'].mean():.2f}", flush=True)
for aa_, bb_ in [("2021-01-04","2022-12-30"), ("2022-01-04","2023-12-29"), ("2023-01-03","2024-12-31"),
                 ("2024-01-02","2025-12-31"), ("2025-01-02","2026-11-30")]:
    s0 = days.index(next(x for x in days if x >= aa_)); e0 = max(i for i, x in enumerate(days) if x <= bb_)
    for tag, keep in [("excl_all",{"FILL"}), ("incl_fict",{"FILL","YIZI","OPENLU_SEALED","OPENLU_OPENED"})]:
        o = run(cand_dict(keep, start=s0, end=e0), start=s0, end=e0)
        print(f"ROLL2Y {days[s0]}..{days[e0]} {tag} 0.5%: {summ(o,1)} occ_mean={o['occ'].mean():.2f}", flush=True)
def weekly(o, ci=1):
    cur = o["curves"][:, :, ci]; out = {}
    lr = np.diff(np.log(np.maximum(cur, 1e-12)), axis=1)
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]; out[key] = out.get(key, 0) + lr[:, i]
    return np.array([out[kk] for kk in sorted(out)])
wk = {}
for i, x in enumerate(dd[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]; wk[key] = wk.get(key, 0) + mret[S+1+i]
br = np.array([wk[kk] for kk in sorted(wk)])
for tag, _ in ARMS:
    w = weekly(res[tag]); t1, p1 = stats.ttest_1samp(w.mean(1) - br, 0)
    line = f"WEEKLY {tag} vs EQW: n={len(br)} mean_diff={np.mean(w.mean(1)-br):.5f} t={t1:.2f} p={p1:.4f}"
    if tag != "excl_all":
        wb = weekly(res["excl_all"]); t2, p2 = stats.ttest_1samp(w.mean(1) - wb.mean(1), 0)
        line += f" | vs excl_all: mean_diff={np.mean(w.mean(1)-wb.mean(1)):.5f} t={t2:.2f} p={p2:.4f}"
    if tag != "RAND_OPEN":
        wr = weekly(res["RAND_OPEN"]); t3, p3 = stats.ttest_1samp(w.mean(1) - wr.mean(1), 0)
        line += f" | vs RAND: mean_diff={np.mean(w.mean(1)-wr.mean(1)):.5f} t={t3:.2f} p={p3:.4f}"
    print(line)
lv = np.cumprod(1 + mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
print("BEST10 open-limit hypothetical open fill (NOT attainable for YIZI, unknown for others):")
for _, r in unf.sort_values("net_open", ascending=False).drop_duplicates("i").head(10).iterrows():
    print(f"BESTUNF entry={days[int(r.e)]} sym={syms[int(r.i)]} state={r.state} exit={days[int(r.ex)]} net_open_hyp={r.net_open:.4f}")
print("WORST10 open-limit hypothetical open fill:")
for _, r in unf.sort_values("net_open").drop_duplicates("i").head(10).iterrows():
    print(f"WORSTUNF entry={days[int(r.e)]} sym={syms[int(r.i)]} state={r.state} exit={days[int(r.ex)]} net_open_hyp={r.net_open:.4f}")
print(f"TRIALS 5 portfolio arms x 3 costs + 40 random masks x 10 seeds + event permutation/drop 10000 each "
      f"+ cluster bootstrap 2000; no parameter search. Elapsed {time.time()-t0:.0f}s. "
      f"HEADLINE excl_all clean T+1 (signal s, buy s+1 open); incl_fict/excl_yizi* are fictional/optimistic bounds, NOT attainable; "
      f"open_lu=O>=1.095*prev close approx (tick rounding unverified); YIZI per 338 D3; "
      f"seal/queue fill probability unverified (no tick/order data); event/weekly t overlap optimistic; paper only.")
