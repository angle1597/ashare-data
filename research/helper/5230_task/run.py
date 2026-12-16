#!/usr/bin/env python3
"""5230 62候选12月上旬构成审计(续5225): 面板至12-08逐日候选/爆发日/三腿交集率与11月对照.
只审计不改冻结不立过滤 formal_pass=0. 复用5221/5214冻结爆发日版引擎逐字口径:
主板/含退市/PIT逐日isST剔除/上市>=120日/价>=3/近60日无|单日|>25%,
候选=20日涨幅分位>0.6+20日均成交额分位<=0.2+相对60日高回撤分位<=0.2;
T信号/T+1收盘买(复核资格/有成交/非封涨停)/8槽等权/持10日收盘卖/封跌停停牌顺延/
信号日候选>20爆发日不进槽/无大盘门/30种子0-29. 选股与进出时点不随成本改变.
本项只加供给侧诊断(逐月候选/爆发/漏斗三腿交集/T+1复核损耗/槽位占用),不改任何规则.
对账5221(容差5e-4): 2026重启段总0.80%中位0.8071/总0.50%中位0.8494/爆发2/218/
交易132笔每种子/入场pooled逐月[480,480,440,480,233,444,287,480,480,136,30].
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
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30 seg2026 2026-01-01..2026-11-30")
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
P=np.cumprod(1+Rc,axis=0)
COSTS=[0.0,0.005,0.008]; LABELS=["gross0.00%","total0.50%","total0.80%(kill-line)"]
def run(start="2021-01-04",end="2026-11-30",nsim=30,record=False):
    s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T; burst=0; sigdays=0
    for t in range(s,e):
        sigdays+=1
        if int(mask[t-1].sum())>20: burst+=1; continue
        mm=mask[t-1]&traded[t]&~luS[t]&elig[t]
        idx=np.where(mm)[0]
        if len(idx): cands[t]=idx
    nc=len(COSTS); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim)
    curves=[]; trades=[]; entries_all=[]; occ=np.zeros((nsim,e-s+1))  # EOD occupied slots, diagnostic only
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((8,nc),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e-s+1,nc)); ntl=0
        for t in range(s,e+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1; ntl+=1
                    if record: trades.append((k,days[ent[j]],days[t],syms[i],float(r)))
            if t<e and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    if record:
                        for i in pick: entries_all.append((k,days[t],syms[int(i)]))
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            occ[k,t-s]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(8):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        curves.append(eq)
    return dict(fin=fin,mdd=mdd,ntr=ntr,burst=burst,sigdays=sigdays,s=s,e=e,
                curves=np.array(curves),trades=trades,entries_all=entries_all,occ=occ)
def q(a): return f"med={np.median(a):.4f} p10={np.percentile(a,10):.4f} p90={np.percentile(a,90):.4f}"
# ---- 对账5221: 2026重启段 ----
o26=run(start="2026-01-01",end="2026-11-30",record=True)
print(f"[SEG2026 restart] burst_days={o26['burst']}/{o26['sigdays']} trades_med={np.median(o26['ntr']):.0f} "
      f"trades_p10={np.percentile(o26['ntr'],10):.0f} trades_p90={np.percentile(o26['ntr'],90):.0f} pooled={len(o26['trades'])}")
for ci,tgt,lab in [(2,0.8071,"total0.80% SEG2026"),(1,0.8494,"total0.50% SEG2026"),(0,0.9246,"gross0% SEG2026")]:
    v=float(np.median(o26['fin'][:,ci]))
    print(f"REPLICA {lab} med={v:.4f} target5221={tgt} diff={v-tgt:+.6f} tol=5e-4")
    assert abs(v-tgt)<5e-4, f"replica fail {lab}, stop"
assert o26['burst']==2 and o26['sigdays']==218 and np.median(o26['ntr'])==132
ent_pool=[sum(1 for t in o26['trades'] if t[1][:7]==f"2026-{mo:02d}") for mo in range(1,12)]
exit_pool=[sum(1 for t in o26['trades'] if t[2][:7]==f"2026-{mo:02d}") for mo in range(1,12)]
print(f"entries_pooled_by_entry_month={ent_pool} sum={sum(ent_pool)}")
print(f"exits_pooled_by_exit_month={exit_pool} sum={sum(exit_pool)}")
assert ent_pool==[480,480,440,480,233,444,287,480,480,136,30], ent_pool
# 实际入场(含段末未平仓: 入场日晚于e-10的持仓在e日未触发卖出条件,不进trades,NAV按市值计)
act_pool=[sum(1 for t in o26['entries_all'] if t[1][:7]==f"2026-{mo:02d}") for mo in range(1,12)]
print(f"actual_entries_pooled_by_entry_month={act_pool} sum={sum(act_pool)} completed_trade_entries={sum(ent_pool)} open_at_seg_end_unrecorded={sum(act_pool)-sum(ent_pool)}")
for mo in range(1,12):
    print(f"  entries 2026-{mo:02d} actual_pooled={act_pool[mo-1]} per_seed={act_pool[mo-1]/30:.2f} completed_pooled={ent_pool[mo-1]}")
# ---- 供给侧逐日序列 ----
cand_n=mask.sum(1); elig_n=elig.sum(1)
# T+1复核后可入场数(按入场日t计, 爆发日记0且单独标记): mask[t-1]&traded[t]&~luS[t]&elig[t]
recheck_n=np.zeros(T,dtype=int); burst_entry=np.zeros(T,dtype=bool)
for t in range(1,T):
    if cand_n[t-1]>20: burst_entry[t]=True; continue
    recheck_n[t]=int((mask[t-1]&traded[t]&~luS[t]&elig[t]).sum())
def dist(c):
    c=np.asarray(c); n=len(c)
    return (f"mean={c.mean():.2f} med={np.median(c):.1f} min={c.min()} max={c.max()} "
            f"d0={np.mean(c==0):.3f} d1-2={np.mean((c>=1)&(c<=2)):.3f} d3-5={np.mean((c>=3)&(c<=5)):.3f} "
            f"d6-10={np.mean((c>=6)&(c<=10)):.3f} d11-20={np.mean((c>=11)&(c<=20)):.3f} burst>20={np.mean(c>20):.3f}({int((c>20).sum())}/{n})")
def funnel(idxs,label):
    """漏斗: elig均值/三腿边际(分位构造固定~40/20/20%)/两两交集率/三交集率(占elig), 独立基准8/8/4/1.6%."""
    idxs=[t for t in idxs if elig_n[t]>=300]  # pct未定义日(上市史<120日,2021年初)不入供给统计
    en=np.array([elig_n[t] for t in idxs],dtype=float)
    def rate(m): return np.mean([m[t].sum()/elig_n[t] for t in idxs])
    rR,rA,rO=rate(legR),rate(legA),rate(legO)
    rRA,rRO,rAO=rate(legR&legA),rate(legR&legO),rate(legA&legO)
    rRAO=rate(mask)
    # 条件率: 给定r20腿, amt/off各自及联合通过率 (独立基准20/20/4%)
    cA=np.mean([(legR&legA)[t].sum()/max(legR[t].sum(),1) for t in idxs])
    cO=np.mean([(legR&legO)[t].sum()/max(legR[t].sum(),1) for t in idxs])
    cAO=np.mean([mask[t].sum()/max(legR[t].sum(),1) for t in idxs])
    # 分位秩相关(逐日elig内Pearson of pct ranks, 再平均)
    cors=[]
    for t in idxs:
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        cors.append([np.corrcoef(Pr[t,ii],Pa[t,ii])[0,1],np.corrcoef(Pr[t,ii],Po[t,ii])[0,1],
                     np.corrcoef(Pa[t,ii],Po[t,ii])[0,1]])
    cr=np.mean(cors,axis=0)
    # elig原始量中位(逐日中位再平均): r20/off60/amt20相对
    med_r=np.mean([np.median(r20[t,elig[t]]) for t in idxs])
    med_o=np.mean([np.median(off60[t,elig[t]]) for t in idxs])
    print(f"[{label}] sigdays={len(idxs)} elig_mean={en.mean():.1f} cand {dist([cand_n[t] for t in idxs])}")
    print(f"  funnel_rate_of_elig legR={rR:.4f} legA={rA:.4f} legO={rO:.4f} | RA={rRA:.4f}(indep.0800) "
          f"RO={rRO:.4f}(indep.0800) AO={rAO:.4f}(indep.0400) | RAO={rRAO:.4f}(indep.0160) cand_mean_check={rRAO*en.mean():.2f}")
    print(f"  cond_given_R: A={cA:.4f}(indep.2000) O={cO:.4f}(indep.2000) AO={cAO:.4f}(indep.0400)")
    print(f"  rank_corr R-A={cr[0]:+.3f} R-O={cr[1]:+.3f} A-O={cr[2]:+.3f} | elig_med_r20={med_r:+.4f} elig_med_off60={med_o:+.4f}")
    return dict(elig=en.mean(),cand=np.mean([cand_n[t] for t in idxs]),RAO=rRAO,RA=rRA,RO=rRO,AO=rAO)
# ---- 5230: 12-01..12-08逐日审计 + 完整性实查 + 与11月对照 ----
AMT_BS=bs["amt"].astype(float)
print("[completeness panel 2026-11-30..2026-12-08: isST/amt/V among main-board traded]")
for t in range(T):
    if "2026-11-30"<=days[t]<="2026-12-08":
        tr=main&traded[t]
        print(f"  {days[t]} main_traded={int(tr.sum())} isST_true_main={int((ISST[t]&main).sum())} "
              f"isST_true_traded={int((ISST[t]&tr).sum())} amt_bs_finite_pos_traded={int((tr&np.isfinite(AMT_BS[t])&(AMT_BS[t]>0)).sum())} "
              f"V_finite_pos_main={int((main&np.isfinite(V[t])&(V[t]>0)).sum())} elig={int(elig_n[t])}")
print("[completeness cross-check data-3y csv: isST/amount nonnull by day 2026-11-30..2026-12-16]")
try:
    import pandas as pd
    _f=os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
    _df=pd.read_csv(_f,usecols=["date","code","isST","amount"],low_memory=False)
    _df["date"]=_df["date"].astype(str).str[:10]
    for _dt,_g in _df[_df.date.between("2026-11-30","2026-12-16")].groupby("date"):
        print(f"  {_dt} rows={len(_g)} isST_nonnull={int(_g.isST.count())} isST_true={int((_g.isST==1).sum())} "
              f"amount_nonnull={int(_g.amount.count())} amount_pos={int((_g.amount>0).sum())}")
except Exception as ex:
    print(f"  data-3y cross-check failed: {ex} (未核实)")
dec=[t for t in range(T) if "2026-12-01"<=days[t]<="2026-12-08"]
nov=[t for t in range(T) if days[t][:7]=="2026-11"]
print(f"[daily 2026-12-01..12-08 signal day: elig/cand/burst/legs-intersections/recheck-next]")
for t in dec:
    ii=np.where(elig[t])[0]
    rc = f"{days[t+1]} recheck={recheck_n[t+1]}" if t+1<T else "next_day_beyond_panel recheck=未核实"
    print(f"  sig={days[t]} elig={elig_n[t]} cand={cand_n[t]} burst={int(cand_n[t]>20)} "
          f"RA={(legR&legA)[t].sum()/elig_n[t]:.4f} RO={(legR&legO)[t].sum()/elig_n[t]:.4f} "
          f"AO={(legA&legO)[t].sum()/elig_n[t]:.4f} RAO={cand_n[t]/elig_n[t]:.4f} "
          f"rank_corr_R-O={np.corrcoef(Pr[t,ii],Po[t,ii])[0,1]:+.3f} "
          f"elig_med_r20={np.median(r20[t,elig[t]]):+.4f} elig_med_off60={np.median(off60[t,elig[t]]):+.4f} "
          f"cands={[syms[i] for i in np.where(mask[t])[0]]} next={rc}")
print(f"[Dec01-08 summary] sigdays={len(dec)} elig_mean={elig_n[dec].mean():.1f} cand {dist([cand_n[t] for t in dec])} "
      f"cand_total={int(cand_n[dec].sum())} burst_days={int((cand_n[dec]>20).sum())}")
print(f"[Nov summary] sigdays={len(nov)} elig_mean={elig_n[nov].mean():.1f} cand {dist([cand_n[t] for t in nov])} "
      f"cand_total={int(cand_n[nov].sum())} burst_days={int((cand_n[nov]>20).sum())}")
assert abs(np.mean([cand_n[t] for t in nov])-0.29)<0.005, "Nov cand mean replica vs 5225 fail"
print("[funnel comparison: Dec01-08 vs Nov vs Oct vs 2026-01..10 vs 2021-2025 baseline]")
funnel(dec,"FUNNEL 2026-12-01..08")
funnel(nov,"FUNNEL 2026-11")
funnel([t for t in range(T) if days[t][:7]=="2026-10"],"FUNNEL 2026-10")
funnel([t for t in range(T) if "2026-01-01"<=days[t]<="2026-10-31"],"FUNNEL 2026-01..10")
funnel([t for t in range(T) if "2021-01-04"<=days[t]<="2025-12-31"],"FUNNEL 2021-2025")
# 候选身份与持续性: 12月上旬 vs 11月
dec_syms=sorted(set(syms[i] for t in dec for i in np.where(mask[t])[0]))
nov_syms=sorted(set(syms[i] for t in nov for i in np.where(mask[t])[0]))
print(f"distinct_candidate_syms Dec01-08={len(dec_syms)} {dec_syms}")
print(f"distinct_candidate_syms Nov={len(nov_syms)} {nov_syms} overlap={sorted(set(dec_syms)&set(nov_syms))}")
# T+1复核损耗: 12月信号日(12-08次日在面板外,剔除) vs 11月
for lab,idxs in [("Dec01-07sig",[t for t in dec if t+1<T]),("Nov",[t for t in nov if t+1<T])]:
    nb=[t for t in idxs if cand_n[t]<=20]
    cm=np.mean([cand_n[t] for t in nb]); rm=np.mean([recheck_n[t+1] for t in nb])
    print(f"recheck_attrition {lab} cand_sig_mean={cm:.2f} recheck_next_mean={rm:.2f} "
          f"attrition={(1-rm/cm) if cm>0 else float('nan'):.3f} nonburst_days={len(nb)}")
# 连续零候选段: 11-30起至12-08
seq=[(days[t],int(cand_n[t])) for t in range(T) if "2026-11-25"<=days[t]<="2026-12-08"]
print(f"cand_seq_2026-11-25..12-08={seq}")
print("NOTE Dec audit is signal-day supply only; no entry/NAV rerun beyond 11-30 segment replica; 12-08 signal recheck needs 12-09 (isST/amount gap) = 未核实")
print("formal_pass=0 (只审计;不改冻结/不立过滤/未做五线判定,不报过线)")
