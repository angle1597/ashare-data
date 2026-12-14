#!/usr/bin/env python3
"""2377 (corrected rerun): cold-pool capital capacity, canonical engine.

Canonical engine (shared with 2374/2375 baseline cell/2376 zero-slippage/
2378 full-period baseline; acceptance: no-capacity 0.5% terminal median
must agree across all of them):
 1) signal day s, market gate above[s] (EW level > MA20 at s);
 2) entry at open of t=s+1 BEFORE exits at close of t (a slot exiting
    at today's close is not reusable at today's open);
 3) P = cumprod(1+Rc), Rc = close return clipped to 0 when |R|>25%;
    ent_adj = P[t-1]*O[t]/Cf[t-1]; exit ratio = P[exit]/ent_adj;
 4) 8 fixed-partition slots: each slot starts with capital/8 CNY and
    compounds inside the slot; target investment = current slot capital
    (NOT total NAV/8); per-name cap = 2% x signal-day 20d mean amount
    (CNY); invested = min(target, cap); uninvested stays as slot cash;
    return and cost apply only to the invested part;
 5) candidates filtered executable first (traded[t] & O>0 finite &
    open gain vs Cf[t-1] < 9.5%), held names excluded, then
    rng = default_rng((seed, t)) shuffle, seeds 0-29; hold 10 trading
    days, sell at t+10 close (limit-down/suspension deferred, forced
    at window end); round-trip cost 0.5% (baseline also 0.25%/1%).

Unit check (verified in output): AMTBS is in CNY (amt ~= close_bs*V*100,
V in lots of 100 shares). amt_raw = 20d mean of AMTBS/100 (1640 verbatim),
so true 20d mean amount in CNY = amt_raw*100, and
cap_CNY = 0.02*amt_raw*100 = 2*amt_raw. Cap uses signal day s (known
before entry); entry-day amount share is descriptive only.

Signal s elig: main board incl. delisted, point-in-time isST removed,
traded, nhist>=120, bad60==0, r20/off60 finite, raw close>=3, amt_raw>0;
candidates within elig: r20 pct>0.6, amt pct<=0.2, off60 pct<=0.2.
Capital tiers 100k/500k/2M CNY at 0.5%. No-capacity baseline: same
engine, cap=inf. Random control: elig pool, no cap, 0.5%.
Trials: 3 capital tiers + baseline (costs/control are reporting, no search).
Price-impact cost NOT verified: quantity cap only. No split-half in this
item: do not call passing candidate.
Supersedes the previous 2377 run (gate above[s-1], NAV/8 pooled-cash
target, Cf/O return ratio); those numbers are void.
"""
import os, json, hashlib, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
P1, P2 = f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"
for p in (P1, P2):
    print(f"SHA256 {p} {hashlib.sha256(open(p,'rb').read()).hexdigest()}")
d = np.load(P1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(P2, allow_pickle=True)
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
      f"full={days[s0]}..{days[e0]} ndays={e0-s0+1}")

# unit verification: AMTBS vs close_bs * V (V in lots)
tt = days.index("2025-06-03")
mm = traded[tt] & np.isfinite(RAW[tt]) & (AMTBS[tt] > 0) & (V[tt] > 0)
ratio = AMTBS[tt, mm]/(RAW[tt, mm]*V[tt, mm])
print(f"UNIT day={days[tt]} n={int(mm.sum())} AMTBS_median_CNY={np.median(AMTBS[tt,mm]):.0f} "
      f"AMTBS/(close_bs*V)_median={np.median(ratio):.3f} "
      f"p10={np.percentile(ratio,10):.3f} p90={np.percentile(ratio,90):.3f} "
      f"=> AMTBS in CNY, V in lots(100sh); amt_raw=20dmean(AMTBS/100); "
      f"true_amt_CNY=amt_raw*100; cap_CNY=0.02*amt_raw*100=2*amt_raw")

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
print(f"FUNNEL_POOL elig_days_med={np.median(elig[s0:e0].sum(1)):.0f} "
      f"mask_days_med={np.median(mask[s0:e0].sum(1)):.0f} "
      f"gate_days_above_s={int(above[s0-1:e0-1].sum())}/{e0-s0}")

# candidates per entry day t (signal s=t-1, gate above[s]=above[t-1]);
# executable filtered BEFORE random selection (open known at auction)
open_gain = np.full_like(C, np.nan); open_gain[1:] = O[1:]/Cf[:-1]-1
exec_ok = traded & np.isfinite(O) & (O > 0) & (open_gain < 0.095)
def build_cands(mask_):
    cands = [None]*T; tot = exe = nd = gate = 0
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        gate += 1
        idx = np.where(mask_[s])[0]
        tot += len(idx)
        idx = idx[exec_ok[t, idx]]; exe += len(idx)
        if len(idx): cands[t] = idx; nd += 1
    print(f"FUNNEL_CAND gate_open_days={gate} gate_open_cand_stockdays={tot} "
          f"executable_stockdays={exe} blocked_notexec={tot-exe} "
          f"days_with_executable={nd}")
    return cands
cands = build_cands(mask)
cands_rand = build_cands(elig)
ar = np.concatenate([amt_raw[t-1, cands[t]] for t in range(s0, e0) if cands[t] is not None])
print(f"CAND_AMT amt_raw_med={np.median(ar):.0f} amt_raw_p10={np.percentile(ar,10):.0f} "
      f"amt_raw_p90={np.percentile(ar,90):.0f} true20d_amt_med_CNY={np.median(ar)*100:.0f} "
      f"cap2pct_med_CNY={np.median(ar)*2:.0f} cap_p10_CNY={np.percentile(ar,10)*2:.0f} "
      f"cap_p90_CNY={np.percentile(ar,90)*2:.0f}")

def run(cands_, capital, cost, capped, nsim=30, K=8, Hd=10):
    """Fixed-partition slots: slot capital compounds in-slot; target =
    current slot capital; invested = min(target, cap); residual cash
    stays in slot; return/cost only on invested part."""
    curves, per_seed = [], []
    all_fill, all_share, all_tshare = [], [], []
    for k in range(nsim):
        slot_cap = np.full(K, capital/K, dtype=float)
        hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        inv = [0.0]*K; resid = [0.0]*K
        eq = np.zeros(e0-s0+1)
        ntr = entries = trunc = delayed = forced = 0
        fills = []
        for t in range(s0, e0+1):
            # 1) entries at open t (slots exiting at close t still busy)
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        target = slot_cap[j]
                        cap = 2.0*amt_raw[t-1, i] if capped else np.inf
                        invested = min(target, cap)
                        hold[j] = i; exd[j] = t+Hd; entries += 1
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
                        inv[j] = invested; resid[j] = target - invested
                        if cap < target: trunc += 1
                        fills.append(invested/target)
                        all_fill.append(invested/target)
                        if np.isfinite(AMTBS[t, i]) and AMTBS[t, i] > 0:
                            all_share.append(invested/AMTBS[t, i])
                            all_tshare.append(target/AMTBS[t, i])
            # 2) exits at close t
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    rel = P[t, i]/ent_adj[j]
                    slot_cap[j] = resid[j] + inv[j]*(rel - cost)
                    hold[j] = -1; ntr += 1
                    if t > exd[j]: delayed += 1
                    if t == e0 and exd[j] > e0: forced += 1
            # 3) mark at close
            nav = 0.0
            for j in range(K):
                if hold[j] >= 0:
                    nav += resid[j] + inv[j]*P[t, hold[j]]/ent_adj[j]
                else:
                    nav += slot_cap[j]
            eq[t-s0] = nav/capital
        curves.append(eq)
        per_seed.append(dict(entries=entries, trades=ntr, trunc=trunc,
                             delayed=delayed, forced=forced,
                             fill_med=float(np.median(fills)) if fills else float("nan")))
    agg = dict(fill=np.array(all_fill), share=np.array(all_share),
               tshare=np.array(all_tshare))
    return np.array(curves), per_seed, agg

def wk_groups(dts):
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
def weekly_from(curves, dts):
    groups = wk_groups(dts); out = []
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    for k in range(len(curves)):
        out.append([ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups])
    return np.array(out), len(groups)
def seg_years(cur):
    dts = days[s0:e0+1]; segs = []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    yrs = []
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs.append(float(np.median(cur[:, idx[-1]]/base)))
    return segs, yrs

dts = days[s0:e0+1]
eqw = np.cumprod(1+mret[s0:e0+1])
we, nwk = weekly_from(eqw[None, :], dts); we = we[0]
results = {}

def summarize(name, curves, per_seed, agg=None, rand_curves=None):
    fin = curves[:, -1]
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    segs, yrs = seg_years(curves)
    w, _ = weekly_from(curves, dts)
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(curves))]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(len(curves))]
    out = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
               p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
               mdd_worst=float(mdd.min()), segs=segs, yrs=yrs,
               wk_t0_med=float(np.median(t0)), wk_t_eqw_med=float(np.median(te)),
               entries_med=float(np.median([x["entries"] for x in per_seed])),
               trades_med=float(np.median([x["trades"] for x in per_seed])),
               delayed_med=float(np.median([x["delayed"] for x in per_seed])),
               forced_med=float(np.median([x["forced"] for x in per_seed])),
               trunc_med=float(np.median([x["trunc"] for x in per_seed])))
    line = (f"RESULT {name} med={out['med']:.4f} p10={out['p10']:.4f} p90={out['p90']:.4f} "
            f"mdd_med={out['mdd_med']:.4f} mdd_worst={out['mdd_worst']:.4f} "
            f"entries_med={out['entries_med']:.0f} trades_med={out['trades_med']:.0f} "
            f"delayed_med={out['delayed_med']:.0f} forced_e0_med={out['forced_med']:.0f} "
            f"wk_t_vs0_med={out['wk_t0_med']:.3f} "
            f"wk_t_vsEQW_med={out['wk_t_eqw_med']:.3f} nweeks={nwk}")
    if rand_curves is not None:
        wr, _ = weekly_from(rand_curves, dts)
        tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(curves))]
        out["wk_t_rand_med"] = float(np.median(tr))
        out["wk_t_rand_p10"] = float(np.percentile(tr, 10))
        out["wk_t_rand_p90"] = float(np.percentile(tr, 90))
        line += (f" wk_t_vsRAND_med={out['wk_t_rand_med']:.3f} "
                 f"wk_t_vsRAND_p10={out['wk_t_rand_p10']:.3f} wk_t_vsRAND_p90={out['wk_t_rand_p90']:.3f}")
    print(line)
    print(f"SEG {name} 2021-23={segs[0]:.4f} 2024-26={segs[1]:.4f} "
          + " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(yrs)))
    if agg is not None and len(agg["fill"]):
        f, sh, tsh = agg["fill"], agg["share"], agg["tshare"]
        out.update(fill_mean=float(f.mean()), fill_med=float(np.median(f)),
                   fill_p10=float(np.percentile(f, 10)),
                   trunc_share=float((f < 1-1e-12).mean()),
                   n_fills=int(len(f)),
                   share_med=float(np.median(sh)), share_p90=float(np.percentile(sh, 90)),
                   share_p99=float(np.percentile(sh, 99)), share_max=float(sh.max()),
                   tshare_med=float(np.median(tsh)), tshare_p90=float(np.percentile(tsh, 90)))
        print(f"FILL {name} n_fills_pooled30seeds={len(f)} fill_mean={f.mean():.4f} "
              f"fill_med={np.median(f):.4f} fill_p10={np.percentile(f,10):.4f} "
              f"truncated_share={out['trunc_share']:.4f} trunc_med_per_seed={out['trunc_med']:.0f}")
        print(f"ENTRYSHARE {name} invested/entryday_amt med={np.median(sh):.5f} "
              f"p90={np.percentile(sh,90):.5f} p99={np.percentile(sh,99):.5f} max={sh.max():.5f} "
              f"| target/entryday_amt med={np.median(tsh):.5f} p90={np.percentile(tsh,90):.5f}")
    results[name] = out
    return out

# random control first (for baseline weekly t vs random)
rc, rs, _ = run(cands_rand, 100000, 0.005, capped=False)
summarize("RAND_nocap_cost0.005", rc, rs)
print(f"EQW terminal={eqw[-1]:.4f} "
      f"mdd={(np.concatenate([[1.0],eqw])/np.maximum.accumulate(np.concatenate([[1.0],eqw]))-1).min():.4f}")

base_curves = {}
for cost in (0.0025, 0.005, 0.01):
    cv, ps, agg = run(cands, 100000, cost, capped=False)
    base_curves[cost] = cv
    summarize(f"BASE_nocap_cost{cost}", cv, ps, agg,
              rand_curves=rc if cost == 0.005 else None)
print(f"ACCEPTANCE BASE_nocap_cost0.005 med={results['BASE_nocap_cost0.005']['med']:.4f} "
      f"(must equal 2374 / 2375 baseline cell / 2376 zero-slippage / 2378 full baseline)")

cap_rows = []
for capital in (100000, 500000, 2000000):
    cv, ps, agg = run(cands, capital, 0.005, capped=True)
    name = f"CAP{capital}_cost0.005"
    out = summarize(name, cv, ps, agg)
    bf = base_curves[0.005][:, -1]; cf_ = cv[:, -1]
    decay_med_ratio = float(np.median(cf_)/np.median(bf)-1)
    paired = float(np.median(cf_/bf-1))
    out["decay_vs_base_med_ratio"] = decay_med_ratio
    out["decay_paired_seed_med"] = paired
    print(f"DECAY {name} vs BASE_nocap_cost0.005 med_ratio_minus1={decay_med_ratio:+.4f} "
          f"paired_seed_med_ratio_minus1={paired:+.4f} "
          f"base_med={np.median(bf):.4f} cap_med={np.median(cf_):.4f}")
    cap_rows.append(dict(capital=capital, **{k: out[k] for k in
        ("med","p10","p90","mdd_med","mdd_worst","fill_mean","fill_med","fill_p10","trunc_share",
         "share_med","share_p90","share_p99","share_max","decay_vs_base_med_ratio",
         "decay_paired_seed_med","entries_med","trunc_med")},
        seg1=out["segs"][0], seg2=out["segs"][1],
        **{f"yr{2021+i}": y for i, y in enumerate(out["yrs"])}))

pd.DataFrame(cap_rows).to_csv(f"{HERE}/capacity.csv", index=False)
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, indent=2, ensure_ascii=False)
print("TRIALS 3 capital tiers + baseline; costs 0.25/1% and random/EQW are reporting controls, no parameter search")
print("NOTE corrected rerun supersedes prior 2377 (gate above[s-1]/NAV8 pooled cash/Cf-O ratio void); "
      "no split-half run in this item: do not call passing candidate; price impact unverified, quantity cap only")
print("DONE")
