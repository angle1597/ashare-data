#!/usr/bin/env python3
"""489 信号衰减曲线: 62冷门(478口径)+W4事件层, 入场日T后h=1..20逐日累计超额(对主板等权).
冷门: 信号s收盘截面(r20分位>0.6,amt20分位<=0.2,off60分位<=0.2,门above[s]),
      T=s+1收盘买(跳封涨停/停牌), h日收益=P[T+h]/P[T]-1, 基准=等权[T+1..T+h]复利.
W4:   t-1涨停,t-2无涨停,rp60<=0.5(均t-1及以前), T=t开盘[0.96,0.97]x前收买,
      h日收益=C[T+h]/O[T]-1(h>=1为T+1可执行), 基准=等权[T..T+h]复利(开盘基准无序列,近似,另报[T+1..T+h]敏感性).
事件层: 冷门按入场日候选均值(日为单位); W4按笔并附按日均值t. 成本只作均值扣减.
前视检查: 特征时间戳审计 + 入场前诊断(冷门s->s+1超额; W4开盘跳空与T日开->收h=0,均不可卖/不可得).
多重检验主族=2策略x20持有期=40格. 纸面only,不下单."""
import os, hashlib, time, math
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
print("TRIALS strategies=2 horizons=20 cells=40 bonf_alpha=0.00125 horizons_nested_correlated peak_selection_in_sample")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape; bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
di={x:i for i,x in enumerate(days)}; yrs=np.array([int(x[:4]) for x in days])
S,E=di["2021-01-04"],di["2026-11-30"]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} WINDOW {days[S]}..{days[E]}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20s=np.full_like(C,np.nan); r20s[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(invalid="ignore"): hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20s)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
pr,pa,po=pct(r20s,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1); ew_r=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0); ew_r[0]=0
ew_cum=np.cumprod(1+ew_r)  # ew_cum[t]/ew_cum[t0-1]-1 = prod_{t0..t}
def ew_ret(a,b):  # inclusive a..b
    return ew_cum[b]/ (ew_cum[a-1] if a>0 else 1.0) - 1
print(f"BASE_EW gross_S_E={ew_cum[E]/ew_cum[S-1]-1:+.4f}")
print("LOOKAHEAD_AUDIT cold_features_at_s: r20=Cf[s]/Cf[s-20], amt20=mean[s-19..s], off60 uses H[s-59..s], above[s] uses lvl<=s, elig PIT isST[s]; entry s+1 close")
print("LOOKAHEAD_AUDIT w4_features_at_t-1: LU[t-1],~LU[t-2],rp60[t-1] uses H/L[t-60..t-1], isST[t-1],Cf[t-1]; entry t open in [0.96,0.97]xCf[t-1] (auction-known), exit>=t+1 close T+1-executable")

def summ(name,vals):
    r=np.asarray(vals,float); r=r[np.isfinite(r)]
    if len(r)<2: print(f"{name} n={len(r)}"); return r
    tt=r.mean()/(r.std(ddof=1)/math.sqrt(len(r))); pp=2*stats.t.sf(abs(tt),len(r)-1)
    print(f"{name} n={len(r)} mean={r.mean():+.4f} median={np.median(r):+.4f} win={np.mean(r>0):.3f} t={tt:+.2f} p={pp:.4f} sd={r.std(ddof=1):.4f}")
    return r

# ---------- COLD events: entry day t, candidate mean excess per h ----------
cand={}
for t in range(S,E-20):
    if above[t-1]:
        idx=np.where(mask[t-1]&traded[t]&~luS[t])[0]
        if len(idx): cand[t]=idx
print(f"COLD_FUNNEL cand_total={sum(len(v) for v in cand.values())} entry_days={len(cand)} entry_range={days[min(cand)]}..{days[max(cand)]}")
# pre-entry diagnostic s->s+1 (signal close to entry close), not capturable
pre=[]
for t,idx in cand.items():
    pre.append(np.mean(P[t,idx]/P[t-1,idx]-1)-ew_ret(t,t))
summ("COLD_PREENTRY_s_to_entry_excess_NOT_CAPTURABLE",pre)
cold={}  # h -> list of (t, daymean excess, daymean raw)
for h in range(1,21):
    rows=[]
    for t,idx in cand.items():
        raw=np.mean(P[t+h,idx]/P[t,idx]-1); rows.append((t,raw-ew_ret(t+1,t+h),raw))
    cold[h]=rows
print("COLD_DEC h n_days mean_excess median_excess win t p mean_raw net05_excess incr_mean_excess per_day_net05")
prev=0.0
for h in range(1,21):
    ex=np.array([r[1] for r in cold[h]]); raw=np.array([r[2] for r in cold[h]])
    tt=ex.mean()/(ex.std(ddof=1)/math.sqrt(len(ex))); pp=2*stats.t.sf(abs(tt),len(ex)-1)
    print(f"COLD_DEC h={h} n={len(ex)} mean_ex={ex.mean():+.4f} med_ex={np.median(ex):+.4f} win={np.mean(ex>0):.3f} t={tt:+.2f} p={pp:.4f} mean_raw={raw.mean():+.4f} net05={ex.mean()-0.005:+.4f} incr={ex.mean()-prev:+.4f} perday_net05={(ex.mean()-0.005)/h:+.5f}")
    prev=ex.mean()
# ---------- W4 events ----------
LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
SIG={}
for t in range(max(2,S),E-20):
    a=LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5)
    cw=np.where(a)[0]
    if len(cw):
        op=O[t,cw]/Cf[t-1,cw]; keep=cw[(op>=0.96)&(op<=0.97)]
        if len(keep): SIG[t]=keep.astype(int)
print(f"W4_FUNNEL signals_h20complete={sum(len(v) for v in SIG.values())} days={len(SIG)} by_year={ {y:sum(len(SIG[t]) for t in SIG if yrs[t]==y) for y in range(2021,2027)} }")
gap=[O[t,i]/Cf[t-1,i]-1 for t in SIG for i in SIG[t]]
summ("W4_PREENTRY_open_gap_BY_CONSTRUCTION",gap)
h0=[C[t,i]/O[t,i]-1-ew_ret(t,t) for t in SIG for i in SIG[t]]
summ("W4_H0_open_to_sameclose_excess_NOT_SELLABLE_Tplus1",h0)
w4={}
for h in range(1,21):
    rows=[]
    for t in SIG:
        for i in SIG[t]:
            if not np.isfinite(C[t+h,i]): continue
            raw=C[t+h,i]/O[t,i]-1; rows.append((t,raw-ew_ret(t,t+h),raw,raw-ew_ret(t+1,t+h)))
    w4[h]=rows
print("W4_DEC h n mean_excess median_excess win t p mean_raw net05_excess incr daymean_t altbench_mean_ex")
prev=0.0
for h in range(1,21):
    ex=np.array([r[1] for r in w4[h]]); raw=np.array([r[2] for r in w4[h]]); alt=np.array([r[3] for r in w4[h]])
    tt=ex.mean()/(ex.std(ddof=1)/math.sqrt(len(ex))); pp=2*stats.t.sf(abs(tt),len(ex)-1)
    dm=pd.Series(ex).groupby([r[0] for r in w4[h]]).mean().values
    tdm=dm.mean()/(dm.std(ddof=1)/math.sqrt(len(dm)))
    print(f"W4_DEC h={h} n={len(ex)} mean_ex={ex.mean():+.4f} med_ex={np.median(ex):+.4f} win={np.mean(ex>0):.3f} t={tt:+.2f} p={pp:.4f} mean_raw={raw.mean():+.4f} net05={ex.mean()-0.005:+.4f} incr={ex.mean()-prev:+.4f} perday_net05={(ex.mean()-0.005)/h:+.5f} daymean_n={len(dm)} daymean_mean={dm.mean():+.4f} daymean_t={tdm:+.2f} altbench_mean_ex={alt.mean():+.4f}")
    prev=ex.mean()
# ---------- peak / segments / yearly / OOS peak transfer ----------
for name,tab in (("COLD",cold),("W4",w4)):
    means={h:np.mean([r[1] for r in tab[h]]) for h in range(1,21)}
    ts={}
    for h in range(1,21):
        ex=np.array([r[1] for r in tab[h]]); ts[h]=ex.mean()/(ex.std(ddof=1)/math.sqrt(len(ex)))
    hp=max(means,key=means.get); ht=max(ts,key=ts.get)
    hpd=max(range(1,21),key=lambda h:(means[h]-0.005)/h)
    print(f"PEAK {name} peak_mean_h={hp} mean_ex={means[hp]:+.4f} peak_t_h={ht} t={ts[ht]:+.2f} peak_perday_net05_h={hpd} perday={(means[hpd]-0.005)/hpd:+.5f} h1={means[1]:+.4f} h5={means[5]:+.4f} h10={means[10]:+.4f} h20={means[20]:+.4f}")
    for lab,ys in (("2021-23",(2021,2022,2023)),("2024-26",(2024,2025,2026))):
        ms={h:np.mean([r[1] for r in tab[h] if yrs[r[0]] in ys]) for h in range(1,21)}
        ns={h:sum(1 for r in tab[h] if yrs[r[0]] in ys) for h in range(1,21)}
        print(f"SEG {name} {lab} n={ns[10]} "+" ".join(f"h{h}={ms[h]:+.4f}" for h in (1,2,3,5,7,10,15,20))+f" peak_h={max(ms,key=ms.get)} peak={max(ms.values()):+.4f}")
    for y in range(2021,2027):
        ms={}
        for h in (5,10,20):
            v=[r[1] for r in tab[h] if yrs[r[0]]==y]; ms[h]=np.mean(v) if v else np.nan
        n=sum(1 for r in tab[10] if yrs[r[0]]==y)
        print(f"YEAR {name} {y} n={n} h5={ms[5]:+.4f} h10={ms[10]:+.4f} h20={ms[20]:+.4f}")
    # peak chosen on one segment, evaluated on other (pseudo-OOS for holding choice only)
    for lab_tr,ys_tr,lab_te,ys_te in (("2021-23",(2021,2022,2023),"2024-26",(2024,2025,2026)),("2024-26",(2024,2025,2026),"2021-23",(2021,2022,2023))):
        mtr={h:np.mean([r[1] for r in tab[h] if yrs[r[0]] in ys_tr]) for h in range(1,21)}
        hp2=max(mtr,key=mtr.get)
        v=np.array([r[1] for r in tab[hp2] if yrs[r[0]] in ys_te])
        tt=v.mean()/(v.std(ddof=1)/math.sqrt(len(v)))
        print(f"PEAK_TRANSFER {name} train={lab_tr} peak_h={hp2} train_mean={mtr[hp2]:+.4f} test={lab_te} n={len(v)} test_mean={v.mean():+.4f} test_t={tt:+.2f} test_net05={v.mean()-0.005:+.4f}")
    for c in (0.0025,0.005,0.01):
        print(f"COST {name} cost={c:.4f} "+" ".join(f"h{h}_net_ex={means[h]-c:+.4f}" for h in (1,5,10,20,hp)))
print("MULTIPLE_TESTING main_family=40 (2x20 nested horizons, highly correlated) bonf_alpha=0.00125; peak_h selected in-sample overstates; segment peak-transfer is pseudo-OOS for holding choice only, strategies themselves selected earlier (478/W4) so not clean OOS")
print("LIMITS event-layer only (no portfolio terminal/MDD/weekly: overlapping entries, slot occupancy not modelled here); cold exit close approx (limit-down deferral not modelled, cf 478 portfolio); W4 benchmark open approx + altbench sensitivity; auction fill/slippage unverified; 2026 incomplete, h20-complete sample truncates late-2026 entries. Paper only.")
print(f"Elapsed {time.time()-t0:.0f}s")
print("DONE")
