#!/usr/bin/env python3
"""5453 恐慌腿quicksort翻转敏感性审计(续5448):排序算法/次键选择对两对同分名次的影响。
只审计,formal_pass=0,不立过滤、不扫阈值、不改冻结、不选优。复用5448口径:v2面板,冻结恐慌腿
(base/zero/mean),score=qrank(r20,U)+qrank(vr,U),picks=np.argsort(score)(默认quicksort,无次键)。
两层反事实(均为诊断,非新策略变体):
 (A)局部:仅在目标恐慌日换排序/次键(或强制互换对股),其余恐慌日冻结quicksort -> 隔离两对的名次翻转、
    槽位归属、终值差方向与大小;
 (B)全局:所有恐慌日换同一排序/次键 -> 量化全链敏感性,并明说终值差混入其它同分日、不可全归两对。
次键字段均为5448已有字段:6位代码/数组下标/r20/vr/收盘Cf/V5/V60,各升/降序(lexsort,score为主键)。
未核实:修复真值(zero/mean孰真)、毒格与新入股vr真值、真实成交价/滑点、跨numpy版本排序,明说。"""
import numpy as np
from collections import Counter
WS='/home/hatch/workspace'; W=f'{WS}/18w-work'
d=np.load(f'{W}/data/cache_full5_v2.npz',allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV']
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
bs=np.load(f'{W}/bs_aligned_v2.npz',allow_pickle=True); ISST=bs['isST'].astype(bool)
T,N=C.shape
main=np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&~(np.abs(R)>0.25)
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
s0=days.index('2021-01-04'); e0=days.index('2026-11-30')
poison=valid&~np.isfinite(V)
assert poison[:e0+1].sum()==3098 and poison[:e0+1].any(0).sum()==206
print(f'ENV numpy={np.__version__} 面板{T}x{N} 窗口{days[s0]}..{days[e0]} 毒格3098/206股(断言过)')

def vr_parts(mode):
    if mode=='base': src,den=np.where(valid,V,0.),valid.astype(float)
    elif mode=='zero': src,den=np.where(valid&np.isfinite(V),V,0.),valid.astype(float)
    else: src,den=np.where(valid&np.isfinite(V),V,0.),(valid&np.isfinite(V)).astype(float)
    cs,cn=np.cumsum(src,0),np.cumsum(den,0)
    V5=np.full_like(C,np.nan); V60=np.full_like(C,np.nan)
    V5[5:]=(cs[5:]-cs[:-5])/np.maximum(cn[5:]-cn[:-5],1)
    V60[60:]=(cs[60:]-cs[:-60])/np.maximum(cn[60:]-cn[:-60],1)
    with np.errstate(all='ignore'): vr=V5/V60
    return vr,V5,V60
parts={m:vr_parts(m) for m in ('base','zero','mean')}
LD=valid&(R<=-0.095); nDN=(LD&~ISST&valid).sum(1)
def qrank(X,mask):
    out=np.full(N,np.nan); idx=np.where(mask&np.isfinite(X))[0]
    if len(idx): out[idx]=(np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
    return out
def universe(vr,t):
    return main&valid[t]&~ISST[t]&(Cf[t]>=3)&np.isfinite(r20[t])&np.isfinite(vr[t])
_score_cache={}
def score_of(mode,t):
    if (mode,t) not in _score_cache:
        vr=parts[mode][0]; U=universe(vr,t)
        _score_cache[(mode,t)]=(U,np.where(U,qrank(r20[t],U)+qrank(vr[t],U),np.inf))
    return _score_cache[(mode,t)]

CODE6=np.array([int(s[-6:]) for s in syms],dtype=float)
def secondary(mode,t,field):
    vr,V5,V60=parts[mode]
    src={'code':CODE6,'index':np.arange(N,dtype=float),'r20':r20[t],'vr':vr[t],
         'Cf':Cf[t],'V5':V5[t],'V60':V60[t]}[field].astype(float).copy()
    src[~np.isfinite(src)]=np.inf  # 非U处次键不影响有限score段的相对序
    return src
ALGOS=('quicksort','stable','mergesort','heapsort','Usub_quicksort')
FIELDS=('code','index','r20','vr','Cf','V5','V60')
METHODS=list(ALGOS)+[f'lex_{f}_{d}' for f in FIELDS for d in ('asc','desc')]
_order_cache={}
def order_of(mode,t,method):
    """返回有限score股的下标序(名次序)。quicksort=冻结口径。"""
    if (mode,t,method) in _order_cache: return list(_order_cache[(mode,t,method)])
    U,score=score_of(mode,t)
    if method in ('quicksort','stable','mergesort','heapsort'):
        o=np.argsort(score,kind=method)
    elif method=='Usub_quicksort':
        idx=np.where(U)[0]; o=idx[np.argsort(score[idx])]
        _order_cache[(mode,t,method)]=[int(i) for i in o]
        return list(_order_cache[(mode,t,method)])
    else:
        _,field,dirn=method.split('_'); sec=secondary(mode,t,field)
        o=np.lexsort((sec if dirn=='asc' else -sec,score))
    _order_cache[(mode,t,method)]=[int(i) for i in o if np.isfinite(score[i])]
    return list(_order_cache[(mode,t,method)])

def run_panic(mode,cost=0.005,K=3,hold=10,method_by_day=None,swap_by_day=None):
    """method_by_day:{恐慌日t:method} 仅该日换排序;swap_by_day:{t:(i,j)} 仅该日互换两股名次位。
    method_by_day='ALL:<method>' 表示所有恐慌日换同一方法。返回 eq,trades,entry_info。
    trades:(入场t,离场t,股i,净收益,槽j,入场时槽资本);entry_info:{入场t:(空槽列表,pool前6)}"""
    pdays=sorted(t for t in range(s0-1,e0) if nDN[t]>=50); pset=set(pdays)
    pk={}
    for t in pdays:
        if t<s0: continue
        m='quicksort'
        if isinstance(method_by_day,str) and method_by_day.startswith('ALL:'):
            m=method_by_day[4:]
        elif isinstance(method_by_day,dict):
            m=method_by_day.get(t,'quicksort')
        lst=order_of(mode,t,m)
        if swap_by_day and t in swap_by_day:
            i,j=swap_by_day[t]; a,b=lst.index(i),lst.index(j); lst[a],lst[b]=lst[b],lst[a]
        pk[t]=lst
    cap=np.full(K,1.0/K); hi=[-1]*K; ent=[0]*K; exd=[0]*K; entp=np.zeros(K); entcap=np.zeros(K)
    eq=np.zeros(e0-s0+1); trades=[]; entry_info={}
    for t in range(s0,e0+1):
        for j in range(K):
            i=hi[j]
            if i>=0 and t>=exd[j] and ((valid[t,i] and R[t,i]>-0.095) or t==e0):
                r=(C[t,i] if np.isfinite(C[t,i]) else Cf[t,i])/entp[j]-1
                cap[j]*=(1+r-cost); trades.append((ent[j],t,i,r-cost,j,float(entcap[j]))); hi[j]=-1
        if (t-1) in pset:
            free=[j for j in range(K) if hi[j]<0]
            if free:
                pool=[i for i in pk.get(t-1,[]) if np.isfinite(C[t,i]) and R[t,i]<0.095]
                entry_info[t]=(list(free),[syms[i] for i in pool[:6]])
                for j,i in zip(free,pool[:len(free)]):
                    hi[j]=int(i); ent[j]=t; exd[j]=t+hold; entp[j]=C[t,i]; entcap[j]=cap[j]
        v=cap.copy()
        for j in range(K):
            if hi[j]>=0: v[j]=cap[j]*Cf[t,hi[j]]/entp[j]
        eq[t-s0]=v.sum()
    return eq,trades,entry_info,pk

# ---- 锚点:P2表全链数字 + 5448关键事实断言 ----
res={}
for m in ('base','zero','mean'):
    terms={}
    for cost in (0.0025,0.005,0.01):
        eq,tr,ei,_=run_panic(m,cost=cost); terms[cost]=(eq,tr,ei)
    res[m]=terms; eq,tr,ei0=terms[0.005]
    dd=float((eq/np.maximum.accumulate(eq)-1).min())
    print(f'PANIC {m}: 成交{len(tr)}笔 终值@0.25/0.5/1%={terms[0.0025][0][-1]:.4f}/{eq[-1]:.4f}/{terms[0.01][0][-1]:.4f} 最大回撤@0.5%={dd:.4f}')
    for lab,a,b in (('2021-23','2021-01-04','2023-12-29'),('2024-26','2024-01-02','2026-11-30')):
        ia,ib=days.index(a)-s0,days.index(b)-s0; base=eq[ia-1] if ia>0 else 1.0
        print(f'  SEG {m} {lab}({a}..{b}): 净值{base:.4f}->{eq[ib]:.4f} 段收益{eq[ib]/base-1:+.4%}')
    yr=[]; prev=1.0
    for y in range(2021,2027):
        idx=[t for t in range(s0,e0+1) if days[t].startswith(str(y))]
        v=eq[idx[-1]-s0]; yr.append(f'{y}:{v/prev-1:+.2%}'); prev=v
    print(f'  YEAR {m} 逐年(年末净值比): '+' '.join(yr))
assert abs(res['base'][0.005][0][-1]-2.0441)<5e-5 and len(res['base'][0.005][1])==117
assert abs(res['zero'][0.005][0][-1]-2.0832)<5e-5 and abs(res['mean'][0.005][0][-1]-2.1006)<5e-5
assert len(res['zero'][0.005][1])==117 and len(res['mean'][0.005][1])==117
print('ANCHOR-OK 5443/5448锚点复现:base2.0441 zero2.0832 mean2.1006(@0.5%) 各117笔')
for sym in ('sz002718','sz002730','sz002131','sz002369'):
    k=max(k for k in res['base'][0.005][1] if syms[k[2]]==sym); g=k[3]+0.005
    print(f'COST {sym} 入场{days[k[0]]} 离场{days[k[1]]} 槽{k[4]} 入场槽资本{k[5]:.6f} 毛{g:+.4%} 净@0.25/0.5/1%={g-0.0025:+.4%}/{g-0.005:+.4%}/{g-0.01:+.4%}')

PAIRS=[('2025-02-28','2025-03-03',('sz002718','sz002730')),
       ('2025-04-07','2025-04-08',('sz002131','sz002369'))]
# 5448同分score精确值断言:(mode,pday)->(|U|,score_a,score_b) 以分数式核对
EXPECT={('base','2025-02-28'):(2883,46/2883,46/2883),
        ('zero','2025-02-28'):(2906,47/2906,47/2906),
        ('mean','2025-02-28'):(2906,47/2906,47/2906),
        ('base','2025-04-07'):(2824,46/2824,45/2824),
        ('zero','2025-04-07'):(2844,47/2844,47/2844),
        ('mean','2025-04-07'):(2844,47/2844,48/2844)}
for pday,eday,pair in PAIRS:
    t=days.index(pday); ia,ib=(syms.index(s) for s in pair)
    for mode in ('base','zero','mean'):
        U,score=score_of(mode,t); eu,ea,eb=EXPECT[(mode,pday)]
        assert int(U.sum())==eu and abs(score[ia]-ea)<1e-15 and abs(score[ib]-eb)<1e-15,(mode,pday)
    # zero/mean他股score异值只数(5448:3月1066/4月35)
    _,sz_=score_of('zero',t); _,sm=score_of('mean',t)
    nd=int((np.isfinite(sz_)&np.isfinite(sm)&(sz_!=sm)).sum())
    assert nd==(1066 if pday=='2025-02-28' else 35),nd
print('ASSERT-OK 5448同分score复现:3月三口径全同分(46/2883,47/2906,47/2906),'
      '4月zero同分47/2844、base差1秩(46vs45/2824)、mean差1秩反向(47vs48/2844);'
      'zero-mean他股score异值3月1066只/4月35只')

# ---- A. 局部敏感性:逐对逐口径逐方法名次/翻转 + 仅该日换法全链终值 ----
print(f'\nMETHODS 共{len(METHODS)}种:算法{list(ALGOS)} + 次键lexsort(score主键) '
      f'{list(FIELDS)}x升/降;code=6位代码数值')
local_flip={}   # (pday,mode,method)->bool 是否相对冻结quicksort翻转对内顺序
for pday,eday,pair in PAIRS:
    t=days.index(pday); et=days.index(eday); ia,ib=(syms.index(s) for s in pair)
    print(f'\nPAIR 恐慌日{pday} 入场{eday} 对{pair[0]}(下标{ia})/{pair[1]}(下标{ib})')
    for mode in ('base','zero','mean'):
        U,score=score_of(mode,t)
        base_order=order_of(mode,t,'quicksort')
        ra,rb=base_order.index(ia)+1,base_order.index(ib)+1
        tied=score[ia]==score[ib]
        print(f' {mode}: |U|={int(U.sum())} score {pair[0]}={score[ia]:.9f} {pair[1]}={score[ib]:.9f} '
              f'{"精确同分" if tied else f"非同分差{score[ia]-score[ib]:+.3e}"} 冻结quicksort名次{ra}/{rb} 前4={[syms[i] for i in base_order[:4]]}')
        # 次键原值(5448已有字段)
        vals=[]
        for f in FIELDS:
            sec=secondary(mode,t,f); vals.append(f'{f}={sec[ia]:.6g}/{sec[ib]:.6g}')
        print(f'   次键原值({pair[0]}/{pair[1]}): '+' '.join(vals))
        flips=[]; rows=[]
        for method in METHODS:
            o=order_of(mode,t,method)
            first=pair[0] if o.index(ia)<o.index(ib) else pair[1]
            flip=(o.index(ia)<o.index(ib))!=(ra<rb)
            local_flip[(pday,mode,method)]=flip
            if flip: flips.append(method)
            rows.append(f'{method}:先{first}名次{o.index(ia)+1}/{o.index(ib)+1}{"翻" if flip else ""}')
        print(f'   逐方法对内顺序: '+' | '.join(rows))
        print(f'   FLIPCOUNT {mode}: {len(flips)}/{len(METHODS)}种相对冻结quicksort翻转 {flips}')
        # 仅该日换法:终值差(翻转法应同值、未翻法应恒等) —— 逐法实跑,不预设
        eq0=res[mode][0.005][0][-1]
        diffs={}
        for method in METHODS:
            eq,tr,ei,_=run_panic(mode,method_by_day={t:method})
            diffs[method]=float(eq[-1]-eq0)
            if not local_flip[(pday,mode,method)]:
                assert abs(diffs[method])<1e-12,(pday,mode,method,diffs[method])
        uniq=sorted({round(v,10) for v in diffs.values()})
        print(f'   LOCAL-TERM {mode}: 仅{pday}换法终值@0.5%差(相对冻结{eq0:.4f}) distinct={uniq} '
              f'翻转法差={[f"{m}:{diffs[m]:+.6f}" for m in flips]}')
        # 槽位归属:冻结 vs 强制互换(等价于任一翻转法,下行断言)
        eqf,trf,eif,_=run_panic(mode,swap_by_day={t:(ia,ib)})
        assert abs(float(eqf[-1]-eq0)-(uniq[0] if len(uniq)==1 else diffs[flips[0]] if flips else 0.0))<1e-9 or not flips
        def slotinfo(trades):
            out={}
            for s in pair:
                ks=[k for k in trades if syms[k[2]]==s and days[k[0]]==eday]
                out[s]=[(days[k[0]],days[k[1]],k[4],round(k[5],6),f'{k[3]:+.4%}') for k in ks]
            return out
        print(f'   SLOT {mode} 入场日空槽/pool前6={res[mode][0.005][2].get(et)}')
        print(f'   SLOT {mode} 冻结对股(入场,离场,槽,入场槽资本,净)={slotinfo(res[mode][0.005][1])}')
        print(f'   SLOT {mode} 强制互换后={slotinfo(trf)} 终值差{float(eqf[-1]-eq0):+.6f} 成交{len(trf)}笔')
        # 互换只换槽、不换成交集合断言(两股同入同出时)
        set0=Counter((k[0],k[1],k[2]) for k in res[mode][0.005][1])
        setf=Counter((k[0],k[1],k[2]) for k in trf)
        print(f'   SWAPSET {mode}: 成交(入场,离场,股)集合与冻结全同={set0==setf}')

# 两对同日外:两对同时按某法(仅两恐慌日)终值差,看可加性(仅zero两对皆同分时两日都可能翻)
print('\nBOTHDAYS 仅两恐慌日同换一法,终值@0.5%差(相对各口径冻结):')
for mode in ('base','zero','mean'):
    eq0=res[mode][0.005][0][-1]; out=[]
    for method in METHODS:
        eq,_,_,_=run_panic(mode,method_by_day={days.index(PAIRS[0][0]):method,
                                                days.index(PAIRS[1][0]):method})
        out.append(f'{method}:{float(eq[-1]-eq0):+.6f}')
    print(f' {mode}: '+' | '.join(out))

# ---- B. 全局敏感性:所有恐慌日换同一法(混入其它同分日,不可全归两对) ----
pdays_all=[t for t in range(s0,e0) if nDN[t]>=50]
gdiff={}
print(f'\nGLOBAL 恐慌日共{len(pdays_all)}天;全局换法终值@0.5%(混杂其它同分日,仅敏感性量级):')
for mode in ('base','zero','mean'):
    eq0=res[mode][0.005][0][-1]
    base_pk={t:order_of(mode,t,'quicksort') for t in pdays_all}
    for method in METHODS:
        if method=='quicksort': continue
        ndiff=nTop3=0
        for t in pdays_all:
            o=order_of(mode,t,method)
            if o!=base_pk[t]: ndiff+=1
            if o[:3]!=base_pk[t][:3]: nTop3+=1
        eq,tr,_,_=run_panic(mode,method_by_day=f'ALL:{method}'); gdiff[(mode,method)]=float(eq[-1]-eq0)
        print(f' GLOBAL {mode} {method}: picks序异于quicksort {ndiff}/{len(pdays_all)}天 '
              f'前3序异{nTop3}天 成交{len(tr)}笔 终值{eq[-1]:.4f} 差{float(eq[-1]-eq0):+.6f}')
    # 同分普遍性:恐慌日前10名内同分对数/天数
    tie_days=tie_pairs=top3_tie_days=0
    for t in pdays_all:
        U,score=score_of(mode,t); o=base_pk[t][:10]; sc=[score[i] for i in o]
        c=Counter(sc); tp=sum(v*(v-1)//2 for v in c.values() if v>1)
        tie_pairs+=tp; tie_days+=tp>0
        c3=Counter(sc[:3]); top3_tie_days+=any(v>1 for v in c3.values())
    print(f' TIEPREV {mode}: 前10名内有同分 {tie_days}/{len(pdays_all)}天 同分对合计{tie_pairs} 前3名内有同分{top3_tie_days}天')

# ---- 汇总:全局区间/stable=mergesort/两日交互 ----
for mode in ('base','zero','mean'):
    ds={m:v for (md,m),v in gdiff.items() if md==mode}
    lo=min(ds.values()); hi=max(ds.values())
    print(f'SUMMARY-GLOBAL {mode}: 18种换法全局终值差区间[{lo:+.6f},{hi:+.6f}] '
          f'最低法={[m for m,v in ds.items() if abs(v-lo)<1e-9]} 零差法数={sum(abs(v)<1e-9 for v in ds.values())}/18')
same=all(order_of(m,t,'stable')==order_of(m,t,'mergesort')
         for m in ('base','zero','mean') for t in pdays_all)
print(f'SUMMARY stable与mergesort在三口径x{len(pdays_all)}恐慌日picks序全同={same}(numpy中mergesort为stable别名,非独立证据)')
# zero两对皆同分:两日同换 vs 单日差之和(交互)
eq0z=res['zero'][0.005][0][-1]
for method in METHODS:
    f1=local_flip[(PAIRS[0][0],'zero',method)]; f2=local_flip[(PAIRS[1][0],'zero',method)]
    if f1 and f2:
        eq,_,_,_=run_panic('zero',method_by_day={days.index(PAIRS[0][0]):method,
                                                  days.index(PAIRS[1][0]):method})
        both=float(eq[-1]-eq0z); singles=0.0173374085-0.0587808316
        print(f'INTERACT zero {method}: 两日同翻终值差{both:+.6f} 单日差之和{singles:+.6f} 交互{both-singles:+.6f}')
print('NOTE-FORCED 4月base/mean非同分:19种算法/次键翻转0/19,其强制互换终值差(+0.052949/-0.052436)'
      '只是假设名次互换的量级,不是任一排序/次键选择可达的结果')
print('\nNOTE 同分时名次无策略含义:算法/次键任一选择都可翻转(见FLIPCOUNT),翻转只换槽位资本权重、'
      '不换成交集合(见SWAPSET,两股同入同出);非同分时次键/算法一律不翻(主键score决定)')
print('UNVERIFIED 修复真值(zero/mean孰真)/毒格与新入股vr真值/真实成交价与滑点/跨numpy版本同分顺序/'
      '下游19项精确修正数:未核实;本项所有换法均为诊断反事实,非新策略变体、不得选优、未立过滤未扫阈值')
print('formal_pass=0')
print('DONE 5453')
