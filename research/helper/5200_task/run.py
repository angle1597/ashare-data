#!/usr/bin/env python3
"""5200 62池大盘状态分层审计: 沪深300 20日涨跌/波动三分位下的收益,看是否只在牛市赚钱.
真沪深300序列本地无(未核实,不编指数): 用主板等权代理(5194同口径 mret=主板&有成交&非|单日|>25%日收益均值)
构造代理20日涨跌(信号日t-1为止20日连乘-1)与20日波动(同窗日收益std),全样本入场日三分位切分(描述性审计,
阈值含全样本信息,不可作事前开关;择时已证伪,分层只审计不立开关).
62口径冻结3071/5017爆发日版(同5193/5194): T信号,T+1收盘买,8槽,持10日,候选>20爆发日不进槽,30种子0-29.
逐笔净收益=r-cost(加性,同5194);分层统计30种子逐笔池化+逐种子配对差t(防池化重复计数虚增t).
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz."""
import os, datetime as dt
import numpy as np
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
print("CSI300 true series: NOT FOUND locally (unverified); proxy=mainboard EQW daily mean return (5194 mret)")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
# proxy market state at signal day s=t-1: trailing 20d incl s
proxy_ret20=np.full(T,np.nan); proxy_vol20=np.full(T,np.nan)
cum=np.cumprod(1+mret)
for s in range(20,T):
    proxy_ret20[s]=cum[s]/cum[s-20]-1
    proxy_vol20[s]=mret[s-19:s+1].std(ddof=1)
COSTS=[0.0025,0.005,0.01]
def run(start="2021-01-04",end="2026-11-30",nsim=30,curve=False,collect=False):
    s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T; burst=0; sigdays=0
    for t in range(s,e):
        sigdays+=1
        if int(mask[t-1].sum())>20: burst+=1; continue
        idx=np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]
        if len(idx): cands[t]=idx
    nc=len(COSTS); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim); curves=[]; trades=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((8,nc),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e-s+1,nc)); ntl=0
        for t in range(s,e+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1; ntl+=1
                    if collect: trades.append((k,ent[j],t,i,r))
            if t<e and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            v=cap.copy()
            for j in range(8):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        if curve: curves.append(eq)
    return dict(fin=fin,mdd=mdd,ntr=ntr,burst=burst,sigdays=sigdays,s=s,e=e,trades=trades,
                curves=np.array(curves) if curve else None)
def show(tag,o):
    print(f"[{tag}] burst_days={o['burst']}/{o['sigdays']} trades_med={np.median(o['ntr']):.0f}")
    for ci,c in enumerate(COSTS):
        f=o['fin'][:,ci]
        print(f"  cost{c*100:.2f}% med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f}")
o=run(curve=True,collect=True); show("FULL 2021-01-04..2026-11-30",o)
base_med=float(np.median(o['fin'][:,1]))
print(f"REPLICA cost0.50% med={base_med:.4f} target3071/5017/5194=2.7307 diff={base_med-2.7307:+.6f}")
assert abs(base_med-2.7307)<5e-4,"replica fail, stop"
for tag,kw in [("SEG 2021-23",dict(end="2023-12-29")),("SEG 2024-26",dict(start="2024-01-02"))]:
    show(tag,run(**kw))
for y in range(2021,2027):
    oo=run(start=f"{y}-01-01",end=min(f"{y}-12-31","2026-11-30"))
    print(f"[YEAR {y}] "+" ".join(f"cost{c*100:.2f}% med={np.median(oo['fin'][:,ci]):.4f}" for ci,c in enumerate(COSTS)))
cur=np.median(o['curves'][:,:,1],axis=0); dd=days[o['s']:o['e']+1]
lr=np.diff(np.log(cur)); br=mret[o['s']+1:o['e']+1]; wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0])
    wk[key][0]+=lr[i]; wk[key][1]+=br[i]
a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)])
ex=a-b; print(f"WEEKLY cost0.50% n={len(ex)} excess_mean={ex.mean():.6f} t={ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex))):.4f} (vs mainboard EQW proxy, median curve)")
# --- stratification on pooled trades ---
tr=o['trades']; seed=np.array([x[0] for x in tr]); ent=np.array([x[1] for x in tr]); gross=np.array([x[4] for x in tr])
sig=ent-1; sret=proxy_ret20[sig]; svol=proxy_vol20[sig]
print(f"TRADES pooled30seeds n={len(tr)} per_seed_med={np.median(o['ntr']):.0f} gross_mean={gross.mean():.6f} gross_med={np.median(gross):.6f}")
for name,state,fmt in [("proxy_ret20",sret,"{:+.4f}"),("proxy_vol20",svol,"{:.4f}")]:
    # tercile thresholds from unique entry signal days (not trade-weighted)
    uniq=np.unique(sig); vals=proxy_ret20[uniq] if name=="proxy_ret20" else proxy_vol20[uniq]
    q1,q2=np.nanpercentile(vals,[100/3,200/3])
    grp=np.where(state<=q1,0,np.where(state<=q2,1,2))
    print(f"STRAT {name} tercile_cuts(unique_entry_days n={len(uniq)}) q1={fmt.format(q1)} q2={fmt.format(q2)}")
    means=[]
    for g,lab in enumerate(["low","mid","high"]):
        sel=grp==g; gg=gross[sel]; means.append(gg.mean()-0.005)
        print(f"  {lab} n={sel.sum()} share={sel.mean():.4f} gross_mean={gg.mean():+.6f} net_mean@0.25/0.5/1%={gg.mean()-0.0025:+.6f}/{gg.mean()-0.005:+.6f}/{gg.mean()-0.01:+.6f} net_med@0.5%={np.median(gg)-0.005:+.6f} win@0.5%={(gg>0.005).mean():.4f} p10={np.percentile(gg,10)-0.005:+.6f} p90={np.percentile(gg,90)-0.005:+.6f}")
    # per-seed paired diff high-low net mean
    diffs=[]
    for k in range(30):
        hi=gross[(seed==k)&(grp==2)]; lo=gross[(seed==k)&(grp==0)]
        if len(hi) and len(lo): diffs.append(hi.mean()-lo.mean())
    diffs=np.array(diffs); tstat=diffs.mean()/(diffs.std(ddof=1)/np.sqrt(len(diffs)))
    print(f"  high-low net_mean_diff pooled={means[2]-means[0]:+.6f} per_seed_paired mean={diffs.mean():+.6f} sd={diffs.std(ddof=1):.6f} t={tstat:.4f} nseeds={len(diffs)}")
# 3x3 cross (net mean @0.5%, n)
uniq=np.unique(sig)
qr=np.nanpercentile(proxy_ret20[uniq],[100/3,200/3]); qv=np.nanpercentile(proxy_vol20[uniq],[100/3,200/3])
gr=np.where(sret<=qr[0],0,np.where(sret<=qr[1],1,2)); gv=np.where(svol<=qv[0],0,np.where(svol<=qv[1],1,2))
print("CROSS ret_rows(low/mid/high) x vol_cols(low/mid/high): net_mean@0.5% (n)")
for i in range(3):
    cells=[]
    for j in range(3):
        sel=(gr==i)&(gv==j); cells.append(f"{gross[sel].mean()-0.005:+.4f}({sel.sum()})" if sel.any() else "NA(0)")
    print("  "+" ".join(cells))
print("formal_pass=0 (market-state stratification audit only, no timing switch; proxy not CSI300; no five-line/split-half on strata)")
