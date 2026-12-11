#!/usr/bin/env python3
"""71 industry neutralization of cold pool (62-deep D+gate lag1).

PRE-DECLARED (before running, exactly 2 cells, no threshold scan):
  Hypothesis/mechanism: cold-pool candidates cluster by industry in some
  windows (neglected sectors), so part of terminal/drawdown may be a sector
  bet rather than stock-level neglect repair. Neutralizing industry
  concentration should cut drawdown if clustering is uncompensated risk;
  it will cut terminal if the cluster itself is the neglected-sector alpha.
  Cell A industry_equal: when filling free slots, greedy pick minimizing
    count of candidate's (known) industry among current holdings+new picks
    (random tie-break, seeds 0..29) -> holdings spread across industries.
  Cell B cap30: random-order greedy, skip candidate if its known industry
    already occupies >=2 of 8 slots (2/8=25%<=30%; 3/8=37.5%>30%);
    unfilled slot stays cash that day, retries next day.
  Unknown industry: exempt from both rules (treated unique), because
    grouping all unknowns as one industry would test data coverage, not
    neutralization. Known-share of candidates/trades is printed (funnel).
Industry field: sina_industry_members.csv = 2026-12-11 Sina 48-sector
  CURRENT membership snapshot (copied from helper-45), NOT point-in-time,
  NOT Shenwan L1; delisted/removed names absent (survivorship), historical
  reclassification unknown -> PIT industry UNVERIFIED. Results are a proxy.
Engine identical to 62-deep: elig (main-board prefixes, traded, >=120d,
  close>=3, real per-day isST excluded, no |r|>25% in 61d), candidate
  r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2 at T-1, gate main-board
  EQW level > 20d MA at entry day T, buy T close (not sealed limit-up),
  hold 10 trading days, sell close (limit-down/suspension defer), K=8
  equal slots, seeds 0..29, round-trip cost on slot capital.
  Baseline must align 0.5% median terminal 2.535.
Trials counted: 2 pre-declared cells (+ baseline reproduction + random
  control; segments/years/rolling are same rules, no parameter search).
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz.
"""
import json, os, datetime as dt
from collections import Counter
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]}")

# industry map (current Sina snapshot, not PIT - see header)
ind_df = pd.read_csv(os.path.join(OUT, "sina_industry_members.csv"), dtype=str)
ind_df = ind_df[ind_df.sector_name != "次新股"].drop_duplicates("code")
code2ind = dict(zip(ind_df.code, ind_df.sector_name))
IND = [code2ind.get(s[-6:]) for s in syms]  # None = unknown
print(f"INDUSTRY sina_snapshot rows={len(ind_df)} sectors={ind_df.sector_name.nunique()} "
      f"panel_known={sum(x is not None for x in IND)}/{N}")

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
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0)
amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
    & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} ({e-s+1} trading days)")

# funnel: candidate industry coverage (signal days in window)
cand_idx = [np.where(mask[t])[0] for t in range(s, e)]
all_c = np.concatenate([c for c in cand_idx if len(c)]) if any(len(c) for c in cand_idx) else np.array([], int)
known_c = np.array([IND[i] is not None for i in all_c])
uniq_c = np.unique(all_c)
print(f"FUNNEL panel={N} main={int(main.sum())} industry_known_main="
      f"{sum(1 for i in range(N) if main[i] and IND[i])}/{int(main.sum())} "
      f"candidate_stockdays={len(all_c)} known_share={known_c.mean():.4f} "
      f"unique_candidate_stocks={len(uniq_c)} known_unique="
      f"{sum(1 for i in uniq_c if IND[i])}/{len(uniq_c)} "
      f"candidate_sectors={len(set(IND[i] for i in uniq_c if IND[i]))}")

def pick(mode, cl, held, nfree, rng):
    """cl: candidate indices not held. held: list of held indices."""
    if mode == "base":
        return list(rng.choice(cl, nfree, replace=False)) if len(cl) > nfree else list(cl)
    order = list(rng.permutation(cl))
    cnt = Counter(IND[i] for i in held if IND[i] is not None)
    chosen = []
    if mode == "cap30":
        for i in order:
            if len(chosen) >= nfree: break
            if IND[i] is not None and cnt[IND[i]] >= 2: continue
            chosen.append(int(i))
            if IND[i] is not None: cnt[IND[i]] += 1
        return chosen
    if mode == "equal":
        pool = order[:]
        while pool and len(chosen) < nfree:
            scores = [cnt[IND[i]] if IND[i] is not None else 0 for i in pool]
            j = int(np.argmin(scores))  # first min in random order = random tie-break
            i = int(pool.pop(j)); chosen.append(i)
            if IND[i] is not None: cnt[IND[i]] += 1
        return chosen
    raise ValueError(mode)

def run(mode="base", mask_=None, K=8, Hd=10, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=False):
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s0, e0):
        if not above[t]: continue
        mm = mask_[t-1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs)
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves, trades, conc = [], [], []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); tl = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + r - np.array(costs))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r),
                                   ind=IND[i] or "UNKNOWN"))
                    hold[j] = -1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = [h for h in hold if h >= 0]
                    cl = [i for i in cands[t] if i not in set(held)]
                    for j, i in zip(free, pick(mode, cl, held, len(free), rng)):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*(1 + P[t, i]/P[ent[j], i]-1)
            eq[t-s0] = v.sum(0)
            held = [h for h in hold if h >= 0]
            if held:
                cnt = Counter(IND[i] for i in held if IND[i] is not None)
                conc.append((len(held), max(cnt.values()) if cnt else 0,
                             sum(1 for i in held if IND[i] is None)))
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0)
        mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq)
        if collect: trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0-s0)/243, s=s0, e=e0,
               trades=trades, conc=np.array(conc, float))
    if curve: out["curves"] = np.array(curves)
    return out

def summ(o, ci=1):
    f, md = o["fin"][:, ci], o["mdd"][:, ci]
    return dict(med=round(float(np.median(f)), 4), p10=round(float(np.percentile(f, 10)), 4),
                p90=round(float(np.percentile(f, 90)), 4),
                mdd_med=round(float(np.median(md)), 4), ntr=int(np.median(o["ntr"])))
def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; dd = np.array(days[o["s"]:o["e"]+1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if not len(idx): continue
        i0, i1 = max(idx[0]-1, 0), idx[-1]
        rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
        yr[y] = round(float(np.median(rr)), 4)
    return yr
def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    return dict(fin=round(float(lv[-1]), 4), mdd=round(float((lv/pk-1).min()), 4))
def weekly(o, ci=1):
    cur = np.median(o["curves"][:, :, ci], axis=0)
    dd = np.array(days[o["s"]:o["e"]+1]); lr = np.diff(np.log(cur)); wk = {}
    for i, dstr in enumerate(dd[1:]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]
        wk[key] = wk.get(key, 0.0)+lr[i]
    keys = sorted(wk); return keys, np.array([wk[k] for k in keys])
def weekly_bench(s0, e0):
    wk = {}
    for i, dstr in enumerate(days[s0+1:e0+1]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]
        wk[key] = wk.get(key, 0.0)+mret[s0+1+i]  # simple-sum weekly bench, same as 62-deep
    return wk
def wt(o, other=None):
    keys, a = weekly(o)
    if other is None:
        bw = weekly_bench(o["s"], o["e"]); b = np.array([bw[k] for k in keys])
    else:
        _, b = weekly(other)
    t, p = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)), 5),
                t=round(float(t), 3), p=round(float(p), 4))
def conc_stats(o):
    c = o["conc"]  # filled, max known-industry count, unknown count (per seed-day)
    share = c[:, 1]/c[:, 0]
    return dict(seed_days=int(len(c)), filled_med=float(np.median(c[:, 0])),
                max_ind_count_med=float(np.median(c[:, 1])),
                max_ind_share_med=round(float(np.median(share)), 4),
                share_days_max_gt30pct=round(float((share > 0.30).mean()), 4),
                unknown_share_of_held=round(float(c[:, 2].sum()/c[:, 0].sum()), 4))

RES = {}
runs = {}
for mode, tag in (("base", "BASE"), ("equal", "EQUAL"), ("cap30", "CAP30")):
    o = run(mode=mode, curve=True, collect=True); runs[mode] = o
    tr = pd.DataFrame(o["trades"])
    res = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
    res["yearly_0.5%"] = yearly(o)
    for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
        res[seg] = summ(run(mode=mode, **kw))
    res["weekly_vs_bench"] = wt(o)
    res["conc"] = conc_stats(o)
    res["trade_known_share"] = round(float((tr.ind != "UNKNOWN").mean()), 4)
    res["trade_top_industries"] = tr.ind.value_counts().head(8).to_dict()
    RES[tag] = res
    print(f"{tag}: {res}", flush=True)
print(f"BENCH main-board EQW full={bench_stats()} 2021-23={bench_stats(end='2023-12-29')} "
      f"2024-26={bench_stats(start='2024-01-02')}")
for mode in ("equal", "cap30"):
    print(f"WEEKLY-PAIRED {mode} vs base: {wt(runs[mode], other=runs['base'])}")
    RES[f"{mode}_vs_base_weekly"] = wt(runs[mode], other=runs["base"])
# random control (gated elig pool, same shape) for P2 control column
rc = run(mode="base", mask_=elig, curve=True)
print(f"RANDOM-CONTROL gated elig lag1: cost0.005={summ(rc)} weekly_vs_bench={wt(rc)}")
for mode in ("base", "equal", "cap30"):
    print(f"WEEKLY {mode} vs random-control: {wt(runs[mode], other=rc)}")
    RES[f"{mode}_vs_random_weekly"] = wt(runs[mode], other=rc)
# rolling fixed-rule OOS years (no tuning: rules pre-declared, test each year fresh)
for mode in ("base", "equal", "cap30"):
    rows = {}
    for y in (2024, 2025, 2026):
        kw = dict(start=f"{y}-01-01", end=f"{y}-12-31" if y < 2026 else "2026-11-30")
        rows[y] = summ(run(mode=mode, **kw))
    comp = float(np.prod([rows[y]["med"] for y in rows]))
    print(f"ROLLING-FIXED {mode} test-years med={ {y: rows[y]['med'] for y in rows} } "
          f"mdd={ {y: rows[y]['mdd_med'] for y in rows} } compound_med={comp:.4f}")
    RES[f"rolling_{mode}"] = dict(years=rows, compound_med=round(comp, 4))
# monthly concentration of median curve (0.5%) per mode
for mode in ("base", "equal", "cap30"):
    o = runs[mode]; cur = np.median(o["curves"][:, :, 1], axis=0)
    dd = np.array(days[o["s"]:o["e"]+1]); prev, lm = 1.0, {}
    for mo in sorted(set(x[:7] for x in dd)):
        idx = np.where([x[:7] == mo for x in dd])[0]
        lm[mo] = float(np.log(cur[idx[-1]]/prev)); prev = cur[idx[-1]]
    tot = sum(lm.values()); top3 = sorted(lm.items(), key=lambda kv: -kv[1])[:3]
    print(f"CONC-MONTH {mode}: terminal_medcurve={cur[-1]:.4f} top3={[(a, round(b,4)) for a,b in top3]} "
          f"top3_share_log={sum(b for _,b in top3)/tot:.4f} wo_top3={np.exp(tot-sum(b for _,b in top3)):.4f}")
    RES[f"conc_month_{mode}"] = dict(top3=[(a, round(b, 4)) for a, b in top3],
        top3_share_log=round(sum(b for _, b in top3)/tot, 4),
        wo_top3=round(float(np.exp(tot-sum(b for _, b in top3))), 4))
# seed-level paired diffs (same seed index across modes; RNG streams differ by design)
for mode in ("equal", "cap30"):
    df_ = runs[mode]["fin"][:, 1]-runs["base"]["fin"][:, 1]
    dm = runs[mode]["mdd"][:, 1]-runs["base"]["mdd"][:, 1]
    print(f"SEED-PAIRED {mode}-base terminal diff med={np.median(df_):+.4f} "
          f"share_seeds_better={(df_>0).mean():.3f} mdd_diff_med={np.median(dm):+.4f} "
          f"share_seeds_mdd_better={(dm>0).mean():.3f}")
print("TRIALS predeclared_cells=2 (equal, cap30); baseline+random control; no threshold scan")
# trades file: seed0 of each mode
rows = []
for mode in ("base", "equal", "cap30"):
    for t_ in runs[mode]["trades"]:
        if t_["seed"] == 0:
            rows.append(dict(mode=mode, seed=0, entry=days[t_["ent"]], exit=days[t_["ex"]],
                             code=syms[t_["i"]][-6:], industry=t_["ind"],
                             gross_r=round(t_["r"], 6), net_r_05=round(t_["r"]-0.005, 6)))
pd.DataFrame(rows).to_csv(os.path.join(OUT, "trades_seed0.csv"), index=False)
with open(os.path.join(OUT, "results.json"), "w") as f:
    json.dump(RES, f, ensure_ascii=False, indent=1, default=str)
print("WROTE results.json trades_seed0.csv")
