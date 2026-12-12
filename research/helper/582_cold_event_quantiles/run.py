"""582 冷门事件收益分布分位全表: 门开事件净收益(毛-0.5%)分位 x 三时代, 与553右尾对照, 只描述.
复用551/577/579事件构造零新参: 9y面板, elig/mask(r20分位>0.6, off60分位<=0.2,
amt20分位<=0.2), 门 above[s]=主板等权水平>MA20, s=t-1, t收盘买(跳封涨停/停牌),
持10日收盘卖(封跌停/停牌顺延上限60日/面板末). 只取门开事件.
分位: numpy percentile 线性插值, 1/5/10/25/50/75/90/95/99.
右尾分解(553同口径): 最好5%(按净收益排序取 ceil? 见下)净和占总净和比, 余95%均值;
本脚本取 k=round(0.05*n) 个最好事件(553取整法未核实, 对照只看量级).
另报最好1%/10%占比、去最好5%后均值、最差5%均值、偏度. 三时代=2018-20/2021-23/2024-26
(577实际口径, 含2018起), 另加2018-26全期与2021-26. 纸面不下单, 不立过滤不选参."""
import os, hashlib, time
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2)
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
exit_idx=np.full((T,N),T-1,dtype=int); ok_exit=traded&~dnS
for t in range(T-11,-1,-1):
    e=t+10; ex=np.full(N,e); bad_e=~ok_exit[e]
    for k in range(e+1,min(e+61,T)):
        fix=bad_e&ok_exit[k]; ex=np.where(fix,k,ex); bad_e=bad_e&~ok_exit[k]
        if not bad_e.any(): break
    exit_idx[t]=ex
cand_cold=np.zeros_like(mask)
cand_cold[1:]=mask[:-1]&traded[1:]&~luS[1:]
ev_cold=[np.array([]) for _ in range(T)]
for t in range(1,T-1):
    idx=np.where(cand_cold[t])[0]
    if len(idx): ev_cold[t]=P[exit_idx[t,idx],idx]/P[t,idx]-1.0
gate_open_entry=np.zeros(T,bool); gate_open_entry[1:]=above[:-1]

def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
ERAS=(("2018-26","2018-01-02","2026-12-31"),("2018-20","2018-01-02","2020-12-31"),
      ("2021-23","2021-01-01","2023-12-31"),("2024-26","2024-01-01","2026-12-31"),
      ("2021-26","2021-01-01","2026-12-31"))
QS=(1,5,10,25,50,75,90,95,99)
print("\n=== 门开事件净收益(毛-0.5%)分位全表 ===")
for lab,a,b in ERAS:
    s0,e0=seg_bounds(a,b)
    sel=[t for t in range(s0,e0+1) if gate_open_entry[t] and len(ev_cold[t])]
    net=np.concatenate([ev_cold[t] for t in sel])-0.005
    gross=net+0.005
    q=np.percentile(net,QS)
    print(f"QUANT {lab} {days[s0]}..{days[e0]} n={len(net)} entry_days={len(sel)} "
          f"gross_mean={gross.mean()*100:+.3f}% net_mean={net.mean()*100:+.3f}% net_med={np.median(net)*100:+.3f}% "
          f"net_win={(net>0).mean()*100:.1f}% std={net.std(ddof=1)*100:.2f}% skew={stats.skew(net):+.3f} "
          f"min={net.min()*100:+.2f}% max={net.max()*100:+.2f}%")
    print(f"QUANT {lab} pct " + " ".join(f"p{qq}={v*100:+.3f}%" for qq,v in zip(QS,q)))
    srt=np.sort(net)  # 升序
    tot=net.sum()
    parts=[]
    for frac in (0.01,0.05,0.10):
        k=max(1,int(round(frac*len(net))))
        top=srt[-k:]; rest=srt[:-k]
        share=top.sum()/tot if tot!=0 else np.nan
        parts.append(f"top{int(frac*100)}% k={k} top_mean={top.mean()*100:+.3f}% "
                     f"top_sum_share_of_net_sum={share:.4f} rest_mean={rest.mean()*100:+.3f}% "
                     f"top_min={top.min()*100:+.3f}%")
    k5=max(1,int(round(0.05*len(net))))
    bot=srt[:k5]
    print(f"TAIL {lab} net_sum={tot:.4f} | "+" | ".join(parts)+
          f" | bot5% k={k5} bot_mean={bot.mean()*100:+.3f}% bot_max={bot.max()*100:+.3f}% "
          f"bot_sum_share_of_net_sum={bot.sum()/tot if tot!=0 else np.nan:.4f}")
    # 阈值命中率(描述)
    print(f"HIT {lab} net>+10%={(net>0.10).mean()*100:.2f}% net>+20%={(net>0.20).mean()*100:.2f}% "
          f"net>+50%={(net>0.50).mean()*100:.3f}% net<-10%={(net<-0.10).mean()*100:.2f}% "
          f"net<-20%={(net<-0.20).mean()*100:.2f}%")
print("\nREF553 (task-given, not recomputed here) best5% share_of_net_sum=4.6406 rest95_mean=-1.1659% n=5760 hold10d")
print("TRIALS 1 frozen rule; descriptive quantiles 9 points x 5 windows (full+3 eras+2021-26) + tail shares 1/5/10%; 0 new parameter sets, 0 filters derived")
print("NOTE event n=stock-days overlapping (10d holds, consecutive entries), quantiles are pooled-event not portfolio; net=gross-0.5% flat; top-share denominator=total net sum, unstable/meaningless when net sum near 0 or negative (see era net_sum); 553 universe/rule differs and its top5% rounding unverified, comparison is magnitude only; 2018 warmup-truncated; 2026 partial to panel end; survivorship/delisted coverage unverified; slippage beyond 0.5% unverified. Paper only, no candidate.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
