#!/usr/bin/env python3
"""4105 滚动样本外: 62规则 12个月训练/3个月测试窗口逐窗结果. formal_pass=0.
62规则冻结不调参: 训练窗只作对照(同冻结规则在训练期的表现), 不选参、不扫阈值、
不按训练结果取舍测试窗. 参考4055 W4滚动口径(本地无4055文件, 按任务口径推定:
12月训练+3月测试、步长3月、测试窗不重叠拼接; 4055原文未核实).
引擎 verbatim 沿用4095/4073: 信号t-1, 入场t收盘, 持10日T+1, 8槽等权随机选(30种子),
爆发日候选>20不进槽, 入场日收盘封涨停不买/跌停顺延, 扣0.5%往返.
窗口: 测试首窗2022-01..03(训练2021-01..12), 步长3月至2026-10..11-30(末窗仅2月, 标PARTIAL).
每窗独立重置1.0/8槽空仓起步, 窗末强制平仓(引擎verbatim: t==e_强平, 持仓不足10日被截断),
故拼接终值 != 连续运行终值(窗界现金拖累+强平截断), 只作逐窗稳健性描述.
逐窗报: 测试期终值(30种子中位/p10/p90)/笔数(种子中位+池化)/净均值(池化笔, 种子非独立, 描述性);
训练窗同口径对照列. 拼接=同种子逐窗终值连乘后取中位/p10/p90, 另报中位连乘.
2026测试窗单列+2026拼接. 全样本基线复现assert 2.7307(4095).
试验计数=1冻结规则 x 滚动切分描述, 无参数搜索.
"""
import sys, os, time, pathlib, csv, datetime
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0=time.time(); W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV'); ISST=bs['isST'].astype(float).copy(); T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
# ---------- 冷门引擎信号层 (4095/4073 verbatim, 冻结不调参) ----------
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
P_coarse=np.cumprod(1+Rc,axis=0)
s=days.index(next(x for x in days if x>='2021-01-04'))
e=max(i for i,x in enumerate(days) if x<='2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1} rule=FROZEN_62 train=对照only_no_param_selection")
# ---------- 组合引擎 (4095 verbatim) ----------
def cand_lists(s_,e_):
    out={}
    for t in range(s_,e_):
        if int(mask[t-1].sum())>20: continue
        mm=mask[t-1]&traded[t]&elig[t]&~luS[t]
        ii=np.where(mm)[0]
        if len(ii): out[t]=ii
    return out
def run(seed,cost,s_,e_,cands,Pmat,Hd=10):
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int); cap_ent=np.zeros(K)
    eq=np.zeros(e_-s_+1); trades=[]
    for t in range(s_,e_+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e_):
                r=Pmat[t,i]/Pmat[ent[j],i]-1; cap[j]*=(1+r-cost); hold[j]=-1
                trades.append((ent[j],t,int(i),r,r-cost,cap_ent[j]))
        if t<e_ and t in cands:
            free=[j for j in range(K) if hold[j]<0]; held=set(h for h in hold if h>=0)
            cl=[i for i in cands[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; cap_ent[j]=cap[j]
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*Pmat[t,hold[j]]/Pmat[ent[j],hold[j]]
        eq[t-s_]=v.sum()
    return eq,trades
def window_idx(a,b):
    return days.index(next(x for x in days if x>=a)), max(i for i,x in enumerate(days) if x<=b)
cost=0.005; seeds=list(range(30))
def eval_window(a,b):
    s_,e_=window_idx(a,b); s_=max(s_,s); e_=min(e_,e)
    cl=cand_lists(s_,e_); terms=[]; dds=[]; ntr=[]; pooled=[]
    for sd in seeds:
        eq,tr=run(sd,cost,s_,e_,cl,P_coarse)
        terms.append(eq[-1]); dds.append(np.min(eq/np.maximum.accumulate(eq)-1)); ntr.append(len(tr))
        pooled += [x[4] for x in tr]
    terms=np.array(terms); pooled=np.array(pooled)
    return dict(a=days[s_],b=days[e_],ndays=e_-s_+1,terms=terms,
                med=float(np.median(terms)),p10=float(np.percentile(terms,10)),p90=float(np.percentile(terms,90)),
                dd_med=float(np.median(dds)),trades_med=float(np.median(ntr)),
                pooled_n=len(pooled),net_mean=float(pooled.mean()) if len(pooled) else float('nan'),
                win=float((pooled>0).mean()) if len(pooled) else float('nan'))
# 全样本复现校验
full=eval_window("2021-01-04","2026-11-30")
print(f"FULL_BASELINE med={full['med']:.4f} p10={full['p10']:.4f} p90={full['p90']:.4f} dd_med={full['dd_med']:.4f} trades_med={full['trades_med']:.0f} pooled_n={full['pooled_n']} net_mean%={full['net_mean']*100:+.3f} win%={full['win']*100:.1f}")
assert abs(full['med']-2.7307)<0.00005, f"replica failed {full['med']}"
print("REPLICA_OK baseline_med=2.7307")
# ---------- 滚动窗口: 12月训练 / 3月测试, 步长3月 ----------
def add_months(y,m,k):
    m2=m-1+k; return y+m2//12, m2%12+1
def month_first(y,m): return f"{y:04d}-{m:02d}-01"
def month_last(y,m):
    ny,nm=add_months(y,m,1)
    return (datetime.date(ny,nm,1)-datetime.timedelta(days=1)).isoformat()
rows=[]; test_terms_by_seed=[]; y,m=2022,1
while (y,m)<=(2026,10):
    ty,tm=add_months(y,m,-12)          # 训练首月
    ey,em=add_months(y,m,2)            # 测试末月
    train_a,train_b=month_first(ty,tm),month_last(*add_months(y,m,-1))
    test_a,test_b=month_first(y,m),month_last(ey,em)
    tr=eval_window(train_a,train_b); te=eval_window(test_a,test_b)
    partial = " PARTIAL" if (y,m)==(2026,10) else ""
    lab=f"TEST_{y:04d}-{m:02d}"
    print(f"WINDOW {lab}{partial} train={tr['a']}..{tr['b']} train_med={tr['med']:.4f} train_trades_med={tr['trades_med']:.0f} train_net_mean%={tr['net_mean']*100:+.3f} "
          f"| test={te['a']}..{te['b']} ndays={te['ndays']} test_med={te['med']:.4f} p10={te['p10']:.4f} p90={te['p90']:.4f} dd_med={te['dd_med']:.4f} "
          f"trades_med={te['trades_med']:.0f} pooled_n={te['pooled_n']} net_mean%={te['net_mean']*100:+.3f} win%={te['win']*100:.1f}")
    rows.append((lab,partial.strip(),tr,te)); test_terms_by_seed.append(te['terms'])
    y,m=add_months(y,m,3)
# 拼接: 同种子连乘
M=np.array(test_terms_by_seed)  # windows x seeds
spliced=np.prod(M,axis=0)
print(f"SPLICED_TEST windows={len(rows)} span={rows[0][3]['a']}..{rows[-1][3]['b']} med={np.median(spliced):.4f} p10={np.percentile(spliced,10):.4f} p90={np.percentile(spliced,90):.4f} "
      f"prod_of_meds={np.prod([r[3]['med'] for r in rows]):.4f} pos_windows_med={sum(1 for r in rows if r[3]['med']>1)}/{len(rows)} "
      f"trades_med_sum={sum(r[3]['trades_med'] for r in rows):.0f} pooled_n={sum(r[3]['pooled_n'] for r in rows)}")
# 剔末窗PARTIAL的拼接(完整3月窗)
sp_full=np.prod(M[:-1],axis=0)
print(f"SPLICED_FULL3M_ONLY windows={len(rows)-1} span={rows[0][3]['a']}..{rows[-2][3]['b']} med={np.median(sp_full):.4f} p10={np.percentile(sp_full,10):.4f} p90={np.percentile(sp_full,90):.4f} prod_of_meds={np.prod([r[3]['med'] for r in rows[:-1]]):.4f}")
# 2026单列
r26=[r for r in rows if r[0].startswith("TEST_2026")]
idx26=[i for i,r in enumerate(rows) if r[0].startswith("TEST_2026")]
sp26=np.prod(M[idx26],axis=0)
for lab,partial,tr,te in r26:
    print(f"Y2026 {lab}{' '+partial if partial else ''} test={te['a']}..{te['b']} med={te['med']:.4f} trades_med={te['trades_med']:.0f} net_mean%={te['net_mean']*100:+.3f} win%={te['win']*100:.1f}")
print(f"SPLICED_2026 windows={len(r26)} med={np.median(sp26):.4f} p10={np.percentile(sp26,10):.4f} p90={np.percentile(sp26,90):.4f} prod_of_meds={np.prod([r[3]['med'] for r in r26]):.4f} "
      f"trades_med_sum={sum(r[3]['trades_med'] for r in r26):.0f}")
# 逐年测试窗拼接(按测试首月年)
for yy in range(2022,2027):
    idx=[i for i,r in enumerate(rows) if r[0]==f"TEST_{yy}-01" or r[0].startswith(f"TEST_{yy}-")]
    if not idx: continue
    sp=np.prod(M[idx],axis=0)
    print(f"SPLICED_YEAR {yy} windows={len(idx)} med={np.median(sp):.4f} prod_of_meds={np.prod([rows[i][3]['med'] for i in idx]):.4f} "
          f"pos_windows={sum(1 for i in idx if rows[i][3]['med']>1)}/{len(idx)} trades_med_sum={sum(rows[i][3]['trades_med'] for i in idx):.0f}")
# 训练vs测试对照汇总(只对照, 不选参)
print(f"TRAIN_VS_TEST train_med_of_meds={np.median([r[2]['med'] for r in rows]):.4f} test_med_of_meds={np.median([r[3]['med'] for r in rows]):.4f} "
      f"train_pos={sum(1 for r in rows if r[2]['med']>1)}/{len(rows)} test_pos={sum(1 for r in rows if r[3]['med']>1)}/{len(rows)}")
with open(pathlib.Path(__file__).parent/"windows.csv","w",newline="") as f:
    w=csv.writer(f)
    w.writerow(["window","partial","train_start","train_end","train_med","train_trades_med","train_net_mean_pct",
                "test_start","test_end","test_ndays","test_med","test_p10","test_p90","test_dd_med",
                "test_trades_med","test_pooled_n","test_net_mean_pct","test_win_pct"])
    for lab,partial,tr,te in rows:
        w.writerow([lab,partial,tr['a'],tr['b'],f"{tr['med']:.4f}",f"{tr['trades_med']:.0f}",f"{tr['net_mean']*100:+.3f}",
                    te['a'],te['b'],te['ndays'],f"{te['med']:.4f}",f"{te['p10']:.4f}",f"{te['p90']:.4f}",f"{te['dd_med']:.4f}",
                    f"{te['trades_med']:.0f}",te['pooled_n'],f"{te['net_mean']*100:+.3f}",f"{te['win']*100:.1f}"])
print("CSV windows.csv written")
print("NOTE train_windows=对照only, no param selection/tuning; window reset+forced_exit_at_window_end truncates holds; spliced!=continuous; 4055原文未核实(本地无文件, 口径按任务推定); seeds non-independent descriptive")
print("TRIALS configs=1 frozen rule x rolling split descriptive, no param search")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
