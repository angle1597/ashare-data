#!/usr/bin/env python3
"""419: W4 auction fillability (auction vol share + queue estimate) at low open, minute-data check. Paper only.

W4 (359/377): t-1 limit-up >=9.5%, t-2 not, rp60<=0.5, main board,
PIT non-ST at t-1, prev close>=3, open/prevclose in [0.96,0.97];
buy t open, sell en+1 close (defer missing/limit-down), 10000 yuan,
100-share lot, sequential free=exit+1, uniform pick, 5000 draws.
Anchor 359/377: 0.5% terminal median 3.6645 (5000 draws).

Minute data: pre-existing local extracts only (119: 214 rows with
vol1/turn1/vwap1 for 09:30 bar, vol5/turn5/vwap5 for 09:30-09:34;
36: 430 rows vwap5/turn5/vol5; union 430 stock-day keys, W4 covered
214/247=86.64%). NOTE: 09:30 1-min bar volume aggregates call auction
+ first continuous minute; auction queue/own fill cannot be separated
-> auction fill itself 未核实. Checks: vol1>0, turn1 vs 10000 order,
participation 10000/turn1, vwap1 vs open, open vs limit-down price
(sealed-LD at open), daily-diagnostic entry-day low/close at LD
(labelled daily, not minute). Uncovered 33: no proxy; arms either keep
them (optimistic) or drop them (conservative), both labelled.
Trials: fill-threshold arms are nested subsets of one signal set;
counted in output, best-arm selection needs multiplicity caution.
"""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats

t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
NSIM=5000; NRAND=2000
COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST bs path note: task text said data/bs_aligned_v2.npz; actual local file is ~/workspace/18w-work/bs_aligned_v2.npz (as 377)")

# minute extracts
MIN119={}; MIN36={}
src119=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-119/119_w4_slip/results/minute_extract.csv")
src36=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-36/36_open_vwap/results/minute_extract.csv")
m119=pd.read_csv(src119); m36=pd.read_csv(src36)
for _,r in m119.iterrows(): MIN119[(str(r.sym),str(r.date)[:10])]=r
for _,r in m36.iterrows(): MIN36[(str(r.sym),str(r.date)[:10])]=r
print(f"MINUTE_SRC 119 rows={len(m119)} syms={m119.sym.nunique()} {m119.date.min()}..{m119.date.max()} cols=vol1/turn1/vwap1(09:30 bar),vol5/turn5/vwap5(09:30-09:34)")
print(f"MINUTE_SRC 36 rows={len(m36)} syms={m36.sym.nunique()} {m36.date.min()}..{m36.date.max()} union_keys={len(set(MIN119)|set(MIN36))}")

d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape; di={x:i for i,x in enumerate(days)}
yrs=np.array([int(x[:4]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
s0=di["2021-01-04"]; e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} days={e0-s0}")
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
elig=np.zeros_like(valid); elig[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig.sum(1); ew_r=np.where(cnt>0,np.where(elig,R,0).sum(1)/np.maximum(cnt,1),0.); ew_r[0]=0
ew_term=float(np.prod(1+ew_r[s0:e0])); ew_eq=np.cumprod(1+ew_r[s0:e0])
print(f"BENCH main_EW terminal={ew_term:.4f} mdd={float((ew_eq/np.maximum.accumulate(ew_eq)-1).min()):.4f}")
wk_key={t:date(*map(int,days[t].split('-'))).isocalendar()[:2] for t in range(s0,e0)}
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}
ew_wk=np.zeros(len(weeks))
for t in range(s0,e0): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])

funnel=dict(days_scanned=0,lu_prev=0,not_lu_prev2=0,main_valid_nonst_price=0,rp60=0,band_96_97=0)
sig={}
for t in range(2,T):
    if t<s0 or t>=e0: continue
    funnel["days_scanned"]+=1
    a=np.where(LU[t-1])[0]; funnel["lu_prev"]+=len(a)
    a=a[~LU[t-2,a]]; funnel["not_lu_prev2"]+=len(a)
    a=a[main[a]&valid[t-1,a]&~ISST[t-1,a]&(Cf[t-1,a]>=3)]; funnel["main_valid_nonst_price"]+=len(a)
    a=a[np.isfinite(rp60[t-1,a])&(rp60[t-1,a]<=0.5)]; funnel["rp60"]+=len(a)
    if len(a):
        op=O[t,a]/Cf[t-1,a]
        k=a[(op>=0.96)&(op<=0.97)&np.isfinite(O[t,a])]
        funnel["band_96_97"]+=len(k)
        if len(k): sig[t]=k.astype(int)
print("FUNNEL "+" ".join(f"{k}={v}" for k,v in funnel.items()))
nsig=sum(len(v) for v in sig.values())
print(f"SIGNALS n={nsig} entry_days={len(sig)} indep_weeks={len({wk_key[t] for t in sig})}")

def prep(cand,mult=None):
    out={}
    for en,idx in cand.items():
        idx=np.asarray(idx,int); x=np.full(len(idx),en+1,int)
        for _ in range(T):
            xc=np.minimum(x,T-1)
            bad=(x<T)&(~np.isfinite(C[xc,idx])|(valid[xc,idx]&(R[xc,idx]<=-0.095)))
            if not bad.any(): break
            x=np.where(bad,x+1,x)
        ok=(x<T)&np.isfinite(C[np.minimum(x,T-1),idx])&(x>en); xc=np.minimum(x,T-1)
        p=O[en,idx].copy()
        if mult is not None: p=p*np.array([mult.get((en,int(i)),1.0) for i in idx])
        r=np.where(ok,C[xc,idx]/p-1,0.)
        sh=np.where(np.isfinite(p)&(p>0),(10000.//(np.where(p>0,p,np.nan)*100))*100,0)
        f=np.where(sh>0,sh*p/10000.,0.)
        out[en]=(x,r,f,ok,p)
    return out

def simulate(cand,PRE,seed,entry_days,nsim,want_wk=False,want_yr=False):
    rng=np.random.default_rng(seed); n=nsim; free=np.full(n,s0,int)
    logt=np.zeros((n,3)); eq=np.ones((n,3)); peak=np.ones((n,3)); mdd=np.zeros((n,3)); ntr=np.zeros(n,int)
    wk=np.zeros((n,len(weeks))) if want_wk else None
    yr=np.zeros((n,6)) if want_yr else None
    for en in entry_days:
        idx=cand.get(en,[])
        if len(idx)==0: continue
        x,r,f,ok,p=PRE[en]; j=rng.integers(len(idx),size=n)
        act=(en>=free)&ok[j]
        if not act.any(): continue
        free=np.where(act,x[j]+1,free); rec=act&(f[j]>0)
        if rec.any():
            fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.)
            logt+=np.log(fac); eq*=fac; peak=np.maximum(peak,eq); mdd=np.minimum(mdd,eq/peak-1); ntr+=rec
            if want_wk: wk[:,wk_idx[wk_key[en]]]+=np.log(fac[:,1])
            if want_yr: yr[:,yrs[en]-2021]+=np.log(fac[:,1])
    return dict(term=np.exp(logt),mdd=mdd,ntr=ntr,wk=wk,yr=np.exp(yr) if want_yr else None)

def summ(tag,o):
    for ci in range(3):
        v=o["term"][:,ci]
        print(f"{tag} cost={CLAB[ci]} term_med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} mean={v.mean():.4f} share>1={np.mean(v>1):.3f} MDDmed={np.median(o['mdd'][:,ci]):.4f}")
    print(f"{tag} ntr_med={np.median(o['ntr']):.0f} ntr_mean={o['ntr'].mean():.1f}")

# per-signal rows (as 378) + exchange tag
PRE0=prep(sig); rows=[]
for en,idx in sig.items():
    x,r,f,ok,p=PRE0[en]
    for jj,i in enumerate(idx):
        prev=float(Cf[en-1,i]); key=(syms[i],days[en]); m=MIN119.get(key)
        rows.append(dict(en=en,i=int(i),sym=syms[i],date=days[en],yr=yrs[en],
            ex="SH" if syms[i].startswith("sh") else "SZ",
            gap=float(O[en,i]/prev-1),open=float(O[en,i]),prev=prev,r=float(r[jj]),
            ok=bool(ok[jj]),lot_f=float(f[jj]),cov=m is not None,
            min_open=float(m.min_open) if m is not None else np.nan,
            vol1=float(m.vol1) if m is not None else np.nan,
            turn1=float(m.turn1) if m is not None else np.nan,
            vol5=float(m.vol5) if m is not None else np.nan,
            turn5=float(m.turn5) if m is not None else np.nan,
            vwap1=float(m.vwap1) if m is not None else np.nan,
            day_vol=float(V[en,i]) if np.isfinite(V[en,i]) else np.nan))
df=pd.DataFrame(rows); cov=df[df["cov"]].copy(); unc=df[~df["cov"]]
print(f"ROWS n={len(df)} cov={len(cov)} unc={len(unc)} unc_dates={unc.date.min()}..{unc.date.max()} cov_by_ex={cov.ex.value_counts().to_dict()} all_by_ex={df.ex.value_counts().to_dict()} unc_by_ex={unc.ex.value_counts().to_dict()}")
cov["sl1"]=cov.vwap1/cov.min_open-1
cov["t1_t5"]=cov.turn1/cov.turn5; cov["v1_day"]=cov.vol1/(cov.day_vol*100)  # day_vol in lots(手), vol1 in shares: UNIT check below
# KEY TEST: if SH 09:30 bar is pure call-auction (single clearing price), vwap1==min_open exactly.
for ex in ("SH","SZ"):
    s=cov[cov.ex==ex]
    print(f"AUCTION_PURITY {ex} n={len(s)} |vwap1/open-1| med={s.sl1.abs().median():.6f} max={s.sl1.abs().max():.6f} share_abs_le_1e-4={np.mean(s.sl1.abs()<=1e-4):.4f} share_abs_le_0.1pct={np.mean(s.sl1.abs()<=0.001):.4f} sl1_mean={s.sl1.mean():.5f}")
    for col in ("turn1","t1_t5","v1_day"):
        v=s[col].dropna()
        print(f"DIST {ex} {col} n={len(v)} min={v.min():.4f} p10={np.percentile(v,10):.4f} med={np.median(v):.4f} mean={v.mean():.4f} p90={np.percentile(v,90):.4f} max={v.max():.4f}")
    for cap in (10000,100000):
        part=cap/s.turn1
        print(f"PART {ex} order={cap} /turn1 med={np.median(part):.5f} p90={np.percentile(part,90):.5f} max={part.max():.5f} n_gt1pct={int((part>0.01).sum())}/{len(s)} n_gt10pct={int((part>0.10).sum())}")
print(f"DIST ALL t1_t5 med={cov.t1_t5.median():.4f} v1_day med={cov.v1_day.median():.4f} (SH v1_day=auction share of day vol if purity holds; SZ=upper bound incl 1st min)")
# day_vol unit sanity: vol1<=day_vol should hold if same unit (shares)
print(f"UNIT vol1_le_dayvol {int((cov.vol1<=cov.day_vol).sum())}/{len(cov)} vol5_le_dayvol {int((cov.vol5<=cov.day_vol).sum())}/{len(cov)}")
# Queue model: buy limit L=prev*k. Fill in auction iff L>=clearing open (price priority if L>open;
# L==open -> time/pro-rata queue, unknown). Premium paid if filled = open (uniform clearing), NOT L.
for k in (0.96,0.963,0.965,0.967,0.97,0.975):
    prem=k/(1+df.gap)-1  # limit vs clearing
    print(f"QUEUE limit=prev*{k} all247 L_gt_open={int((prem>1e-9).sum())} L_eq_open={int((prem.abs()<=1e-9).sum())} L_lt_open_no_fill={int((prem<-1e-9).sum())} prem_med={np.median(prem):.4f}")
# but limit must be set pre-09:25 from indicative price: if indicative at 09:20 in band, drift to final open unmeasured.
# Auction-fraction breakeven for SZ (turn1=auction+1min, auction=f*turn1): part<=1% needs f>=order/(0.01*turn1)
for ex in ("SH","SZ"):
    s=cov[cov.ex==ex]
    for cap in (10000,100000):
        fstar=cap/(0.01*s.turn1)
        print(f"FSTAR {ex} order={cap} part_le1pct needs auction_frac f>=fstar: fstar med={np.median(fstar):.4f} p90={np.percentile(fstar,90):.4f} max={fstar.max():.4f} n_fstar_gt1={int((fstar>1).sum())}/{len(s)} n_fstar_gt0.5={int((fstar>0.5).sum())}")
for tag,sub in [("all247",df),("cov214",cov),("unc33",unc),("SHcov",cov[cov.ex=="SH"]),("SZcov",cov[cov.ex=="SZ"])]:
    r=sub.r.to_numpy()
    print(f"EVENT {tag} n={len(r)} mean={r.mean():.4f} med={np.median(r):.4f} win={np.mean(r>0):.3f} t={r.mean()/(r.std(ddof=1)/math.sqrt(len(r))):.2f}")
def subset_cand(mask):
    keep=set(zip(df[mask].en,df[mask].i)); out={}
    for en,idx in sig.items():
        k=np.array([i for i in idx if (en,int(i)) in keep],int)
        if len(k): out[en]=k
    return out
ARMS=[("A0_BASE_all247",sig,None),
      ("A1_COV214",subset_cand(df["cov"]),None),
      ("B1_SHcov_auction_exact",subset_cand(df["cov"]&(df.ex=="SH")),None),
      ("B2_SZcov_mixed",subset_cand(df["cov"]&(df.ex=="SZ")),None),
      ("B3_COV_10wan_part_le1pct",subset_cand(df["cov"]&(100000/df.turn1<=0.01)),None)]
print(f"TRIALS arms={len(ARMS)} (A0/A1 anchors from 378 + SH/SZ split + 10wan capacity; pre-set, not return-searched) +1 random")
results={}
for tag,cand,mult in ARMS:
    n=sum(len(v) for v in cand.values()); ed=sorted(cand)
    o=simulate(cand,prep(cand,mult),377002,ed,NSIM,True,True); results[tag]=o
    print(f"ARM {tag} signals={n} entry_days={len(ed)} indep_weeks={len({wk_key[t] for t in ed})}")
    summ(f"ARM {tag}",o)
    for lab2,yset in [("2021-23",{2021,2022,2023}),("2024-26",{2024,2025,2026}),("roll2022-24",{2022,2023,2024}),("roll2023-25",{2023,2024,2025})]:
        ed2=[t for t in ed if yrs[t] in yset]
        os_=simulate(cand,prep(cand,mult),377002,ed2,NSIM)
        print(f"SEGMENT {tag} {lab2} ntr_med={np.median(os_['ntr']):.0f} term05_med={np.median(os_['term'][:,1]):.4f} p10={np.percentile(os_['term'][:,1],10):.4f}")
    print(f"YEARLY {tag} "+" ".join(f"{y}={np.median(o['yr'][:,y-2021]):.4f}" for y in range(2021,2027)))
pool={}
for t in sorted(sig):
    bp=np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(O[t]))[0]
    g=O[t,bp]/Cf[t-1,bp]; bp=bp[(g>=0.96)&(g<=0.97)]
    pool[t]=np.array([i for i in bp if i not in set(sig[t].tolist())],int)
orr=simulate(pool,prep(pool),377102,sorted(sig),NRAND,True)
summ("RANDOM_SHAPE",orr)
for tag in ("A0_BASE_all247","B1_SHcov_auction_exact"):
    o=results[tag]; med=float(np.median(o["term"][:,1]))
    mi=int(np.argsort(o["term"][:,1])[NSIM//2]); diff=o["wk"][mi]-ew_wk
    tt,pp=stats.ttest_1samp(diff,0)
    ri=int(np.argsort(orr["term"][:,1])[NRAND//2]); dd=o["wk"][mi]-orr["wk"][ri]
    t2,p2=stats.ttest_1samp(dd,0)
    print(f"RANDOM_CMP {tag} med={med:.4f} rand_med={np.median(orr['term'][:,1]):.4f} pctile={100*np.mean(orr['term'][:,1]<med):.2f} n_ge={int((orr['term'][:,1]>=med).sum())}/{NRAND}")
    print(f"WEEKLY {tag} weeks={len(weeks)} vsEW t={tt:.2f} p={pp:.4f} vsRANDmed t={t2:.2f} p={p2:.4f}")
thin=cov.nsmallest(10,"turn1")
print("THIN10 "+" | ".join(f"{r.sym} {r.date} turn1={r.turn1:.0f} v1_day={r.v1_day:.3f} r={r.r:.3f}" for r in thin.itertuples()))
srt=df.sort_values("r")
print("WORST10 "+" | ".join(f"{r.sym} {r.date} r={r.r:.3f} cov={int(r.cov)}" for r in srt.head(10).itertuples()))
print("BEST10 "+" | ".join(f"{r.sym} {r.date} r={r.r:.3f} cov={int(r.cov)}" for r in srt.tail(10).iloc[::-1].itertuples()))
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE SZ auction-only vol 未核实 (09:30 bar mixes auction+1st min); indicative-price drift 09:20->09:25 未核实 (no series data local); own-order queue position 未核实; uncovered33 未核实. Paper only, no true rolling OOS.")
