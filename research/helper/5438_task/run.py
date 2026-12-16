#!/usr/bin/env python3
"""5438 恐慌腿被换1笔构成审计(续5433):2024-01-23 sh605086->sz000609量比/收益差构成。
只审计,formal_pass=0。复用5433口径: v2面板,冻结恐慌腿(base/zero/mean三量比口径),
分解: (1)2024-01-22 score=r20分位+vr分位两分量及原始值/名次/池大小;
(2)sz000609毒格与V5/V60窗口内缺失构成(zero/mean分母差);
(3)入场2024-01-23/离场2024-02-06价格与逐日路径收益差,成本0.25/0.5/1%;
(4)终值差构成:离场日净值差 vs 终值差(后续同笔复利传导),及zero/mean终值差来源(槽位分配)。
未核实: 修复真值口径(zero/mean孰真)、真实成交价/滑点、毒格原始量真值,均明说不选优。"""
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

def vr_parts(mode):
    if mode=='base': src,den=np.where(valid,V,0.),valid.astype(float)
    elif mode=='zero': src,den=np.where(valid&np.isfinite(V),V,0.),valid.astype(float)
    else: src,den=np.where(valid&np.isfinite(V),V,0.),(valid&np.isfinite(V)).astype(float)
    cs,cn=np.cumsum(src,0),np.cumsum(den,0)
    V5=np.full_like(C,np.nan); V60=np.full_like(C,np.nan)
    V5[5:]=(cs[5:]-cs[:-5])/np.maximum(cn[5:]-cn[:-5],1)
    V60[60:]=(cs[60:]-cs[:-60])/np.maximum(cn[60:]-cn[:-60],1)
    with np.errstate(all='ignore'): vr=V5/V60
    return vr,V5,V60,cn
parts={m:vr_parts(m) for m in ('base','zero','mean')}
LD=valid&(R<=-0.095); nDN=(LD&~ISST&valid).sum(1)
def qrank(X,mask):
    out=np.full(N,np.nan); idx=np.where(mask&np.isfinite(X))[0]
    if len(idx): out[idx]=(np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
    return out
def picks(vr,e=e0):
    pdays=sorted(t for t in range(s0-1,e) if nDN[t]>=50); pk={}; sc={}
    for t in pdays:
        if t<s0: continue
        U=main&valid[t]&~ISST[t]&(Cf[t]>=3)&np.isfinite(r20[t])&np.isfinite(vr[t])
        score=np.where(U,qrank(r20[t],U)+qrank(vr[t],U),np.inf)
        pk[t]=[int(i) for i in np.argsort(score) if np.isfinite(score[i])]; sc[t]=score
    return pdays,pk,sc
def run_panic(vr,cost=0.005,K=3,hold=10):
    pdays,pk,_=picks(vr); pset=set(pdays)
    cap=np.full(K,1.0/K); hi=[-1]*K; ent=[0]*K; exd=[0]*K; entp=np.zeros(K)
    eq=np.zeros(e0-s0+1); trades=[]; slot_eq=np.zeros((e0-s0+1,K)); assign=[]
    for t in range(s0,e0+1):
        for j in range(K):
            i=hi[j]
            if i>=0 and t>=exd[j] and ((valid[t,i] and R[t,i]>-0.095) or t==e0):
                r=(C[t,i] if np.isfinite(C[t,i]) else Cf[t,i])/entp[j]-1
                cap[j]*=(1+r-cost); trades.append((ent[j],t,i,r-cost,j,cap[j])); hi[j]=-1
        if (t-1) in pset:
            free=[j for j in range(K) if hi[j]<0]
            if free:
                pool=[i for i in pk.get(t-1,[]) if np.isfinite(C[t,i]) and R[t,i]<0.095]
                for j,i in zip(free,pool[:len(free)]):
                    hi[j]=int(i); ent[j]=t; exd[j]=t+hold; entp[j]=C[t,i]
                    assign.append((t,int(i),j,cap[j]))
        v=cap.copy()
        for j in range(K):
            if hi[j]>=0: v[j]=cap[j]*Cf[t,hi[j]]/entp[j]
        eq[t-s0]=v.sum(); slot_eq[t-s0]=v
    return eq,trades,pk,slot_eq,assign

res={m:run_panic(parts[m][0]) for m in ('base','zero','mean')}
for m in res: print(f'PANIC {m}: 终值@0.5%={res[m][0][-1]:.4f} 成交{len(res[m][1])}笔')
assert abs(res['base'][0][-1]-2.0441)<5e-5 and len(res['base'][1])==117
bset={(a,i) for a,_,i,_,_,_ in res['base'][1]}
for m in ('zero','mean'):
    mset={(a,i) for a,_,i,_,_,_ in res[m][1]}
    print(f'DIFF {m}-base: base独有{[(days[a],syms[i]) for a,i in sorted(bset-mset)]} '
          f'修复独有{[(days[a],syms[i]) for a,i in sorted(mset-bset)]} 终值差{res[m][0][-1]-res["base"][0][-1]:+.4f}')
    assert len(bset-mset)==1 and len(mset-bset)==1

# ---- (1) 2024-01-22 score构成 ----
t22=days.index('2024-01-22'); t23=days.index('2024-01-23')
A=syms.index('sh605086'); B=syms.index('sz000609')
print(f'PANICDAY {days[t22]} 跌停家数nDN={nDN[t22]} 次日入场={days[t23]}')
for m in ('base','zero','mean'):
    vr=parts[m][0]; _,pk,sc=picks(vr)
    U=main&valid[t22]&~ISST[t22]&(Cf[t22]>=3)&np.isfinite(r20[t22])&np.isfinite(vr[t22])
    qr=qrank(r20[t22],U); qv=qrank(vr[t22],U)
    print(f'SCORE {m}: 池={U.sum()} Top5={[(syms[i],round(float(sc[t22][i]),4)) for i in pk[t22][:5]]}')
    for j,lab in ((A,'sh605086'),(B,'sz000609')):
        rank=pk[t22].index(j)+1 if j in pk[t22] else -1
        print(f'  {lab}: 名次={rank if rank>0 else "不在池"} r20={r20[t22,j]:+.4%} r20分位={qr[j]:.4f} '
              f'vr={vr[t22,j]:.4f} vr分位={qv[j]:.4f} score={sc[t22][j] if np.isfinite(sc[t22][j]) else float("nan"):.4f} '
              f'Cf={Cf[t22,j]:.2f} isST={bool(ISST[t22,j])} valid={bool(valid[t22,j])}')
# 分量差(zero口径,两股同池可比)
vr=parts['zero'][0]
U=main&valid[t22]&~ISST[t22]&(Cf[t22]>=3)&np.isfinite(r20[t22])&np.isfinite(vr[t22])
qr=qrank(r20[t22],U); qv=qrank(vr[t22],U)
print(f'GAP zero口径 sz000609-sh605086: score差={(qr[B]+qv[B])-(qr[A]+qv[A]):+.4f} '
      f'= r20分位差{qr[B]-qr[A]:+.4f} + vr分位差{qv[B]-qv[A]:+.4f}; '
      f'r20原始差{r20[t22,B]-r20[t22,A]:+.4%} vr原始差{vr[t22,B]-vr[t22,A]:+.4f}')

# ---- (2) 毒格与V5/V60窗口构成 ----
for j,lab in ((A,'sh605086'),(B,'sz000609')):
    pd=np.where(poison[:e0+1,j])[0]
    print(f'POISON {lab}: 毒格{len(pd)}格 日期={[days[t] for t in pd]}')
    for m in ('zero','mean'):
        _,V5,V60,cn=parts[m]
        # V5窗口=t22-4..t22, V60窗口=t22-59..t22(代码cs差分口径)
        print(f'  {m}: V5={V5[t22,j]:.1f}(分母{cn[t22,j]-cn[t22-5,j]:.0f}日) '
              f'V60={V60[t22,j]:.1f}(分母{cn[t22,j]-cn[t22-60,j]:.0f}日) vr={V5[t22,j]/V60[t22,j]:.4f}')
    w5=poison[t22-4:t22+1,j].sum(); w60=poison[t22-59:t22+1,j].sum()
    vf5=np.isfinite(V[t22-4:t22+1,j]).sum(); vf60=np.isfinite(V[t22-59:t22+1,j]).sum()
    print(f'  窗口内毒格: V5窗{w5}/5 V60窗{w60}/60; V有限日 V5窗{vf5}/5 V60窗{vf60}/60; '
          f'valid日 V5窗{valid[t22-4:t22+1,j].sum()}/5 V60窗{valid[t22-59:t22+1,j].sum()}/60')
print('NOTE sz000609首毒格2022-05-13(入场前仅此1格,其余6格在入场后),2024-01-22的V5/V60窗口内无毒格;'
      'base下vr为NaN纯因cumsum毒化传播(5428/5433),修复后vr由窗口内真实V算得;'
      'zero/mean若分母相同则vr相同,差仅来自分母计数口径(见上分母行)')

# ---- (3) 收益差构成:入场/离场/逐日路径 ----
tex=days.index('2024-02-06')
for j,lab in ((A,'sh605086'),(B,'sz000609')):
    gross=C[tex,j]/C[t23,j]-1
    print(f'TRADE {lab}: 入场{days[t23]}收盘={C[t23,j]:.2f}(当日涨跌{R[t23,j]:+.2%}) '
          f'离场{days[tex]}收盘={C[tex,j]:.2f} 毛收益={gross:+.4%} '
          f'净@0.25/0.5/1%={gross-0.0025:+.4%}/{gross-0.005:+.4%}/{gross-0.01:+.4%}')
gA=C[tex,A]/C[t23,A]-1; gB=C[tex,B]/C[t23,B]-1
print(f'RETDIFF sz000609-sh605086 毛收益差={gB-gA:+.4%} (成本同扣,净差同值); 两股同为深跌,差为跌幅差非方向差')
print('PATH 逐日收盘/累计毛收益:')
for t in range(t23,tex+1):
    print(f'  {days[t]} sh605086 C={Cf[t,A]:.2f} cum={Cf[t,A]/C[t23,A]-1:+.2%} | '
          f'sz000609 C={Cf[t,B]:.2f} cum={Cf[t,B]/C[t23,B]-1:+.2%} | 差={Cf[t,B]/C[t23,B]-Cf[t,A]/C[t23,A]:+.2%}')
# 槽位与资本
for m in ('base','zero','mean'):
    tr=[x for x in res[m][1] if x[0]==t23]
    asg=[x for x in res[m][4] if x[0]==t23]
    print(f'SLOT {m} 2024-01-23入场: {[(syms[i],f"槽{j}",round(float(c),4)) for _,i,j,c in asg]} '
          f'离场记录{[(days[b],syms[i],round(float(r),4),f"槽{j}",round(float(c),4)) for _,b,i,r,j,c in tr]}')

# ---- (4) 终值差构成:离场日差 vs 后续传导; zero/mean差来源 ----
for m in ('zero','mean'):
    eqb,eqm=res['base'][0],res[m][0]
    d_ex=eqm[tex-s0]-eqb[tex-s0]; d_fin=eqm[-1]-eqb[-1]
    print(f'TERMDECOMP {m}-base: 离场日{days[tex]}净值差={d_ex:+.4f}(占终值差{d_ex/d_fin:.1%}) 终值差={d_fin:+.4f} '
          f'后续传导放大={d_fin-d_ex:+.4f} 放大倍数={d_fin/d_ex:.3f}x '
          f'(离场后成交集合除被换笔外相同,差来自后续同笔在不同资本槽位的分配/权重重排+复利,见ASSIGN/DIFFJUMP)')
# zero vs mean:成交集合相同?槽位分配差?
zset={(a,i) for a,_,i,_,_,_ in res['zero'][1]}; mset={(a,i) for a,_,i,_,_,_ in res['mean'][1]}
print(f'ZEROMEAN 成交集合差: zero独有{[(days[a],syms[i]) for a,i in sorted(zset-mset)]} '
      f'mean独有{[(days[a],syms[i]) for a,i in sorted(mset-zset)]} 终值差={res["mean"][0][-1]-res["zero"][0][-1]:+.4f}')
za={(a,i):(j,round(float(c),6)) for a,i,j,c in res['zero'][4]}
ma={(a,i):(j,round(float(c),6)) for a,i,j,c in res['mean'][4]}
diff_assign=[(days[a],syms[i],za.get((a,i)),ma.get((a,i))) for a,i in sorted(set(za)|set(ma)) if za.get((a,i))!=ma.get((a,i))]
print(f'ZEROMEAN 入场槽位/入场资本不同笔数={len(diff_assign)} 前10={diff_assign[:10]}')
for m in ('zero','mean'):
    dd=np.diff(res[m][0]-res['base'][0]); idx=np.argsort(-np.abs(dd))[:5]
    print(f'DIFFJUMP {m}-base 净值差单日变化最大5日: '+', '.join(
        f'{days[s0+1+i]} {dd[i]:+.4f}(累计差{res[m][0][i+1]-res["base"][0][i+1]:+.4f})' for i in sorted(idx)))
ba={(a,i):(j,round(float(c),6)) for a,i,j,c in res['base'][4]}
for m,mp in (('zero',za),('mean',ma)):
    dd=[(days[a],syms[i]) for a,i in sorted(set(ba)&set(mp)) if ba[(a,i)][0]!=mp[(a,i)][0]]
    print(f'ASSIGN {m}-base 同笔不同槽位数={len(dd)} 首例={dd[:3]} 终局槽净值={np.round(res[m][3][-1],4)} base终局槽净值={np.round(res["base"][3][-1],4)}')
print('NOTE zero/mean终值差若成交集合相同,则来自同日多槽入场时股票到不同资本槽位的分配差'
      '(pool排序微差),非被换笔本身收益差;修复真值口径未核实,不得选优')
print('UNVERIFIED 修复真值(zero/mean孰真)/毒格原始量真值/真实成交价与滑点/下游19项精确修正数:未核实')
print('formal_pass=0')
print('DONE 5438')
