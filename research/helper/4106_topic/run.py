#!/usr/bin/env python3
"""4106 T+1与涨跌停约束敏感: 次日(到期卖出日)跌停卖不出的比例与损失估计. formal_pass=0.
62冻结规则(信号/引擎verbatim沿用4105/4095/4073): pct(r20)>0.6 & pct(amt20)<=0.2 &
pct(off60)<=0.2, 爆发日候选>20不进槽, 8槽随机选30种子, 信号t-1入场t收盘, 持10日,
入场日封涨停不买, 扣0.5%往返. 参考4053卖出失败口径但独立复算(本地无4053文件, 原文未核实).
到期日=入场+10个交易日. 到期卖出失败=到期日 dnS(收盘封跌停: R<=-9.5%且收盘贴最低)
或停牌(未成交); 实际引擎顺延至首个可卖日(成交且非封跌停), 期末强平.
统计(30种子池化, 种子非独立, 描述性; 另报种子中位比例):
 1) 到期锁死比例(分跌停/停牌), 顺延天数分布;
 2) 锁死笔顺延1日收益 P[due+1]/P[due]-1 分布 + 实际顺延至卖出日收益 P[exit]/P[due]-1 分布;
 3) 终值差扣0.5%: (a)同笔价格效应=实际终值 vs 同一批笔假想到期日收盘卖出(槽位占用不变);
    (b)全引擎反事实=允许到期日封跌停也卖(槽位提前释放/后续选股随之变), 同种子配对差.
两段(2021-23/2024-26)+逐年: 锁死/损失按到期日年份池化(全样本连续运行);
终值差另以分段/逐年独立重置运行报(窗内强平截断, 与池化口径不同, 分开标注).
T+1: 持10日远超T+1, 入场次日不可卖对本规则不构成约束(到期日才卖), 仅跌停/停牌顺延有效.
试验计数=1冻结规则 x 约束敏感描述, 无参数搜索.
"""
import sys, os, time, pathlib, csv
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0=time.time(); W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV'); ISST=bs['isST'].astype(float).copy(); T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
# ---------- 冷门引擎信号层 (4105/4095 verbatim, 冻结不调参) ----------
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); P_[t,ii]=(o+0.5)/len(ii)
    return P_
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
s=days.index(next(x for x in days if x>='2021-01-04'))
e=max(i for i,x in enumerate(days) if x<='2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1} rule=FROZEN_62 cost=0.005")
# ---------- 组合引擎 (4105 verbatim + 到期记录; allow_dn=反事实开关) ----------
def cand_lists(s_,e_):
    out={}
    for t in range(s_,e_):
        if int(mask[t-1].sum())>20: continue
        mm=mask[t-1]&traded[t]&elig[t]&~luS[t]
        ii=np.where(mm)[0]
        if len(ii): out[t]=ii
    return out
def run(seed,cost,s_,e_,cands,allow_dn=False,Hd=10):
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int); cap_ent=np.zeros(K)
    eq=np.zeros(e_-s_+1); trades=[]
    for t in range(s_,e_+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and (allow_dn or not dnS[t,i])) or t==e_):
                r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-cost); hold[j]=-1
                trades.append(dict(seed=seed,ent=int(ent[j]),due=int(exd[j]),exit=int(t),i=int(i),
                                   r=r,net=r-cost,cap_ent=float(cap_ent[j])))
        if t<e_ and t in cands:
            free=[j for j in range(K) if hold[j]<0]; held=set(h for h in hold if h>=0)
            cl=[i for i in cands[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; cap_ent[j]=cap[j]
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
        eq[t-s_]=v.sum()
    return eq,trades
cost=0.005; seeds=list(range(30))
def window_idx(a,b):
    return days.index(next(x for x in days if x>=a)), max(i for i,x in enumerate(days) if x<=b)
def eval_pair(a,b):
    """实际(跌停顺延) vs 反事实(到期封跌停也卖) 同种子配对 + 同笔价格效应终值."""
    s_,e_=window_idx(a,b); s_=max(s_,s); e_=min(e_,e)
    cl=cand_lists(s_,e_); act=[]; cf=[]; same=[]; dds=[]; alltr=[]
    for sd in seeds:
        eq,tr=run(sd,cost,s_,e_,cl,allow_dn=False)
        eq2,_=run(sd,cost,s_,e_,cl,allow_dn=True)
        act.append(eq[-1]); cf.append(eq2[-1]); dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
        # 同笔价格效应: 终值=1+sum(cap_ent*net); 假想到期日卖(到期>e_的强平笔不变)
        # 同笔价格效应: 实际终值减去锁死笔顺延多赚/少赚部分(期末未平仓MTM两边相同, 不动)
        tot=eq[-1]
        for x in tr:
            if x['due']<=e_ and x['exit']>x['due']:
                r_due=P[x['due'],x['i']]/P[x['ent'],x['i']]-1
                tot-=x['cap_ent']*(x['net']-(r_due-cost))
        same.append(tot); alltr+=tr
    act,cf,same,dds=map(np.array,(act,cf,same,dds))
    return dict(a=days[s_],b=days[e_],e_=e_,act=act,cf=cf,same=same,dds=dds,trades=alltr)
def q(x):
    x=np.asarray(x,float)
    if len(x)==0: return "n=0"
    return (f"n={len(x)} mean%={x.mean()*100:+.3f} med%={np.median(x)*100:+.3f} "
            f"p10%={np.percentile(x,10)*100:+.3f} p90%={np.percentile(x,90)*100:+.3f} "
            f"min%={x.min()*100:+.3f} max%={x.max()*100:+.3f} neg%={(x<0).mean()*100:.1f} le-9.5%={(x<=-0.095).mean()*100:.1f}")
def lock_stats(trades,label):
    due=[x for x in trades if x['due']<=e]
    trunc=len(trades)-len(due)
    locked=[x for x in due if x['exit']>x['due']]
    dn=[x for x in due if dnS[x['due'],x['i']]]
    susp=[x for x in due if not traded[x['due'],x['i']]]
    # 种子中位锁死比例
    per_seed=[]
    for sd in seeds:
        dd=[x for x in due if x['seed']==sd]
        if dd: per_seed.append(np.mean([x['exit']>x['due'] for x in dd]))
    delays=np.array([x['exit']-x['due'] for x in locked],float)
    d1=[P[min(x['due']+1,T-1),x['i']]/P[x['due'],x['i']]-1 for x in locked]
    dact=[P[x['exit'],x['i']]/P[x['due'],x['i']]-1 for x in locked]
    uniq=len(set((x['due'],x['i']) for x in locked)); uniq_due=len(set((x['due'],x['i']) for x in due))
    print(f"LOCK {label} uniq_locked_events={uniq} uniq_due_events={uniq_due} due_n={len(due)} trunc_end={trunc} locked_n={len(locked)} "
          f"locked%={len(locked)/max(len(due),1)*100:.3f} seed_med_locked%={np.median(per_seed)*100:.3f} "
          f"dn_due_n={len(dn)} dn%={len(dn)/max(len(due),1)*100:.3f} susp_due_n={len(susp)} susp%={len(susp)/max(len(due),1)*100:.3f}")
    if len(locked):
        print(f"DELAY {label} days_mean={delays.mean():.3f} med={np.median(delays):.0f} max={delays.max():.0f} "
              f"delay1_share%={(delays==1).mean()*100:.1f} delay>=3_share%={(delays>=3).mean()*100:.1f}")
        print(f"LOSS1D {label} {q(d1)}")
        print(f"LOSSACT {label} {q(dact)}")
    return due,locked,d1,dact
def term_line(res,label):
    act,cf,same=res['act'],res['cf'],res['same']
    lk=[x for x in res['trades'] if x['due']<=res['e_'] and x['exit']>x['due']]
    print(f"RESETLOCK {label} locked_n={len(lk)} uniq_events={len(set((x['due'],x['i']) for x in lk))} dn_n={sum(1 for x in lk if dnS[x['due'],x['i']])} susp_n={sum(1 for x in lk if not traded[x['due'],x['i']])}")
    print(f"TERM {label} span={res['a']}..{res['b']} actual_med={np.median(act):.4f} p10={np.percentile(act,10):.4f} p90={np.percentile(act,90):.4f} "
          f"dd_med={np.median(res['dds']):.4f} same_trade_due_sell_med={np.median(same):.4f} "
          f"price_effect_med_diff={np.median(act-same):+.4f} price_effect_mean_diff={np.mean(act-same):+.4f} "
          f"cf_allow_dn_sell_med={np.median(cf):.4f} engine_diff_med={np.median(act-cf):+.4f} engine_diff_mean={np.mean(act-cf):+.4f} "
          f"engine_diff_p10={np.percentile(act-cf,10):+.4f} engine_diff_p90={np.percentile(act-cf,90):+.4f}")
# ---------- 全样本 ----------
full=eval_pair("2021-01-04","2026-11-30")
term_line(full,"FULL")
assert abs(np.median(full['act'])-2.7307)<0.00005, f"replica failed {np.median(full['act'])}"
print("REPLICA_OK baseline_med=2.7307")
due,locked,d1,dact=lock_stats(full['trades'],"FULL")
# 锁死笔本身净收益 vs 非锁死
lk_net=[x['net'] for x in locked]; nl_net=[x['net'] for x in due if x['exit']==x['due']]
print(f"NET locked {q(lk_net)}")
print(f"NET not_locked {q(nl_net)}")
# 两段+逐年: 池化(按到期日)锁死/损失
for lab,lo,hi in [("SEG_2021-23","2021","2023"),("SEG_2024-26","2024","2026")]+[(f"Y{y}",str(y),str(y)) for y in range(2021,2027)]:
    sub=[x for x in full['trades'] if lo<=days[x['due']][:4]<=hi]
    lock_stats(sub,lab+"(pooled_by_due)")
# 两段+逐年: 独立重置终值差
for lab,a,b in [("SEG_2021-23","2021-01-04","2023-12-31"),("SEG_2024-26","2024-01-01","2026-11-30")]+[
        (f"Y{y}",f"{y}-01-01",f"{y}-12-31" if y<2026 else "2026-11-30") for y in range(2021,2027)]:
    term_line(eval_pair(a,b),lab+"(reset)")
# 明细csv: 锁死笔
with open(pathlib.Path(__file__).parent/"locked_trades.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["seed","entry_date","due_date","exit_date","sym","delay_days","due_dnS","due_traded","loss_1d_pct","loss_actual_pct","net_pct"])
    for x in locked:
        w.writerow([x['seed'],days[x['ent']],days[x['due']],days[x['exit']],syms[x['i']],x['exit']-x['due'],
                    int(dnS[x['due'],x['i']]),int(traded[x['due'],x['i']]),
                    f"{(P[min(x['due']+1,T-1),x['i']]/P[x['due'],x['i']]-1)*100:+.3f}",
                    f"{(P[x['exit'],x['i']]/P[x['due'],x['i']]-1)*100:+.3f}",f"{x['net']*100:+.3f}"])
print("CSV locked_trades.csv written")
print("NOTE 4053原文未核实(本地无文件), 独立复算; dnS=收盘封跌停近似(无盘口队列, 封板未必全天买不到/卖不出); "
      "顺延收益用复权价比; 池化种子非独立描述性; 分段/逐年终值独立重置含窗末强平截断; T+1对持10日不构成约束")
print("TRIALS configs=1 frozen rule x constraint sensitivity descriptive, no param search")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
