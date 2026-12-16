#!/usr/bin/env python3
"""5225 62候选枯竭2026构成审计(续5221): 2026逐月候选数/爆发日/入场笔数与11月枯竭成因.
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
# 信号日口径: 2026逐月 (信号日在该月; 入场为次一交易日, 月界差1日)
print("[2026 monthly supply by SIGNAL month + entries/occupancy by ENTRY month]")
dd26=days[o26['s']:o26['e']+1]
for mo in range(1,12):
    sig=[t for t in range(T) if days[t][:7]==f"2026-{mo:02d}"]
    # 入场日落在该月且在2026段内的复核数/占用
    ent_idx=[i for i,x in enumerate(dd26) if x[:7]==f"2026-{mo:02d}"]
    rc=[recheck_n[o26['s']+i] for i in ent_idx]
    occm=o26['occ'][:,ent_idx].mean()
    print(f"2026-{mo:02d} sigdays={len(sig)} elig_mean={elig_n[sig].mean():.1f} cand {dist([cand_n[t] for t in sig])}")
    print(f"        entry_days={len(ent_idx)} recheck_mean={np.mean(rc):.2f} recheck_med={np.median(rc):.1f} "
          f"recheck0_days={int((np.array(rc)==0).sum())} burst_entry_days={int(burst_entry[[o26['s']+i for i in ent_idx]].sum())} "
          f"actual_entries_pooled={act_pool[mo-1]} per_seed={act_pool[mo-1]/30:.2f} completed_pooled={ent_pool[mo-1]} exits_pooled={exit_pool[mo-1]} "
          f"slot_occupancy_EOD={occm:.2f}/8 ({occm/8:.3f})")
# 2026逐月漏斗
print("[2026 monthly funnel]")
for mo in range(1,12):
    funnel([t for t in range(T) if days[t][:7]==f"2026-{mo:02d}"],f"FUNNEL 2026-{mo:02d}")
# 对照期漏斗与供给
print("[baseline supply/funnel]")
funnel([t for t in range(T) if "2021-01-04"<=days[t]<="2025-12-31"],"FUNNEL 2021-2025")
for y in range(2021,2027):
    idx=[t for t in range(T) if days[t][:4]==str(y) and days[t]<="2026-11-30" and days[t]>="2021-01-04" and elig_n[t]>=300]
    print(f"YEAR {y} sigdays={len(idx)} elig_mean={elig_n[idx].mean():.1f} cand {dist([cand_n[t] for t in idx])}")
funnel([t for t in range(T) if "2026-01-01"<=days[t]<="2026-10-31"],"FUNNEL 2026-01..10")
funnel([t for t in range(T) if days[t][:7]=="2026-11"],"FUNNEL 2026-11 (repeat)")
for y in range(2021,2026):
    idx=[t for t in range(T) if days[t][:7]==f"{y}-11"]
    print(f"NOV {y} sigdays={len(idx)} elig_mean={elig_n[idx].mean():.1f} cand {dist([cand_n[t] for t in idx])}")
# 历史逐月候选均值分布: 2026-10/11在2021-01..2026-11全部月份中的位置
first_elig=next(days[t] for t in range(T) if elig_n[t]>=300)
print(f"first_day_elig>=300={first_elig} (earlier signal days have no pct/candidates by construction, excluded from supply baselines)")
months=sorted(set(days[t][:7] for t in range(T) if elig_n[t]>=300 and days[t]<="2026-11-30"))
# 只保留整月elig>=300的月份(剔除2021-03过渡月)
months=[m for m in months if all(elig_n[t]>=300 for t in range(T) if days[t][:7]==m)]
mmean={m:float(np.mean([cand_n[t] for t in range(T) if days[t][:7]==m])) for m in months}
ranked=sorted(mmean.items(),key=lambda kv:kv[1])
print(f"[monthly cand_mean ranking full-elig months {months[0]}..2026-11 n_months={len(months)}] lowest12={[(m,round(v,2)) for m,v in ranked[:12]]}")
for m in ("2026-09","2026-10","2026-11"):
    r=1+sum(1 for _,v in ranked if v<mmean[m])
    print(f"  {m} cand_mean={mmean[m]:.2f} rank_low_to_high={r}/{len(months)} pctile={r/len(months):.3f}")
# 2026逐日候选明细 10-11月 (枯竭窗口逐日)
print("[daily cand 2026-10-01..2026-11-30 signal day -> next entry recheck]")
for t in range(T-1):
    if "2026-10-01"<=days[t]<="2026-11-30":
        print(f"  sig={days[t]} elig={elig_n[t]} cand={cand_n[t]} burst={int(cand_n[t]>20)} "
              f"next={days[t+1]} recheck={recheck_n[t+1]}")
# 爆发日清单2026 (信号日口径) 与段内爆发(入场日口径, 对账2/218)
b26=[days[t] for t in range(T) if days[t][:4]=="2026" and days[t]<="2026-11-30" and cand_n[t]>20]
print(f"burst_signal_days_2026={[(x,int(cand_n[days.index(x)])) for x in b26]}")
print(f"burst_entry_days_in_seg2026={[dd26[i] for i in range(len(dd26)) if burst_entry[o26['s']+i] and i<len(dd26)-1]}")
# T+1复核损耗: 2026逐月 cand(信号) vs recheck(入场) 非爆发日均值
print("[recheck attrition 2026 by entry month, non-burst entry days in segment]")
for mo in range(1,12):
    ent=[o26['s']+i for i,x in enumerate(dd26) if x[:7]==f"2026-{mo:02d}" and i<len(dd26)-1]
    nb=[t for t in ent if not burst_entry[t]]
    if nb:
        print(f"  2026-{mo:02d} cand_sig_mean={np.mean([cand_n[t-1] for t in nb]):.2f} "
              f"recheck_mean={np.mean([recheck_n[t] for t in nb]):.2f} "
              f"attrition={1-np.mean([recheck_n[t] for t in nb])/max(np.mean([cand_n[t-1] for t in nb]),1e-9):.3f} nonburst_days={len(nb)}")
print("[2026-10..11 candidate identity / entries by entry date pooled]")
for t in range(T-1):
    if "2026-10-01"<=days[t]<="2026-11-30" and cand_n[t]>0:
        cs=[syms[i] for i in np.where(mask[t])[0]]
        en=sum(1 for tr in o26['entries_all'] if tr[1]==days[t+1])
        print(f"  sig={days[t]} cand={cs} entry={days[t+1]} actual_entries_pooled_that_day={en}")
nov_syms=sorted(set(syms[i] for t in range(T) if days[t][:7]=="2026-11" for i in np.where(mask[t])[0]))
oct_syms=sorted(set(syms[i] for t in range(T) if days[t][:7]=="2026-10" for i in np.where(mask[t])[0]))
print(f"distinct_candidate_syms 2026-10={len(oct_syms)} {oct_syms}")
print(f"distinct_candidate_syms 2026-11={len(nov_syms)} {nov_syms}")
print("NOTE candidate supply is signal-day count; entries lag 1 trading day; Nov segment ends 2026-11-30 (5221 convention), Dec panel rows not used")
print("formal_pass=0 (只审计;不改冻结/不立过滤/未做五线判定,不报过线)")
