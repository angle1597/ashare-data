#!/usr/bin/env python3
"""5264 62候选池逐月纸面跟踪账本(12月): 每日09:32信号/T+1成交可行性/涨停封死标记,只记录.
formal_pass=0,新增试验0,不改冻结不立过滤. 复用5235/5230冻结爆发日版逐字:
主板/含退市/PIT逐日isST剔除/上市>=120日/价>=3/近60日无|单日|>25%,
候选=Pr>0.6+Pa<=0.2+Po<=0.2; T信号/T+1收盘买(复核有成交/非封涨停luS/仍elig)/候选>20爆发日不进槽.
面板至2026-12-08,isST/amount缺口自12-09起(5230实查): 12-09起信号与12-08信号T+1均未核实.
09:32为盘中时点,本地面板为日线无09:32记录,逐日标未核实,不编造;信号按冻结T日收盘口径复算.
纸面HOLD 0/30 fail-closed,不模拟槽位/NAV/收益.
对账锚: 12月14笔/逐日[5,2,3,0,1,3]/去重9只/可核实11笔T+1全可买封涨停0/11/12-08信号3笔未核实.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz
"""
import os, datetime
import numpy as np
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} ledger Dec2026")
assert days[-1]=="2026-12-08", days[-1]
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
mask=elig&(Pr>0.6)&(Pa<=0.2)&(Po<=0.2)
cand_n=mask.sum(1)
dec=[t for t in range(T) if "2026-12-01"<=days[t]<="2026-12-08"]
dec_daily=[int(cand_n[t]) for t in dec]
dec_syms=sorted(set(syms[i] for t in dec for i in np.where(mask[t])[0]))
# per-trade T+1
trades=[]
for t in dec:
    for i in np.where(mask[t])[0]:
        i=int(i)
        if t+1<T:
            nt=t+1
            trades.append(dict(sig=days[t],sym=syms[i],t1=days[nt],traded=bool(traded[nt,i]),
                luS=bool(luS[nt,i]),elig=bool(elig[nt,i]),
                buyable=bool(traded[nt,i] and not luS[nt,i] and elig[nt,i]),ret=float(R[nt,i])))
        else:
            trades.append(dict(sig=days[t],sym=syms[i],t1=None,traded=None,luS=None,elig=None,buyable=None,ret=None))
ver=[r for r in trades if r['t1'] is not None]; unv=[r for r in trades if r['t1'] is None]
print(f"REPLICA dec_daily={dec_daily} total={sum(dec_daily)} distinct={len(dec_syms)} {dec_syms}")
print(f"REPLICA verifiable={len(ver)} buyable={sum(r['buyable'] for r in ver)} sealed={sum(r['luS'] for r in ver)} unverified={len(unv)} {[r['sym'] for r in unv]}")
assert dec_daily==[5,2,3,0,1,3] and sum(dec_daily)==14
assert dec_syms==['sh600234','sh603900','sz001223','sz001234','sz002742','sz002868','sz002871','sz002942','sz002999']
assert len(ver)==11 and sum(r['buyable'] for r in ver)==11 and sum(r['luS'] for r in ver)==0
assert len(unv)==3 and all(r['sig']=="2026-12-08" for r in unv)
assert all(cand_n[t]<=20 for t in dec)
# ledger rows: Dec weekdays 12-01..12-16; panel covers to 12-08
print("[LEDGER date weekday 09:32signal cand_n codes burst T+1 entry_feasibility sealed paper]")
for day in range(1,17):
    dt=datetime.date(2026,12,day)
    if dt.weekday()>=5:
        print(f"  {dt} weekend non-trading cand=NA codes=[] burst=NA T+1=NA entry=NA sealed=NA paper=HOLD_0/30")
        continue
    ds=str(dt)
    if ds in days:
        t=days.index(ds); codes=[syms[i] for i in np.where(mask[t])[0]]
        tr=[r for r in trades if r['sig']==ds]
        if tr and tr[0]['t1'] is not None:
            t1=tr[0]['t1']; feas=f"可买{sum(r['buyable'] for r in tr)}/{len(tr)}"; sealed=f"{sum(r['luS'] for r in tr)}/{len(tr)}"
        elif tr:
            t1="2026-12-09(名义次日)"; feas="未核实(isST/amount缺口自12-09,面板至12-08)"; sealed="未核实"
        else:
            t1=days[t+1] if t+1<T else "未核实"; feas="无候选,无入场"; sealed="0/0"
        print(f"  {ds} wd{dt.weekday()} 09:32=未核实(本地无盘中记录,T收盘口径复算) cand={len(codes)} codes={codes} burst={int(cand_n[t]>20)} T+1={t1} entry={feas} sealed_luS={sealed} paper=HOLD_0/30")
    else:
        print(f"  {ds} wd{dt.weekday()} 09:32=未核实(本地无盘中记录) cand=未核实 codes=未核实 burst=未核实 T+1=未核实 entry=未核实(isST/amount缺口自12-09,面板至12-08) sealed=未核实 paper=HOLD_0/30")
for r in trades:
    if r['t1']: print(f"  TRADE {r['sig']} {r['sym']} T+1={r['t1']} traded={int(r['traded'])} luS={int(r['luS'])} elig={int(r['elig'])} buyable={int(r['buyable'])} ret_T1={r['ret']:+.4f}")
    else: print(f"  TRADE {r['sig']} {r['sym']} T+1=未核实(12-09缺口) sealed=未核实 buyable=未核实")
print("NOTE ledger only; no slot/NAV/holding return; 09:32 intraday not in local panel=未核实; Dec09-16 signals unverified, paper HOLD 0/30 fail-closed")
print("formal_pass=0 (只记录;不改冻结/不立过滤/新增试验0,不报过线)")
