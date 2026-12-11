#!/usr/bin/env python3
"""Item 248: lookahead audit of the earnings-not-loss filter (62 + fin filter, helper-236
plus_earnings, terminal 2.044 @0.5%).

Questions:
 (1) Does the filter use only financials visible by announcement date (pubDate),
     never statDate (report period end)?
 (2) For every actual trade (30 seeds) and every candidate-day, is the pubDate of the
     epsTTM record actually used < buy date (and <= signal date)?
 (3) Borderline: pubDate == signal date (announcement counted visible at that day's
     close; if released after close this is intraday lookahead). How many trades,
     and what happens under a strict variant (record usable only from the first
     trading day AFTER pubDate)?
 (4) Fixed-seed sample of 30 trades listed one by one.
Engine/mapping replicated exactly from helper-236 run.py (62 D+gate lag1, 8 slots,
hold 10d, T signal T+1 close buy; fin: sort by pubDate/statDate, last record per
pubDate, eps_mat at first trading day >= pubDate, forward-fill, epsTTM<0 excluded,
no record retained). Reproduction check vs 236 printed.
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from collections import Counter

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
day_ord = np.array([dt.date.fromisoformat(x).toordinal() for x in days])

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

# ---------------- fin table audit ----------------
try: fin = pd.read_parquet(f"{W}/data/fin_bs.parquet", engine="pyarrow")
except Exception: fin = pd.read_parquet(f"{W}/data/fin_bs.parquet", engine="fastparquet")
print(f"FIN cols={list(fin.columns)}")
fin["epsTTM"] = pd.to_numeric(fin["epsTTM"], errors="coerce")
fin["code2"] = fin["code"].str.replace(".", "", regex=False)
fin["pub"] = fin["pubDate"].astype(str).str[:10]
fin["stat"] = fin["statDate"].astype(str).str[:10]
print(f"FIN rows={len(fin)} codes={fin['code2'].nunique()} pubDate {fin['pub'].min()}..{fin['pub'].max()} "
      f"statDate {fin['stat'].min()}..{fin['stat'].max()}")
print(f"FIN missing pubDate={int(fin['pub'].isna().sum())} statDate={int(fin['stat'].isna().sum())} "
      f"epsTTM_nan={int(fin['epsTTM'].isna().sum())} epsTTM<0={int((fin['epsTTM']<0).sum())}")
pub_o = np.array([dt.date.fromisoformat(x).toordinal() if len(x)==10 else -1 for x in fin["pub"]])
stat_o = np.array([dt.date.fromisoformat(x).toordinal() if len(x)==10 else -1 for x in fin["stat"]])
lag_ps = pub_o - stat_o
print(f"FIN pub-stat lag days: min={lag_ps.min()} p10={np.percentile(lag_ps,10):.0f} median={np.median(lag_ps):.0f} "
      f"p90={np.percentile(lag_ps,90):.0f} max={lag_ps.max()} pub<=stat rows={int((lag_ps<=0).sum())}")
dup_pub = fin.groupby(["code2","pub"]).size()
dup_stat = fin.groupby(["code2","stat"]).size()
print(f"FIN dup code+pubDate groups>1: {int((dup_pub>1).sum())} (max {int(dup_pub.max())}); "
      f"dup code+statDate groups>1: {int((dup_stat>1).sum())} (max {int(dup_stat.max())})")
# among code+pubDate duplicates, does eps sign differ (tail-1 choice matters)?
g = fin.dropna(subset=["epsTTM"]).groupby(["code2","pub"])["epsTTM"]
sign_mix = int(((g.min() < 0) & (g.max() >= 0)).sum())
print(f"FIN dup code+pubDate with mixed eps sign: {sign_mix}")
g2 = fin.dropna(subset=["epsTTM"]).groupby(["code2","stat"])["epsTTM"]
print(f"FIN dup code+statDate (restatement-like) with mixed eps sign: {int(((g2.min()<0)&(g2.max()>=0)).sum())} "
      f"of {int((dup_stat>1).sum())} groups")
in_panel = fin["code2"].isin(set(syms))
print(f"FIN rows code in panel: {int(in_panel.sum())}/{len(fin)}; panel syms with any fin row: "
      f"{fin.loc[in_panel,'code2'].nunique()}/{N}")
trading_set = set(days)
print(f"FIN pubDate on a panel trading day: {int(fin['pub'].isin(trading_set).sum())}/{len(fin)} "
      f"(rest weekend/holiday/pre-panel)")

# ---------------- replicate 236 mapping, with provenance ----------------
fin_s = fin.sort_values(["pubDate","statDate"]).reset_index(drop=True)
sidx = {s:i for i,s in enumerate(syms)}
days_arr = np.array(days)

def build(side):
    """side='left'  -> first trading day >= pubDate (236 original)
       side='right' -> first trading day >  pubDate (strict: announcement day not usable)
       Returns fin_ok, fin_known, prov_pub_ord, prov_stat_ord, prov_eps (ffilled)."""
    eps_mat = np.full((T,N), np.nan)
    pub_mat = np.full((T,N), -1, dtype=np.int64)
    stat_mat = np.full((T,N), -1, dtype=np.int64)
    for code, gg in fin_s.groupby("code2"):
        if code not in sidx: continue
        gg = gg.groupby("pubDate").tail(1)          # exactly as 236
        pos = np.searchsorted(days_arr, gg["pub"].values, side=side)
        for p, v, pb, st in zip(pos, gg["epsTTM"].values, gg["pub"].values, gg["stat"].values):
            if p < T:                                # later record overwrites same pos, as 236
                j = sidx[code]
                eps_mat[p,j] = v
                pub_mat[p,j] = dt.date.fromisoformat(pb).toordinal()
                stat_mat[p,j] = dt.date.fromisoformat(st).toordinal()
    # forward fill: event only where eps_mat finite (236 semantics; NaN event ignored)
    ev = np.isfinite(eps_mat)
    rows = np.where(ev, np.arange(T)[:,None], -1)
    last_row = np.maximum.accumulate(rows, axis=0)
    known = last_row >= 0
    jj = np.arange(N)[None,:]
    safe = np.maximum(last_row, 0)
    eps_ff = np.where(known, eps_mat[safe, jj], np.nan)
    pub_ff = np.where(known, pub_mat[safe, jj], -1)
    stat_ff = np.where(known, stat_mat[safe, jj], -1)
    fin_ok = np.ones((T,N), dtype=bool)
    fin_ok[known] = ~(eps_ff[known] < 0)
    return fin_ok, known, pub_ff, stat_ff, eps_ff

fin_ok, fin_known, prov_pub, prov_stat, prov_eps = build("left")
fin_ok_strict, fin_known_strict, _, _, _ = build("right")
print(f"FINMAP last day known frac={fin_known[-1].mean():.3f} eps<0 among known="
      f"{float((~fin_ok[-1]&fin_known[-1]).sum()/max(fin_known[-1].sum(),1)):.3f} (236: 0.986 / 0.331)")
# sanity: provenance pub <= day everywhere known
viol_map = int((known_v := fin_known & (prov_pub > day_ord[:,None])).sum())
print(f"FINMAP provenance pubDate>day cells (all T x N): {viol_map}")
print(f"FINMAP strict differs from original cells: {int((fin_ok!=fin_ok_strict).sum())} of {T*N} "
      f"({(fin_ok!=fin_ok_strict).mean()*100:.3f}%)")

# ---------------- candidate mask (62 + fin) ----------------
def make_mask(elig_):
    def pct(x):
        P = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig_[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
        return P
    return elig_ & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

mask_base = make_mask(elig)
mask_fin = mask_base & fin_ok
mask_strict = mask_base & fin_ok_strict
s0 = days.index("2021-01-04"); e0 = max(i for i,x in enumerate(days) if x <= "2026-11-30")
for nm, mk in [("plus_earnings", mask_fin), ("strict_nextday", mask_strict)]:
    cp = mk[s0:e0+1].sum(1)
    print(f"CAND {nm}: mean/day={cp.mean():.2f} median={np.median(cp):.0f} zero_days={int((cp==0).sum())} "
          f"total_cand_days={int(cp.sum())} window_days={e0-s0+1}")
print(f"CAND base62 mean/day={mask_base[s0:e0+1].sum(1).mean():.2f} (236: 5.89; plus_earnings 3.69)")
_md = mask_fin[s0:e0+1] != mask_strict[s0:e0+1]
print(f"CAND mask diff plus vs strict in window: {int(_md.sum())} cells "
      f"(plus-only {int((mask_fin[s0:e0+1]&~mask_strict[s0:e0+1]).sum())}, "
      f"strict-only {int((mask_strict[s0:e0+1]&~mask_fin[s0:e0+1]).sum())})")

# candidate-day provenance audit (signal day = candidate day; buy = next trading day)
sig_idx, sym_idx = np.where(mask_fin[s0:e0+1])
sig_idx = sig_idx + s0
known_c = fin_known[sig_idx, sym_idx]
pub_c = prov_pub[sig_idx, sym_idx]; stat_c = prov_stat[sig_idx, sym_idx]; eps_c = prov_eps[sig_idx, sym_idx]
sig_ord = day_ord[sig_idx]
buy_ord_c = day_ord[np.minimum(sig_idx+1, T-1)]
print(f"CAND_AUDIT n={len(sig_idx)} known={int(known_c.sum())} no_record={int((~known_c).sum())} "
      f"({(~known_c).mean()*100:.2f}%)")
if known_c.any():
    print(f"CAND_AUDIT pub>signal: {int((pub_c[known_c]>sig_ord[known_c]).sum())}; "
          f"pub>=buy(next td): {int((pub_c[known_c]>=buy_ord_c[known_c]).sum())}; "
          f"pub==signal: {int((pub_c[known_c]==sig_ord[known_c]).sum())} "
          f"({(pub_c[known_c]==sig_ord[known_c]).mean()*100:.2f}% of known); "
          f"eps<0 among candidates: {int((eps_c[known_c]<0).sum())}")
    age = sig_ord[known_c] - pub_c[known_c]
    print(f"CAND_AUDIT signal-pub age days: median={np.median(age):.0f} p90={np.percentile(age,90):.0f} max={age.max()}")
    print(f"CAND_AUDIT stat>signal (would-be lookahead if statDate used): {int((stat_c[known_c]>sig_ord[known_c]).sum())}")

# ---------------- engine (236-identical) with entry recording ----------------
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

def run(mask_, elig_, K=8, Hd=10, lag=1, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, record=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i,x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        mm = mask_[t-lag] & traded[t] & elig_[t] & ~luS[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin_ = np.zeros((nsim,nc)); mdd = np.zeros((nsim,nc)); ntr = np.zeros(nsim)
    curves = []; entries = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K,nc), 1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq = np.zeros((e-s+1,nc)); ntl=0; ent_k=[]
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
                        hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; ent_k.append((t,int(i)))
            v=cap.copy()
            for j in range(K):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin_[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        if curve: curves.append(eq)
        if record: entries.append(ent_k)
    out=dict(fin=fin_,mdd=mdd,ntr=ntr,s=s,e=e)
    if curve: out["curves"]=np.array(curves)
    if record: out["entries"]=entries
    return out

def summ(o, ci):
    f=o["fin"][:,ci]; md=o["mdd"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd_med=round(float(np.median(md)),3),
                ntr=int(np.median(o["ntr"])))

o_fin = run(mask_fin, elig, curve=True, record=True)
o_strict = run(mask_strict, elig)
for nm, o, mk in [("plus_earnings", o_fin, mask_fin), ("strict_nextday", o_strict, mask_strict)]:
    seg1 = summ(run(mk, elig, end="2023-12-29"),1)
    seg2 = summ(run(mk, elig, start="2024-01-02"),1)
    print(f"VARIANT {nm}: costs={{ {', '.join(f'cost{c}: {summ(o,ci)}' for ci,c in enumerate((0.0025,0.005,0.01)))} }} "
          f"seg2021_23={seg1} seg2024_26={seg2}")
print("REPRO check vs 236 plus_earnings: med 2.457/2.044/1.429 p10(0.5%)=1.799 mdd=-0.188 ntr=599 "
      "seg 1.207/1.744 cand_mean 3.69")

# ---------------- trade-level audit, all 30 seeds ----------------
all_ent = [(k,t,i) for k,ek in enumerate(o_fin["entries"]) for (t,i) in ek]
print(f"TRADES entries pooled 30 seeds={len(all_ent)} per-seed median={int(np.median([len(e) for e in o_fin['entries']]))} "
      f"min={min(len(e) for e in o_fin['entries'])} max={max(len(e) for e in o_fin['entries'])}")
def audit(entries, label):
    n=len(entries); known=0; pub_gt_sig=0; pub_ge_buy=0; pub_eq_sig=0; eps_neg=0; ages=[]
    for (t,i) in entries:   # t=buy day, signal=t-1
        if fin_known[t-1,i]:
            known+=1; pb=prov_pub[t-1,i]
            pub_gt_sig += pb > day_ord[t-1]
            pub_ge_buy += pb >= day_ord[t]
            pub_eq_sig += pb == day_ord[t-1]
            eps_neg += prov_eps[t-1,i] < 0
            ages.append(day_ord[t]-pb)
    ages=np.array(ages)
    print(f"{label} n={n} known={known} no_record={n-known} pub>signal={pub_gt_sig} pub>=buy={pub_ge_buy} "
          f"pub==signal={pub_eq_sig} ({pub_eq_sig/max(known,1)*100:.2f}% of known) eps<0={eps_neg} "
          f"buy-pub days median={np.median(ages):.0f} min={ages.min()} p10={np.percentile(ages,10):.0f}")
    return known, pub_eq_sig
audit([(t,i) for _,t,i in all_ent], "TRADE_AUDIT pooled30")
audit(o_fin["entries"][0], "TRADE_AUDIT seed0")

# ---------------- fixed-seed sample of 30 trades (seed0 entries, rng 248) ----------------
ent0 = o_fin["entries"][0]
rng248 = np.random.default_rng(248)
sel = sorted(rng248.choice(len(ent0), size=30, replace=False).tolist(),
             key=lambda x: (ent0[x][0], syms[ent0[x][1]]))
print(f"SAMPLE30 from seed0 entries n={len(ent0)}, rng=default_rng(248), without replacement, sorted by buy date")
print("SAMPLE30 # | code | signal | buy | pubDate | statDate | epsTTM | buy-pub_d | pub<buy | pub<=signal")
n_ok=0
for r, x in enumerate(sel, 1):
    t,i = ent0[x]
    if fin_known[t-1,i]:
        pb = dt.date.fromordinal(int(prov_pub[t-1,i])).isoformat()
        st = dt.date.fromordinal(int(prov_stat[t-1,i])).isoformat()
        eps = prov_eps[t-1,i]; gap = int(day_ord[t]-prov_pub[t-1,i])
        ok1 = prov_pub[t-1,i] < day_ord[t]; ok2 = prov_pub[t-1,i] <= day_ord[t-1]
        n_ok += ok1
        print(f"SAMPLE30 {r:2d} | {syms[i]} | {days[t-1]} | {days[t]} | {pb} | {st} | {eps:.4f} | {gap} | {ok1} | {ok2}")
    else:
        print(f"SAMPLE30 {r:2d} | {syms[i]} | {days[t-1]} | {days[t]} | NO_RECORD | - | - | - | retained_no_record | -")
print(f"SAMPLE30 pub<buy: {n_ok}/30 (no-record counted separately if any)")

# ---------------- P2 extras for plus_earnings ----------------
cur = o_fin["curves"][:,:,1]; dts = np.array(days[o_fin["s"]:o_fin["e"]+1]); yr={}
for y in range(2021,2027):
    idx=np.where([x[:4]==str(y) for x in dts])[0]; i0=max(idx[0]-1,0); i1=idx[-1]
    rr = cur[:,i1]/cur[:,i0]-1 if y>2021 else cur[:,i1]-1
    yr[y]=(round(float(np.median(rr)),3), round(float(np.percentile(rr,10)),3))
print(f"PLUS yearly_0.5% med/p10: {yr}")
lr=np.diff(np.log(np.median(cur,axis=0))); br=mret[o_fin["s"]+1:o_fin["e"]+1]; wk={}
for i,dd in enumerate(dts[1:]):
    key=dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0]); wk[key][0]+=lr[i]; wk[key][1]+=br[i]
keys=sorted(wk); a=np.array([wk[k][0] for k in keys]); b=np.array([wk[k][1] for k in keys])
tt,pp=stats.ttest_rel(a,b)
print(f"PLUS weekly t vs mainEQW: n_weeks={len(keys)} mean_wk_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f}")
bench = float(lvl[e0]/lvl[s0-1]); bpk=np.maximum.accumulate(lvl[s0:e0+1]); bmdd=float((lvl[s0:e0+1]/bpk-1).min())
print(f"BENCH mainEQW terminal={bench:.3f} mdd={bmdd:.3f} alt lvl[e]/lvl[s]={lvl[e0]/lvl[s0]:.3f}")
o_rc = run(elig, elig)
print(f"RANDOM control gated: {{ {', '.join(f'cost{c}: {summ(o_rc,ci)}' for ci,c in enumerate((0.0025,0.005,0.01)))} }}")
print(f"SELECTION contribution 0.5% med diff vs random: {summ(o_fin,1)['med']-summ(o_rc,1)['med']:.3f}")
cum=1.0; parts={}
for y in range(2023,2027):
    oy=run(mask_fin, elig, start=f"{y}-01-01", end=f"{y}-12-31" if y<2026 else "2026-11-30")
    sy=summ(oy,1); parts[y]=sy; cum*=sy["med"]
print(f"ROLLING plus_earnings fixed-param yearly standalone 0.5%: {parts} cum_product_of_medians={cum:.3f}")
print("TRIALS: audit of 1 existing variant (236 plus_earnings) + 1 strict-next-day sensitivity; "
      "each 30 seeds x 3 costs; sample30 rng seed 248 from seed0 entries; no parameter search")
