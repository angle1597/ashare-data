#!/usr/bin/env python3
"""Item 270: item-62 (D+gate lag1) stratified by industry; drop weeks where a single
industry is >30% of that week's gate-passing candidates, to test sector-week dependence.

Industry field: NO Shenwan L1 (point-in-time or current constituents) in local panel/meta/
daily_bs/fin_bs -> UNVERIFIED/missing. Local available classification used instead, labelled:
Sina 48-industry CURRENT snapshot 2026-12-11 (helper-45 sina_industry_members.csv, excl.
'次新股'), static, non-PIT, delisted/former members largely unmapped (survivorship bias).
Unmapped candidates are kept as their own 'UNMAPPED' stratum, never silently dropped.
Concentration: ISO week of SIGNAL day; share = industry events / MAPPED events that week
(unmapped is not an industry; its share reported separately). Primary rule literal: max
share >0.30 (any week size); sensitivity: same with >=10 mapped events/week (small weeks
mechanically exceed 30%). Excluding concentrated weeks is an EX-POST diagnostic (week share
known only at week end), NOT a tradable filter.
Trials: 1 baseline + mapped-only + unmapped-only + excl-concentrated(literal)
+ excl-concentrated(n>=10) + excl-top-mapped-net-share-industry = 6 configs;
no parameter search (30% fixed by task).
"""
import os, datetime as dt, hashlib, pickle
import numpy as np, pandas as pd
from scipy import stats
W = os.path.expanduser("~/workspace/18w-work")
HERE = os.path.dirname(os.path.abspath(__file__))
for _f in ("data/cache_full5_v2.npz", "bs_aligned_v2.npz"):
    _h = hashlib.sha256(open(f"{W}/{_f}", "rb").read()).hexdigest()[:16]
    print(f"INPUT {_f} sha256[:16]={_h}")
# industry source: local copy first, else helper-45 original
for cand in (f"{HERE}/sina_industry_members.csv",
             os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv")):
    if os.path.exists(cand):
        IND_CSV = cand; break
print(f"INPUT industry_csv={IND_CSV} sha256[:16]={hashlib.sha256(open(IND_CSV,'rb').read()).hexdigest()[:16]}")
print("INDUSTRY_FIELD shenwan_L1=UNVERIFIED_MISSING local_proxy=Sina48_current_snapshot_2026-12-11_nonPIT_survivorship")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape; print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
r20p = pct(r20); amtp = pct(amt20); offp = pct(off60)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

# --- industry map (Sina proxy) ---
mem = pd.read_csv(IND_CSV, dtype=str)
mem_all = len(mem); mem = mem[mem.sector_name != "次新股"].copy()
sectors = sorted(mem.sector_name.unique()); sec_i = {s: k for k, s in enumerate(sectors)}
sym_i = {s[-6:]: j for j, s in enumerate(syms)}
ind = np.full(N, -1); dup = 0
for r in mem.itertuples():
    j = sym_i.get(r.code)
    if j is None: continue
    if ind[j] >= 0: dup += 1; continue
    ind[j] = sec_i[r.sector_name]
print(f"INDUSTRY proxy_rows={mem_all} excl_xingu_rows={len(mem)} sectors={len(sectors)} "
      f"panel_mapped={int((ind>=0).sum())}/{N} ({(ind>=0).mean():.3f}) dup_ignored={dup} unmapped={int((ind<0).sum())}")

# --- slot engine (item 62 verbatim logic, as 269) ---
def run(mask_, K=8, Hd=10, lag=1, costs=(0.0025, 0.005, 0.01), start="2021-01-04", end="2026-11-30", nsim=30, curve=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        mm = mask_[t-lag] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim); curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(costs)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-s] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl
        if curve: curves.append(eq)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e-s)/243, s=s, e=e)
    if curve: out["curves"] = np.array(curves)
    return out
def summ(o, ci):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med), 3), p10=round(float(np.percentile(f, 10)), 3),
        p90=round(float(np.percentile(f, 90)), 3), cagr=round(float(med**(1/o["yrs"])-1), 3),
        mdd_med=round(float(np.median(md)), 3), ntr=int(np.median(o["ntr"])))

o = run(mask, curve=True); s, e = o["s"], o["e"]
BASE = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
cur = o["curves"][:, :, 1]; dts = np.array(days[s:e+1]); yr = {}
for y in range(2021, 2027):
    idx = np.where([x[:4] == str(y) for x in dts])[0]; i0 = max(idx[0]-1, 0); i1 = idx[-1]
    rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
    yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
BASE["yearly_0.5%"] = yr
for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    BASE[seg] = summ(run(mask, **kw), 1)
lr = np.diff(np.log(np.median(cur, axis=0))); br = mret[s+1:e+1]; wk = {}
for i, dd in enumerate(dts[1:]):
    key = dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key, [0.0, 0.0])
    wk[key][0] += lr[i]; wk[key][1] += br[i]
keys = sorted(wk); a = np.array([wk[k][0] for k in keys]); b = np.array([wk[k][1] for k in keys])
tt, pp = stats.ttest_rel(a, b)
BASE["weekly_ttest_0.5%"] = dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)), 4), t=round(float(tt), 2), p=round(float(pp), 4))
print(f"BASELINE replicate62: {BASE}", flush=True)
o_rc = run(elig); RC = {f"cost{c}": summ(o_rc, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
print(f"RANDOM-CONTROL gated: {RC}", flush=True)
print(f"SELECTION-CONTRIBUTION med0.5%: {BASE['cost0.005']['med']-RC['cost0.005']['med']:.3f}", flush=True)
print(f"FUNNEL window days={e-s+1} elig/day med={int(np.median(elig[s:e].sum(1)))} "
      f"cand/day med={int(np.median(mask[s:e].sum(1)))} mean={mask[s:e].sum(1).mean():.2f} "
      f"zero-cand days={int((mask[s:e].sum(1)==0).sum())} gate-open days={int(above[s:e].sum())}")

# --- events (gate-passing candidates, entry t+1 close -> +10d close, gross) ---
rows = []
for t in range(s, e-11):
    if not above[t+1]: continue
    idx = np.where(mask[t] & traded[t+1] & ~luS[t+1] & elig[t+1])[0]
    for i in idx:
        rows.append((t, i, ind[i], P[t+11, i]/P[t+1, i]-1))
ev = pd.DataFrame(rows, columns=["t", "i", "ind", "r10"])
ev["date"] = [days[t] for t in ev.t]; ev["yr"] = ev.date.str[:4].astype(int)
ev["sym"] = [syms[i] for i in ev.i]
ev["industry"] = [sectors[g] if g >= 0 else "UNMAPPED" for g in ev.ind]
ev["week"] = [dt.date.fromisoformat(x).isocalendar()[:2] for x in ev.date]
ev["week"] = ev.week.apply(lambda z: f"{z[0]}-W{z[1]:02d}")
print(f"EVENTS gate-passing n={len(ev)} days={ev.t.nunique()} weeks={ev.week.nunique()} "
      f"mapped={int((ev.ind>=0).sum())} ({(ev.ind>=0).mean():.3f}) unmapped={int((ev.ind<0).sum())} ({(ev.ind<0).mean():.3f}) "
      f"industries_present={ev.loc[ev.ind>=0,'industry'].nunique()}")
print(f"EVENTS mapped by segment: 2021-23 mapped_share={(ev[ev.yr<=2023].ind>=0).mean():.3f} n={int((ev.yr<=2023).sum())}; "
      f"2024-26 mapped_share={(ev[ev.yr>=2024].ind>=0).mean():.3f} n={int((ev.yr>=2024).sum())}")

# --- industry stratification (event layer; overlapping -> t inflated) ---
tot_net = (ev.r10-0.005).sum()
print(f"\nEVENT BY INDUSTRY (Sina proxy; gross10d; share_net=sum(r-0.5%)/sum_all; ALL mean={ev.r10.mean():.4f} med={ev.r10.median():.4f} win={(ev.r10>0).mean():.3f})")
g = ev.groupby("industry").agg(n=("r10", "size"), mean=("r10", "mean"), med=("r10", "median"),
    win=("r10", lambda x: (x > 0).mean()), net=("r10", lambda x: (x-0.005).sum()))
g["share_n"] = g.n/len(ev); g["share_net"] = g.net/tot_net
g["seg21_23"] = ev[ev.yr <= 2023].groupby("industry").r10.mean()
g["seg24_26"] = ev[ev.yr >= 2024].groupby("industry").r10.mean()
g = g.sort_values("n", ascending=False)
for name, r in g.iterrows():
    print(f" IND {name}: n={int(r.n)} share_n={r.share_n:.3f} mean={r['mean']:.4f} med={r.med:.4f} win={r.win:.3f} "
          f"share_net={r.share_net:.3f} seg21-23={r.seg21_23:.4f} seg24-26={r.seg24_26:.4f}")
top_n = g.index[0]; top_net = g.sort_values("share_net", ascending=False).index[0]
print(f"TOP by_n={top_n} n={int(g.loc[top_n,'n'])} share_n={g.loc[top_n,'share_n']:.3f} share_net={g.loc[top_n,'share_net']:.3f}")
print(f"TOP by_share_net={top_net} n={int(g.loc[top_net,'n'])} share_n={g.loc[top_net,'share_n']:.3f} share_net={g.loc[top_net,'share_net']:.3f} mean={g.loc[top_net,'mean']:.4f}")
print("TOP5 share_net: " + "; ".join(f"{k}:{v:.3f}(n={int(g.loc[k,'n'])})" for k, v in g.sort_values('share_net', ascending=False).head(5).share_net.items()))
print("BOTTOM5 share_net: " + "; ".join(f"{k}:{v:.3f}(n={int(g.loc[k,'n'])})" for k, v in g.sort_values('share_net').head(5).share_net.items()))
mapped = ev[ev.ind >= 0]
print(f"MAPPED-ONLY events n={len(mapped)} mean={mapped.r10.mean():.4f} med={mapped.r10.median():.4f} win={(mapped.r10>0).mean():.3f} share_net={(mapped.r10-0.005).sum()/tot_net:.3f}")
unm = ev[ev.ind < 0]
print(f"UNMAPPED events n={len(unm)} mean={unm.r10.mean():.4f} med={unm.r10.median():.4f} win={(unm.r10>0).mean():.3f} share_net={(unm.r10-0.005).sum()/tot_net:.3f}")

# --- weekly concentration ---
wk_rows = []
for wkname, sub in ev.groupby("week"):
    mp = sub[sub.ind >= 0]
    if len(mp):
        vc = mp.industry.value_counts(); top_ind, top_c = vc.index[0], int(vc.iloc[0]); maxshare = top_c/len(mp)
    else:
        top_ind, top_c, maxshare = "NONE", 0, np.nan
    wk_rows.append(dict(week=wkname, n=len(sub), n_mapped=len(mp), n_unmapped=int((sub.ind < 0).sum()),
                        top_ind=top_ind, top_c=top_c, maxshare=maxshare, mean_r=sub.r10.mean(),
                        net=(sub.r10-0.005).sum(), first=sub.date.min()))
wkdf = pd.DataFrame(wk_rows).sort_values("week")
print(f"\nWEEKS total={len(wkdf)} mapped_events/week med={wkdf.n_mapped.median():.0f} mean={wkdf.n_mapped.mean():.2f} "
      f"maxshare med={wkdf.maxshare.median():.3f} p90={wkdf.maxshare.quantile(.9):.3f} max={wkdf.maxshare.max():.3f}")
for lab, sel in (("literal_maxshare>0.30", wkdf.maxshare > 0.30),
                 ("n_mapped>=10_and_maxshare>0.30", (wkdf.n_mapped >= 10) & (wkdf.maxshare > 0.30)),
                 ("n_mapped>=5_and_maxshare>0.30", (wkdf.n_mapped >= 5) & (wkdf.maxshare > 0.30))):
    conc = wkdf[sel]; rest = wkdf[~sel.fillna(False)]
    ev_c = ev[ev.week.isin(set(conc.week))]; ev_r = ev[~ev.week.isin(set(conc.week))]
    print(f"CONC {lab}: weeks={len(conc)}/{len(wkdf)} ({len(conc)/len(wkdf):.3f}) events_in={len(ev_c)} ({len(ev_c)/len(ev):.3f}) "
          f"mean_in={ev_c.r10.mean() if len(ev_c) else float('nan'):.4f} share_net_in={(ev_c.r10-0.005).sum()/tot_net if len(ev_c) else 0:.3f} | "
          f"rest_weeks={len(rest)} events_rest={len(ev_r)} mean_rest={ev_r.r10.mean():.4f} med_rest={ev_r.r10.median():.4f} "
          f"win_rest={(ev_r.r10>0).mean():.3f} share_net_rest={(ev_r.r10-0.005).sum()/tot_net:.3f}")
print("CONC top-industry frequency (literal): " + "; ".join(
    f"{k}:{v}" for k, v in wkdf[wkdf.maxshare > 0.30].top_ind.value_counts().head(10).items()))
print("CONC weeks by year (literal): " + "; ".join(
    f"{y}:{int(((wkdf.week.str[:4]==str(y)) & (wkdf.maxshare>0.30)).sum())}/{int((wkdf.week.str[:4]==str(y)).sum())}"
    for y in range(2021, 2027)))
wkdf.to_csv(f"{HERE}/weeks.csv", index=False)
ev.to_csv(f"{HERE}/events.csv", index=False)
g.to_csv(f"{HERE}/industry.csv")

# --- portfolio diagnostics ---
def allowed_days(conc_weeks):
    # signal day allowed if its ISO week not in conc_weeks
    allow = np.ones(T, bool)
    for t in range(T):
        ic = dt.date.fromisoformat(days[t]).isocalendar()
        if f"{ic[0]}-W{ic[1]:02d}" in conc_weeks: allow[t] = False
    return allow
conc_lit = set(wkdf.loc[wkdf.maxshare > 0.30, "week"])
conc_n10 = set(wkdf.loc[(wkdf.n_mapped >= 10) & (wkdf.maxshare > 0.30), "week"])
g_mapped = g.drop(index="UNMAPPED", errors="ignore")
top_mapped_net = g_mapped.sort_values("share_net", ascending=False).index[0]
print(f"TOP-MAPPED by_share_net={top_mapped_net} n={int(g.loc[top_mapped_net,'n'])} "
      f"share_net={g.loc[top_mapped_net,'share_net']:.3f} mean={g.loc[top_mapped_net,'mean']:.4f} med={g.loc[top_mapped_net,'med']:.4f}")
top_net_idx = sec_i[top_mapped_net]
configs = [
    ("MAPPED-ONLY", mask & (ind >= 0)[None, :]),
    ("UNMAPPED-ONLY", mask & (ind < 0)[None, :]),
    ("EXCL-CONC-WEEKS-literal>30%", mask & allowed_days(conc_lit)[:, None]),
    ("EXCL-CONC-WEEKS-n>=10>30%", mask & allowed_days(conc_n10)[:, None]),
    (f"EXCL-TOPMAPPEDNET-{top_mapped_net}", mask & (ind != top_net_idx)[None, :]),
]
print("\nPORTFOLIO diagnostics (8 slots, same engine; excl-conc is ex-post, not tradable)")
for name, mq in configs:
    oo = run(mq)
    print(f" {name}: cand/day mean={mq[s:e].sum(1).mean():.2f} "
          + " ".join(f"cost{c}={summ(oo, ci)}" for ci, c in enumerate((0.0025, 0.005, 0.01))), flush=True)
    oo1 = run(mq, end="2023-12-29"); oo2 = run(mq, start="2024-01-02")
    print(f"   seg21-23 0.5%={summ(oo1,1)} seg24-26 0.5%={summ(oo2,1)}", flush=True)
print("SAVED events.csv weeks.csv industry.csv; TRIALS=6 configs (1 base+mapped-only+unmapped-only+excl-conc literal+excl-conc n>=10+excl-top-mapped-net); 30% fixed, no search")
