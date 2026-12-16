#!/usr/bin/env python3
"""5235 62候选12月14笔逐笔构成审计(续5230): 逐笔三腿分位/入场可行性与11月候选对照.
只审计不改冻结不立过滤 formal_pass=0. 复用5230/5225冻结爆发日版口径逐字:
主板/含退市/PIT逐日isST剔除/上市>=120日/价>=3/近60日无|单日|>25%,
候选=20日涨幅分位>0.6+20日均成交额分位<=0.2+相对60日高回撤分位<=0.2;
T信号/T+1收盘买(复核: 有成交/非封涨停luS/仍elig)/信号日候选>20爆发日不进槽.
本项只逐笔列2026-12-01..12-08的14笔与2026-11的6笔三腿分位+原始量+T+1可买性,
不跑入场/NAV/收益(12-08信号T+1需12-09,isST/amount缺口,未核实),不改任何规则.
对账5230: 12月候选合计14/逐日[5,2,3,0,1,3]/不同9只名单, 11月合计6/不同5只.
依赖本地缓存 ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz.
"""
import os
import numpy as np
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} audit Dec2026-12-01..12-08 vs Nov2026")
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
Pr,Pa,Po=pct(r20),pct(amt20),pct(off60)
legR=elig&(Pr>0.6); legA=elig&(Pa<=0.2); legO=elig&(Po<=0.2)
mask=legR&legA&legO
cand_n=mask.sum(1); elig_n=elig.sum(1)

dec=[t for t in range(T) if "2026-12-01"<=days[t]<="2026-12-08"]
nov=[t for t in range(T) if days[t][:7]=="2026-11"]
# ---- 对账5230 ----
dec_daily=[int(cand_n[t]) for t in dec]; nov_daily=[int(cand_n[t]) for t in nov]
dec_syms=sorted(set(syms[i] for t in dec for i in np.where(mask[t])[0]))
nov_syms=sorted(set(syms[i] for t in nov for i in np.where(mask[t])[0]))
print(f"REPLICA dec_daily={dec_daily} total={sum(dec_daily)} distinct={len(dec_syms)} {dec_syms}")
print(f"REPLICA nov_daily_nonzero={[(days[t],int(cand_n[t])) for t in nov if cand_n[t]>0]} total={sum(nov_daily)} distinct={len(nov_syms)} {nov_syms}")
assert dec_daily==[5,2,3,0,1,3] and sum(dec_daily)==14
assert dec_syms==['sh600234','sh603900','sz001223','sz001234','sz002742','sz002868','sz002871','sz002942','sz002999'], dec_syms
assert sum(nov_daily)==6 and len(nov_syms)==5
assert all(cand_n[t]<=20 for t in dec+nov), "burst day in window"

def rows(idxs):
    out=[]
    for t in idxs:
        for i in np.where(mask[t])[0]:
            i=int(i)
            if t+1<T:
                nt=t+1
                buyable=bool(traded[nt,i] and not luS[nt,i] and elig[nt,i])
                nxt=dict(date=days[nt],traded=bool(traded[nt,i]),luS=bool(luS[nt,i]),
                         elig=bool(elig[nt,i]),isST=bool(ISST[nt,i]),
                         open=float(O[nt,i]) if np.isfinite(O[nt,i]) else float('nan'),
                         close=float(C[nt,i]) if np.isfinite(C[nt,i]) else float('nan'),
                         ret=float(R[nt,i]),buyable=buyable,
                         still_cand=bool(mask[nt,i]))
            else:
                nxt=None
            out.append(dict(t=t,i=i,sig=days[t],sym=syms[i],
                            Pr=float(Pr[t,i]),Pa=float(Pa[t,i]),Po=float(Po[t,i]),
                            r20=float(r20[t,i]),amt20=float(amt20[t,i]),off60=float(off60[t,i]),
                            close=float(Cf[t,i]),ret_sig=float(R[t,i]),nxt=nxt))
    return out
dec_rows=rows(dec); nov_rows=rows(nov)

def dump(label,rr):
    print(f"[{label} per-trade: sig sym Pr(>0.6) Pa(<=0.2) Po(<=0.2) | r20 amt20 off60 close_sig ret_sig | T+1 date traded luS elig isST open close ret buyable still_cand]")
    for r in rr:
        n=r['nxt']
        if n is None:
            ns="T+1=未核实(面板外/12-09缺口)"
        else:
            ns=(f"T+1={n['date']} traded={int(n['traded'])} luS={int(n['luS'])} elig={int(n['elig'])} "
                f"isST={int(n['isST'])} open={n['open']:.3f} close={n['close']:.3f} ret={n['ret']:+.4f} "
                f"buyable={int(n['buyable'])} still_cand={int(n['still_cand'])}")
        print(f"  {r['sig']} {r['sym']} Pr={r['Pr']:.4f} Pa={r['Pa']:.4f} Po={r['Po']:.4f} "
              f"marginR={r['Pr']-0.6:+.4f} marginA={0.2-r['Pa']:+.4f} marginO={0.2-r['Po']:+.4f} | "
              f"r20={r['r20']:+.4f} amt20={r['amt20']:.0f} off60={r['off60']:+.4f} close_sig={r['close']:.3f} ret_sig={r['ret_sig']:+.4f} | {ns}")
dump("DEC 2026-12-01..12-08 (14)",dec_rows)
dump("NOV 2026-11 (6)",nov_rows)

def summ(label,rr):
    def stats(key):
        a=np.array([r[key] for r in rr],dtype=float)
        return f"med={np.median(a):.4f} mean={a.mean():.4f} min={a.min():.4f} max={a.max():.4f}"
    print(f"[{label} summary n={len(rr)} distinct={len(set(r['sym'] for r in rr))}]")
    for k in ["Pr","Pa","Po","r20","off60","close","ret_sig"]:
        print(f"  {k}: {stats(k)}")
    a=np.array([r['amt20'] for r in rr])
    print(f"  amt20: med={np.median(a):.0f} mean={a.mean():.0f} min={a.min():.0f} max={a.max():.0f}")
    # 边际贴线度: 任一腿距阈值<=0.02 / <=0.05 的笔数(只描述,不立过滤)
    for eps in (0.02,0.05):
        k=sum(1 for r in rr if min(r['Pr']-0.6,0.2-r['Pa'],0.2-r['Po'])<=eps)
        print(f"  near_threshold_any_leg<={eps}: {k}/{len(rr)}")
    print(f"  r20_positive={sum(r['r20']>0 for r in rr)}/{len(rr)} ret_sig>=0.095={sum(r['ret_sig']>=0.095 for r in rr)}/{len(rr)}")
    # 重复出现
    from collections import Counter
    c=Counter(r['sym'] for r in rr)
    print(f"  repeat_counts={sorted(c.items(),key=lambda kv:-kv[1])}")
    # T+1可买性(可核实子集)
    ver=[r for r in rr if r['nxt'] is not None]
    print(f"  T+1 verifiable={len(ver)}/{len(rr)} buyable={sum(r['nxt']['buyable'] for r in ver)} "
          f"sealed_luS={sum(r['nxt']['luS'] for r in ver)} not_traded={sum(not r['nxt']['traded'] for r in ver)} "
          f"not_elig={sum(not r['nxt']['elig'] for r in ver)} still_cand_next={sum(r['nxt']['still_cand'] for r in ver)}")
    if ver:
        rets=np.array([r['nxt']['ret'] for r in ver])
        print(f"  T+1 ret: med={np.median(rets):+.4f} mean={rets.mean():+.4f} min={rets.min():+.4f} max={rets.max():+.4f} "
              f"(仅入场日涨跌描述,非持有收益)")
summ("DEC",dec_rows); summ("NOV",nov_rows)
print(f"overlap_syms={sorted(set(r['sym'] for r in dec_rows)&set(r['sym'] for r in nov_rows))}")
# 12-08信号3笔T+1未核实单列
print(f"dec_sig_2026-12-08_unverified_T+1={[r['sym'] for r in dec_rows if r['sig']=='2026-12-08']}")
print("NOTE per-trade audit only; no entry slot simulation/NAV/holding return; 12-08 T+1 needs 12-09 isST/amount = 未核实; names not in panel = 未核实")
print("formal_pass=0 (只审计;不改冻结/不立过滤/未做五线判定,不报过线)")
