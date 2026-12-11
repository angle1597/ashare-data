#!/usr/bin/env python3
"""391: 3 new directions from 372-390 evidence, rules+判据 FROZEN before running.
D1 (374+386): 62 clean + listing age>=2y (ipoDate PIT) + truth sealed luS/dnS.
D2 (374->W4): W4 proxy + listing age>=2y at t-1.
D3 (387): 62 clean with real-price gate close_bs>=3 + real amt20=close_bs*V pct.
判据(冻结): 方向值得纸面跟踪 iff 0.5%终值中位>各自基线 AND 两段0.5%均>=基线同段
AND 周t(vs等权)>基线周t. 三方向 Bonferroni alpha=0.05/3=0.0167(周t p须<此才称显著).
样本内探索: 基线规则继承~15000组筛选, 本项新增试验=3方向+3基线复现, 无参数搜索.
Paper only."""
import os, hashlib, math, time, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz",f"{W}/data/meta.csv"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV"); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); CBS=bs["close_bs"].astype(float); T,N=C.shape; di={x:i for i,x in enumerate(days)}
meta=pd.read_csv(f"{W}/data/meta.csv",dtype=str)
ipo={r.code.replace(".",""):r.ipoDate for r in meta.itertuples()}
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
valid=np.isfinite(C)&(np.abs(R)<=0.25)
S=di[next(x for x in days if x>="2021-01-04")]; E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[S]}..{days[E]}")
# listing age >=2 calendar years, PIT by ipoDate; missing ipo -> old (49 syms, 386口径)
day_ord=np.array([dt.date.fromisoformat(x).toordinal() for x in days])
ipo_ord=np.array([dt.date.fromisoformat(ipo[s]).toordinal() if s in ipo and isinstance(ipo[s],str) and len(ipo[s])==10 else -10**9 for s in syms])
age2=(day_ord[:,None]-ipo_ord[None,:])>=730
print(f"AGE2 missing_ipo_syms={int((ipo_ord<-1e8).sum())} age2_share_window={age2[S:E+1].mean():.4f}")
# truth sealed limit (386口径)
prev_bs=np.full_like(CBS,np.nan); last=np.full(N,np.nan)
for t in range(T):
    prev_bs[t]=last; m=np.isfinite(CBS[t])&traded[t]; last=np.where(m,CBS[t],last)
cum=np.cumsum(traded,0); age_sess=np.full((T,N),999,dtype=int)
for j,s in enumerate(syms):
    if s in ipo and isinstance(ipo[s],str) and ipo[s]>=days[0]: age_sess[:,j]=cum[:,j]-1
post=np.array([(ipo.get(s) or "1900-01-01")>="2023-04-10" for s in syms])
st_lim=np.where(np.array(days)[:,None]>="2026-07-06",0.10,0.05)
lim_up=np.where(ISST,st_lim,0.10); lim_dn=lim_up.copy()
age0=traded&(age_sess==0); age14=traded&(age_sess>=1)&(age_sess<=4); pre=~post[None,:]
lim_up=np.where(age0&pre,0.44,lim_up); lim_dn=np.where(age0&pre,0.36,lim_dn)
nolimit=(age0|age14)&(~pre); lim_up=np.where(nolimit,np.nan,lim_up); lim_dn=np.where(nolimit,np.nan,lim_dn)
def rhu(x): return np.floor(x*100+0.5+1e-4)/100.0
with np.errstate(all="ignore"):
    up_px=rhu(prev_bs*(1+lim_up)); dn_px=rhu(prev_bs*(1-lim_dn)); Rbs=CBS/prev_bs-1
base_m=main&traded&np.isfinite(prev_bs)&np.isfinite(CBS)
corp=traded&np.isfinite(prev_bs)&(np.abs(R-Rbs)>0.002)
corp=corp|(base_m&np.isfinite(up_px)&((CBS>up_px+0.011)|(CBS<dn_px-0.011)))
truth_up=base_m&np.isfinite(up_px)&(np.abs(CBS-up_px)<0.0051)
truth_dn=base_m&np.isfinite(dn_px)&(np.abs(CBS-dn_px)<0.0051)
sealed_up_t=truth_up&(Cf>=Hf*0.999)&~corp; sealed_dn_t=truth_dn&(Cf<=Lf*1.001)&~corp
LU_p=valid&(R>=0.095)
luS_p=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS_p=traded&(R<=-0.095)&(Cf<=Lf*1.001)
COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
# EW bench + weeks
elig_ew=np.zeros_like(valid); elig_ew[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_ew.sum(1); ew_r=np.where(cnt>0,np.where(elig_ew,R,0).sum(1)/np.maximum(cnt,1),0.0); ew_r[0]=0
wk_key={t:dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in range(S,E+1)}
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}
ew_wk=np.zeros(len(weeks))
for t in range(S,E+1): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])
print(f"BENCH EW terminal={float(np.prod(1+ew_r[S:E+1])):.4f} weeks={len(weeks)}")

# ---------- W4 engine (386) ----------
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(all="ignore"): rp60=(Cf-L60)/(H60-L60)
def w4_sig(extra=None):
    sig={}
    for t in range(max(2,S),E):
        a=LU_p[t-1]&~LU_p[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5)
        if extra is not None: a=a&extra[t-1]
        cand=np.where(a)[0]
        if len(cand):
            op=O[t,cand]/Cf[t-1,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
            if len(keep): sig[t]=keep.astype(int)
    return sig
def w4_prep(sig):
    dnbad=valid&(R<=-0.095); out={}
    for en,idx in sig.items():
        x=np.full(len(idx),en+1,dtype=int)
        for _ in range(T):
            xc=np.minimum(x,T-1); bad=(x<T)&(~np.isfinite(C[xc,idx])|dnbad[xc,idx])
            if not bad.any(): break
            x=np.where(bad,x+1,x)
        ok=(x<T)&np.isfinite(C[np.minimum(x,T-1),idx])&(x>en); xc=np.minimum(x,T-1)
        r=np.where(ok,C[xc,idx]/O[en,idx]-1,0.0); p=O[en,idx]
        sh=np.where(np.isfinite(p)&(p>0),(10000.0//(np.where(p>0,p,np.nan)*100))*100,0)
        out[en]=(x,r,np.where(sh>0,sh*p/10000.0,0.0),ok)
    return out
def w4_sim(sig,prep_,seed=386001,n=5000,entry_days=None):
    rng=np.random.default_rng(seed); free=np.full(n,S,dtype=int)
    logterm=np.zeros((n,3)); eq=np.ones((n,3)); peak=np.ones((n,3)); mdd=np.zeros((n,3)); ntr=np.zeros(n)
    wk=np.zeros((n,len(weeks)))
    for en in (entry_days or sorted(sig)):
        idx=sig.get(en,[])
        if len(idx)==0: continue
        x,r,f,ok=prep_[en]; j=rng.integers(len(idx),size=n); active=(en>=free)&ok[j]
        if not active.any(): continue
        free=np.where(active,x[j]+1,free); rec=active&(f[j]>0)
        if rec.any():
            fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.0)
            logterm+=np.log(fac); eq*=fac; peak=np.maximum(peak,eq); mdd=np.minimum(mdd,eq/peak-1); ntr+=rec
            wk[:,wk_idx[wk_key[en]]]+=np.log(fac[:,1])
    return dict(term=np.exp(logterm),mdd=mdd,ntr=ntr,wk=wk)
def report_w4(lab,sig):
    prep_=w4_prep(sig); o=w4_sim(sig,prep_)
    ev=np.array([prep_[en][1][k] for en,idx in sig.items() for k in range(len(idx)) if prep_[en][3][k]])
    print(f"{lab} signals={sum(len(v) for v in sig.values())} days={len(sig)} ntr_med={np.median(o['ntr']):.0f} event_n={len(ev)} event_mean={ev.mean():+.4f} win={np.mean(ev>0):.3f}")
    for ci in range(3): print(f"{lab} cost={CLAB[ci]} FIN {q3(o['term'][:,ci])} MDDmed={np.median(o['mdd'][:,ci]):.4f}")
    mi=int(np.argsort(o['term'][:,1])[len(o['term'])//2]); tt,pp=stats.ttest_1samp(o['wk'][mi]-ew_wk,0)
    print(f"{lab} weekly_vs_EW median_draw t={tt:.2f} p={pp:.4f} weeks={len(weeks)}")
    seg={}
    for lab2,yset in [("2021-23",{2021,2022,2023}),("2024-26",{2024,2025,2026})]:
        ed=[t for t in sorted(sig) if int(days[t][:4]) in yset]
        oo=w4_sim(sig,prep_,seed=386050,entry_days=ed); seg[lab2]=float(np.median(oo['term'][:,1]))
        print(f"{lab} SEG {lab2} signals={sum(len(sig[t]) for t in ed)} fin05 {q3(oo['term'][:,1])} ntr_med={np.median(oo['ntr']):.0f}")
    return float(np.median(o['term'][:,1])),seg,float(tt)

# ---------- 62 engine (386 clean) ----------
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); o=cs.copy(); o[w:]=cs[w:]-cs[:-w]; return o
bad60=rsum(bad,61)
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"): hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
def make_mask(real=False):
    if real:  # D3: real price gate + real amt
        amt20=rsum(np.where(traded&np.isfinite(CBS),CBS*np.nan_to_num(V),0.0),20)/20
        elig=main&traded&(nhist>=120)&(CBS>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
    else:
        amt20=rsum(np.where(traded,Cf*np.nan_to_num(V),0.0),20)/20
        elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
    r20p,amtp,offp=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
    return elig&(r20p>0.6)&(amtp<=0.2)&(offp<=0.2), elig
mask,elig=make_mask(False); mask_real,elig_real=make_mask(True)
print(f"62FUNNEL mask={int(mask[S-1:E].sum())} mask_real={int(mask_real[S-1:E].sum())} mask_age2={int((mask&age2)[S-1:E].sum())} elig={int(elig[S-1:E].sum())} elig_real={int(elig_real[S-1:E].sum())}")
P=np.cumprod(1+Rc,axis=0)
mret=np.array([Rc[t,(main&traded&~bad)[t]].mean() if (main&traded&~bad)[t].any() else 0 for t in range(T)]); mret[0]=0
lvl=np.cumprod(1+mret); above=lvl>pd.Series(lvl).rolling(20).mean().values
def run62(mask_,luS_,dnS_,start="2021-01-04",end="2026-11-30",nsim=30,curve=False):
    s0=di[next(x for x in days if x>=start)]; e0=max(i for i,x in enumerate(days) if x<=end)
    cands={}
    for t in range(s0,e0):
        if not above[t-1]: continue
        mm=mask_[t-1]&traded[t]&~luS_[t]
        idx=np.where(mm)[0]
        if len(idx): cands[t]=idx
    fin=np.zeros((nsim,3)); mdd=np.zeros((nsim,3)); ntr=np.zeros(nsim); curves=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((8,3),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e0-s0+1,3))
        for t in range(s0,e0+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (t==e0 or (traded[t,i] and not dnS_[t,i])):
                    cap[j]*=(1+(P[t,i]/P[ent[j],i]-1)-COSTS); hold[j]=-1; ntr[k]+=1
            if t<e0 and t in cands:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}; cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            v=cap.copy()
            for j in range(8):
                if hold[j]>=0: v[j]=cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]])
            eq[t-s0]=v.sum(0)
        fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0)
        if curve: curves.append(eq)
    return dict(fin=fin,mdd=mdd,ntr=ntr,ncand=sum(len(v) for v in cands.values()),curves=curves,s=s0,e=e0)
def report62(lab,mask_,lu,dn):
    o=run62(mask_,lu,dn,curve=True)
    print(f"{lab} cand={o['ncand']} ntr_med={np.median(o['ntr']):.0f} "+" ".join(f"fin{CLAB[ci]} {q3(o['fin'][:,ci])}" for ci in range(3))+f" MDDmed05={np.median(o['mdd'][:,1]):.4f}")
    cur=np.median(np.array(o['curves'])[:,:,1],axis=0); wk={}; wkb={}
    for i,ds in enumerate(days[o['s']+1:o['e']+1]):
        key=dt.date.fromisoformat(ds).isocalendar()[:2]
        wk[key]=wk.get(key,0.0)+np.log(cur[i+1]/cur[i]); wkb[key]=wkb.get(key,0.0)+mret[o['s']+1+i]
    keys=sorted(wk); tt,pp=stats.ttest_rel([wk[k] for k in keys],[wkb[k] for k in keys])
    print(f"{lab} weekly_vs_mainEQ weeks={len(keys)} t={tt:.2f} p={pp:.4f} mainEQ_term={float(np.exp(sum(wkb.values()))):.4f}")
    seg={}
    for seglab,kw in [("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))]:
        oo=run62(mask_,lu,dn,**kw); seg[seglab]=float(np.median(oo['fin'][:,1]))
        print(f"{lab} SEG {seglab} cand={oo['ncand']} fin05 {q3(oo['fin'][:,1])} ntr_med={np.median(oo['ntr']):.0f}")
    return float(np.median(o['fin'][:,1])),seg,float(tt)

print("== BASE62 clean proxy =="); b62=report62("BASE62",mask,luS_p,dnS_p)
print("== D1 62clean+age2+truth =="); d1=report62("D1",mask&age2,sealed_up_t,sealed_dn_t)
print("== D3 62clean real gate/amt proxy =="); d3=report62("D3",mask_real,luS_p,dnS_p)
print("== BASEW4 proxy =="); bw=report_w4("BASEW4",w4_sig())
print("== D2 W4+age2 =="); d2=report_w4("D2",w4_sig(extra=age2))
for lab,res,base in [("D1",d1,b62),("D3",d3,b62),("D2",d2,bw)]:
    ok=(res[0]>base[0]) and all(res[1][k]>=base[1][k] for k in base[1]) and (res[2]>base[2])
    print(f"VERDICT {lab} fin05 {res[0]:.4f} vs base {base[0]:.4f}; seg {res[1]} vs {base[1]}; weekly_t {res[2]:.2f} vs {base[2]:.2f}; frozen_criteria_pass={ok}")
print("TRIALS new=3 directions + 3 base replications; no parameter search; inherited ~15000 sets; Bonferroni alpha=0.0167 for 3 weekly-t")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE in-sample exploration only; age2=ipoDate>=730d PIT, missing ipo treated old; truth sealed per 386; D3 real amt=CBS*V (V units assumed shares, 未核实 vs exchange amt); dividend adj bias (387 ~-1%/yr) NOT corrected in returns. Paper only.")
