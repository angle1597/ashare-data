#!/usr/bin/env python3
"""5433 v2毒化206只影响核查(续5428):19项同式v2结论逐项判定,只审计,formal_pass=0。
方法:复现v2毒化206只;核19项run.py的vr/csV/U/score行是否同一恐慌腿引擎且vr无其他用途;
按2031冻结恐慌腿原样重跑base,断言终值2.0441;反事实量比NaN安全修复zero/mean(同5423口径:
zero=V缺失按0计分子分母计valid日,mean=分母只计V有限日),比池/Top3/Top10/实际成交/终值。
不重跑19项各自下游分析(组合/分解/随机对照),其精确修正数标未核实;不扫阈值、不报过线。"""
import os, re, hashlib
from collections import Counter
import numpy as np

WS = '/home/hatch/workspace'; W = f'{WS}/18w-work'
ITEMS = [2031,2036,2041,2046,2051,2056,2061,2066,2076,2081,2086,2087,2088,2089,2090,2091,2092,2109,2112]
d = np.load(f'{W}/data/cache_full5_v2.npz', allow_pickle=True)
O,C,H,L,V = [d[k].astype(float) for k in 'OCHLV']
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
bs=np.load(f'{W}/bs_aligned_v2.npz',allow_pickle=True); ISST=bs['isST'].astype(bool)
T,N=C.shape
main=np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; valid=np.isfinite(C)&~bad
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
s0=days.index('2021-01-04'); e0=days.index('2026-11-30')
poison=valid&~np.isfinite(V)
first=np.full(N,-1)
for j in range(N):
    w=np.where(poison[:e0+1,j])[0]
    if len(w): first[j]=w[0]
hit=first>=0
print(f'PANEL v2 {days[0]}..{days[-1]} T={T} N={N} main={main.sum()} 窗口{days[s0]}..{days[e0]}')
print(f'POISON 截止2026-11-30 毒格={poison[:e0+1].sum()} 涉及={hit.sum()}只(主板{main[hit].sum()}) '
      f'首次年分布 '+' '.join(f'{y}={c}' for y,c in sorted(Counter(days[first[j]][:4] for j in np.where(hit)[0]).items())))
e8=days.index('2026-12-08')
print(f'POISON 截止2026-12-08(2087窗口) 毒格={poison[:e8+1].sum()} 涉及={poison[:e8+1].any(0).sum()}只')
assert hit.sum()==206 and poison[:e0+1].sum()==3098

def vr_of(mode):
    if mode=='base': src,den=np.where(valid,V,0.),valid.astype(float)
    elif mode=='zero': src,den=np.where(valid&np.isfinite(V),V,0.),valid.astype(float)
    else: src,den=np.where(valid&np.isfinite(V),V,0.),(valid&np.isfinite(V)).astype(float)
    cs,cn=np.cumsum(src,0),np.cumsum(den,0)
    V5=np.full_like(C,np.nan); V60=np.full_like(C,np.nan)
    V5[5:]=(cs[5:]-cs[:-5])/np.maximum(cn[5:]-cn[:-5],1)
    V60[60:]=(cs[60:]-cs[:-60])/np.maximum(cn[60:]-cn[:-60],1)
    with np.errstate(all='ignore'): return V5/V60
vrs={m:vr_of(m) for m in ('base','zero','mean')}
LD=valid&(R<=-0.095); nDN=(LD&~ISST&valid).sum(1)

def qrank(X,mask):
    out=np.full(N,np.nan); idx=np.where(mask&np.isfinite(X))[0]
    if len(idx): out[idx]=(np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
    return out

def picks(vr,e):
    pdays=sorted(t for t in range(s0-1,e) if nDN[t]>=50); pk={}; scores={}
    for t in pdays:
        if t<s0: continue
        U=main&valid[t]&~ISST[t]&(Cf[t]>=3)&np.isfinite(r20[t])&np.isfinite(vr[t])
        score=np.where(U,qrank(r20[t],U)+qrank(vr[t],U),np.inf)
        pk[t]=[int(i) for i in np.argsort(score) if np.isfinite(score[i])]; scores[t]=score
    return pdays,pk,scores

def run_panic(vr,e,cost=0.005,K=3,hold=10):
    pdays,pk,_=picks(vr,e); pset=set(pdays)
    cap=np.full(K,1.0/K); hi=[-1]*K; ent=[0]*K; exd=[0]*K; entp=np.zeros(K)
    eq=np.zeros(e-s0+1); trades=[]
    for t in range(s0,e+1):
        for j in range(K):
            i=hi[j]
            if i>=0 and t>=exd[j] and ((valid[t,i] and R[t,i]>-0.095) or t==e):
                r=(C[t,i] if np.isfinite(C[t,i]) else Cf[t,i])/entp[j]-1
                cap[j]*=(1+r-cost); trades.append((ent[j],t,i,r-cost)); hi[j]=-1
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
    return eq,trades,pk

# 恐慌日被排除的本可入U者(毒化且修复后vr有限)
panic=[t for t in range(s0,e0) if nDN[t]>=50]
excl=[]; distinct=set(); by_year={}
for t in panic:
    other=main&valid[t]&~ISST[t]&(Cf[t]>=3)&np.isfinite(r20[t])
    ex=other&~np.isfinite(vrs['base'][t])&np.isfinite(vrs['zero'][t])
    excl.append(int(ex.sum())); distinct.update(np.where(ex)[0].tolist())
    by_year.setdefault(days[t][:4],[]).append(int(ex.sum()))
print(f'EXCL 恐慌日{len(panic)}天({days[panic[0]]}..{days[panic[-1]]}) 本可入U却因毒化被排除: '
      f'中位{np.median(excl):.0f}/日 均值{np.mean(excl):.2f} 最大{max(excl)} 股票-日{sum(excl)} '
      f'涉及不同股票{len(distinct)}只(206只中{206-len(distinct)}只从未在恐慌日满足其他U条件) 有排除天数{sum(x>0 for x in excl)}')
print('EXCL 逐年中位/日 '+' '.join(f'{y}={np.median(v):.0f}(n={len(v)})' for y,v in sorted(by_year.items())))
excl_all=[]; distinct_all=set()
for t in range(s0,e0+1):
    other=main&valid[t]&~ISST[t]&(Cf[t]>=3)&np.isfinite(r20[t])
    ex=other&~np.isfinite(vrs['base'][t])&np.isfinite(vrs['zero'][t])
    excl_all.append(int(ex.sum())); distinct_all.update(np.where(ex)[0].tolist())
print(f'EXCL 全窗口{e0-s0+1}日: 中位{np.median(excl_all):.0f}/日 最大{max(excl_all)} 股票-日{sum(excl_all)} 涉及不同股票{len(distinct_all)}只')

def stats(eq):
    ext=np.concatenate([[1.],eq]); dd=(ext/np.maximum.accumulate(ext)-1).min()
    yrs=[]
    for y in range(2021,2027):
        idx=[i for i in range(s0,e0+1) if int(days[i][:4])==y]
        base=eq[idx[0]-s0-1] if idx[0]>s0 else 1.0; yrs.append(eq[idx[-1]-s0]/base)
    seg=[]
    for y0,y1 in [(2021,2023),(2024,2026)]:
        idx=[i for i in range(s0,e0+1) if y0<=int(days[i][:4])<=y1]
        base=eq[idx[0]-s0-1] if idx[0]>s0 else 1.0; seg.append(eq[idx[-1]-s0]/base)
    return dd,yrs,seg

res={}
for mode in ('base','zero','mean'):
    terms={}
    for cost in (0.0025,0.005,0.01):
        eq,tr,pk=run_panic(vrs[mode],e0,cost); terms[cost]=eq[-1]
        if cost==0.005: res[mode]=(eq,tr,pk)
    eq,tr,pk=res[mode]; dd,yrs,seg=stats(eq)
    print(f'PANIC {mode}: 终值@0.25/0.5/1%={terms[0.0025]:.4f}/{terms[0.005]:.4f}/{terms[0.01]:.4f} '
          f'成交{len(tr)}笔 池中位{np.median([len(v) for v in pk.values()]):.1f}/恐慌日 maxDD={dd:.4f} '
          f'两段{seg[0]:.4f}/{seg[1]:.4f} 逐年'+'/'.join(f'{y:.4f}' for y in yrs))
assert abs(res['base'][0][-1]-2.0441)<5e-5 and len(res['base'][1])==117, 'base锚点复现失败'
print('ASSERT OK: base恐慌腿终值2.0441/成交117笔与2031锚点一致;206只/3098格与5428一致')
btr={(a,c):(x,r) for a,x,c,r in res['base'][1]}
for mode in ('zero','mean'):
    eq,tr,pk=res[mode]; mtr={(a,c):(x,r) for a,x,c,r in tr}
    print(f'DIFF {mode}-base: 终值差{ eq[-1]-res["base"][0][-1]:+.4f}({eq[-1]/res["base"][0][-1]-1:+.4%}) '
          f'成交差 base独有{[(days[a],syms[c],days[btr[(a,c)][0]],round(btr[(a,c)][1],4)) for a,c in sorted(set(btr)-set(mtr))]} '
          f'修复独有{[(days[a],syms[c],days[mtr[(a,c)][0]],round(mtr[(a,c)][1],4)) for a,c in sorted(set(mtr)-set(btr))]} '
          f'Top3集不同恐慌日{sum(1 for t in pk if set(pk[t][:3])!=set(res["base"][2][t][:3]))}/{len(pk)} '
          f'Top10集不同{sum(1 for t in pk if set(pk[t][:10])!=set(res["base"][2][t][:10]))}/{len(pk)}')
# 被换入股毒化证据
for sym in ('sz000609','sh605086'):
    j=syms.index(sym)
    print(f'SWAP {sym}: 首次毒格={days[first[j]] if first[j]>=0 else "无"} 毒格数={poison[:e0+1,j].sum()}')
t22=days.index('2024-01-22')
for mode in ('base','zero','mean'):
    _,pk,sc=picks(vrs[mode],e0)
    print(f'SWAP 2024-01-22 {mode} Top5={[(syms[i],round(float(sc[t22][i]),4)) for i in pk[t22][:5]]}')
# 2087窗口(至2026-12-08)
for mode in ('base','zero','mean'):
    eq,tr,pk=run_panic(vrs[mode],e8)
    print(f'PANIC2087 {mode}: 至2026-12-08终值@0.5%={eq[-1]:.4f} 成交{len(tr)}笔 恐慌日{len(pk)}')
# 2089/2109随机池poolpan(R<0.095)池大小差:恐慌日口径
diffs=[]
for t in panic:
    pb=(main&valid[t]&~ISST[t]&(Cf[t]>=3)&(R[t]<0.095)&np.isfinite(r20[t])&np.isfinite(vrs['base'][t])).sum()
    pz=(main&valid[t]&~ISST[t]&(Cf[t]>=3)&(R[t]<0.095)&np.isfinite(r20[t])&np.isfinite(vrs['zero'][t])).sum()
    diffs.append(int(pz-pb))
print(f'POOLPAN 2089/2109随机池恐慌日: 修复后池增中位{np.median(diffs):.0f}只/日 最大{max(diffs)} (下游p值/分位精确影响未核实,未重跑随机对照)')

# ---------- 19项逐项代码证据 ----------
CORE=['csV=np.cumsum(np.where(valid,V,0.),axis=0)','vr=V5/V60',
      'U=main&valid[t]&~ISST[t]&(Cf[t]>=3)&np.isfinite(r20[t])&np.isfinite(vr[t])',
      'score=np.where(U,qrank_day(r20[t],U)+qrank_day(vr[t],U),np.inf)']
for n in ITEMS:
    run=open(f'{WS}/{n}_task/run.py',errors='ignore').read()
    rep=open(f'{WS}/{n}_task/report.md',errors='ignore').read() if os.path.exists(f'{WS}/{n}_task/report.md') else ''
    title=rep.splitlines()[0].lstrip('# ').strip()[:60] if rep else '未核实(无report)'
    core_ok=all(any(c in l for l in run.splitlines()) for c in CORE)
    vr_lines=[l.strip() for l in run.splitlines() if re.search(r'\bvr\b|csV',l)]
    extra_pool='poolpan' in run
    win='至2026-12-08' if n==2087 else '2021-01-04..2026-11-30'
    verdict='受影响(小):同恐慌腿1/117笔被换,终值+0.0392~+0.0565;下游精确数未核实'
    if n==2087: verdict='受影响(小):窗口至12-08毒化207只,同1笔被换(120笔中);下游精确数未核实'
    if extra_pool: verdict+=';另随机池poolpan含vr有限门,池增中位见POOLPAN,p值影响未核实'
    print(f'ITEM {n} [{verdict}] core4行齐={core_ok} vr相关行={len(vr_lines)} 窗口={win} poolpan={extra_pool} :: {title}')
    assert core_ok, f'{n} core行不齐'
print('NOTE 19项vr仅用于同一冻结恐慌腿(62/W4腿不读vr,vr相关行见上);修复口径zero/mean差本身即真值不确定性,'
      '不得选优改结论;19项下游组合/分解/随机数精确修正未核实(未逐项重跑)')
print('formal_pass=0')
print('DONE 5433')
