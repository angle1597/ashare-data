#!/usr/bin/env python3
"""HELPER_TODO 66: neighbourhood heatmaps + rolling OOS for near-line items 12/13/16 (of 7-18).
Reuses exact engines/formulas of helper-12-panic, helper-13, helper-16 local scripts.
Grids (baseline centre, +-1 step, NO peak picking - all cells reported):
 12 panic-cold B: panic_thresh{40,50,60} x hold{5,10,15}, seq non-overlap terminal.
 13 auction-gap filter on cold D+gate lag1 8-slot: gap_lo{-3,-2,-1}% x gap_hi{0,0.5,1}%.
 16 holders: thr{5,10,15}% x rp250{0.1,0.2,0.3}, H20 primary (+H60 in csv), basket med.
Rolling OOS: prior 3y choose best cell in that item's grid (train metric stated), test next
 year 2024/25/26; fixed baseline cell reported alongside. Costs 0.25/0.5/1% round-trip.
Data: ~/workspace/18w-work v2 panel + ~/workspace/helper05_work/data holdernum_*.parquet.
Paper only. Run: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py > output.txt 2>&1
"""
import json, os, glob, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work"); HD=os.path.expanduser("~/workspace/helper05_work/data")
OUT=os.path.dirname(os.path.abspath(__file__)); COSTS=(0.0025,0.005,0.01)
rng16=np.random.default_rng(16)
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV"); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape; bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); AMT_BS=bs["amt"].astype(float)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0); Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); badcs=np.vstack([np.zeros((1,N)),np.cumsum(bad,0)])
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"): hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
elig65=main&traded&(nhist>=65)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&(amt20>0)
def pctm(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
r20p,amtp,offp=pctm(r20,elig),pctm(amt20,elig),pctm(off60,elig)
cold=elig&(r20p>0.6)&(amtp<=0.2)&(offp<=0.2)          # 12 B / 13 mask (a=.4,b=.2,c=.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret)
def gate_above(w=20): return lvl>pd.Series(lvl).rolling(w).mean().values
above=gate_above(20)
GAP=np.full_like(C,np.nan)
with np.errstate(all="ignore"): GAP[1:]=np.where(np.isfinite(O[1:])&(O[1:]>0)&(Cf[:-1]>0),O[1:]/Cf[:-1]-1,np.nan)
s=days.index(next(x for x in days if x>="2021-01-04")); e=max(i for i,x in enumerate(days) if x<="2026-11-30")
def didx(dat,after=True):
    return days.index(next(x for x in days if x>=dat)) if after else max(i for i,x in enumerate(days) if x<=dat)
print(f"PANEL {T}x{N} {days[0]}..{days[-1]} window {days[s]}..{days[e]} main={int(main.sum())}")
bench_term=float(np.prod(1+mret[s+1:e+1])); print(f"BENCH main-EW terminal={bench_term:.4f}")
def wk_t_from_curve(curve,s0):
    lr=np.diff(np.log(np.maximum(curve,1e-12))); br=mret[s0+1:s0+len(curve)]
    wk={}
    for i,dd in enumerate(days[s0+1:s0+len(curve)]):
        k=dt.date.fromisoformat(dd).isocalendar()[:2]; a=wk.setdefault(k,[0.,0.]); a[0]+=lr[i]; a[1]+=br[i]
    ks=sorted(wk); a=np.array([wk[k][0] for k in ks]); b=np.array([wk[k][1] for k in ks])
    tt,pp=stats.ttest_rel(a,b); return len(ks),round(float(tt),2),round(float(pp),4),round(float(np.mean(a-b)),5)
RES={}; rows12=[]; rows13=[]; rows16=[]

# ================= 12 panic-cold =================
nDN=(main&traded&~ISST&(R<=-0.095)&~bad).sum(1)
def ev_ret(t,idx,hold):
    en=t+1
    if en+hold-1>=T or len(idx)==0: return None
    rets=[];exits=[]
    for i in idx:
        if not traded[en,i] or not np.isfinite(O[en,i]) or O[en,i]>=Cf[en-1,i]*1.095 or O[en,i]<=0: continue
        x=en+hold-1
        while x<min(en+hold+10,T-1) and (not traded[x,i] or dnS[x,i]): x+=1
        if np.isfinite(Cf[x,i]): rets.append(float(Cf[x,i]/O[en,i]-1)); exits.append(int(x))
    if not rets: return None
    return dict(n=len(rets),gross=float(np.mean(rets)),exit_idx=int(np.max(exits)),exit=days[int(np.median(exits))])
def seq12(evs,cost,lo=None,hi=None):
    cap,free,taken=1.0,-1,[]
    for t,g,x,n in evs:
        if (lo is not None and t<lo) or (hi is not None and t>hi): continue
        if t+1<=free: continue
        cap*=1+g-cost; free=x; taken.append((t,g-cost,cap))
    return cap,taken
def curve12(taken,cost):
    cur=np.ones(e-s+1); jumps={}
    for t,net,cap in taken: jumps[t]=net  # placeholder replaced below
    return cur
print("\n==12 HEATMAP B_cold terminal05 (rows thresh, cols hold)==")
grid12={}
for thr in (40,50,60):
    panic=[t for t in range(s,e) if nDN[t]>=thr]
    eps=[];last=-10**9
    for t in panic:
        if t-last>10: eps.append(t)
        last=t
    for hold in (5,10,15):
        evs=[];ep_g=[];empty=0;ns=[]
        for t in panic:
            r=ev_ret(t,np.where(cold[t])[0],hold); ns.append(0 if r is None else r["n"])
            if r is None: empty+=1
            else:
                evs.append((t,r["gross"],r["exit_idx"],r["n"]))
                if t in eps: ep_g.append(r["gross"])
        terms={c:seq12(evs,c)[0] for c in COSTS}; cap,taken=seq12(evs,0.005)
        caps=np.array([1.]+[x[2] for x in taken]); mdd=float((caps/np.maximum.accumulate(caps)-1).min()) if taken else None
        seg=[seq12(evs,0.005,hi=didx("2023-12-29",False))[0],seq12(evs,0.005,lo=didx("2024-01-02"))[0]]
        yr={y:round(seq12(evs,0.005,didx(f"{y}-01-01"),didx(f"{y}-12-31",False))[0],4) for y in range(2021,2027)}
        # weekly t: exit-day jump curve
        cur=np.ones(e-s+1); jumps={}
        for t,g,x,n in evs:
            pass
        # rebuild taken with exit idx
        cap2,free,taken2=1.0,-1,[]
        for t,g,x,n in evs:
            if t+1<=free: continue
            cap2*=1+g-0.005; free=x; taken2.append((x,g-0.005))
        jm={}
        for x,net in taken2: jm[x]=jm.get(x,1.0)*(1+net)
        cc=1.0
        for t in range(s,e+1):
            if t in jm: cc*=jm[t]
            cur[t-s]=cc
        nwk,wt,wp,wex=wk_t_from_curve(cur,s)
        ep=np.array(ep_g); ett=float(stats.ttest_1samp(ep-0.005,0)[0]) if len(ep)>2 else None
        row=dict(item=12,thr=thr,hold=hold,panic_days=len(panic),episodes=len(eps),empty=empty,
                 basket_med=float(np.median(ns)),n_seq=len(taken),
                 term025=round(terms[0.0025],4),term05=round(terms[0.005],4),term10=round(terms[0.01],4),
                 mdd_seq=round(mdd,4) if mdd is not None else None,seg2123=round(seg[0],4),seg2426=round(seg[1],4),
                 yearly=json.dumps(yr),ep_net05_mean=round(float(ep.mean()-0.005),4) if len(ep) else None,
                 ep_t=round(ett,2) if ett is not None else None,weeks=nwk,weekly_t=wt,weekly_p=wp)
        rows12.append(row); grid12[(thr,hold)]=(evs,row)
        print(f"12 thr={thr} hold={hold}: panic={len(panic)} ep={len(eps)} empty={empty} basket_med={row['basket_med']} n_seq={len(taken)} term025/05/10={row['term025']}/{row['term05']}/{row['term10']} mdd={row['mdd_seq']} seg={row['seg2123']}/{row['seg2426']} yearly={yr} ep_net05={row['ep_net05_mean']} ep_t={row['ep_t']} weekly_t={wt} (wks={nwk})")
for thr in (40,50,60):
    print(f"HEAT12 thr{thr}: "+" ".join(f"h{h}={grid12[(thr,h)][1]['term05']}" for h in (5,10,15)))
b12=grid12[(50,10)][1]; print(f"ALIGN12 baseline thr50h10 term05={b12['term05']} (orig 2.3411) term025={b12['term025']} (2.5247) term10={b12['term10']} (2.0119) seg={b12['seg2123']}/{b12['seg2426']} (1.2651/1.8505)")
# random-day control B h10: nonpanic days gross mean + 1000 draws size=#episodes(50)
nonp=[t for t in range(s,e-11) if nDN[t]<50]; vals=[]
for t in nonp:
    r=ev_ret(t,np.where(cold[t])[0],10)
    if r: vals.append(r["gross"])
vals=np.array(vals); ep50=[t for t in range(s,e) if nDN[t]>=50]
eps50=[];last=-10**9
for t in ep50:
    if t-last>10: eps50.append(t)
    last=t
epm=np.mean([ev_ret(t,np.where(cold[t])[0],10)["gross"] for t in eps50 if ev_ret(t,np.where(cold[t])[0],10)])
rng=np.random.default_rng(0); draws=np.array([rng.choice(vals,size=len(eps50),replace=False).mean() for _ in range(1000)])
print(f"CONTROL12 B_h10 nonpanic n={len(vals)} mean_gross={vals.mean():.4f} panic_ep_mean_gross={epm:.4f} frac_random_ge={float((draws>=epm).mean()):.4f}")
# rolling 12: train seq terminal05 choose cell, test year
roll12={}; cum_r=cum_f=1.0
for y in (2024,2025,2026):
    lo,hi=didx(f"{y}-01-01"),didx(f"{y}-12-31",False); plo=didx(f"{y-3}-01-01")
    scores={str(k):round(seq12(v[0],0.005,plo,lo-1)[0],4) for k,v in grid12.items()}
    pick=max(scores,key=scores.get); pick=eval(pick)
    tr=seq12(grid12[pick][0],0.005,lo,hi); tf=seq12(grid12[(50,10)][0],0.005,lo,hi)
    cum_r*=tr[0]; cum_f*=tf[0]
    roll12[y]=dict(train=scores,pick=str(pick),test_roll=round(tr[0],4),n_roll=len(tr[1]),test_fixed=round(tf[0],4),n_fixed=len(tf[1]))
    print(f"ROLL12 {y}: train={scores} pick={pick} test_roll={tr[0]:.4f}(n={len(tr[1])}) test_fixed50h10={tf[0]:.4f}(n={len(tf[1])})")
print(f"ROLL12 cum2024-26 roll={cum_r:.4f} fixed={cum_f:.4f}")
RES["item12"]=dict(grid=rows12,rolling=roll12,cum_roll=round(cum_r,4),cum_fixed=round(cum_f,4))

# ================= 13 auction gap =================
def run13(mask_=None,K=8,Hd=10,lag=1,gate=True,costs=COSTS,start="2021-01-04",end="2026-11-30",nsim=30,curve=False,gap_band=None):
    mask_=cold if mask_ is None else mask_; s0=didx(start); e0=didx(end,False)
    okday=above if gate else np.ones(T,bool); cands=[None]*T
    for t in range(s0,e0):
        if not okday[t]: continue
        mm=mask_[t-lag]&traded[t]&~luS[t]&elig[t]
        if gap_band is not None:
            lo,hi=gap_band; g=GAP[t]; mm=mm&np.isfinite(g)&(g>=lo)&(g<=hi)
        idx=np.where(mm)[0]
        if len(idx): cands[t]=idx
    nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim); curves=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((e0-s0+1,nc)); tl=0
        for t in range(s0,e0+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e0):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(costs)); tl+=1; hold[j]=-1
            if t<e0 and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*(1+P[t,hold[j]]/P[ent[j],hold[j]]-1)
            eq[t-s0]=v.sum(0)
        fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0); ntr[k]=tl
        if curve: curves.append(eq)
    out=dict(fin=fin,mdd=mdd,ntr=ntr,s=s0,e=e0)
    if curve: out["curves"]=np.array(curves)
    return out
def summ13(o,ci=1):
    f=o["fin"][:,ci]; return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
        p90=round(float(np.percentile(f,90)),3),mdd=round(float(np.median(o["mdd"][:,ci])),3),ntr=int(np.median(o["ntr"])))
def yearly13(o,ci=1):
    cur=o["curves"][:,:,ci]; dd=days[o["s"]:o["e"]+1]; yr={}
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dd) if x[:4]==str(y)]
        if idx:
            rr=cur[:,idx[-1]]/cur[:,max(idx[0]-1,0)]-1 if y>2021 else cur[:,idx[-1]]-1
            yr[y]=round(float(np.median(rr)),3)
    return yr
print("\n==13 HEATMAP med terminal05 (rows gap_lo, cols gap_hi)==")
grid13={}
for lo in (-0.03,-0.02,-0.01):
    for hi in (0.0,0.005,0.01):
        o=run13(gap_band=(lo,hi),curve=True)
        sm=[summ13(o,ci) for ci in range(3)]; cur=np.median(o["curves"][:,:,1],axis=0)
        i23=didx("2023-12-29",False)-o["s"]; segc=[round(float(cur[i23]),3),round(float(cur[-1]/cur[i23]),3)]
        nwk,wt,wp,wex=wk_t_from_curve(cur,o["s"]); yr=yearly13(o,1)
        row=dict(item=13,gap_lo=lo,gap_hi=hi,med025=sm[0]["med"],med05=sm[1]["med"],med10=sm[2]["med"],
                 p10_05=sm[1]["p10"],p90_05=sm[1]["p90"],mdd05=sm[1]["mdd"],ntr=sm[1]["ntr"],
                 seg_curve2123=segc[0],seg_curve2426=segc[1],yearly=json.dumps(yr),weeks=nwk,weekly_t=wt,weekly_p=wp)
        rows13.append(row); grid13[(lo,hi)]=row
        print(f"13 band[{lo},{hi}]: med025/05/10={sm[0]['med']}/{sm[1]['med']}/{sm[2]['med']} p10/p90_05={sm[1]['p10']}/{sm[1]['p90']} mdd05={sm[1]['mdd']} ntr={sm[1]['ntr']} seg_curve={segc} yearly={yr} weekly_t={wt}")
for lo in (-0.03,-0.02,-0.01):
    print(f"HEAT13 lo{lo}: "+" ".join(f"hi{hi}={grid13[(lo,hi)]['med05']}(1%:{grid13[(lo,hi)]['med10']})" for hi in (0.0,0.005,0.01)))
base13=run13(curve=True); filt13o=None
print(f"CONTROL13 unfiltered med025/05/10={[summ13(base13,ci)['med'] for ci in range(3)]} yearly05={yearly13(base13,1)}")
rand13=run13(mask_=elig,gap_band=(-0.02,0.0),curve=True)
print(f"CONTROL13 random-elig-filtered med025/05/10={[summ13(rand13,ci)['med'] for ci in range(3)]}")
# baseline segment reruns (restart) for alignment
for seg,kw in (("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))):
    o=run13(gap_band=(-0.02,0.0),**kw); print(f"SEG13 baseline {seg}: 0.5%={summ13(o,1)} 1%={summ13(o,2)}")
b13=grid13[(-0.02,0.0)]; print(f"ALIGN13 baseline med05={b13['med05']} (orig 2.807) med10={b13['med10']} (1.927) med025={b13['med025']} (3.387) mdd05={b13['mdd05']} (-0.288) ntr={b13['ntr']} (607)")
roll13={}; cum_r=cum_f=cum_n=1.0
for y,tr_lo,tr_hi in ((2024,"2021-01-04","2023-12-29"),(2025,"2022-01-04","2024-12-31"),(2026,"2023-01-03","2025-12-31")):
    scores={}
    for (lo,hi) in grid13: scores[f"[{lo},{hi}]"]=summ13(run13(start=tr_lo,end=tr_hi,gap_band=(lo,hi),nsim=10),1)["med"]
    pick=max(scores,key=scores.get); plo,phi=[float(x) for x in pick.strip("[]").split(",")]
    te=dict(start=f"{y}-01-01",end=f"{y}-12-31" if y<2026 else "2026-11-30")
    r_roll=summ13(run13(gap_band=(plo,phi),**te),1); r_fix=summ13(run13(gap_band=(-0.02,0.0),**te),1); r_none=summ13(run13(**te),1)
    cum_r*=r_roll["med"]; cum_f*=r_fix["med"]; cum_n*=r_none["med"]
    roll13[y]=dict(train=scores,pick=pick,test_roll=r_roll,test_fixed=r_fix,test_unfiltered=r_none)
    print(f"ROLL13 {y}: train={scores} pick={pick} test_roll={r_roll} test_fixed={r_fix} test_unfiltered={r_none}")
print(f"ROLL13 cum2024-26 roll={cum_r:.3f} fixed={cum_f:.3f} unfiltered={cum_n:.3f}")
RES["item13"]=dict(grid=rows13,rolling=roll13,cum_roll=round(cum_r,3),cum_fixed=round(cum_f,3),cum_unfiltered=round(cum_n,3))

# ================= 16 holders =================
Cdf=pd.DataFrame(Cf); mn=Cdf.rolling(250).min().values; mx=Cdf.rolling(250).max().values
with np.errstate(all="ignore"): rp250=np.where(mx>mn,(Cf-mn)/(mx-mn),np.nan)
fin=pd.read_parquet(f"{W}/data/fin_bs.parquet"); fin["code6"]=fin.code.astype(str).str[-6:]
fin["pub"]=pd.to_datetime(fin.pubDate); fin["netProfit"]=pd.to_numeric(fin.netProfit,errors="coerce")
sym_i={s[-6:]:j for j,s in enumerate(syms)}; day_ts=pd.to_datetime(days)
profit_ok=np.zeros((T,N),bool)
for code,g in fin.sort_values("pub").groupby("code6"):
    j=sym_i.get(code)
    if j is None: continue
    idx=np.searchsorted(g.pub.values,day_ts.values,side="right")-1; ok=idx>=0
    vals=np.where(ok,g.netProfit.values[np.maximum(idx,0)],np.nan)
    age=np.where(ok,(day_ts.values-g.pub.values[np.maximum(idx,0)]).astype("timedelta64[D]").astype(float),1e9)
    profit_ok[:,j]=ok&(vals>0)&(age<=400)
elig16=main[None,:]&traded&~ISST&(Cf>=3)&~bad&profit_ok
entry_ok=elig16&np.isfinite(GAP)&(GAP<0.095)&np.isfinite(O)&(O>0)
bench16={};pool16={}
for h in (20,60):
    ret=np.full((T,N),np.nan); x=np.arange(T-h)
    with np.errstate(all="ignore"): r=Cf[x+h]/O[x]-1
    ok=entry_ok[x]&traded[x+h]&np.isfinite(r)&(np.abs(r)<2)&((badcs[x+h+1]-badcs[x+1])==0)
    ret[x]=np.where(ok,r,np.nan); bench16[h]=np.nanmean(ret,axis=1); pool16[h]=ret
fs=sorted(glob.glob(f"{HD}/holdernum_*.parquet")); df=pd.concat([pd.read_parquet(f) for f in fs],ignore_index=True)
for c in ["END_DATE","PRE_END_DATE","HOLD_NOTICE_DATE"]: df[c]=pd.to_datetime(df[c])
df["code"]=df.SECURITY_CODE.astype(str).str.zfill(6)
df=df.sort_values(["code","END_DATE","HOLD_NOTICE_DATE"]).reset_index(drop=True)
df["ratio"]=df.HOLDER_NUM/df.PRE_HOLDER_NUM-1; df["ratio_prev"]=df.groupby("code").ratio.shift(1)
df["prev_notice"]=df.groupby("code").HOLD_NOTICE_DATE.shift(1)
df=df[(df.HOLDER_NUM>0)&(df.HOLD_NOTICE_DATE>=df.END_DATE)&(df.prev_notice<=df.HOLD_NOTICE_DATE)]
def build16(thr):
    s=df[(df.ratio<=-thr)&(df.ratio_prev<=-thr)].copy()
    s["entry_t"]=np.searchsorted(day_ts.values,s.HOLD_NOTICE_DATE.values,side="right")
    s=s[(s.entry_t>=250)&(s.entry_t<T-61)].copy(); s["j"]=s.code.map(sym_i); s=s[s.j.notna()].copy(); s["j"]=s.j.astype(int)
    s["sig_t"]=s.entry_t-1; e_,j,st=s.entry_t.values,s.j.values,s.sig_t.values
    s["rp250"]=rp250[st,j]; s["sig_elig"]=elig16[st,j]; s["entry_ok"]=entry_ok[e_,j]
    return s.sort_values(["code","entry_t","HOLD_NOTICE_DATE"]).drop_duplicates(["code","entry_t"])
def fwd16(s,h):
    e_=s.entry_t.values;j=s.j.values;x=e_+h;xx=x.copy()
    for _ in range(10):
        badx=(~traded[xx,j])|dnS[xx,j]
        if not badx.any(): break
        xx=np.where(badx&(xx<T-1),xx+1,xx)
    with np.errstate(all="ignore"): r=Cf[xx,j]/O[e_,j]-1
    badjump=(badcs[np.minimum(xx,T-1)+1,j]-badcs[e_+1,j])>0
    ok=np.isfinite(r)&(np.abs(r)<2)&~badjump
    return np.where(ok,r,np.nan),xx
def cell16(s,h):
    r,xx=fwd16(s,h); d=s.assign(ret=r,exit_t=xx); d=d[np.isfinite(d.ret)].copy()
    if not len(d): return None,d
    d["bench"]=bench16[h][d.entry_t.values]; d["excess"]=d.ret-d.bench
    d["entry_date"]=[days[t] for t in d.entry_t.values]; d["year"]=pd.to_datetime(d.entry_date).dt.year
    d["week"]=pd.to_datetime(d.entry_date).dt.strftime("%G-%V")
    wk=d.groupby("week").excess.mean()
    wt=float(wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk)))) if len(wk)>2 and wk.std(ddof=1)>0 else None
    terms={c:[] for c in COSTS}; dds=[]
    dd_=d.sort_values("entry_t").reset_index(drop=True)
    for seed in range(30):
        r_=np.random.default_rng(1000+seed); order=dd_.assign(k=r_.random(len(dd_))).sort_values(["entry_t","k"])
        last_exit=-1; eq={c:[1.0] for c in COSTS}
        for row in order.itertuples():
            if row.entry_t>last_exit:
                for c in COSTS: eq[c].append(eq[c][-1]*(1+row.ret-c))
                last_exit=row.exit_t
        for c in COSTS: terms[c].append(eq[c][-1])
        a=np.array(eq[0.005]); dds.append(float((a/np.maximum.accumulate(a)-1).min()))
    seg={k:dict(n=int(len(q)),net05=round(float(q.ret.mean()-0.005)*100,4) if len(q) else None,
                excess=round(float(q.excess.mean())*100,4) if len(q) else None)
         for k,q in [("2021-23",d[d.year<=2023]),("2024-26",d[d.year>=2024])]}
    yr={str(y):dict(n=int(len(q)),net05_pct=round(float(q.ret.mean()-0.005)*100,4)) for y,q in d.groupby("year")}
    out=dict(n=len(d),weeks=int(d.week.nunique()),gross_pct=round(float(d.ret.mean())*100,4),
        net025_pct=round(float(d.ret.mean()-0.0025)*100,4),net05_pct=round(float(d.ret.mean()-0.005)*100,4),
        net10_pct=round(float(d.ret.mean()-0.01)*100,4),excess_pct=round(float(d.excess.mean())*100,4),
        weekly_t=round(wt,3) if wt is not None else None,
        basket025=round(float(np.median(terms[0.0025])),4),basket05=round(float(np.median(terms[0.005])),4),
        basket10=round(float(np.median(terms[0.01])),4),
        p10_05=round(float(np.quantile(terms[0.005],.1)),4),p90_05=round(float(np.quantile(terms[0.005],.9)),4),
        mdd05=round(float(np.median(dds)),4),seg=seg,yearly=yr)
    return out,d
print("\n==16 HEATMAP basket05 H20 (rows thr, cols rp)==")
grid16={}
for thr in (0.05,0.10,0.15):
    s_all=build16(thr)
    for rp in (0.10,0.20,0.30):
        ss=s_all[(s_all.rp250<=rp)&s_all.sig_elig&s_all.entry_ok].copy()
        for h in (20,60):
            out,d=cell16(ss,h)
            row=dict(item=16,thr=thr,rp=rp,H=h,**{k:(json.dumps(v) if isinstance(v,dict) else v) for k,v in out.items()})
            rows16.append(row); grid16[(thr,rp,h)]=(out,d)
            if h==20: print(f"16 thr={thr} rp={rp} H20: n={out['n']} wks={out['weeks']} net025/05/10%={out['net025_pct']}/{out['net05_pct']}/{out['net10_pct']} excess%={out['excess_pct']} wk_t={out['weekly_t']} basket025/05/10={out['basket025']}/{out['basket05']}/{out['basket10']} p10/p90={out['p10_05']}/{out['p90_05']} mdd={out['mdd05']} seg={out['seg']} yearly={out['yearly']}")
for thr in (0.05,0.10,0.15):
    print(f"HEAT16 thr{thr}: "+" ".join(f"rp{rp}={grid16[(thr,rp,20)][0]['basket05']}(net05%{grid16[(thr,rp,20)][0]['net05_pct']},n{grid16[(thr,rp,20)][0]['n']})" for rp in (0.10,0.20,0.30)))
b16=grid16[(0.10,0.20,20)][0]
print(f"ALIGN16 baseline n={b16['n']} (169) wks={b16['weeks']} (50) net05%={b16['net05_pct']} (7.4127) wk_t={b16['weekly_t']} (3.71) basket05={b16['basket05']} (1.5701) mdd={b16['mdd05']} (-0.2322)")
# random control baseline H20, 200 draws same n per entry date
d=grid16[(0.10,0.20,20)][1]; draws=[]
for _ in range(200):
    tot,cnt=0.,0
    for e_,n in d.groupby(d.entry_t.values).size().items():
        p=pool16[20][e_]; p=p[np.isfinite(p)]
        if len(p): k=min(n,len(p)); tot+=rng16.choice(p,size=k,replace=False).sum(); cnt+=k
    draws.append(tot/cnt)
draws=np.array(draws)
print(f"CONTROL16 random H20 draw_mean%={draws.mean()*100:.4f} p5/p95%={np.quantile(draws,.05)*100:.4f}/{np.quantile(draws,.95)*100:.4f} frac_ge_signal={float((draws>=d.ret.mean()).mean()):.4f}")
roll16={}; 
for y in (2024,2025,2026):
    best=None
    for k,(out,dd_) in grid16.items():
        tr=dd_[(dd_.year>=y-3)&(dd_.year<y)]
        if len(tr)>=30:
            sc=tr.ret.mean()-0.005
            if best is None or sc>best[0]: best=(sc,k,len(tr))
    sc,k,ntr=best; te=grid16[k][1][grid16[k][1].year==y]
    fx=grid16[(0.10,0.20,20)][1]; fte=fx[fx.year==y]
    roll16[y]=dict(chosen=str(k),train_net05_pct=round(float(sc)*100,4),train_n=int(ntr),test_n=len(te),
                   test_net05_pct=round(float(te.ret.mean()-0.005)*100,4) if len(te) else None,
                   fixed_test_n=len(fte),fixed_test_net05_pct=round(float(fte.ret.mean()-0.005)*100,4) if len(fte) else None)
    print(f"ROLL16 {y}: chosen thr/rp/H={k} train_net05%={sc*100:.4f}(n={ntr}) test_net05%={roll16[y]['test_net05_pct']}(n={len(te)}) fixed10/20/H20 test_net05%={roll16[y]['fixed_test_net05_pct']}(n={len(fte)})")
RES["item16"]=dict(grid=rows16,rolling=roll16)
RES["bench_term"]=round(bench_term,4)
RES["trials"]="66 grid cells: 12:9 + 13:9(+unfiltered+random controls) + 16:18(9x2H)=36 selection cells; rolling re-chooses among same grids 3y each (no new cells); historical search ~15000 configs (item115) - best cell must not be read as discovery; Bonferroni |z| for 36 ~3.2, for 15000 ~4.5"
print("\nTRIALS",RES["trials"])
pd.DataFrame(rows12).to_csv(f"{OUT}/heatmap12.csv",index=False)
pd.DataFrame(rows13).to_csv(f"{OUT}/heatmap13.csv",index=False)
pd.DataFrame(rows16).to_csv(f"{OUT}/heatmap16.csv",index=False)
json.dump(RES,open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1,default=str)
print("DONE heatmap12/13/16.csv results.json")
