#!/usr/bin/env python3
"""Item 353: 62 fin-filter strength comparison, 3 cells.
A base62 (no fin gate, terminal 2.535@0.5% known)
B base + latest announced epsTTM>=0 (236/248/271 plus_earnings, 2.044@0.5%;
  mapping exactly 236: sort pubDate/statDate, last record per pubDate, event at
  first trading day >= pubDate, ffill, epsTTM<0 excluded, no-record retained.
  Note: pubDate==signal day is therefore allowed (248 audited: 57 cand-days;
  strict next-day variant 1.979@0.5% in 248, not rerun here).)
C strong: latest TWO distinct-pubDate records epsTTM>=0 AND latest netProfit>0
  AND latest MBRevenue YoY>0 (YoY vs same statDate period prior year; fields
  exist in fin_bs.parquet). Missing prev-record / netProfit / YoY -> excluded
  (strong gate requires evidence; differs from B no-record-retained).
Engine identical to 248/236: G1 r20 pct>0.6 / G2 amt20 pct<=0.2 / G3 off60
pct<=0.2 at signal t-1, G4 entry-day main-board EQW > 20d MA, buy t close,
hold 10d, 8 slots, seeds 0..29, costs 0.25/0.5/1%, 2021-01-04..2026-11-30,
main board incl delisted, PIT isST, >=120d, price>=3, no |R|>25% in prior 60d.
No parameter search; 3 pre-defined cells only.
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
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
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base_common = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig = base_common & main & (Cf >= 3) & (~ISST)

# ---------------- fin: build B and C gates with same event mapping ----------------
fin = pd.read_parquet(f"{W}/data/fin_bs.parquet", engine="pyarrow")
print(f"FIN cols={list(fin.columns)} rows={len(fin)}")
for c in ["epsTTM","netProfit","MBRevenue"]:
    fin[c] = pd.to_numeric(fin[c], errors="coerce")
    print(f"FIN {c}: nan={int(fin[c].isna().sum())} <=0={int((fin[c]<=0).sum())} <0={int((fin[c]<0).sum())}")
fin["code2"] = fin["code"].str.replace(".", "", regex=False)
fin["pub"] = fin["pubDate"].astype(str).str[:10]
fin["stat"] = fin["statDate"].astype(str).str[:10]
# MBRevenue YoY: same code, statDate exactly one year earlier (cumulative YTD fields)
fin["stat_dt"] = pd.to_datetime(fin["stat"])
prior = fin[["code2","stat_dt","MBRevenue"]].copy()
prior["stat_dt"] = prior["stat_dt"] + pd.DateOffset(years=1)
prior = prior.rename(columns={"MBRevenue":"MBRevenue_prior"})
fin = fin.merge(prior, on=["code2","stat_dt"], how="left")
fin["rev_yoy"] = fin["MBRevenue"]/fin["MBRevenue_prior"] - 1
fin.loc[~(fin["MBRevenue_prior"] > 0), "rev_yoy"] = np.nan
print(f"FIN rev_yoy nan={int(fin['rev_yoy'].isna().sum())}/{len(fin)} "
      f"rev_yoy>0={int((fin['rev_yoy']>0).sum())} median={fin['rev_yoy'].median():.3f}")
print(f"FIN dup code+statDate groups>1: {int((fin.groupby(['code2','stat']).size()>1).sum())}")

fin_s = fin.sort_values(["pubDate","statDate"]).reset_index(drop=True)
sidx = {s:i for i,s in enumerate(syms)}; days_arr = np.array(days)
# event matrices (236 semantics: later record overwrites same mapped day)
ev_eps = np.full((T,N), np.nan); ev_prev = np.full((T,N), np.nan)
ev_net = np.full((T,N), np.nan); ev_yoy = np.full((T,N), np.nan)
ev_has = np.zeros((T,N), dtype=bool)
for code, gg in fin_s.groupby("code2"):
    if code not in sidx: continue
    gg = gg.groupby("pubDate").tail(1)          # exactly as 236
    pos = np.searchsorted(days_arr, gg["pub"].values, side="left")
    eps = gg["epsTTM"].values; net = gg["netProfit"].values; yoy = gg["rev_yoy"].values
    j = sidx[code]; prev_eps = np.nan
    for p, e, nt, yy in zip(pos, eps, net, yoy):
        if p < T:
            ev_eps[p,j] = e; ev_prev[p,j] = prev_eps; ev_net[p,j] = nt; ev_yoy[p,j] = yy
            ev_has[p,j] = True
        prev_eps = e
def ffill(ev, has):
    rows = np.where(has, np.arange(T)[:,None], -1)
    last = np.maximum.accumulate(rows, axis=0); known = last >= 0
    jj = np.arange(N)[None,:]; safe = np.maximum(last, 0)
    return np.where(known, ev[safe, jj], np.nan), known
# B: ffill only on finite-eps events (236 semantics)
eps_ff, known = ffill(ev_eps, np.isfinite(ev_eps))
fin_ok_B = np.ones((T,N), dtype=bool); fin_ok_B[known] = ~(eps_ff[known] < 0)
# C: ffill full record state on any-record events
eps2_ff, known2 = ffill(ev_eps, ev_has)
prev_ff, _ = ffill(ev_prev, ev_has); net_ff, _ = ffill(ev_net, ev_has); yoy_ff, _ = ffill(ev_yoy, ev_has)
fin_ok_Cnaive = known2 & (eps2_ff >= 0) & (prev_ff >= 0) & (net_ff > 0) & (yoy_ff > 0)
# DATA DEFECT found in first run: MBRevenue present only in half-year/annual
# reports (Q1/Q3 coverage ~0.5%), so latest-record rev_yoy is NaN most of the
# year and Cnaive collapses from missingness, not filter strength. Fixed C:
# rev_yoy from latest announced record WITH MBRevenue (own pubDate mapping, PIT).
ev_yoy2 = np.full((T,N), np.nan); ev_has2 = np.zeros((T,N), dtype=bool)
for code, gg in fin_s.groupby("code2"):
    if code not in sidx: continue
    gg = gg[np.isfinite(gg["rev_yoy"].values)].groupby("pubDate").tail(1)
    pos = np.searchsorted(days_arr, gg["pub"].values, side="left")
    j = sidx[code]
    for p, yy in zip(pos, gg["rev_yoy"].values):
        if p < T: ev_yoy2[p,j] = yy; ev_has2[p,j] = True
yoy2_ff, known_yoy = ffill(ev_yoy2, ev_has2)
fin_ok_C = known2 & (eps2_ff >= 0) & (prev_ff >= 0) & (net_ff > 0) & known_yoy & (yoy2_ff > 0)
print(f"FIN MBRevenue coverage by stat month-day (share non-nan): "
      f"{fin.groupby(fin['stat'].str[5:])['MBRevenue'].apply(lambda x: round(float(x.notna().mean()),3)).to_dict()}")
print(f"FINMAP last day known frac={known[-1].mean():.3f} (248: 0.986)")

def make_mask(elig_):
    def pct(x):
        P = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig_[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
        return P
    return elig_ & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

maskA = make_mask(elig); maskB = maskA & fin_ok_B; maskC = maskA & fin_ok_C; maskCn = maskA & fin_ok_Cnaive
s0 = days.index("2021-01-04"); e0 = max(i for i,x in enumerate(days) if x <= "2026-11-30")
win = slice(s0, e0+1)
# funnel (candidate signal-days in window)
def funnel():
    a = maskA[win]
    stages = [("A_base62_cand", a),
              ("B_plus_eps>=0", maskB[win]),
              ("C_two_period_eps>=0", a & known2[win] & (eps2_ff[win]>=0) & (prev_ff[win]>=0)),
              ("C_netProfit>0", a & (net_ff[win]>0)),
              ("C_rev_yoy>0_latestMBRevRecord", a & known_yoy[win] & (yoy2_ff[win]>0)),
              ("C_strong_all_fixed", maskC[win]),
              ("Cnaive_strong_latestRecordYoY_DIAGNOSTIC", maskCn[win])]
    for nm, m in stages:
        cp = m.sum(1)
        print(f"FUNNEL {nm}: cand_days={int(m.sum())} mean/day={cp.mean():.2f} median={np.median(cp):.0f} "
              f"zero_days={int((cp==0).sum())} uniq_syms={int(m.any(0).sum())}")
    # why C drops B candidates
    b = maskB[win]
    print(f"FUNNEL B_dropped_by_C={int((b & ~maskC[win]).sum())} of B={int(b.sum())}; "
          f"among B: prev_eps<0_or_nan={int((b & ~(prev_ff[win]>=0)).sum())} "
          f"net<=0_or_nan={int((b & ~(net_ff[win]>0)).sum())} "
          f"yoy_fixed<=0_or_nan={int((b & ~(known_yoy[win] & (yoy2_ff[win]>0))).sum())} "
          f"yoy_fixed_nan={int((b & ~known_yoy[win]).sum())} "
          f"prev_nan={int((b & ~np.isfinite(prev_ff[win])).sum())}")
funnel()

# ---------------- engine (248-identical) ----------------
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

def run(mask_, elig_, K=8, Hd=10, lag=1, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i,x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        mm = mask_[t-lag] & traded[t] & elig_[t] & ~luS[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin_ = np.zeros((nsim,nc)); mdd = np.zeros((nsim,nc)); ntr = np.zeros(nsim)
    curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K,nc), 1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq = np.zeros((e-s+1,nc)); ntl=0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t,i] and not dnS[t,i] or t == e):
                    r = P[t,i]/P[ent[j],i]-1; cap[j] *= (1+r-np.array(costs)); hold[j]=-1; ntl+=1
            if t < e and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin_[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        if curve: curves.append(eq)
    out=dict(fin=fin_,mdd=mdd,ntr=ntr,s=s,e=e)
    if curve: out["curves"]=np.array(curves)
    return out

def summ(o, ci):
    f=o["fin"][:,ci]; md=o["mdd"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd_med=round(float(np.median(md)),3),
                ntr=int(np.median(o["ntr"])))

for nm, mk in [("A_base62", maskA), ("B_plus_earnings", maskB), ("C_strong_fixed", maskC), ("Cnaive_DIAGNOSTIC", maskCn)]:
    o = run(mk, elig, curve=True)
    seg1 = summ(run(mk, elig, end="2023-12-29"),1)
    seg2 = summ(run(mk, elig, start="2024-01-02"),1)
    print(f"CELL {nm}: costs={{ {', '.join(f'cost{c}: {summ(o,ci)}' for ci,c in enumerate((0.0025,0.005,0.01)))} }} "
          f"seg2021_23={seg1} seg2024_26={seg2}")
    cur = o["curves"][:,:,1]; dts = np.array(days[o["s"]:o["e"]+1]); yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dts])[0]; i0=max(idx[0]-1,0); i1=idx[-1]
        rr = cur[:,i1]/cur[:,i0]-1 if y>2021 else cur[:,i1]-1
        yr[y]=(round(float(np.median(rr)),3), round(float(np.percentile(rr,10)),3))
    print(f"CELL {nm} yearly_0.5% med/p10: {yr}")
    lr=np.diff(np.log(np.median(cur,axis=0))); br=mret[o["s"]+1:o["e"]+1]; wk={}
    for i,dd in enumerate(dts[1:]):
        key=dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0]); wk[key][0]+=lr[i]; wk[key][1]+=br[i]
    keys=sorted(wk); a=np.array([wk[k][0] for k in keys]); b=np.array([wk[k][1] for k in keys])
    tt,pp=stats.ttest_rel(a,b)
    print(f"CELL {nm} weekly t vs mainEQW: n_weeks={len(keys)} mean_wk_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f}")
    cum=1.0; parts={}
    for y in range(2023,2027):
        oy=run(mk, elig, start=f"{y}-01-01", end=f"{y}-12-31" if y<2026 else "2026-11-30")
        sy=summ(oy,1); parts[y]=sy; cum*=sy["med"]
    print(f"CELL {nm} rolling fixed-param yearly standalone 0.5% (pseudo-OOS, params fixed in-sample): "
          f"{parts} cum_product_of_medians={cum:.3f}")

print("REPRO check: A med@0.5%=2.535 mdd=-0.216 cand 5.89/day; B med 2.457/2.044/1.429 mdd@0.5%=-0.188 cand 3.69/day (236/248/271)")
bench = float(lvl[e0]/lvl[s0-1]); bpk=np.maximum.accumulate(lvl[s0:e0+1]); bmdd=float((lvl[s0:e0+1]/bpk-1).min())
print(f"BENCH mainEQW terminal={bench:.3f} mdd={bmdd:.3f} alt lvl[e]/lvl[s]={lvl[e0]/lvl[s0]:.3f}")
o_rc = run(elig, elig)
print(f"RANDOM control gated: {{ {', '.join(f'cost{c}: {summ(o_rc,ci)}' for ci,c in enumerate((0.0025,0.005,0.01)))} }}")
print("TRIALS: 3 pre-defined cells (A/B/C-fixed) + 1 post-hoc diagnostic cell Cnaive (data-defect check, disclosed) + MBRevenue coverage check x (full+2 segments+4 rolling years) + 1 random control, "
      "each 30 seeds x 3 costs; strong definition fixed before run (AND of two-period/net/revYoY); no parameter search")
