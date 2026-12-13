#!/usr/bin/env python3
"""HELPER_TODO 1535: leave-one-industry-out terminal-value change.
Base = cold-pool candidate, item62 D+gate lag1 as reproduced in 1534_10
(engine reused verbatim; baseline cell must replicate 1534 cap=inf x H10):
 main board, price>=3, point-in-time isST excluded, no |daily ret|>25% in 60d,
 >=60 traded days in panel, finite 20d mean turnover (1534 elig, kept for
 replication); candidate = r20 top40% & amt20 (close*vol proxy) lowest20% &
 drawdown-from-60d-high deepest20%; 8 slots equal weight, signal T close,
 buy T+1 close (lag1), hold 10d close sell, defer limit-down/suspended,
 market gate = entry-day main-board EW level > 20d MA.
This item only: rerun excluding each industry in turn (candidate-level
exclusion; eligibility/percentiles/gate unchanged), report full table.
INDUSTRY FIELD (unverified): local 3y daily has NO industry column; repo
angle1597/ashare-data has no industry mapping file (checked 346/318 reports
via PAT get-file 2026-12-13: both state SW-L1 PIT unverified). Only existing
mapping = Sina 48-industry CURRENT snapshot 2026-12-11 (helper-45 csv, excl.
xingu), as used in items 45/270/318/346: static, non-PIT, survivorship bias,
NOT Shenwan. Unmapped is NOT an industry: kept in baseline, and its exclusion
run is labelled stratum-diagnostic only. No code-prefix pseudo-industry.
Trials: 50 configs (baseline + 48 industries + unmapped stratum) x 3 costs x
30 seeds, all reported, no peak picking, no new parameter search; base rule
itself from ~15,000 prior sets (item62/1525).
Data: local 3y daily 2023-12-12..2026-12-11, unadjusted; isST missing last
3 days -> ineligible at entry (as 1534).
"""
import os, json, hashlib
import numpy as np, pandas as pd

F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
IND_CSV = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv")
df = pd.read_csv(F, usecols=["date","symbol","open","high","low","close","volume","isST","turnover"])
print(f"COLUMNS {list(df.columns)} industry_column_present="
      f"{any(c in df.columns for c in ('industry','sector','sw','申万'))}")
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d:i for i,d in enumerate(days)}; si = {s:i for i,s in enumerate(syms)}
def mat(col):
    m = np.full((T,N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
O,H,L,C,V,TURN = mat("open"),mat("high"),mat("low"),mat("close"),mat("volume"),mat("turnover")
ISST = mat("isST")
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)}")

main = np.array([s[2:5] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1,T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x,w):
    cs = np.cumsum(x,0,dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad,61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT,20)/20
turn_ok = np.isfinite(TURN)
turn20 = rsum(np.where(turn_ok,TURN,0.0),20)/np.maximum(rsum(turn_ok,20),1)
turn20[rsum(turn_ok,20) < 15] = np.nan
r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C,np.nan); hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded,0)
elig = main & traded & (nhist>=60) & (Cf>=3) & (ISST==0) & (bad60==0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20>0) & np.isfinite(turn20)
def pct(x):
    P = np.full_like(x,np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t,idx])); P[t,idx] = (o+0.5)/len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
base_mask = elig & (r20p>0.6) & (amtp<=0.2) & (offp<=0.2)
P = np.cumprod(1+Rc,axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None]>0) & (ISST==0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0.0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl>ma

# --- industry proxy map (Sina 48, current snapshot, unverified; as 346) ---
print(f"INPUT industry_csv={IND_CSV} sha256[:16]="
      f"{hashlib.sha256(open(IND_CSV,'rb').read()).hexdigest()[:16]}")
mem = pd.read_csv(IND_CSV, dtype=str); mem_all = len(mem)
mem = mem[mem.sector_name != "次新股"].copy()
sectors = sorted(mem.sector_name.unique()); sec_i = {s:k for k,s in enumerate(sectors)}
sym_i = {s[-6:]: j for j,s in enumerate(syms)}
ind = np.full(N,-1); dup = 0
for r in mem.itertuples():
    j = sym_i.get(r.code)
    if j is None: continue
    if ind[j] >= 0: dup += 1; continue
    ind[j] = sec_i[r.sector_name]
print(f"INDUSTRY proxy_rows={mem_all} excl_xingu_rows={len(mem)} sectors={len(sectors)} "
      f"panel_mapped={int((ind>=0).sum())}/{N} ({(ind>=0).mean():.4f}) dup_ignored={dup} "
      f"unmapped={int((ind<0).sum())} (SW-L1 PIT unverified, static current snapshot)")

COSTS = np.array([0.0025,0.005,0.01]); Hd = 10
S = 61; E = T-1
print(f"ENTRY window {days[S]}..{days[E]} ({E-S+1} days) gate_open_days={int(above[S:E].sum())}/{E-S}")
elig_cnt = elig[S-1:E].sum(1)
print(f"FUNNEL elig/day median={np.median(elig_cnt):.0f} mean={elig_cnt.mean():.1f}")
cand_days = base_mask[S-1:E-1].sum(1)
print(f"FUNNEL baseline cand_stockdays={int(cand_days.sum())} cand/day median={np.median(cand_days):.1f} "
      f"mean={cand_days.mean():.2f} zero_days={int((cand_days==0).sum())}/{len(cand_days)}")
# candidate composition by industry (signal days S-1..E-2)
sub = base_mask[S-1:E-1]
comp = {}
for k,sname in enumerate(sectors):
    comp[sname] = int(sub[:, ind==k].sum())
comp["UNMAPPED"] = int(sub[:, ind<0].sum())
tot = int(sub.sum())
print(f"FUNNEL cand mapped_share={1-comp['UNMAPPED']/tot:.4f} unmapped={comp['UNMAPPED']}/{tot} "
      f"industries_with_candidates={sum(1 for s in sectors if comp[s]>0)}/{len(sectors)}")

def run(mask_, nsim=30, seed0=0):
    cands = [None]*T
    for t in range(S,E):
        if not above[t]: continue
        idx = np.where(mask_[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); curves = np.zeros((nsim,E-S+1,nc)); ntr = np.zeros(nsim)
    for k in range(nsim):
        rng = np.random.default_rng(seed0+k)
        cap = np.full((8,nc),1.0/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8; ntl=0
        for t in range(S,E+1):
            for j in range(8):
                i = hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==E):
                    r = P[t,i]/P[ent[j],i]-1; cap[j] *= (1+r-COSTS); hold[j]=-1; ntl+=1
            if t<E and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}
                    cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            eq = cap.sum(0).copy()
            for j in range(8):
                if hold[j]>=0: eq += cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]]-1)
            curves[k,t-S] = eq
        ntr[k]=ntl
    return curves, ntr

def summ(curves):
    fin = curves[:,-1,:]; out = {}
    for ci,c in enumerate(COSTS):
        v = fin[:,ci]
        out[str(c)] = dict(med=round(float(np.median(v)),4),
                           p10=round(float(np.percentile(v,10)),4),
                           p90=round(float(np.percentile(v,90)),4))
    med_curve = np.median(curves[:,:,1],axis=0)
    mdds=[(curves[k,:,1]/np.maximum.accumulate(curves[k,:,1])-1).min()
          for k in range(curves.shape[0])]
    out["mdd_seedmed_05"] = round(float(np.median(mdds)),4)
    def ratio(d0,d1):
        i0 = max(i for i,d in enumerate(days) if d<=d0)-S
        i1 = max(i for i,d in enumerate(days) if d<=d1)-S
        base = np.ones(curves.shape[0]) if i0<0 else curves[:,i0,1]
        return round(float(np.median(curves[:,i1,1]/base)),4)
    out["seg_2024_2025_05"] = round(float(np.median(
        curves[:,max(i for i,d in enumerate(days) if d<="2025-12-31")-S,1])),4)
    out["seg_2026_05"] = ratio("2025-12-31",days[E])
    out["year_2024_partial_05"] = round(float(np.median(
        curves[:,max(i for i,d in enumerate(days) if d<="2024-12-31")-S,1])),4)
    out["year_05"] = {str(y): ratio(f"{y-1}-12-31", f"{y}-12-31") for y in (2025,2026)}
    wk = pd.Series(med_curve,index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    ew = pd.Series(lvl[S:E+1],index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    d = (wk.pct_change()-ew.pct_change()).dropna()
    out["weekly_t_vs_ew"] = round(float(d.mean()/(d.std(ddof=1)/np.sqrt(len(d)))),3) \
        if len(d)>2 and d.std(ddof=1)>0 else None
    out["weeks"] = int(len(d)); out["wk_excess_mean"] = round(float(d.mean()),5)
    return out

ew_fin = float(lvl[E]/lvl[S-1]); ew_curve = lvl[S:E+1]/lvl[S-1]
ew_mdd = float((ew_curve/np.maximum.accumulate(ew_curve)-1).min())
print(f"CONTROL equal_weight fin={ew_fin:.4f} mdd={ew_mdd:.4f} window {days[S]}..{days[E]} (gross)")

curves_b, ntr_b = run(base_mask); sb = summ(curves_b)
fin_b = curves_b[:,-1,1]
print(f"\nBASELINE ntr_med={np.median(ntr_b):.0f} ({int(ntr_b.min())}-{int(ntr_b.max())}) "
      f"fin_med 0.25/0.5/1% = {sb['0.0025']['med']}/{sb['0.005']['med']}/{sb['0.01']['med']} "
      f"p10_05={sb['0.005']['p10']} p90_05={sb['0.005']['p90']} mdd05={sb['mdd_seedmed_05']} "
      f"seg24-25={sb['seg_2024_2025_05']} seg26={sb['seg_2026_05']} wk_t={sb['weekly_t_vs_ew']} "
      f"(1534 cap=inf H10 replication check: 2.4993/2.2559/1.8370)")

results = {}
for k,sname in enumerate(sectors):
    mask_ = base_mask & (ind[None,:] != k)
    curves,ntr = run(mask_); s = summ(curves); fin = curves[:,-1,1]
    s.update(cand_stockdays=comp[sname], cand_share=round(comp[sname]/tot,4),
             panel_members=int((ind==k).sum()),
             ntr_med=float(np.median(ntr)),
             delta_med_05=round(s["0.005"]["med"]-sb["0.005"]["med"],4),
             paired_diff_med_05=round(float(np.median(fin-fin_b)),4),
             paired_ratio_med_05=round(float(np.median(fin/fin_b)),4),
             pct_seeds_above_base=round(float((fin>fin_b).mean()),4))
    results[sname] = s
    print(f"EXCL {sname}: members={s['panel_members']} cand={comp[sname]} ({s['cand_share']:.4f}) "
          f"ntr_med={s['ntr_med']:.0f} fin_med {s['0.0025']['med']}/{s['0.005']['med']}/{s['0.01']['med']} "
          f"delta05={s['delta_med_05']:+.4f} paired_diff={s['paired_diff_med_05']:+.4f} "
          f"ratio={s['paired_ratio_med_05']:.4f} above={s['pct_seeds_above_base']:.3f} "
          f"mdd05={s['mdd_seedmed_05']} seg24-25={s['seg_2024_2025_05']} seg26={s['seg_2026_05']} wk_t={s['weekly_t_vs_ew']}")

# unmapped stratum exclusion (NOT an industry; diagnostic only)
mask_u = base_mask & (ind[None,:] >= 0)
curves_u,ntr_u = run(mask_u); su = summ(curves_u); fin_u = curves_u[:,-1,1]
su.update(cand_stockdays=comp["UNMAPPED"], cand_share=round(comp["UNMAPPED"]/tot,4),
          ntr_med=float(np.median(ntr_u)),
          delta_med_05=round(su["0.005"]["med"]-sb["0.005"]["med"],4),
          paired_diff_med_05=round(float(np.median(fin_u-fin_b)),4),
          paired_ratio_med_05=round(float(np.median(fin_u/fin_b)),4),
          pct_seeds_above_base=round(float((fin_u>fin_b).mean()),4))
print(f"EXCL UNMAPPED(stratum,not industry): cand={comp['UNMAPPED']} ({su['cand_share']:.4f}) "
      f"ntr_med={su['ntr_med']:.0f} fin_med {su['0.0025']['med']}/{su['0.005']['med']}/{su['0.01']['med']} "
      f"delta05={su['delta_med_05']:+.4f} paired_diff={su['paired_diff_med_05']:+.4f} "
      f"ratio={su['paired_ratio_med_05']:.4f} above={su['pct_seeds_above_base']:.3f} "
      f"mdd05={su['mdd_seedmed_05']} seg24-25={su['seg_2024_2025_05']} seg26={su['seg_2026_05']} wk_t={su['weekly_t_vs_ew']}")

# random same-shape control (elig random, H10, same gate) as 1534
curves_r,ntr_r = run(elig.copy()); sr = summ(curves_r)
print(f"CONTROL random_elig_H10_gate ntr_med={np.median(ntr_r):.0f} fin_med "
      f"{sr['0.0025']['med']}/{sr['0.005']['med']}/{sr['0.01']['med']} p10_05={sr['0.005']['p10']} mdd05={sr['mdd_seedmed_05']}")

deltas = np.array([results[s]["delta_med_05"] for s in sectors])
shares = np.array([results[s]["cand_share"] for s in sectors])
order = np.argsort(-deltas)
print(f"\nSUMMARY industries={len(sectors)} delta05 median={np.median(deltas):+.4f} "
      f"mean={deltas.mean():+.4f} min={deltas.min():+.4f} ({sectors[int(np.argmin(deltas))]}) "
      f"max={deltas.max():+.4f} ({sectors[int(np.argmax(deltas))]}) "
      f"excl_raises_fin={int((deltas>0).sum())} excl_lowers_fin={int((deltas<0).sum())} "
      f"|delta|<=0.05: {int((np.abs(deltas)<=0.05).sum())} |delta|>0.2: {int((np.abs(deltas)>0.2).sum())}")
print(f"SUMMARY corr(cand_share,delta05)={np.corrcoef(shares,deltas)[0,1]:.4f} "
      f"corr(cand_share,|delta05|)={np.corrcoef(shares,np.abs(deltas))[0,1]:.4f}")
print("TOP5 excl-raises-most: " + "; ".join(
    f"{sectors[i]} delta={deltas[i]:+.4f} cand_share={shares[i]:.4f} fin05={results[sectors[i]]['0.005']['med']}"
    for i in order[:5]))
print("BOTTOM5 excl-lowers-most: " + "; ".join(
    f"{sectors[i]} delta={deltas[i]:+.4f} cand_share={shares[i]:.4f} fin05={results[sectors[i]]['0.005']['med']}"
    for i in order[-5:][::-1]))
fin05 = np.array([results[s]["0.005"]["med"] for s in sectors])
print(f"SUMMARY excl fin05 range {fin05.min():.4f}..{fin05.max():.4f} vs baseline {sb['0.005']['med']} "
      f"vs EW {ew_fin:.4f}; all_above_EW={bool((fin05>ew_fin).all())} "
      f"wk_t range {min(results[s]['weekly_t_vs_ew'] for s in sectors)}.."
      f"{max(results[s]['weekly_t_vs_ew'] for s in sectors)} baseline_wk_t={sb['weekly_t_vs_ew']}")
print("\nJSON " + json.dumps({"ew_fin":round(ew_fin,4),"ew_mdd":round(ew_mdd,4),
      "baseline":sb,"baseline_ntr_med":float(np.median(ntr_b)),
      "random_H10":sr,"unmapped_excl":su,"excl":results},ensure_ascii=False))
print("TRIALS configs=50 (baseline+48 industries+unmapped stratum) x 3 costs x 30 seeds; "
      "all reported, no peak adoption, no industry filter; proxy unverified")
