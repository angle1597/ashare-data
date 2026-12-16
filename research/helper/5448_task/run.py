#!/usr/bin/env python3
"""5448 恐慌腿同分排序翻转构成审计(续5443):2025-03-03/04-08两对同分score构成与排序键来源。
只审计,formal_pass=0,不改冻结、不扫阈值、不报过线。复用5443口径:v2面板,冻结恐慌腿(base/zero/mean),
score=qrank(r20,U)+qrank(vr,U),qrank=(argsort(argsort(x))+0.5)/|U|,picks=np.argsort(score)(默认quicksort)。
逐对拆:r20/vr原值与秩、秩和整数式、U扩张与新入者秩位贡献、毒格窗、排序键对照
(quicksort/stable/heapsort/U子集/lexsort次键)。未核实:修复真值、毒格原始量、真实成交价/滑点,明说。"""
import numpy as np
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
def qrank(X,mask,kind=None):
    out=np.full(N,np.nan); idx=np.where(mask&np.isfinite(X))[0]
    if len(idx):
        kw={} if kind is None else {'kind':kind}
        out[idx]=(np.argsort(np.argsort(X[idx],**kw),**kw)+0.5)/len(idx)
    return out
def universe(vr,t):
    return main&valid[t]&~ISST[t]&(Cf[t]>=3)&np.isfinite(r20[t])&np.isfinite(vr[t])
def score_of(mode,t):
    vr=parts[mode][0]; U=universe(vr,t)
    return U,np.where(U,qrank(r20[t],U)+qrank(vr[t],U),np.inf)
def picks(vr,e=e0):
    pdays=sorted(t for t in range(s0-1,e) if nDN[t]>=50); pk={}
    for t in pdays:
        if t<s0: continue
        U=universe(vr,t)
        score=np.where(U,qrank(r20[t],U)+qrank(vr[t],U),np.inf)
        pk[t]=[int(i) for i in np.argsort(score) if np.isfinite(score[i])]
    return pdays,pk
def run_panic(vr,cost=0.005,K=3,hold=10):
    pdays,pk=picks(vr); pset=set(pdays)
    cap=np.full(K,1.0/K); hi=[-1]*K; ent=[0]*K; exd=[0]*K; entp=np.zeros(K)
    eq=np.zeros(e0-s0+1); trades=[]
    for t in range(s0,e0+1):
        for j in range(K):
            i=hi[j]
            if i>=0 and t>=exd[j] and ((valid[t,i] and R[t,i]>-0.095) or t==e0):
                r=(C[t,i] if np.isfinite(C[t,i]) else Cf[t,i])/entp[j]-1
                cap[j]*=(1+r-cost); trades.append((ent[j],t,i,r-cost,j)); hi[j]=-1
        if (t-1) in pset:
            free=[j for j in range(K) if hi[j]<0]
            if free:
                pool=[i for i in pk.get(t-1,[]) if np.isfinite(C[t,i]) and R[t,i]<0.095]
                for j,i in zip(free,pool[:len(free)]):
                    hi[j]=int(i); ent[j]=t; exd[j]=t+hold; entp[j]=C[t,i]
        v=cap.copy()
        for j in range(K):
            if hi[j]>=0: v[j]=cap[j]*Cf[t,hi[j]]/entp[j]
        eq[t-s0]=v.sum()
    return eq,trades

# ---- 锚点 + P2表所需全链数字(三成本终值/回撤/两段/逐年) ----
res={}
for m in ('base','zero','mean'):
    terms={}
    for cost in (0.0025,0.005,0.01):
        eq,tr=run_panic(parts[m][0],cost=cost); terms[cost]=(eq,tr)
    res[m]=terms
    eq,tr=terms[0.005]
    dd=float((eq/np.maximum.accumulate(eq)-1).min())
    print(f'PANIC {m}: 成交{len(tr)}笔 终值@0.25/0.5/1%={terms[0.0025][0][-1]:.4f}/{eq[-1]:.4f}/{terms[0.01][0][-1]:.4f} 最大回撤@0.5%={dd:.4f}')
    for lab,a,b in (('2021-23','2021-01-04','2023-12-29'),('2024-26','2024-01-02','2026-11-30')):
        ia,ib=days.index(a)-s0,days.index(b)-s0
        base=eq[ia-1] if ia>0 else 1.0
        print(f'  SEG {m} {lab}({a}..{b}): 净值{base:.4f}->{eq[ib]:.4f} 段收益{eq[ib]/base-1:+.4%}')
    yr=[]
    prev=1.0
    for y in range(2021,2027):
        idx=[t for t in range(s0,e0+1) if days[t].startswith(str(y))]
        v=eq[idx[-1]-s0]; yr.append(f'{y}:{v/prev-1:+.2%}'); prev=v
    print(f'  YEAR {m} 逐年(年末净值比): '+' '.join(yr))
assert abs(res['base'][0.005][0][-1]-2.0441)<5e-5 and len(res['base'][0.005][1])==117
assert abs(res['zero'][0.005][0][-1]-2.0832)<5e-5 and abs(res['mean'][0.005][0][-1]-2.1006)<5e-5
print('ANCHOR-OK 5443锚点复现:base2.0441/117笔 zero2.0832 mean2.1006(@0.5%)')
for sym in ('sz002718','sz002730','sz002131','sz002369'):
    k=max(k for k in res['base'][0.005][1] if syms[k[2]]==sym); g=k[3]+0.005
    print(f'COST {sym} 入场{days[k[0]]} 离场{days[k[1]]} 毛{g:+.4%} 净@0.25/0.5/1%={g-0.0025:+.4%}/{g-0.005:+.4%}/{g-0.01:+.4%}')

# ---- 两对逐项构成 ----
PAIRS=[('2025-02-28','2025-03-03',('sz002718','sz002730')),
       ('2025-04-07','2025-04-08',('sz002131','sz002369'))]
for pday,eday,pair in PAIRS:
    t=days.index(pday)
    print(f'\nPAIR 恐慌日{pday} 入场{eday} 对{pair[0]}/{pair[1]} 数组下标{[syms.index(s) for s in pair]}')
    Us={}; scores={}
    for mode in ('base','zero','mean'):
        vr,V5,V60=parts[mode]; U,score=score_of(mode,t); Us[mode]=U; scores[mode]=score
        order=np.argsort(score)  # 冻结口径:默认quicksort(不稳定)
        print(f' {mode}: |U|={U.sum()} 前4={[syms[i] for i in order[:4]]}')
        for s in pair:
            i=syms.index(s)
            rr=int((U&(r20[t]<r20[t,i])).sum()); rv=int((U&(vr[t]<vr[t,i])).sum())
            tie_r=int((U&(r20[t]==r20[t,i])).sum()); tie_v=int((U&(vr[t]==vr[t,i])).sum())
            assert abs(score[i]-(rr+rv+1)/U.sum())<1e-15
            print(f'   {s}: r20={r20[t,i]:+.6f} 秩{rr}(同值{tie_r}只) vr={vr[t,i]:.6f} 秩{rv}(同值{tie_v}只) '
                  f'秩和{rr}+{rv}={rr+rv} score=({rr+rv}+1)/{U.sum()}={score[i]:.9f} 名次{list(order).index(i)+1} '
                  f'V5={V5[t,i]:.6g} V60={V60[t,i]:.6g} 收盘Cf={Cf[t,i]:.2f}')
        a,b=(syms.index(s) for s in pair)
        print(f'   PAIRDIFF {mode}: score差({pair[0]}-{pair[1]})={score[a]-score[b]:+.3e} '
              f'={"精确同分" if score[a]==score[b] else "非同分"}')
    # 对股自身毒格窗(两股原值跨口径不变的核对)
    for s in pair:
        i=syms.index(s)
        pz5=[days[r] for r in range(t-4,t+1) if poison[r,i]]
        pz60=[days[r] for r in range(t-59,t+1) if poison[r,i]]
        vrs=[parts[m][0][t,i] for m in ('base','zero','mean')]
        print(f'  POISON {s}: V5窗毒格{pz5} V60窗毒格{pz60} vr三口径={[round(float(x),9) for x in vrs]} '
              f'{"全同" if vrs[0]==vrs[1]==vrs[2] else "不同"} r20三口径同值(与vr无关)')
    # U扩张分解:新入者与秩位贡献
    for mode in ('zero','mean'):
        ent=np.where(Us[mode]&~Us['base'])[0]; ex=np.where(Us['base']&~Us[mode])[0]
        common=Us['base']&Us[mode]
        dv=np.abs(parts[mode][0][t]-parts['base'][0][t])
        print(f'  UEXPAND {mode}-base: 新入{len(ent)}只 退出{len(ex)}只 共同{common.sum()}只中vr改值{int((common&(dv>0)).sum())}只')
        for s in pair:
            i=syms.index(s)
            for name,Xb,Xm in (('r20',r20[t],r20[t]),('vr',parts['base'][0][t],parts[mode][0][t])):
                rb=int((Us['base']&(Xb<Xb[i])).sum()); rm=int((Us[mode]&(Xm<Xm[i])).sum())
                below=[syms[j] for j in ent if Xm[j]<Xm[i]]
                cshift=int((common&(Xm<Xm[i])).sum())-int((common&(Xb<Xb[i])).sum())
                print(f'    {s} {name}秩{rb}->{rm}({rm-rb:+d})=新入者居下{len(below)}{below}+共同股相对移位{cshift:+d}')
    # zero vs mean:U与对股score是否同、他股score差多少
    zdiff=np.where(np.isfinite(scores['zero'])&np.isfinite(scores['mean'])&(scores['zero']!=scores['mean']))[0]
    print(f'  ZEROMEAN |U|同={Us["zero"].sum()==Us["mean"].sum()} U集合全同={bool((Us["zero"]==Us["mean"]).all())} '
          f'对股score差={[float(scores["zero"][syms.index(s)]-scores["mean"][syms.index(s)]) for s in pair]} '
          f'全市场score异值{len(zdiff)}只')
    # 排序键对照:同score数组换排序算法/次键,看对内顺序
    for mode in ('base','zero','mean'):
        score=scores[mode]; vr=parts[mode][0]
        outs={}
        for kind in ('quicksort','stable','heapsort'):
            o=np.argsort(score,kind=kind); outs[kind]=[syms[i] for i in o[:4]]
        idx=np.where(Us[mode])[0]; outs['U子集quicksort']=[syms[i] for i in idx[np.argsort(score[idx])][:4]]
        for name,sec in (('r20',r20[t]),('vr',vr[t]),('下标',np.arange(N,dtype=float))):
            o=np.lexsort((sec,score)); outs[f'lex+{name}']=[syms[i] for i in o[:4]]
        # qrank内部改stable:score是否变
        U=Us[mode]
        sc_st=np.where(U,qrank(r20[t],U,'stable')+qrank(vr[t],U,'stable'),np.inf)
        outs['qrank-stable后quicksort']=[syms[i] for i in np.argsort(sc_st)[:4]]
        print(f'  SORTKEY {mode}: '+' | '.join(f'{k}={v}' for k,v in outs.items()))
        print(f'    qrank改stable后对股score差变化={[float(sc_st[syms.index(s)]-score[syms.index(s)]) for s in pair]}')

print('\nNOTE score=(r20秩+vr秩+1)/|U|为整数秩和式:同分 <=> 秩和相等,与原值距离无关;'
      '冻结picks=np.argsort(score)默认quicksort不稳定,同分顺序由全数组值分布的划分路径决定,无次键')
print('UNVERIFIED 修复真值(zero/mean孰真)/毒格原始量真值/真实成交价与滑点/下游19项精确修正数:未核实;'
      'stable/lexsort等仅作排序键对照诊断,非新策略变体、未跑全链终值')
print('formal_pass=0')
print('DONE 5448')
