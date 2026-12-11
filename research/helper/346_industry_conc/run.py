#!/usr/bin/env python3
"""Item 346: item-62 industry concentration: actual holding share by industry and
terminal value after removing the LARGEST holding industry (not strongest, cf 318).
Industry: Shenwan L1 UNVERIFIED/missing locally (270/318); labelled proxy = Sina
48-industry CURRENT snapshot 2026-12-11 (helper-45 csv, excl. xingu), static,
non-PIT, survivorship bias; unmapped is NOT an industry, kept as own stratum.
Frozen: holding share primary = daily capital weight (0.5% cost arm, end-of-day
after exits/entries, 30 seeds x 8 slots, denominator = total equity incl cash);
also slot-days share of occupied and entry-count share. Largest = mapped industry
with max capital-weight share; sensitivity excl top-3 by same ranking. Ex-post
diagnostic, not a tradable filter. Trials: 5 configs + random control, no search.
Engine item-62 verbatim (8 slots, hold10d, T+1 close buy, cold triple, 20d gate,
main-board PIT non-ST, >=3, incl delisted)."""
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
def run(mask_, K=8, Hd=10, lag=1, costs=(0.0025, 0.005, 0.01), start="2021-01-04", end="2026-11-30", nsim=30, curve=False, record=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        mm = mask_[t-lag] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim); curves = []
    NB = len(sectors)+1  # last bucket = UNMAPPED
    slot_days = np.zeros(NB); cap_w = np.zeros(NB); entries_b = np.zeros(NB); entry_sym = np.zeros(N)
    d_occ=[]; d_maxmap=[]; d_hhi_all=[]; d_hhi_map=[]; d_unmap=[]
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
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                        if record:
                            b = ind[i] if ind[i] >= 0 else NB-1; entries_b[b] += 1; entry_sym[i] += 1
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-s] = v.sum(0)
            if record:
                tot = v[:, 1].sum(); occ = 0; day_c = np.zeros(NB)
                for j in range(K):
                    i = hold[j]
                    if i >= 0:
                        b = ind[i] if ind[i] >= 0 else NB-1
                        slot_days[b] += 1; cap_w[b] += v[j, 1]/tot; day_c[b] += 1; occ += 1
                d_occ.append(occ)
                if occ > 0:
                    d_unmap.append(day_c[-1]/occ)
                    d_hhi_all.append(float(((day_c/occ)**2).sum()))
                    mc = day_c[:-1]
                    if mc.sum() > 0:
                        d_maxmap.append(float(mc.max()/occ)); d_hhi_map.append(float(((mc/mc.sum())**2).sum()))
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl
        if curve: curves.append(eq)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e-s)/243, s=s, e=e)
    if curve: out["curves"] = np.array(curves)
    if record: out["hold"] = dict(slot_days=slot_days, cap_w=cap_w, entries=entries_b, entry_sym=entry_sym,
        occ=np.array(d_occ), maxmap=np.array(d_maxmap), hhi_all=np.array(d_hhi_all),
        hhi_map=np.array(d_hhi_map), unmap=np.array(d_unmap), ndays=e-s+1)
    return out
def summ(o, ci):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med), 3), p10=round(float(np.percentile(f, 10)), 3),
        p90=round(float(np.percentile(f, 90)), 3), cagr=round(float(med**(1/o["yrs"])-1), 3),
        mdd_med=round(float(np.median(md)), 3), ntr=int(np.median(o["ntr"])))

def yearly_weekly(o_):
    cur_ = o_["curves"][:, :, 1]; s_, e_ = o_["s"], o_["e"]; dts_ = np.array(days[s_:e_+1]); yr_ = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dts_])[0]; i0 = max(idx[0]-1, 0); i1 = idx[-1]
        rr = cur_[:, i1]/cur_[:, i0]-1 if y > 2021 else cur_[:, i1]-1
        yr_[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    lr_ = np.diff(np.log(np.median(cur_, axis=0))); br_ = mret[s_+1:e_+1]; wk_ = {}
    for i, dd in enumerate(dts_[1:]):
        key = dt.date.fromisoformat(dd).isocalendar()[:2]; wk_.setdefault(key, [0.0, 0.0])
        wk_[key][0] += lr_[i]; wk_[key][1] += br_[i]
    kk = sorted(wk_); a_ = np.array([wk_[k][0] for k in kk]); b_ = np.array([wk_[k][1] for k in kk])
    tt_, pp_ = stats.ttest_rel(a_, b_)
    return yr_, dict(n_weeks=len(kk), mean_wk_excess=round(float(np.mean(a_-b_)), 4), t=round(float(tt_), 2), p=round(float(pp_), 4))

o = run(mask, curve=True, record=True); s, e = o["s"], o["e"]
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
print(f"FUNNEL window days={e-s+1} elig/day med={int(np.median(elig[s:e].sum(1)))} "
      f"cand/day med={int(np.median(mask[s:e].sum(1)))} mean={mask[s:e].sum(1).mean():.2f} "
      f"zero-cand days={int((mask[s:e].sum(1)==0).sum())} gate-open days={int(above[s:e].sum())}")

# --- actual holdings concentration (30 seeds, daily EOD) ---
H = o["hold"]; NB = len(sectors)+1; names_b = sectors + ["UNMAPPED"]
cap_share = H["cap_w"]/(30*H["ndays"])          # of total equity incl cash
slot_share_occ = H["slot_days"]/H["slot_days"].sum()
entry_share = H["entries"]/H["entries"].sum()
order = np.argsort(-cap_share)
print(f"HOLDINGS seeds=30 ndays={H['ndays']} slot_days_total={int(H['slot_days'].sum())} entries_total={int(H['entries'].sum())} "
      f"occ_slots_mean={H['occ'].mean():.3f} occ_med={np.median(H['occ']):.0f} cash_cap_share={1-cap_share.sum():.4f} "
      f"mapped_cap_share={cap_share[:-1].sum():.4f} unmapped_cap_share={cap_share[-1]:.4f} "
      f"mapped_slot_share_occ={slot_share_occ[:-1].sum():.4f} mapped_entry_share={entry_share[:-1].sum():.4f}")
print(f"HOLDINGS daily: max_mapped_share_of_occ med={np.median(H['maxmap']):.3f} p90={np.percentile(H['maxmap'],90):.3f} "
      f"frac_days_maxmap>=0.25={(H['maxmap']>=0.25).mean():.3f} >=0.375={(H['maxmap']>=0.375).mean():.3f} "
      f"HHI_incl_unmapped_bucket mean={H['hhi_all'].mean():.4f} HHI_mapped_renorm mean={H['hhi_map'].mean():.4f} "
      f"unmapped_share_occ med={np.median(H['unmap']):.3f}")
for k in (1,3,5,10):
    mo = [b for b in order if b < NB-1][:k]
    print(f"HOLDINGS mapped top{k} by cap: cap_share={cap_share[mo].sum():.4f} cap_share_of_mapped={cap_share[mo].sum()/cap_share[:-1].sum():.4f} "
          f"slot_share_occ={slot_share_occ[mo].sum():.4f} entry_share={entry_share[mo].sum():.4f} industries={','.join(names_b[b] for b in mo)}")
hhi_cap_map = float(((cap_share[:-1]/cap_share[:-1].sum())**2).sum())
print(f"HOLDINGS HHI_cap_mapped_renorm={hhi_cap_map:.4f} effN={1/hhi_cap_map:.1f} industries_held={int((H['entries'][:-1]>0).sum())}")
print("HOLDING BY INDUSTRY sorted cap_share desc (Sina proxy NOT Shenwan; cap=of equity incl cash)")
for b in order:
    if H["entries"][b] == 0: continue
    nsym_h = int(((H["entry_sym"]>0) & (ind==b)).sum()) if b < NB-1 else int(((H["entry_sym"]>0) & (ind<0)).sum())
    print(f" HOLD {names_b[b]}: cap_share={cap_share[b]:.4f} slot_share_occ={slot_share_occ[b]:.4f} entries={int(H['entries'][b])} "
          f"entry_share={entry_share[b]:.4f} nsym_held={nsym_h} slot_days={int(H['slot_days'][b])}")
mapped_order = [b for b in order if b < NB-1]
largest = names_b[mapped_order[0]]; largest3 = [names_b[b] for b in mapped_order[:3]]
print(f"LARGEST mapped by cap_share: {largest} cap_share={cap_share[mapped_order[0]]:.4f} "
      f"slot_share_occ={slot_share_occ[mapped_order[0]]:.4f} entry_share={entry_share[mapped_order[0]]:.4f}; top3={','.join(largest3)}")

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
print(f"EVENTS gate-passing n={len(ev)} days={ev.t.nunique()} mapped={int((ev.ind>=0).sum())} "
      f"({(ev.ind>=0).mean():.3f}) unmapped={int((ev.ind<0).sum())} ({(ev.ind<0).mean():.3f}) "
      f"industries_present={ev.loc[ev.ind>=0,'industry'].nunique()}")
print(f"EVENTS mapped by segment: 2021-23 share={(ev[ev.yr<=2023].ind>=0).mean():.3f} n={int((ev.yr<=2023).sum())}; "
      f"2024-26 share={(ev[ev.yr>=2024].ind>=0).mean():.3f} n={int((ev.yr>=2024).sum())}")

tot_net = (ev.r10-0.005).sum()
g = ev.groupby("industry").agg(n=("r10", "size"), nsym=("sym", "nunique"), mean=("r10", "mean"),
    med=("r10", "median"), win=("r10", lambda x: (x > 0).mean()), net=("r10", lambda x: (x-0.005).sum()))
g["share_n"] = g.n/len(ev); g["share_net"] = g.net/tot_net
g["seg21_23"] = ev[ev.yr <= 2023].groupby("industry").r10.mean()
g["seg24_26"] = ev[ev.yr >= 2024].groupby("industry").r10.mean()
g["n21_23"] = ev[ev.yr <= 2023].groupby("industry").size()
g["n24_26"] = ev[ev.yr >= 2024].groupby("industry").size()
print(f"\nEVENT BY INDUSTRY sorted share_net desc (Sina proxy, NOT Shenwan; gross10d; "
      f"ALL mean={ev.r10.mean():.4f} med={ev.r10.median():.4f} win={(ev.r10>0).mean():.3f} tot_net={tot_net:.3f})")
for name, r in g.sort_values("share_net", ascending=False).iterrows():
    print(f" IND {name}: n={int(r.n)} nsym={int(r.nsym)} share_n={r.share_n:.3f} mean={r['mean']:.4f} med={r.med:.4f} "
          f"win={r.win:.3f} share_net={r.share_net:.3f} n21-23={0 if pd.isna(r.n21_23) else int(r.n21_23)} "
          f"seg21-23={r.seg21_23:.4f} n24-26={0 if pd.isna(r.n24_26) else int(r.n24_26)} seg24-26={r.seg24_26:.4f}")

gm = g.drop(index="UNMAPPED", errors="ignore").sort_values("share_net", ascending=False)
pos = gm[gm.net > 0]; pos_sum = pos.net.sum()
for k in (1, 3, 5, 10):
    print(f"CONC mapped top{k}: share_of_mapped_positive_net={pos.head(k).net.sum()/pos_sum:.3f} "
          f"share_net_all={gm.head(k).share_net.sum():.3f} share_n_all={gm.head(k).share_n.sum():.3f} "
          f"industries={','.join(gm.head(k).index)}")
hhi_n = float(((gm.n/gm.n.sum())**2).sum()); hhi_pos = float(((pos.net/pos_sum)**2).sum())
print(f"CONC mapped HHI_eventcount={hhi_n:.4f} effN={1/hhi_n:.1f} HHI_positive_net={hhi_pos:.4f} effN_pos={1/hhi_pos:.1f} "
      f"mapped_industries={len(gm)} positive_net_industries={len(pos)} mapped_net_sum={gm.net.sum():.3f} "
      f"mapped_share_net_all={gm.share_net.sum():.3f} unmapped_share_net={g.loc['UNMAPPED','share_net']:.3f}")
print("CONC bottom5 share_net: " + "; ".join(f"{k}:{v:.3f}(n={int(gm.loc[k,'n'])})" for k, v in gm.tail(5).share_net.items()))

top1 = gm.index[0]; top3 = list(gm.index[:3])
sub = ev[ev.industry == top1]
bysym = sub.groupby("sym").agg(n=("r10", "size"), net=("r10", lambda x: (x-0.005).sum()), mean=("r10", "mean")).sort_values("net", ascending=False)
print(f"TOP1 {top1}: n={len(sub)} nsym={sub.sym.nunique()} share_n={len(sub)/len(ev):.3f} share_net={gm.loc[top1,'share_net']:.3f} "
      f"mean={sub.r10.mean():.4f} med={sub.r10.median():.4f} win={(sub.r10>0).mean():.3f} "
      f"max_events_one_sym={int(bysym.n.max())} top_sym_net_share_within_top1={bysym.net.iloc[0]/bysym.net.sum():.3f} "
      f"top3_sym_net_share_within_top1={bysym.head(3).net.sum()/bysym.net.sum():.3f}")
print("TOP1 by-sym top5 (net desc): " + "; ".join(f"{k}:n={int(v.n)},net={v.net:.3f},mean={v['mean']:.4f}" for k, v in bysym.head(5).iterrows()))
for lab, drop in (("EXCL_TOP1", [top1]), ("EXCL_TOP3", top3)):
    rest = ev[~ev.industry.isin(drop)]
    print(f"EVENT {lab} drop={','.join(drop)}: n={len(rest)} mean={rest.r10.mean():.4f} med={rest.r10.median():.4f} "
          f"win={(rest.r10>0).mean():.3f} share_net_retained={(rest.r10-0.005).sum()/tot_net:.3f}")

base_fin = o["fin"][:, 1]
configs = [
    (f"EXCL-LARGEST-{largest}", mask & ~np.isin(ind, [sec_i[largest]])[None, :]),
    (f"EXCL-LARGEST3-{'+'.join(largest3)}", mask & ~np.isin(ind, [sec_i[x] for x in largest3])[None, :]),
    ("MAPPED-ONLY", mask & (ind >= 0)[None, :]),
    ("UNMAPPED-ONLY", mask & (ind < 0)[None, :]),
]
print("\nPORTFOLIO diagnostics (8 slots, same engine, 30 seeds paired vs baseline; excl ex-post largest holding industry)")
for name, mq in configs:
    oo = run(mq, curve=name.startswith("EXCL-LARGEST-"))
    d = oo["fin"][:, 1]-base_fin; ratio = oo["fin"][:, 1]/base_fin
    print(f" {name}: cand/day mean={mq[s:e].sum(1).mean():.2f} "
          + " ".join(f"cost{c}={summ(oo, ci)}" for ci, c in enumerate((0.0025, 0.005, 0.01)))
          + f" paired0.5% diff_med={np.median(d):.3f} ratio_med={np.median(ratio):.3f} frac_seeds_above_base={(d>0).mean():.3f}", flush=True)
    if "curves" in oo:
        yy, ww = yearly_weekly(oo); print(f"   yearly0.5%={yy} weekly={ww}", flush=True)
    oo1 = run(mq, end="2023-12-29"); oo2 = run(mq, start="2024-01-02")
    print(f"   seg21-23 0.5%={summ(oo1,1)} seg24-26 0.5%={summ(oo2,1)}", flush=True)
print("TRIALS=5 portfolio configs (baseline+excl-largest+excl-largest3+mapped-only+unmapped-only)+random control; no search; Shenwan L1 UNVERIFIED")
