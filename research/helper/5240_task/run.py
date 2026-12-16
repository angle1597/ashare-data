#!/usr/bin/env python3
"""5240 62候选12月sz001234重复入选审计(续5235): 单票4/14逐日三腿轨迹与去重后候选率.
只审计不改冻结不立过滤 formal_pass=0. 口径逐字复用5235/5230冻结爆发日版:
主板/含退市/PIT逐日isST剔除/上市>=120日/价>=3/近60日无|单日|>25%,
候选=Pr(r20分位)>0.6 + Pa(amt20分位)<=0.2 + Po(off60分位)<=0.2 (分位在当日elig内,(rank+0.5)/n);
T信号/T+1收盘买/爆发日(候选>20)不进槽. 本项只审sz001234在2026-11..12-08逐日三腿轨迹
(入选/未入选哪腿断)、12月14笔与11月6笔去重(按日/按票/首现)候选数与率,
不模拟槽位/NAV/持有收益,不改规则. 对账5235: 12月逐日[5,2,3,0,1,3]合计14/不同9只,11月合计6/不同5只.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz.
"""
import os
from collections import Counter
import numpy as np
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} audit sz001234 trajectory 2026-11..2026-12-08, dedup Dec14 vs Nov6")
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
nov=[t for t in range(T) if days[t][:7]=="2026-11"]
dec_daily=[int(cand_n[t]) for t in dec]; nov_daily=[int(cand_n[t]) for t in nov]
dec_pairs=[(days[t],syms[i]) for t in dec for i in np.where(mask[t])[0]]
nov_pairs=[(days[t],syms[i]) for t in nov for i in np.where(mask[t])[0]]
print(f"REPLICA dec_daily={dec_daily} total={sum(dec_daily)} distinct={len(set(s for _,s in dec_pairs))}")
print(f"REPLICA nov_total={sum(nov_daily)} distinct={len(set(s for _,s in nov_pairs))} nonzero={[(days[t],int(cand_n[t])) for t in nov if cand_n[t]>0]}")
assert dec_daily==[5,2,3,0,1,3] and sum(dec_daily)==14 and len(set(s for _,s in dec_pairs))==9
assert sum(nov_daily)==6 and len(set(s for _,s in nov_pairs))==5
assert all(cand_n[t]<=20 for t in dec+nov)

# ---- sz001234 逐日轨迹 2026-11-01..12-08 ----
i=syms.index("sz001234")
win=[t for t in range(T) if "2026-11-01"<=days[t]<="2026-12-08"]
print(f"[sz001234 daily trajectory {days[win[0]]}..{days[win[-1]]} n_days={len(win)}: date elig Pr(>0.6) Pa(<=0.2) Po(<=0.2) legs(R/A/O) cand | r20 amt20 off60 close ret_day cand_n_day elig_n_day]")
sel_dates=[]
for t in win:
    legs=f"{int(legR[t,i])}/{int(legA[t,i])}/{int(legO[t,i])}"
    if mask[t,i]: sel_dates.append(days[t])
    def f(x): return f"{x:.4f}" if np.isfinite(x) else "nan"
    print(f"  {days[t]} elig={int(elig[t,i])} isST={int(ISST[t,i])} traded={int(traded[t,i])} "
          f"Pr={f(Pr[t,i])} Pa={f(Pa[t,i])} Po={f(Po[t,i])} "
          f"marginR={Pr[t,i]-0.6:+.4f} marginA={0.2-Pa[t,i]:+.4f} marginO={0.2-Po[t,i]:+.4f} "
          f"legs={legs} cand={int(mask[t,i])} | r20={r20[t,i]:+.4f} amt20={amt20[t,i]:.0f} off60={off60[t,i]:+.4f} "
          f"close={Cf[t,i]:.3f} ret={R[t,i]:+.4f} cand_n={int(cand_n[t])} elig_n={int(elig_n[t])}")
print(f"sz001234 selected_dates={sel_dates} n={len(sel_dates)}")
assert sel_dates==["2026-12-02","2026-12-03","2026-12-07","2026-12-08"], sel_dates
# 轨迹汇总: 各腿通过天数(11月/12月分开), 未入选断腿
for label,idxs in [("NOV",nov),("DEC01-08",dec),("NOV+DEC",win)]:
    print(f"  sz001234 {label}: days={len(idxs)} elig_days={sum(elig[t,i] for t in idxs)} "
          f"legR_pass={sum(legR[t,i] for t in idxs)} legA_pass={sum(legA[t,i] for t in idxs)} legO_pass={sum(legO[t,i] for t in idxs)} "
          f"cand_days={sum(mask[t,i] for t in idxs)}")
    for nm,P in [("Pr",Pr),("Pa",Pa),("Po",Po)]:
        a=np.array([P[t,i] for t in idxs],dtype=float)
        print(f"    {nm}: min={np.nanmin(a):.4f} med={np.nanmedian(a):.4f} max={np.nanmax(a):.4f} first={a[0]:.4f} last={a[-1]:.4f}")
# 12月未入选两日断腿明细已在轨迹行; 单列
for t in dec:
    if not mask[t,i]:
        fail=[nm for nm,lg in [("R(Pr>0.6)",legR),("A(Pa<=0.2)",legA),("O(Po<=0.2)",legO)] if not lg[t,i]]
        print(f"  sz001234 DEC not_selected {days[t]} fail_legs={fail} Pr={Pr[t,i]:.4f} Pa={Pa[t,i]:.4f} Po={Po[t,i]:.4f} elig={int(elig[t,i])}")
# 入选4日三腿范围
sel_t=[t for t in win if mask[t,i]]
for nm,P in [("Pr",Pr),("Pa",Pa),("Po",Po)]:
    a=np.array([P[t,i] for t in sel_t])
    print(f"  sz001234 selected4 {nm}: med={np.median(a):.4f} range={a.min():.4f}-{a.max():.4f}")
print(f"  sz001234 selected4 r20={[round(float(r20[t,i]),4) for t in sel_t]} off60={[round(float(off60[t,i]),4) for t in sel_t]} close={[round(float(Cf[t,i]),3) for t in sel_t]}")

# ---- 去重候选数/率 ----
def dedup(label,idxs,pairs):
    total=len(pairs); distinct=len(set(s for _,s in pairs))
    by_day=len(set(pairs))  # (日,票)对: 同日同票至多1笔
    c=Counter(s for _,s in pairs)
    repeats={s:k for s,k in sorted(c.items(),key=lambda kv:-kv[1]) if k>1}
    excess=total-distinct
    elig_days=int(sum(elig_n[t] for t in idxs))
    # 首现去重: 每票只留窗口内首个信号日
    seen=set(); first=[]
    for dt,s in pairs:
        if s not in seen: seen.add(s); first.append((dt,s))
    print(f"[{label} dedup] days={len(idxs)} total笔={total} distinct票={distinct} by_day_pairs(日,票)={by_day} "
          f"first_only={len(first)} excess_repeat笔={excess}")
    print(f"  distinct_rate={distinct}/{total}={distinct/total:.4f} repeat_share={excess}/{total}={excess/total:.4f} "
          f"笔/日={total/len(idxs):.4f} distinct/日={distinct/len(idxs):.4f}")
    print(f"  elig_stock_days={elig_days} cand_rate_per_elig_stock_day={total}/{elig_days}={total/elig_days:.6f} "
          f"distinct_per_elig_stock_day={distinct}/{elig_days}={distinct/elig_days:.6f} "
          f"elig_n_per_day_med={int(np.median([elig_n[t] for t in idxs]))}")
    print(f"  repeat_counts={sorted(c.items(),key=lambda kv:-kv[1])} repeats_only={repeats}")
    print(f"  first_appearance={first}")
    return dict(total=total,distinct=distinct,excess=excess,elig_days=elig_days,c=c)
D=dedup("DEC 2026-12-01..12-08",dec,dec_pairs)
Nv=dedup("NOV 2026-11",nov,nov_pairs)
# sz001234 占比与剔除其超额重复后的假设计数(只计数,不改规则/不模拟)
k=D['c']['sz001234']
print(f"sz001234 share_dec={k}/{D['total']}={k/D['total']:.4f} excess_over_first={k-1} "
      f"dec_total_if_sz001234_first_only={D['total']-(k-1)} dec_total_excl_sz001234={D['total']-k} distinct_excl={D['distinct']-1}")
k2=Nv['c']['sz000850']
print(f"nov_top_repeat sz000850 share={k2}/{Nv['total']}={k2/Nv['total']:.4f} excess_over_first={k2-1} "
      f"nov_total_if_first_only={Nv['total']-(k2-1)}")
# 跨窗合并去重(11月+12月)
both=nov_pairs+dec_pairs
print(f"[NOV+DEC dedup] total={len(both)} distinct={len(set(s for _,s in both))} "
      f"distinct_rate={len(set(s for _,s in both))/len(both):.4f} overlap={sorted(set(s for _,s in nov_pairs)&set(s for _,s in dec_pairs))}")
print("NOTE audit only; dedup counts are descriptive, no dedup filter/slot/NAV/holding return; 12-08 T+1 needs 12-09 = 未核实; name not in panel = 未核实; amt20 unit = 未核实")
print("formal_pass=0 (只审计;不改冻结/不立过滤/未做五线判定,不报过线)")
