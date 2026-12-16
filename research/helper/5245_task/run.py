#!/usr/bin/env python3
"""5245 62候选12月去重9只构成审计(续5240): 去重后逐只入选次数/三腿中位与重复超额5笔构成.
只审计不改冻结不立过滤 formal_pass=0. 口径逐字复用5240/5235冻结爆发日版:
主板/含退市/PIT逐日isST剔除/上市>=120日/价>=3/近60日无|单日|>25%,
候选=Pr(r20分位)>0.6 + Pa(amt20分位)<=0.2 + Po(off60分位)<=0.2 (分位在当日elig内,(rank+0.5)/n);
T信号/T+1收盘买/爆发日(候选>20)不进槽. 本项只审2026-12-01..12-08候选14笔去重9只的逐只构成:
入选次数/日期、三腿(Pr/Pa/Po)在其入选日的中位与范围、重复超额5笔(非首现)的逐笔构成,
不模拟槽位/NAV/持有收益,不设去重/次数过滤,不改规则.
对账5240: 12月逐日[5,2,3,0,1,3]合计14/去重9只/超额5笔(sz001234超额3+sz001223、sz002999各1).
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz.
"""
import os
from collections import Counter, defaultdict
import numpy as np
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} audit Dec dedup-9 composition 2026-12-01..12-08")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999)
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
Pr,Pa,Po=pct(r20),pct(amt20),pct(off60)
legR=elig&(Pr>0.6); legA=elig&(Pa<=0.2); legO=elig&(Po<=0.2)
mask=legR&legA&legO
cand_n=mask.sum(1); elig_n=elig.sum(1)

dec=[t for t in range(T) if "2026-12-01"<=days[t]<="2026-12-08"]
dec_daily=[int(cand_n[t]) for t in dec]
dec_pairs=[(t,syms[i],i) for t in dec for i in np.where(mask[t])[0]]  # 按日序,日内按syms序
print(f"REPLICA dec_daily={dec_daily} total={len(dec_pairs)} distinct={len(set(s for _,s,_ in dec_pairs))}")
assert dec_daily==[5,2,3,0,1,3] and len(dec_pairs)==14
assert len(set(s for _,s,_ in dec_pairs))==9
assert all(cand_n[t]<=20 for t in dec)

# ---- 去重9只逐只构成 ----
by_sym=defaultdict(list)
for t,s,i in dec_pairs: by_sym[s].append((t,i))
counts=Counter(s for _,s,_ in dec_pairs)
excess_total=len(dec_pairs)-len(by_sym)
print(f"counts={sorted(counts.items(),key=lambda kv:(-kv[1],kv[0]))} excess_total={excess_total}")
assert excess_total==5
assert counts==Counter({'sz001234':4,'sz001223':2,'sz002999':2,'sh600234':1,'sz002742':1,
                        'sz002868':1,'sz002871':1,'sz002942':1,'sh603900':1}), counts
assert sum(counts.values())==14 and len(counts)==9
# 次数分布: 4次1只/2次2只/1次6只
dist=Counter(counts.values())
print(f"count_dist(次数->只数)={sorted(dist.items())} repeat_syms(>=2)={sum(1 for k in counts.values() if k>=2)} singleton_syms={sum(1 for k in counts.values() if k==1)}")
assert dist==Counter({4:1,2:2,1:6})

def med_rng(a):
    a=np.array(a,dtype=float); return float(np.median(a)),float(a.min()),float(a.max())

print("[per-sym: sym n share excess dates | Pr_med[range] Pa_med[range] Po_med[range] | r20_med off60_med close_med amt20_med]")
rows={}
for s in sorted(by_sym,key=lambda s:(-len(by_sym[s]),by_sym[s][0][0],s)):
    lst=by_sym[s]; n=len(lst)
    pr=[Pr[t,i] for t,i in lst]; pa=[Pa[t,i] for t,i in lst]; po=[Po[t,i] for t,i in lst]
    prm,prlo,prhi=med_rng(pr); pam,palo,pahi=med_rng(pa); pom,polo,pohi=med_rng(po)
    r20m=float(np.median([r20[t,i] for t,i in lst])); offm=float(np.median([off60[t,i] for t,i in lst]))
    clm=float(np.median([Cf[t,i] for t,i in lst])); amm=float(np.median([amt20[t,i] for t,i in lst]))
    dates=[days[t] for t,_ in lst]
    rows[s]=dict(n=n,dates=dates,prm=prm,pam=pam,pom=pom,excess=n-1)
    print(f"  {s} n={n} share={n}/14={n/14:.4f} excess={n-1} dates={dates} "
          f"| Pr_med={prm:.4f}[{prlo:.4f}-{prhi:.4f}] Pa_med={pam:.4f}[{palo:.4f}-{pahi:.4f}] Po_med={pom:.4f}[{polo:.4f}-{pohi:.4f}] "
          f"| r20_med={r20m:+.4f} off60_med={offm:+.4f} close_med={clm:.3f} amt20_med={amm:.0f}")
    # 逐笔明细
    for k,(t,i) in enumerate(lst):
        print(f"      #{k+1} {days[t]} {'首现' if k==0 else '超额'} Pr={Pr[t,i]:.4f} Pa={Pa[t,i]:.4f} Po={Po[t,i]:.4f} "
              f"marginR={Pr[t,i]-0.6:+.4f} marginA={0.2-Pa[t,i]:+.4f} marginO={0.2-Po[t,i]:+.4f} "
              f"r20={r20[t,i]:+.4f} off60={off60[t,i]:+.4f} close={Cf[t,i]:.3f} ret={R[t,i]:+.4f} cand_n_day={int(cand_n[t])}")

# ---- 重复超额5笔构成(非首现逐笔) ----
seen=set(); first_pairs=[]; excess_pairs=[]
for t,s,i in dec_pairs:
    (excess_pairs if s in seen else first_pairs).append((t,s,i)); seen.add(s)
print(f"[excess] first={len(first_pairs)} excess={len(excess_pairs)} excess_share={len(excess_pairs)}/14={len(excess_pairs)/14:.4f}")
assert len(first_pairs)==9 and len(excess_pairs)==5
exc_by=Counter(s for _,s,_ in excess_pairs)
print(f"excess_by_sym={sorted(exc_by.items(),key=lambda kv:-kv[1])}")
assert exc_by==Counter({'sz001234':3,'sz001223':1,'sz002999':1})
for t,s,i in excess_pairs:
    k=[days[tt] for tt,_ in by_sym[s]].index(days[t])+1
    print(f"  excess {days[t]} {s} 第{k}次 Pr={Pr[t,i]:.4f} Pa={Pa[t,i]:.4f} Po={Po[t,i]:.4f} "
          f"r20={r20[t,i]:+.4f} off60={off60[t,i]:+.4f} close={Cf[t,i]:.3f} cand_n_day={int(cand_n[t])}")
# 超额笔 vs 首现笔三腿中位(描述,不立过滤)
for label,pl in [("first9",first_pairs),("excess5",excess_pairs),("all14",dec_pairs)]:
    print(f"  {label}: Pr_med={np.median([Pr[t,i] for t,_,i in pl]):.4f} Pa_med={np.median([Pa[t,i] for t,_,i in pl]):.4f} "
          f"Po_med={np.median([Po[t,i] for t,_,i in pl]):.4f} r20_med={np.median([r20[t,i] for t,_,i in pl]):+.4f} "
          f"off60_med={np.median([off60[t,i] for t,_,i in pl]):+.4f}")
# 逐只三腿中位的跨票中位(9只等权,单次票中位=当日值)
for nm,key in [("Pr","prm"),("Pa","pam"),("Po","pom")]:
    a=np.array([rows[s][key] for s in rows])
    print(f"  cross_sym_med_of_med {nm}: med={np.median(a):.4f} range={a.min():.4f}-{a.max():.4f} "
          f"repeat3_med={np.median([rows[s][key] for s in rows if rows[s]['n']>=2]):.4f} "
          f"singleton6_med={np.median([rows[s][key] for s in rows if rows[s]['n']==1]):.4f}")
# 首现日期分布与连选间隔
print(f"first_dates={[(days[t],s) for t,s,_ in first_pairs]}")
for s in sorted(by_sym,key=lambda s:-len(by_sym[s])):
    if len(by_sym[s])>=2:
        ts=[t for t,_ in by_sym[s]]
        print(f"  repeat {s} dates={[days[t] for t in ts]} gaps_trading_days={[ts[j+1]-ts[j] for j in range(len(ts)-1)]} span={ts[-1]-ts[0]}")
print("NOTE audit only; per-sym medians/excess are descriptive, no dedup/count filter, no slot/NAV/holding return; name not in panel = 未核实; amt20 unit = 未核实; 12-08 T+1 needs 12-09 = 未核实")
print("formal_pass=0 (只审计;不改冻结/不立过滤/未做五线判定,不报过线)")
