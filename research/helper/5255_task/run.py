#!/usr/bin/env python3
"""5255 62候选12月最小余量两笔贴线敏感审计(续5250): sz001223 mO=+0.0043与sh603900 mR=+0.0044的分位扰动敏感.
只审计不改冻结不立过滤 formal_pass=0 新增试验0. 口径逐字复用5250/5245冻结爆发日版:
主板/含退市/PIT逐日isST剔除/上市>=120日/价>=3/近60日无|单日|>25%,
候选=Pr(r20分位)>0.6 + Pa(amt20分位)<=0.2 + Po(off60分位)<=0.2 (分位在当日elig内,(rank0+0.5)/n,rank0为0起);
T信号/T+1收盘买/爆发日(候选>20)不进槽.
本项只审全14笔最小余量两笔: 2026-12-03 sz001223#2(Po贴线)与2026-12-08 sh603900#1(Pr贴线):
复算三腿分位/原始值, elig内名次与阈值边界名次距离, +-k名次扰动与分位点扰动的翻转临界,
原始值到边界名次邻居的距离, elig总数n的rank固定算术临界, 并列值检查.
不模拟槽位/NAV/持有收益,不设余量过滤,不改规则. 先对账5250 assert再新增敏感分析.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz.
"""
import os, math
from collections import Counter, defaultdict
import numpy as np
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} audit Dec two smallest-margin percentile-perturbation sensitivity")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
RAW={"Pr":r20,"Pa":amt20,"Po":off60}
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
Pr,Pa,Po=pct(r20),pct(amt20),pct(off60)
PCT={"Pr":Pr,"Pa":Pa,"Po":Po}
mask=elig&(Pr>0.6)&(Pa<=0.2)&(Po<=0.2)
cand_n=mask.sum(1); elig_n=elig.sum(1)

# ---- 对账5250 ----
dec=[t for t in range(T) if "2026-12-01"<=days[t]<="2026-12-08"]
dec_daily=[int(cand_n[t]) for t in dec]
dec_pairs=[(t,syms[i],i) for t in dec for i in np.where(mask[t])[0]]
print(f"REPLICA5250 dec_daily={dec_daily} total={len(dec_pairs)} distinct={len(set(s for _,s,_ in dec_pairs))}")
assert dec_daily==[5,2,3,0,1,3] and len(dec_pairs)==14 and len(set(s for _,s,_ in dec_pairs))==9
seen=set(); first_pairs=[]; excess_pairs=[]
for t,s,i in dec_pairs:
    (excess_pairs if s in seen else first_pairs).append((t,s,i)); seen.add(s)
assert len(first_pairs)==9 and len(excess_pairs)==5
for label,pl,exp in [("first9",first_pairs,(0.6734,0.1139,0.1245)),
                     ("excess5",excess_pairs,(0.6582,0.1633,0.0590)),
                     ("all14",dec_pairs,(0.6658,0.1313,0.1195))]:
    got=tuple(round(float(np.median([X[t,i] for t,_,i in pl])),4) for X in (Pr,Pa,Po))
    print(f"REPLICA5250 {label} Pr/Pa/Po_med={got} expect={exp}")
    assert got==exp
def margins(t,i): return Pr[t,i]-0.6, 0.2-Pa[t,i], 0.2-Po[t,i]
all_min=sorted(((min(margins(t,i)),days[t],s) for t,s,i in dec_pairs))
print("REPLICA5250 all14 smallest min_margins: "+" ; ".join(f"{dt} {s} {m:+.4f}" for m,dt,s in all_min[:3]))
assert (all_min[0][1],all_min[0][2],round(all_min[0][0],4))==("2026-12-03","sz001223",0.0043)
assert (all_min[1][1],all_min[1][2],round(all_min[1][0],4))==("2026-12-08","sh603900",0.0044)
assert (all_min[2][1],all_min[2][2],round(all_min[2][0],4))==("2026-12-02","sz001234",0.0137)

TARGETS=[("2026-12-03","sz001223","Po"),("2026-12-08","sh603900","Pr")]
# 5250逐笔分位对账(四舍五入4位)
EXPECT={("2026-12-03","sz001223"):(0.8537,0.1297,0.1957,2833,3),
        ("2026-12-08","sh603900"):(0.6044,0.1618,0.1001,2822,3)}
THR={"Pr":0.6,"Pa":0.2,"Po":0.2}
# 通过条件: Pr>0.6(高分位侧); Pa/Po<=0.2(低分位侧)

def leg_audit(t,i,leg):
    """返回该腿名次/边界/翻转临界. rank0由分位反解并与elig内argsort名次互验."""
    n=int(elig_n[t]); p=float(PCT[leg][t,i]); x=float(RAW[leg][t,i])
    rank0=int(round(p*n-0.5))
    assert abs((rank0+0.5)/n-p)<1e-12
    idx=np.where(elig[t])[0]
    order=np.argsort(RAW[leg][t,idx])          # 与5250 pct()同为默认argsort
    ranks=np.empty(len(idx),dtype=int); ranks[order]=np.arange(len(idx))
    pos=int(np.where(idx==i)[0][0]); assert int(ranks[pos])==rank0
    sorted_vals=RAW[leg][t,idx][order]; sorted_syms=[syms[j] for j in idx[order]]
    assert sorted_vals[rank0]==x
    if leg=="Pr":  # p>0.6: 最小通过rank0
        bound=int(math.floor(0.6*n-0.5))+1
        assert (bound+0.5)/n>0.6 and (bound-1+0.5)/n<=0.6
        dist=rank0-bound; direction=-1  # 名次下降(原始值变小)为恶化
        margin=p-0.6
    else:          # p<=0.2: 最大通过rank0
        bound=int(math.floor(0.2*n-0.5))
        assert (bound+0.5)/n<=0.2 and (bound+1+0.5)/n>0.2
        dist=bound-rank0; direction=+1  # 名次上升(原始值变大)为恶化
        margin=0.2-p
    assert dist>=0
    flip_k=dist+1  # 恶化方向移动flip_k个名次恰翻转, dist个仍通过
    # 扰动校验: dist步仍过, flip_k步不过
    def passes(r):
        pp=(r+0.5)/n
        return pp>0.6 if leg=="Pr" else pp<=0.2
    assert passes(rank0+direction*dist) and not passes(rank0+direction*flip_k)
    ties=int(np.sum(RAW[leg][t,idx]==x))
    return dict(leg=leg,x=x,p=p,n=n,rank0=rank0,rank1=rank0+1,bound0=bound,bound1=bound+1,
                dist=dist,direction=direction,margin=float(margin),flip_k=flip_k,
                step=1.0/n,flip_pct_shift=flip_k/n,margin_steps=float(margin)*n,
                bound_val=float(sorted_vals[bound]),
                first_fail_val=float(sorted_vals[bound+direction]),
                first_fail_sym=sorted_syms[bound+direction],
                bound_sym=sorted_syms[bound],ties=ties,
                sorted_vals=sorted_vals,sorted_syms=sorted_syms,passes=passes)

for date,sym,bind in TARGETS:
    t=days.index(date); i=syms.index(sym)
    assert mask[t,i]
    exp=EXPECT[(date,sym)]
    got=(round(float(Pr[t,i]),4),round(float(Pa[t,i]),4),round(float(Po[t,i]),4),int(elig_n[t]),int(cand_n[t]))
    print(f"\nTARGET {date} {sym} bind={bind} Pr/Pa/Po={got[:3]} elig_n={got[3]} cand_n={got[4]} expect5250={exp}")
    assert got==exp, (got,exp)
    m=margins(t,i)
    print(f"  margins mR={m[0]:+.4f} mA={m[1]:+.4f} mO={m[2]:+.4f} min={min(m):+.4f}({bind}) close={Cf[t,i]:.4f}")
    audits={leg:leg_audit(t,i,leg) for leg in ("Pr","Pa","Po")}
    for leg in ("Pr","Pa","Po"):
        a=audits[leg]
        print(f"  leg {leg}: raw={a['x']:.6f} P={a['p']:.6f} rank0={a['rank0']} rank1={a['rank1']}/{a['n']} "
              f"bound_rank0={a['bound0']} bound_rank1={a['bound1']} dist_ranks={a['dist']} "
              f"margin={a['margin']:+.6f} margin_steps={a['margin_steps']:.2f} step1/n={a['step']:.6f} "
              f"flip_k={a['flip_k']} flip_pct_shift={a['flip_pct_shift']:.6f} ties_exact={a['ties']}")
    a=audits[bind]
    # 贴线腿原始值到边界/首个失败名次的距离
    print(f"  BIND {bind} raw={a['x']:.6f} bound_val(rank0={a['bound0']},{a['bound_sym']})={a['bound_val']:.6f} "
          f"gap_to_bound={a['bound_val']-a['x']:+.6f} first_fail_val(rank0={a['bound0']+a['direction']},{a['first_fail_sym']})={a['first_fail_val']:.6f} "
          f"gap_to_first_fail={a['first_fail_val']-a['x']:+.6f}")
    if bind=="Po":
        print(f"    off60读法: 相对60日高回撤 {a['x']*100:.4f}%; 边界名次回撤 {a['bound_val']*100:.4f}%; "
              f"首个失败名次 {a['first_fail_val']*100:.4f}%; 原始距离到首个失败 {(a['first_fail_val']-a['x'])*100:+.4f}pp")
    else:
        print(f"    r20读法: 20日涨幅 {a['x']*100:.4f}%; 边界名次涨幅 {a['bound_val']*100:.4f}%; "
              f"首个失败名次 {a['first_fail_val']*100:.4f}%; 原始距离到首个失败 {(a['first_fail_val']-a['x'])*100:+.4f}pp")
    # 邻居名次原始值(恶化方向 +-k 处是谁/多远): k=1,5,dist,flip_k
    for k in sorted(set([1,5,a['dist'],a['flip_k']])):
        r=a['rank0']+a['direction']*k
        print(f"    neighbor adverse k={k}: rank0={r} sym={a['sorted_syms'][r]} raw={a['sorted_vals'][r]:.6f} "
              f"gap={a['sorted_vals'][r]-a['x']:+.6f} P={(r+0.5)/a['n']:.6f} pass={a['passes'](r)}")
    # +-k名次扰动表(恶化方向; 有利方向恒通过,只列恶化侧临界)
    print(f"  [rank perturbation adverse direction {'+k' if a['direction']>0 else '-k'}: k -> P' pass?]")
    for k in [0,1,2,3,5,8,10,11,12,13,14,15,20]:
        r=a['rank0']+a['direction']*k; pp=(r+0.5)/a['n']
        print(f"    k={k:2d} rank0={r} P'={pp:.6f} margin'={pp-0.6 if bind=='Pr' else 0.2-pp:+.6f} pass={a['passes'](r)}")
    # 分位点连续扰动: 恶化delta>margin翻转; 离散实现最小翻转delta=flip_k/n
    print(f"  [percentile-point perturbation] continuous flip iff adverse delta>{a['margin']:.6f}; "
          f"discrete rank steps: dist={a['dist']} steps={a['dist']/a['n']:.6f} still pass, "
          f"flip_k={a['flip_k']} steps={a['flip_k']/a['n']:.6f} flip; "
          f"margin as % of elig={a['margin']*100:.4f}% dist/n={a['dist']/a['n']*100:.4f}%")
    for delta in [0.001,0.002,0.003,0.004,0.0043,0.0044,0.005,0.01]:
        pp=a['p']+a['direction']*delta
        ok=pp>0.6 if bind=="Pr" else pp<=0.2
        print(f"    delta={delta:.4f} P'={pp:.6f} pass={ok}")
    # elig总数n扰动(rank0固定纯算术; 真实增删elig还会移动rank0, 此处仅隔离n效应)
    if bind=="Pr":
        # (rank0+0.5)/n'>0.6 <=> n'<(rank0+0.5)/0.6
        n_max=int(math.ceil((a['rank0']+0.5)/0.6))-1
        assert (a['rank0']+0.5)/n_max>0.6 and (a['rank0']+0.5)/(n_max+1)<=0.6
        print(f"  [elig_n perturbation rank-fixed] n={a['n']} max_n_still_pass={n_max} headroom_add={n_max-a['n']} "
              f"(加{n_max-a['n']+1}只且rank不变则翻转; 删elig使P升恒有利)")
    else:
        # (rank0+0.5)/n'<=0.2 <=> n'>=(rank0+0.5)/0.2
        n_min=int(math.ceil((a['rank0']+0.5)/0.2))
        assert (a['rank0']+0.5)/n_min<=0.2 and (a['rank0']+0.5)/(n_min-1)>0.2
        print(f"  [elig_n perturbation rank-fixed] n={a['n']} min_n_still_pass={n_min} headroom_remove={a['n']-n_min} "
              f"(删{a['n']-n_min+1}只且rank不变则翻转; 加elig使P降恒有利)")
    # 其余两腿离翻转多远(确认单腿贴线)
    others=[audits[l] for l in ("Pr","Pa","Po") if l!=bind]
    print("  other legs flip_k: "+" ; ".join(f"{o['leg']} dist={o['dist']} flip_k={o['flip_k']} margin={o['margin']:+.4f}" for o in others))

print("\nNOTE audit only; rank perturbation is ceteris-paribus arithmetic on frozen percentile definition, NOT a simulated data revision/filter; raw gaps are that-day elig neighbor distances; name not in panel = 未核实; 12-08 T+1 needs 12-09 = 未核实")
print("formal_pass=0 新增试验=0 (只审计;不改冻结/不立过滤/未做五线判定,不报过线) 62纸面HOLD 0/30")
