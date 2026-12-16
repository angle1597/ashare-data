#!/usr/bin/env python3
"""5250 62候选12月超额5笔贴线余量审计(续5245): 超额笔逐笔三腿余量与首现9笔贴线对照.
只审计不改冻结不立过滤 formal_pass=0 新增试验0. 口径逐字复用5245/5240冻结爆发日版:
主板/含退市/PIT逐日isST剔除/上市>=120日/价>=3/近60日无|单日|>25%,
候选=Pr(r20分位)>0.6 + Pa(amt20分位)<=0.2 + Po(off60分位)<=0.2 (分位在当日elig内,(rank+0.5)/n);
T信号/T+1收盘买/爆发日(候选>20)不进槽.
余量定义(分位点): mR=Pr-0.6, mA=0.2-Pa, mO=0.2-Po; min_margin=min(mR,mA,mO), 贴线腿=argmin.
本项只审2026-12-01..12-08候选14笔: 超额5笔(非首现)逐笔三腿余量 vs 首现9笔对照,
哪条腿最贴线、余量分布/最小余量笔; 不模拟槽位/NAV/持有收益,不设余量/去重过滤,不改规则.
先复现5245关键数(对账assert)再新增贴线分析.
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
print(f"panel T={T} N={N} {days[0]}..{days[-1]} audit Dec excess-5 margin vs first-9 2026-12-01..12-08")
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
dec_pairs=[(t,syms[i],i) for t in dec for i in np.where(mask[t])[0]]
print(f"REPLICA dec_daily={dec_daily} total={len(dec_pairs)} distinct={len(set(s for _,s,_ in dec_pairs))}")
assert dec_daily==[5,2,3,0,1,3] and len(dec_pairs)==14
assert len(set(s for _,s,_ in dec_pairs))==9
assert all(cand_n[t]<=20 for t in dec)

# ---- 复现5245关键数 ----
by_sym=defaultdict(list)
for t,s,i in dec_pairs: by_sym[s].append((t,i))
counts=Counter(s for _,s,_ in dec_pairs)
assert counts==Counter({'sz001234':4,'sz001223':2,'sz002999':2,'sh600234':1,'sz002742':1,
                        'sz002868':1,'sz002871':1,'sz002942':1,'sh603900':1}), counts
assert Counter(counts.values())==Counter({4:1,2:2,1:6})
seen=set(); first_pairs=[]; excess_pairs=[]
for t,s,i in dec_pairs:
    (excess_pairs if s in seen else first_pairs).append((t,s,i)); seen.add(s)
assert len(first_pairs)==9 and len(excess_pairs)==5
assert Counter(s for _,s,_ in excess_pairs)==Counter({'sz001234':3,'sz001223':1,'sz002999':1})
for label,pl,exp in [("first9",first_pairs,(0.6734,0.1139,0.1245)),
                     ("excess5",excess_pairs,(0.6582,0.1633,0.0590)),
                     ("all14",dec_pairs,(0.6658,0.1313,0.1195))]:
    got=tuple(round(float(np.median([X[t,i] for t,_,i in pl])),4) for X in (Pr,Pa,Po))
    print(f"REPLICA5245 {label} Pr/Pa/Po_med={got} expect={exp}")
    assert got==exp, (label,got,exp)
# 5245贴线笔复现: sh603900 Pr余量最小 / sz001223第二次Po余量最小(全14笔口径)
all_mR={ (days[t],s):Pr[t,i]-0.6 for t,s,i in dec_pairs}
all_mO={ (days[t],s):0.2-Po[t,i] for t,s,i in dec_pairs}
assert min(all_mR,key=all_mR.get)==("2026-12-08","sh603900") and round(min(all_mR.values()),4)==0.0044
assert min(all_mO,key=all_mO.get)==("2026-12-03","sz001223") and round(min(all_mO.values()),4)==0.0043
print("REPLICA5245 all14 min mR=sh603900 2026-12-08 +0.0044; min mO=sz001223 2026-12-03 +0.0043 OK")

# ---- 5250新增: 三腿余量 ----
def margins(t,i):
    return Pr[t,i]-0.6, 0.2-Pa[t,i], 0.2-Po[t,i]
LEGS=("Pr","Pa","Po")
def row(t,s,i):
    m=margins(t,i); k=int(np.argmin(m))
    nth=[days[tt] for tt,_ in by_sym[s]].index(days[t])+1
    return dict(date=days[t],sym=s,nth=nth,Pr=float(Pr[t,i]),Pa=float(Pa[t,i]),Po=float(Po[t,i]),
                mR=float(m[0]),mA=float(m[1]),mO=float(m[2]),min_m=float(m[k]),bind=LEGS[k],
                elig_n=int(elig_n[t]),cand_n=int(cand_n[t]))
exc=[row(*p) for p in excess_pairs]
fst=[row(*p) for p in first_pairs]
allr=[row(*p) for p in dec_pairs]
# 余量恒正(候选定义)且与分位恒等
for r in allr:
    assert r["mR"]>0 and r["mA"]>=0 and r["mO"]>=0
    assert abs(r["min_m"]-min(r["mR"],r["mA"],r["mO"]))<1e-12

print("[excess5 margins: date sym nth | Pr Pa Po | mR=Pr-0.6 mA=0.2-Pa mO=0.2-Po | min_margin bind_leg elig_n]")
for r in exc:
    print(f"  {r['date']} {r['sym']} #{r['nth']} Pr={r['Pr']:.4f} Pa={r['Pa']:.4f} Po={r['Po']:.4f} "
          f"mR={r['mR']:+.4f} mA={r['mA']:+.4f} mO={r['mO']:+.4f} min={r['min_m']:+.4f} bind={r['bind']} elig_n={r['elig_n']} cand_n={r['cand_n']}")
print("[first9 margins]")
for r in fst:
    print(f"  {r['date']} {r['sym']} #1 Pr={r['Pr']:.4f} Pa={r['Pa']:.4f} Po={r['Po']:.4f} "
          f"mR={r['mR']:+.4f} mA={r['mA']:+.4f} mO={r['mO']:+.4f} min={r['min_m']:+.4f} bind={r['bind']} elig_n={r['elig_n']} cand_n={r['cand_n']}")

def dist(rows,key):
    a=np.array([r[key] for r in rows],dtype=float)
    return float(np.median(a)),float(a.min()),float(a.max()),float(a.mean())
print("[margin distribution med[min-max] mean: excess5 vs first9 vs all14]")
for key in ("mR","mA","mO","min_m"):
    for label,rows in [("excess5",exc),("first9",fst),("all14",allr)]:
        med,lo,hi,mean=dist(rows,key)
        print(f"  {key} {label}: med={med:+.4f} [{lo:+.4f},{hi:+.4f}] mean={mean:+.4f} n={len(rows)}")
# 贴线腿计数
for label,rows in [("excess5",exc),("first9",fst),("all14",allr)]:
    c=Counter(r["bind"] for r in rows)
    print(f"  bind_leg {label}: Pr={c.get('Pr',0)} Pa={c.get('Pa',0)} Po={c.get('Po',0)} /{len(rows)}")
# 描述性贴线带计数(只描述,不立过滤): min_margin <=0.01/0.03/0.05
for thr in (0.01,0.03,0.05):
    print(f"  min_margin<={thr:.2f}: excess5={sum(r['min_m']<=thr for r in exc)}/5 "
          f"first9={sum(r['min_m']<=thr for r in fst)}/9 all14={sum(r['min_m']<=thr for r in allr)}/14")
# 最小余量笔排序(全14 / 超额内 / 首现内)
for label,rows in [("all14",allr),("excess5",exc),("first9",fst)]:
    srt=sorted(rows,key=lambda r:r["min_m"])
    print(f"  smallest_min_margin {label}: "+" ; ".join(
        f"{r['date']} {r['sym']}#{r['nth']} min={r['min_m']:+.4f}({r['bind']})" for r in srt[:3]))
    print(f"  largest_min_margin {label}: "+" ; ".join(
        f"{r['date']} {r['sym']}#{r['nth']} min={r['min_m']:+.4f}({r['bind']})" for r in srt[-3:][::-1]))
# 每条腿各自最小余量笔(超额/首现分别)
for key,leg in [("mR","Pr"),("mA","Pa"),("mO","Po")]:
    for label,rows in [("excess5",exc),("first9",fst)]:
        r=min(rows,key=lambda r:r[key])
        print(f"  leg_min {leg} {label}: {r['date']} {r['sym']}#{r['nth']} {key}={r[key]:+.4f}")
# sz001234超额3笔单独(构成效应,沿5245)
sub=[r for r in exc if r["sym"]=="sz001234"]; oth=[r for r in exc if r["sym"]!="sz001234"]
for label,rows in [("excess_sz001234x3",sub),("excess_otherx2",oth)]:
    print(f"  {label}: "+" ; ".join(f"{r['date']} mR={r['mR']:+.4f} mA={r['mA']:+.4f} mO={r['mO']:+.4f} min={r['min_m']:+.4f}({r['bind']})" for r in rows))
    for key in ("mR","mA","mO","min_m"):
        med,lo,hi,mean=dist(rows,key)
        print(f"    {key} med={med:+.4f} [{lo:+.4f},{hi:+.4f}]")
# 同票首现->超额余量变化(3只重复票)
print("[same-sym first->excess min_margin change]")
for s in ("sz001234","sz001223","sz002999"):
    rs=[r for r in allr if r["sym"]==s]
    rs=sorted(rs,key=lambda r:r["date"])
    print(f"  {s}: "+" -> ".join(f"{r['date']}#{r['nth']} min={r['min_m']:+.4f}({r['bind']})" for r in rs))
print("NOTE audit only; margins are percentile-point distances to frozen thresholds, descriptive bands are NOT a filter; no margin/dedup filter, no slot/NAV/holding return; name not in panel = 未核实; 12-08 T+1 needs 12-09 = 未核实")
print("formal_pass=0 新增试验=0 (只审计;不改冻结/不立过滤/未做五线判定,不报过线) 62纸面HOLD 0/30")
