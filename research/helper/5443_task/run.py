#!/usr/bin/env python3
"""5443 恐慌腿槽位重排传导构成审计(续5438):被换后后续槽位分配重排逐笔传导与反号路径。
只审计,formal_pass=0,不改冻结。复用5433/5438口径:v2面板,冻结恐慌腿(base/zero/mean)。
先断言复现5438锚点,再逐笔追踪:成交增/删/换集合、共同成交的槽位/入场资本差异、
重排事件的score名次源头、每槽终局log比的独占成交log贡献分解(精确求和)、
总终值log比的槽位LMDI分解、净值差D=修复-base的反号区间与关键时点。
未核实:修复真值口径(zero/mean孰真)、真实成交价/滑点、毒格原始量真值,明说不选优。"""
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
pk_sc={m:picks(parts[m][0])[1:] for m in ('base','zero','mean')}

# ---- 锚点断言(5438) ----
tex=days.index('2024-02-06'); t23=days.index('2024-01-23')
for m in res: print(f'PANIC {m}: 终值@0.5%={res[m][0][-1]:.4f} 成交{len(res[m][1])}笔')
assert abs(res['base'][0][-1]-2.0441)<5e-5 and len(res['base'][1])==117
assert abs(res['zero'][0][-1]-2.0832)<5e-5 and abs(res['mean'][0][-1]-2.1006)<5e-5
def tmap(m): return {(a,i):(b,r,j,c) for a,b,i,r,j,c in res[m][1]}   # (入场,股)->(离场,净收益,槽,离场后槽资本)
def amap(m): return {(a,i):(j,c) for a,i,j,c in res[m][4]}          # (入场,股)->(槽,入场资本)
B,BA=tmap('base'),amap('base')
for m,share in (('zero',8.0),('mean',5.5)):
    M=tmap(m); d_ex=res[m][0][tex-s0]-res['base'][0][tex-s0]; d_fin=res[m][0][-1]-res['base'][0][-1]
    print(f'ANCHOR {m}-base: base独有{[(days[a],syms[i]) for a,i in sorted(set(B)-set(M))]} '
          f'修复独有{[(days[a],syms[i]) for a,i in sorted(set(M)-set(B))]} 终值差{d_fin:+.4f} '
          f'离场日{days[tex]}直接差{d_ex:+.4f} 占终值差{d_ex/d_fin:.1%}')
    assert [(days[a],syms[i]) for a,i in sorted(set(B)-set(M))]==[('2024-01-23','sh605086')]
    assert [(days[a],syms[i]) for a,i in sorted(set(M)-set(B))]==[('2024-01-23','sz000609')]
    assert round(100*d_ex/d_fin,1)==share
print('ANCHOR-OK 5438锚点复现:base2.0441/117笔,两修复各仅差2024-01-23 sh605086->sz000609,直接差占8.0%/5.5%')

# ---- (1) 成交增/删/换与共同成交差异 ----
for m in ('zero','mean'):
    M,MA=tmap(m),amap(m); common=set(B)&set(M)
    exitdiff=[k for k in common if B[k][0]!=M[k][0]]
    retdiff=max(abs(B[k][1]-M[k][1]) for k in common)
    slotdiff=sorted(k for k in common if B[k][2]!=M[k][2])
    capdiff=[k for k in common if abs(MA[k][1]-BA[k][1])>1e-9]
    same_slot_capdiff=[k for k in capdiff if B[k][2]==M[k][2]]
    mx=max(common,key=lambda k:abs(MA[k][1]-BA[k][1]))
    print(f'SETDIFF {m}-base: 共同{len(common)}笔 删1笔sh605086/增1笔sz000609(2024-01-23入,同2024-02-06离) '
          f'共同笔离场日不同{len(exitdiff)}笔 净收益差max={retdiff:.2e} '
          f'同笔不同槽{len(slotdiff)}笔={[(days[a],syms[i],f"槽{B[(a,i)][2]}->槽{M[(a,i)][2]}") for a,i in slotdiff]}')
    print(f'CAPDIFF {m}-base: 共同笔入场资本不同{len(capdiff)}笔(其中同槽{len(same_slot_capdiff)}笔,'
          f'>0.01共{sum(abs(MA[k][1]-BA[k][1])>0.01 for k in common)}笔) 首例{days[min(capdiff)[0]]} {syms[min(capdiff)[1]]} '
          f'base槽{BA[min(capdiff)][0]}/{BA[min(capdiff)][1]:.4f} {m}槽{MA[min(capdiff)][0]}/{MA[min(capdiff)][1]:.4f}; '
          f'最大差{days[mx[0]]} {syms[mx[1]]} base槽{BA[mx][0]}/{BA[mx][1]:.4f} {m}槽{MA[mx][0]}/{MA[mx][1]:.4f} 差{MA[mx][1]-BA[mx][1]:+.4f}')
    assert len(common)==116 and not exitdiff and retdiff==0.0
assert [(days[a],syms[i]) for a,i in sorted(k for k in set(B)&set(tmap('zero')) if B[k][2]!=tmap('zero')[k][2])]== \
    [('2025-03-03','sz002718'),('2025-03-03','sz002730'),('2025-04-08','sz002131'),('2025-04-08','sz002369')]
assert [(days[a],syms[i]) for a,i in sorted(k for k in set(B)&set(tmap('mean')) if B[k][2]!=tmap('mean')[k][2])]== \
    [('2025-04-08','sz002131'),('2025-04-08','sz002369')]

# ---- (2) 重排事件逐笔:score名次源头/槽资本/收益/D时点 ----
for m in ('zero','mean'):
    M,MA=tmap(m),amap(m); D=res[m][0]-res['base'][0]
    ev=sorted({a for a,i in set(B)&set(M) if B[(a,i)][2]!=M[(a,i)][2]})
    for a in ev:
        keys=sorted(k for k in BA if k[0]==a); ex=sorted({B[k][0] for k in keys})
        print(f'REASSIGN {m} 入场{days[a]}(恐慌日{days[a-1]}定score) 离场{[days[t] for t in ex]} '
              f'D前日{D[a-1-s0]:+.4f} 入场日{D[a-s0]:+.4f} 离场日{[(days[t],round(float(D[t-s0]),4)) for t in ex]}')
        for k in keys:
            i=k[1]; line=f'  {syms[i]}: '
            for lab in ('base',m):
                pk,sc=pk_sc[lab]; rank=pk[a-1].index(i)+1 if i in pk[a-1] else -1
                line+=f'{lab}名次{rank}/score{sc[a-1][i]:.9f} '
            line+=(f'| base槽{BA[k][0]}资本{BA[k][1]:.4f} {m}槽{MA[k][0]}资本{MA[k][1]:.4f} '
                   f'| 净收益@0.5%={B[k][1]:+.4%} log(1+r)={np.log1p(B[k][1]):+.4f} 离场{days[B[k][0]]}')
            print(line)
        pair=[k[1] for k in keys if B[k][2]!=M[k][2]]
        for lab in ('base',m):
            pk,sc=pk_sc[lab]
            print(f'  PAIRSCORE {lab} 重排对{syms[pair[0]]}-{syms[pair[1]]} score差={sc[a-1][pair[0]]-sc[a-1][pair[1]]:+.3e} '
                  f'名次{pk[a-1].index(pair[0])+1}/{pk[a-1].index(pair[1])+1}')
        # 入场->离场D变化的逐槽分解(槽标记净值差变化)
        for t in ex:
            sd0=res[m][3][a-1-s0]-res['base'][3][a-1-s0]; sd1=res[m][3][t-s0]-res['base'][3][t-s0]
            print(f'  SLOTD {m} {days[a-1]}->{days[t]}: 逐槽差变化{np.round(sd1-sd0,4)} 合计{sd1.sum()-sd0.sum():+.4f} '
                  f'(槽差 {np.round(sd0,4)} -> {np.round(sd1,4)})')

# ---- (3) 每槽终局log分解:独占成交log贡献精确求和;总log的LMDI槽分解 ----
for m in ('zero','mean'):
    M=tmap(m); Eb,Em=res['base'][0][-1],res[m][0][-1]
    L=(Em-Eb)/np.log(Em/Eb)  # 对数均值:log(Em/Eb)=(Em-Eb)/L,逐槽贡献=槽差/L精确求和
    print(f'TOTALLOG {m}-base: log(终值比)={np.log(Em/Eb):+.4f} 终值差{Em-Eb:+.4f} 对数均值L={L:.4f}')
    tot=0.0
    for j in range(3):
        fb, fm = res['base'][3][-1,j], res[m][3][-1,j]
        eM=sorted(k for k in M if M[k][2]==j and not(k in B and B[k][2]==j))
        eB=sorted(k for k in B if B[k][2]==j and not(k in M and M[k][2]==j))
        s=sum(np.log1p(M[k][1]) for k in eM)-sum(np.log1p(B[k][1]) for k in eB)
        assert abs(s-np.log(fm/fb))<1e-9, (m,j,s,np.log(fm/fb))
        tot+=(fm-fb)/L
        print(f'SLOTLOG {m} 槽{j}: base终局{fb:.4f} {m}终局{fm:.4f} 差{fm-fb:+.4f} log比{np.log(fm/fb):+.4f} '
              f'LMDI总log贡献{(fm-fb)/L:+.4f}')
        for k in eM: print(f'  +独占({m}槽{j}) {days[k[0]]} {syms[k[1]]} 离场{days[M[k][0]]} 净{M[k][1]:+.4%} log贡献{np.log1p(M[k][1]):+.4f}')
        for k in eB: print(f'  -独占(base槽{j}) {days[k[0]]} {syms[k[1]]} 离场{days[B[k][0]]} 净{B[k][1]:+.4%} log贡献{-np.log1p(B[k][1]):+.4f}')
        if not eM and not eB: print(f'  (槽{j}两口径成交序列完全相同,log比=0)')
    assert abs(tot-np.log(Em/Eb))<1e-9
    print(f'TOTALLOG-CHECK {m}: 逐槽LMDI贡献和={tot:+.4f}=log(终值比);逐槽独占log贡献和=各槽log比(断言过)')

# ---- (4) 反号路径与关键时点 ----
for m in ('zero','mean'):
    D=res[m][0]-res['base'][0]
    sgn=np.sign(np.where(np.abs(D)<1e-12,0,D)); ints=[]; st=0
    for t in range(1,len(sgn)):
        if sgn[t]!=sgn[st]: ints.append((st,t-1,int(sgn[st]))); st=t
    ints.append((st,len(sgn)-1,int(sgn[st])))
    print(f'SIGN {m}-base: 负差{(D<-1e-12).sum()}日 正差{(D>1e-12).sum()}日 '
          f'最小{D.min():+.4f}@{days[s0+int(D.argmin())]} 最大{D.max():+.4f}@{days[s0+int(D.argmax())]} 终值差{D[-1]:+.4f}')
    for a,b,s in ints:
        if s!=0: print(f'  {"正" if s>0 else "负"}区间 {days[s0+a]}..{days[s0+b]} ({b-a+1}日) D {D[a]:+.4f}->{D[b]:+.4f}')
    ck=['2024-02-06','2025-02-28','2025-03-03','2025-03-13','2025-03-17','2025-04-07','2025-04-08',
        '2025-04-11','2025-04-22','2025-12-01','2025-12-02','2026-06-30','2026-07-13','2026-11-30']
    print(f'CHECKPOINT {m}-base D: '+', '.join(f'{c} {D[days.index(c)-s0]:+.4f}' for c in ck))
    # 最后一次重排离场后:槽序列不再分叉,逐槽差随该槽后续标记净值同比例演化
    t1=days.index('2025-04-22')
    sd=res[m][3][t1-s0]-res['base'][3][t1-s0]; sdf=res[m][3][-1]-res['base'][3][-1]
    print(f'POST {m} 2025-04-22后无新槽位分叉: 逐槽差{np.round(sd,4)}->终局{np.round(sdf,4)} '
          f'逐槽base标记增长倍数{np.round(res["base"][3][-1]/res["base"][3][t1-s0],4)} D {D[t1-s0]:+.4f}->{D[-1]:+.4f}')
assert (res['zero'][0]-res['base'][0]<-1e-12).sum()==319
assert (res['mean'][0]-res['base'][0]<-1e-12).sum()==3

# ---- (5) zero vs mean:成交全同,仅2025-03-03一对槽位互换 ----
Z,M=tmap('zero'),tmap('mean')
zd=sorted(k for k in set(Z)&set(M) if Z[k][2]!=M[k][2])
print(f'ZEROMEAN 成交集合差0笔 同笔不同槽{len(zd)}笔={[(days[a],syms[i],f"zero槽{Z[(a,i)][2]}->mean槽{M[(a,i)][2]}") for a,i in zd]} '
      f'终值差mean-zero={res["mean"][0][-1]-res["zero"][0][-1]:+.4f} '
      f'逐槽终局差{np.round(res["mean"][3][-1]-res["zero"][3][-1],4)}')
for sym in ('sz002718','sz002730','sz002131','sz002369'):
    k=max(k for k in B if syms[k[1]]==sym); g=B[k][1]+0.005
    print(f'COST {sym} 入场{days[k[0]]} 毛{g:+.4%} 净@0.25/0.5/1%={g-0.0025:+.4%}/{g-0.005:+.4%}/{g-0.01:+.4%}')
print('NOTE 传导源头是score排序微差使同日入场两股互换空槽顺序(见REASSIGN名次),非资本本身;'
      '资本差决定互换的损益量级(高收益股落入大/小资本槽),此后逐槽差随该槽后续同笔交易复利演化')
print('UNVERIFIED 修复真值(zero/mean孰真)/毒格原始量真值/真实成交价与滑点/下游19项精确修正数:未核实;'
      '逐笔log贡献为账面分解,非因果归因的唯一方式(总log逐槽LMDI为精确分解,槽内逐笔为log比精确分解)')
print('formal_pass=0')
print('DONE 5443')
