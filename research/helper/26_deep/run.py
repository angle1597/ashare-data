#!/usr/bin/env python3
"""26-deep: oversold-definition scan crossed with cold pool (D+gate lag1 shape).
Families x 5 tiers = 35 cells, each = cold mask (r20p>0.6 & amtp<=0.2 & offp<=0.2)
AND oversold condition on signal day T; entry T+1 close if gate (EQW>20dMA) on entry
day, 8 slots, hold 10 trading days, exit close (defer limit-down/suspended).
Engine formulas copied from 62_cold_final/run.py (which copied 10_cold_v2/run.py);
baseline cell (no oversold filter) must reproduce 62: 0.5% med 2.535.
Representative cell chosen by pre-set rule: family with highest median-of-5-tiers
final value (0.5%), representative = that family's middle tier (index 2).
Peak cell is reported but NOT adopted.
"""
import json, os, time, datetime as dt, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")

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
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
r20p = pct(r20); amtp = pct(amt20); offp = pct(off60)
cold = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

# ---- oversold features (signal-day, only <=T data) ----
def retk(k):
    x = np.full_like(C, np.nan); x[k:] = Cf[k:]/Cf[:-k]-1; return x
# hi250: rolling 250d max of Hf; before 250 obs use expanding max (elig requires >=120 traded days)
hi250 = np.full_like(C, np.nan)
hi250[249:] = np.nanmax(sw(Hf, 250, axis=0), axis=2)
expmax = np.maximum.accumulate(np.where(np.isfinite(Hf), Hf, -np.inf), axis=0)
hi250[:249] = expmax[:249]
off250 = Cf/hi250-1
# RSI14 Wilder on Cf diffs
delta = np.zeros_like(C); delta[1:] = Cf[1:]-Cf[:-1]
up = np.maximum(delta, 0); dn = np.maximum(-delta, 0)
ag = np.zeros(N); ad = np.zeros(N); RSI = np.full_like(C, np.nan)
for t in range(T):
    if t == 0: continue
    if t <= 14:
        ag = up[1:t+1].mean(0); ad = dn[1:t+1].mean(0)
    else:
        ag = (ag*13+up[t])/14; ad = (ad*13+dn[t])/14
    RSI[t] = np.where(ad > 0, 100-100/(1+ag/np.maximum(ad, 1e-12)), np.where(ag > 0, 100.0, 50.0))
# consecutive down closes
streak = np.zeros_like(C, dtype=int)
for t in range(1, T):
    streak[t] = np.where((R[t] < 0) & traded[t], streak[t-1]+1, 0)

FAMS = [
 ("ret5",  retk(5),  [-0.02,-0.04,-0.06,-0.09,-0.13], "le"),
 ("ret10", retk(10), [-0.03,-0.05,-0.08,-0.12,-0.18], "le"),
 ("ret20", retk(20), [-0.05,-0.08,-0.12,-0.18,-0.25], "le"),
 ("ret60", retk(60), [-0.08,-0.12,-0.18,-0.25,-0.35], "le"),
 ("off250",off250,   [-0.15,-0.25,-0.35,-0.45,-0.55], "le"),
 ("rsi14", RSI,      [45,40,35,30,25], "le"),
 ("downstreak", streak.astype(float), [2,3,4,5,6], "ge"),
]
COSTS = (0.0,0.0025,0.005,0.0075,0.01,0.0125,0.015,0.02,0.025,0.03)
CI = {c:i for i,c in enumerate(COSTS)}

def run(mask_, K=8, Hd=10, lag=1, gate=True, start="2021-01-04", end="2026-11-30",
        nsim=30, account=None, open_entry=False, record_seed0=False):
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i,x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if gate and not above[t]: continue
        mm = mask_[t-lag] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); costs = np.array(COSTS)
    fin = np.zeros((nsim,nc)); mdd = np.zeros((nsim,nc)); ntr = np.zeros(nsim)
    curves = []; trades0 = []; capped = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K,nc), 1.0/K); hold = [-1]*K; ent=[0]*K; exd=[0]*K; frac=[1.0]*K
        eq = np.zeros((e-s+1,nc)); ntl=0; ncap=0; finv=[]
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t,i] and not dnS[t,i] or t == e):
                    r = P[t,i]/P[ent[j],i]-1
                    if open_entry and np.isfinite(O[ent[j],i]) and O[ent[j],i] > 0:
                        r = (1+r)*Cf[ent[j],i]/O[ent[j],i]-1
                    cap[j] *= (1+frac[j]*(r-costs)); hold[j] = -1; ntl += 1
                    if record_seed0 and k == 0:
                        trades0.append(dict(sym=syms[i], entry=days[ent[j]], exit=days[t],
                            hold_days=int(t-ent[j]), gross=round(float(r),4),
                            net005=round(float(r-0.005),4),
                            entry_amt=float(AMT_BS[ent[j],i]) if np.isfinite(AMT_BS[ent[j],i]) else None,
                            eqw_hold=round(float(np.prod(1+mret[ent[j]+1:t+1])-1),4),
                            maxdd_hold=round(float(np.min(P[ent[j]:t+1,i]/P[ent[j],i]-1)),4),
                            limitdown_days=int(dnS[ent[j]+1:t+1,i].sum()),
                            became_ST=bool(ISST[ent[j]+1:t+1,i].any()),
                            deferred=int(t-exd[j])))
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j,i in zip(free,pick):
                        hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; frac[j]=1.0
                        if account is not None:
                            slot_yuan = cap[j,CI[0.005]]*account
                            lim = 0.01*AMT_BS[t,i] if np.isfinite(AMT_BS[t,i]) else np.inf
                            frac[j] = float(min(1.0, lim/slot_yuan)) if slot_yuan > 0 else 1.0
                            if frac[j] < 1.0: ncap += 1
                            finv.append(frac[j])
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0:
                    r = P[t,i]/P[ent[j],i]-1
                    if open_entry and np.isfinite(O[ent[j],i]) and O[ent[j],i] > 0:
                        r = (1+r)*Cf[ent[j],i]/O[ent[j],i]-1
                    v[j] = cap[j]*(1+frac[j]*r)
            eq[t-s] = v.sum(0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        curves.append(eq)
        if account is not None: capped.append((ncap/max(ntl,1), float(np.mean(finv)) if finv else 1.0))
    out = dict(fin=fin,mdd=mdd,ntr=ntr,s=s,e=e,yrs=(e-s)/243,curves=np.array(curves),trades0=trades0)
    if capped: out["capped"] = capped
    return out

def summ(o, cost=0.005):
    ci = CI[cost]; f=o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
        p90=round(float(np.percentile(f,90)),3),mdd=round(float(np.median(o["mdd"][:,ci])),3),
        ntr=int(np.median(o["ntr"])))
def seg_ratio(o, cost=0.005):
    """segment multiples from median curve (scan table only; rep gets standalone reruns)"""
    ci=CI[cost]; cur=np.median(o["curves"][:,:,ci],axis=0); dd=days[o["s"]:o["e"]+1]
    i23=max(i for i,x in enumerate(dd) if x<="2023-12-29")
    return round(float(cur[i23]),3), round(float(cur[-1]/cur[i23]),3)
def weekly_t(o, cost=0.005):
    ci=CI[cost]; cur=np.median(o["curves"][:,:,ci],axis=0); dd=days[o["s"]:o["e"]+1]
    lr=np.diff(np.log(cur)); br=mret[o["s"]+1:o["e"]+1]; wk={}
    for i,x in enumerate(dd[1:]):
        key=dt.date.fromisoformat(x).isocalendar()[:2]
        wk.setdefault(key,[0.0,0.0]); wk[key][0]+=lr[i]; wk[key][1]+=br[i]
    a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)])
    tt,pp=stats.ttest_rel(a,b)
    return dict(n_weeks=len(a),t=round(float(tt),2),p=round(float(pp),4),
                mean_wk_excess=round(float(np.mean(a-b)),4)), a, b
def breakeven(o, target=1.0):
    meds=np.median(o["fin"],axis=0)
    for i in range(len(COSTS)-1):
        if meds[i]>target>=meds[i+1] and meds[i]>meds[i+1]:
            c=COSTS[i]+(meds[i]-target)/(meds[i]-meds[i+1])*(COSTS[i+1]-COSTS[i])
            return round(float(c),4)
    return None

# ---- funnel + scan ----
s_idx=days.index("2021-01-04"); e_idx=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"FUNNEL window days={e_idx-s_idx+1} elig/day mean={elig[s_idx:e_idx+1].sum(1).mean():.1f} "
      f"cold/day mean={cold[s_idx:e_idx+1].sum(1).mean():.2f} median={np.median(cold[s_idx:e_idx+1].sum(1)):.0f} "
      f"zero-cold days={int((cold[s_idx:e_idx+1].sum(1)==0).sum())} gate_above_share={above[s_idx:e_idx+1].mean():.3f}")
cells=[]  # (name, mask)
cells.append(("baseline_cold_no_oversold", cold))
for fname, feat, tiers, direc in FAMS:
    for ti,th in enumerate(tiers):
        cond = (feat<=th) if direc=="le" else (feat>=th)
        cells.append((f"{fname}_{th}", cold & cond & np.isfinite(feat)))
results={}
for name,mask_ in cells:
    o=run(mask_)
    cnt=mask_[s_idx:e_idx+1].sum(1)
    wt,_,_=weekly_t(o)
    results[name]=dict(
        cand_per_day_mean=round(float(cnt.mean()),2), cand_per_day_median=float(np.median(cnt)),
        zero_days=int((cnt==0).sum()),
        cost0025=summ(o,0.0025), cost005=summ(o,0.005), cost01=summ(o,0.01),
        seg_curve_ratio_005=seg_ratio(o), weekly_vs_eqw=wt, breakeven_med=breakeven(o),
        cost_scan_med={str(c):round(float(np.median(o["fin"][:,CI[c]])),3) for c in COSTS})
    print(f"CELL {name}: cand/d={results[name]['cand_per_day_mean']} zero={results[name]['zero_days']} "
          f"0.25%={results[name]['cost0025']['med']} 0.5%={results[name]['cost005']['med']} "
          f"(p10 {results[name]['cost005']['p10']} p90 {results[name]['cost005']['p90']} mdd {results[name]['cost005']['mdd']} ntr {results[name]['cost005']['ntr']}) "
          f"1%={results[name]['cost01']['med']} seg={results[name]['seg_curve_ratio_005']} wk_t={wt['t']} be={results[name]['breakeven_med']}", flush=True)
print(f"SCAN done elapsed={time.time()-t0:.0f}s")
base=results["baseline_cold_no_oversold"]
print(f"BASELINE-REPRO 0.5% med={base['cost005']['med']} p10={base['cost005']['p10']} mdd={base['cost005']['mdd']} (62: 2.535/2.185/-0.216)")

# family neighborhood + representative (pre-set rule)
fam_stats={}
for fname,feat,tiers,direc in FAMS:
    meds=[results[f"{fname}_{th}"]["cost005"]["med"] for th in tiers]
    fam_stats[fname]=dict(tier_meds_005=meds, median_of_tiers=round(float(np.median(meds)),3),
        min_tier=min(meds), max_tier=max(meds),
        adj_ratios=[round(meds[i+1]/meds[i],3) if meds[i]>0 else None for i in range(4)],
        tiers_above_baseline=int(sum(x>base['cost005']['med'] for x in meds)),
        tiers_above_2=int(sum(x>=2 for x in meds)))
    print(f"FAMILY {fname}: {fam_stats[fname]}")
best_fam=max(fam_stats, key=lambda f: fam_stats[f]["median_of_tiers"])
rep_name=f"{best_fam}_{dict((f[0],f[2]) for f in FAMS)[best_fam][2]}"
peak_name=max([n for n in results if n!='baseline_cold_no_oversold'], key=lambda n: results[n]['cost005']['med'])
print(f"REPRESENTATIVE (pre-set: best family median-of-tiers, middle tier): {rep_name}")
print(f"PEAK cell (reported, NOT adopted): {peak_name} 0.5% med={results[peak_name]['cost005']['med']}")
rep_mask=dict(cells)[rep_name]

# ---- deep dive on representative + baseline ----
deep={}
for label,mask_ in (("representative",rep_mask),("baseline",cold)):
    o=run(mask_,record_seed0=True)
    wt,a,b=weekly_t(o)
    cur=np.median(o["curves"][:,:,CI[0.005]],axis=0); dd=days[o["s"]:o["e"]+1]
    yr={}
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dd) if x[:4]==str(y)]
        i0=max(idx[0]-1,0)
        rr=o["curves"][:,idx[-1],CI[0.005]]/o["curves"][:,i0,CI[0.005]]-1 if y>2021 else o["curves"][:,idx[-1],CI[0.005]]-1
        yr[str(y)]=dict(med=round(float(np.median(rr)),3),p10=round(float(np.percentile(rr,10)),3))
    # monthly concentration (median curve)
    months={}
    for i,x in enumerate(dd): months.setdefault(x[:7],[]).append(i)
    mkeys=sorted(months); mlog=[]; prev=1.0
    for mk in mkeys:
        v=cur[months[mk][-1]]; mlog.append(np.log(v/prev)); prev=v
    mlog=np.array(mlog); top3=np.argsort(mlog)[-3:]
    conc=dict(n_months=len(mkeys),pos_months=int((mlog>0).sum()),
        top3=[(mkeys[i],round(float(mlog[i]),4)) for i in sorted(top3)],
        top3_share_log=round(float(mlog[top3].sum()/mlog.sum()),4) if mlog.sum()>0 else None,
        final_drop_top3=round(float(np.exp(mlog.sum()-mlog[top3].sum())),3),
        worst_month=(mkeys[int(np.argmin(mlog))],round(float(np.exp(mlog.min())-1),4)))
    # longest underwater, worst month already; max consec losing trades seed0
    pk=np.maximum.accumulate(cur); uw=cur<pk; longest=cur_run=0
    for u in uw: cur_run=cur_run+1 if u else 0; longest=max(longest,cur_run)
    tr=o["trades0"]; nets=np.array([x["net005"] for x in tr])
    seg={}
    for nm,kw in (("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))):
        seg[nm]=summ(run(mask_,**kw),0.005)
    deep[label]=dict(cost0025=summ(o,0.0025),cost005=summ(o,0.005),cost01=summ(o,0.01),
        yearly_005=yr,segments_standalone_005=seg,weekly_vs_eqw=wt,concentration=conc,
        longest_underwater_days=int(longest),breakeven_med=breakeven(o),
        breakeven_vs_eqw=breakeven(o,target=round(float(np.prod(1+mret[s_idx+1:e_idx+1])),3)),
        cost_scan_med={str(c):round(float(np.median(o["fin"][:,CI[c]])),3) for c in COSTS},
        seed0=dict(n_trades=len(tr),mean_net=round(float(nets.mean()),4),median_net=round(float(np.median(nets)),4),
                   win_rate=round(float((nets>0).mean()),3),
                   entry_amt_median=float(np.median([x["entry_amt"] for x in tr if x["entry_amt"]])),
                   entry_amt_p10=float(np.percentile([x["entry_amt"] for x in tr if x["entry_amt"]],10)),
                   share_amt_lt_100m=round(float(np.mean([x["entry_amt"]<1e8 for x in tr if x["entry_amt"]])),3)))
    print(f"DEEP {label}: {json.dumps(deep[label],ensure_ascii=False)}",flush=True)
    if label=="representative":
        rep_trades=tr; rep_curve=cur; rep_dd=dd; rep_wk=(a,b)
# EQW benchmark
eqw_final=float(np.prod(1+mret[s_idx+1:e_idx+1])); eqw_lvl=np.cumprod(1+mret[s_idx:e_idx+1])
eqw_mdd=float((eqw_lvl/np.maximum.accumulate(eqw_lvl)-1).min())
eqw_yr={}
for y in range(2021,2027):
    idx=[i for i,x in enumerate(days[s_idx:e_idx+1]) if x[:4]==str(y)]
    eqw_yr[str(y)]=round(float(np.prod(1+mret[s_idx+idx[0]+(0 if y==2021 else 0):s_idx+idx[-1]+1])-1),3) if y>2021 else round(float(np.prod(1+mret[s_idx+1:s_idx+idx[-1]+1])-1),3)
print(f"EQW final={eqw_final:.3f} mdd={eqw_mdd:.3f} yearly={eqw_yr}")
# random control (same shape+gate, random eligible)
o_rc=run(elig); rc_wt,ra,rb=weekly_t(o_rc)
tt_r,pp_r=stats.ttest_rel(rep_wk[0],ra)
print(f"RANDOM-CONTROL 0.5% {summ(o_rc,0.005)} 0.25% {summ(o_rc,0.0025)} 1% {summ(o_rc,0.01)} wk_vs_eqw_t={rc_wt['t']}")
_o_base=run(cold); _bw,_ba,_bb=weekly_t(_o_base)
_tt,_pp=stats.ttest_rel(rep_wk[0],_ba)
print(f"REP vs BASELINE weekly paired t={_tt:.2f} p={_pp:.4f} mean_wk_excess={np.mean(rep_wk[0]-_ba):.4f} n_weeks={len(_ba)}")
print(f"CELLS above baseline 0.5%: {sum(1 for n in results if n!='baseline_cold_no_oversold' and results[n]['cost005']['med']>base['cost005']['med'])}/35; cells >=2: {sum(1 for n in results if n!='baseline_cold_no_oversold' and results[n]['cost005']['med']>=2)}/35; cells ntr<30 (thin/empty): {sum(1 for n in results if n!='baseline_cold_no_oversold' and results[n]['cost005']['ntr']<30)}/35")
print(f"REP vs RANDOM weekly paired t={tt_r:.2f} p={pp_r:.4f} mean_wk_excess={np.mean(rep_wk[0]-ra):.4f} n_weeks={len(ra)}")
# capacity representative
cap_res={}
for acct in (100000,500000,2000000):
    o=run(rep_mask,account=acct)
    cap_res[str(acct)]=dict(**summ(o,0.005),
        capped_share_med=round(float(np.median([c[0] for c in o["capped"]])),4),
        mean_invested_frac=round(float(np.median([c[1] for c in o["capped"]])),4))
    print(f"CAPACITY acct={acct}: {cap_res[str(acct)]}",flush=True)
# variants representative
variants={}
for nm,kw in (("hold5",dict(Hd=5)),("hold15",dict(Hd=15)),("K5",dict(K=5)),("K12",dict(K=12)),
              ("lag0",dict(lag=0)),("no_gate",dict(gate=False)),("open_entry",dict(open_entry=True))):
    o=run(rep_mask,**kw); variants[nm]=dict(cost005=summ(o,0.005),seg_curve_ratio_005=seg_ratio(o))
    print(f"VARIANT {nm}: {variants[nm]}",flush=True)
# failure regimes (monthly, rep median curve)
months={}
for i,x in enumerate(rep_dd): months.setdefault(x[:7],[]).append(i)
mkeys=sorted(months); sret=[]; eret=[]; gate_share=[]; mamt=[]; vol=[]
day_amt=np.where(main[None,:]&traded,np.nan_to_num(AMT_BS),0).sum(1)
prev_s=1.0; prev_e=1.0
for mk in mkeys:
    idx=months[mk]; v=rep_curve[idx[-1]]; sret.append(v/prev_s-1); prev_s=v
    ev=float(np.prod(1+mret[s_idx+idx[0]+1:s_idx+idx[-1]+1])); eret.append(ev-1)
    gate_share.append(float(above[s_idx+idx[0]:s_idx+idx[-1]+1].mean()))
    mamt.append(float(day_amt[s_idx+idx[0]:s_idx+idx[-1]+1].mean()))
    vol.append(float(mret[s_idx+idx[0]+1:s_idx+idx[-1]+1].std()))
sret=np.array(sret); eret=np.array(eret); gate_share=np.array(gate_share); mamt=np.array(mamt); vol=np.array(vol)
def regime(sel):
    if sel.sum()==0: return None
    return dict(months=int(sel.sum()),strat_mean=round(float(sret[sel].mean()),4),
        eqw_mean=round(float(eret[sel].mean()),4),excess_mean=round(float((sret-eret)[sel].mean()),4),
        strat_pos_share=round(float((sret[sel]>0).mean()),3),beat_eqw_share=round(float((sret[sel]>eret[sel]).mean()),3))
regimes={"eqw_up_gt2pct":regime(eret>0.02),"eqw_flat":regime(np.abs(eret)<=0.02),"eqw_down_lt-2pct":regime(eret<-0.02),
 "gate_mostly_above":regime(gate_share>0.5),"gate_mostly_below":regime(gate_share<=0.5),
 "mkt_amt_high":regime(mamt>=np.median(mamt)),"mkt_amt_low":regime(mamt<np.median(mamt)),
 "vol_high":regime(vol>=np.median(vol)),"vol_low":regime(vol<np.median(vol))}
print(f"REGIMES {json.dumps(regimes,ensure_ascii=False)}")
# rolling OOS: train 3y select among 36 cells (10 seeds), test next year (30 seeds)
oos=[]
for test_y in (2024,2025,2026):
    tr_kw=dict(start=f"{test_y-3}-01-01",end=f"{test_y-1}-12-31",nsim=10)
    te_kw=dict(start=f"{test_y}-01-01",end=f"{test_y}-12-31" if test_y<2026 else "2026-11-30")
    scored=[]
    for name,mask_ in cells:
        scored.append((summ(run(mask_,**tr_kw),0.005)["med"],name))
    scored.sort(reverse=True); chosen=scored[0][1]
    row=dict(test_year=test_y,train_top3=scored[:3],chosen=chosen,
        chosen_test=summ(run(dict(cells)[chosen],**te_kw),0.005),
        rep_test=summ(run(rep_mask,**te_kw),0.005),
        baseline_test=summ(run(cold,**te_kw),0.005))
    oos.append(row); print(f"OOS {json.dumps(row,ensure_ascii=False)}",flush=True)
for key in ("chosen_test","rep_test","baseline_test"):
    print(f"OOS-CUM {key}={np.prod([r[key]['med'] for r in oos]):.3f}")
# best/worst trades representative seed0
meta=pd.read_csv(f"{W}/data/meta.csv"); meta["code2"]=meta["code"].str.replace(".","",regex=False)
names=meta.set_index("code2")["name"].to_dict()
tr_sorted=sorted(rep_trades,key=lambda x:x["net005"])
for x in tr_sorted: x["name"]=names.get(x["sym"],"未核实")
print("WORST10 "+json.dumps(tr_sorted[:10],ensure_ascii=False))
print("BEST10 "+json.dumps(tr_sorted[-10:][::-1],ensure_ascii=False))
losers=[x for x in rep_trades if x["net005"]<=0]
print(f"LOSERS n={len(losers)} eqw_also_down={sum(x['eqw_hold']<0 for x in losers)} "
      f"limitdown_any={sum(x['limitdown_days']>0 for x in losers)} became_ST={sum(x['became_ST'] for x in losers)} "
      f"deferred={sum(x['deferred']>0 for x in losers)}")
n_trials=len(cells)+len(variants)+len(oos)*len(cells)+len(cap_res)
print(f"TRIALS scan_cells={len(cells)-1} +baseline +variants={len(variants)} +oos_selection={len(oos)}x{len(cells)} +capacity={len(cap_res)} total_configs={n_trials}")
print(f"Bonferroni 35 cells alpha=0.05 -> per-test p<{0.05/35:.5f} |t| approx {stats.t.ppf(1-0.05/35/2,302):.2f} (df=302)")
json.dump(dict(cells=results,families=fam_stats,representative=rep_name,peak=peak_name,deep=deep,
    eqw=dict(final=round(eqw_final,3),mdd=round(eqw_mdd,3),yearly=eqw_yr),
    random_control=summ(o_rc,0.005),rep_vs_random=dict(t=round(float(tt_r),2),p=round(float(pp_r),4)),
    capacity=cap_res,variants=variants,regimes=regimes,oos=oos,n_trials=n_trials),
    open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1)
pd.DataFrame(rep_trades).to_csv(f"{OUT}/trades.csv",index=False)
json.dump(rep_trades,open(f"{OUT}/trades.json","w"),ensure_ascii=False,indent=1)
print(f"SAVED results.json trades.csv({len(rep_trades)}) trades.json elapsed={time.time()-t0:.0f}s")
