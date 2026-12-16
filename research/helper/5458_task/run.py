#!/usr/bin/env python3
"""5458 恐慌腿槽位权重差终值构成审计(续5453):翻转只换权重下局部终值差逐槽构成。
只审计,formal_pass=0,不立过滤、不扫阈值、不改冻结、不选优。
5453已证:两对翻转不换成交集合(117笔全同)、只换槽位资本权重,局部终值差@0.5%
3月base-0.023682/zero+0.017337/mean-0.017337、4月zero-0.058781
(4月base/mean非同分强制互换+0.052949/-0.052436,非排序可达)。
本项逐槽拆该差:对每对x口径,冻结 vs 仅该恐慌日强制互换两股名次位(=任一翻转法,5453已证),
  终值差 = sum_j (互换后槽j终值 - 冻结槽j终值), j=0,1,2;
每槽再拆: pair离场时点即时差 a_j*(r_互换股-r_冻结股) 与其后下游放大增量
  (终值差 - 即时差),下游乘子 G_j = 槽j终值 / pair离场后槽j资本
  (=其后各笔(1+净)连乘 x 终点未平仓盯市因子,脚本断言)。
解析式核对:设两槽入场资本a,b,两股净收益ra(冻结在a槽)/rb(冻结在b槽),
  终值差 = a*(rb-ra)*G_a + b*(ra-rb)*G_b = (rb-ra)*(a*G_a-b*G_b),残差断言~0。
同时断言:互换不改成交集合、两股同入同出、第三槽终值差=0、两槽其后逐笔
  (入场,离场,股,净)序列与冻结全同(下游只放大资本差、不换交易)。
未核实:修复真值/毒格与新入股vr真值/真实成交价滑点/跨numpy版本排序/单空槽情形,明说。"""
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

def vr_of(mode):
    if mode=='base': src,den=np.where(valid,V,0.),valid.astype(float)
    elif mode=='zero': src,den=np.where(valid&np.isfinite(V),V,0.),valid.astype(float)
    else: src,den=np.where(valid&np.isfinite(V),V,0.),(valid&np.isfinite(V)).astype(float)
    cs,cn=np.cumsum(src,0),np.cumsum(den,0)
    V5=np.full_like(C,np.nan); V60=np.full_like(C,np.nan)
    V5[5:]=(cs[5:]-cs[:-5])/np.maximum(cn[5:]-cn[:-5],1)
    V60[60:]=(cs[60:]-cs[:-60])/np.maximum(cn[60:]-cn[:-60],1)
    with np.errstate(all='ignore'): return V5/V60
VR={m:vr_of(m) for m in ('base','zero','mean')}
LD=valid&(R<=-0.095); nDN=(LD&~ISST&valid).sum(1)
def qrank(X,mask):
    out=np.full(N,np.nan); idx=np.where(mask&np.isfinite(X))[0]
    if len(idx): out[idx]=(np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
    return out
def universe(vr,t):
    return main&valid[t]&~ISST[t]&(Cf[t]>=3)&np.isfinite(r20[t])&np.isfinite(vr[t])
_cache={}
def score_of(mode,t):
    if (mode,t) not in _cache:
        vr=VR[mode]; U=universe(vr,t)
        _cache[(mode,t)]=(U,np.where(U,qrank(r20[t],U)+qrank(vr[t],U),np.inf))
    return _cache[(mode,t)]

def run_panic(mode,cost=0.005,K=3,hold=10,swap_by_day=None):
    """同5453引擎(冻结quicksort)。swap_by_day:{恐慌日t:(i,j)}仅该日互换两股名次位。
    返回 eq,trades,entry_info,term_slot(终点逐槽盯市值),open_end(终点逐槽持仓股下标或-1)。
    trades:(入场t,离场t,股i,净收益,槽j,入场时槽资本)"""
    pdays=sorted(t for t in range(s0-1,e0) if nDN[t]>=50); pset=set(pdays)
    pk={}
    for t in pdays:
        if t<s0: continue
        _,score=score_of(mode,t)
        o=np.argsort(score)  # 默认quicksort=冻结
        lst=[int(i) for i in o if np.isfinite(score[i])]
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
        if t==e0:
            term_slot=v.copy(); open_end=list(hi)
    return eq,trades,entry_info,term_slot,open_end

# ---- 锚点:P2表全链数字(同5453) ----
res={}
for m in ('base','zero','mean'):
    terms={}
    for cost in (0.0025,0.005,0.01):
        terms[cost]=run_panic(m,cost=cost)
    res[m]=terms; eq,tr,ei0,ts,oe=terms[0.005]
    dd=float((eq/np.maximum.accumulate(eq)-1).min())
    print(f'PANIC {m}: 成交{len(tr)}笔 终值@0.25/0.5/1%={terms[0.0025][0][-1]:.4f}/{eq[-1]:.4f}/{terms[0.01][0][-1]:.4f} '
          f'最大回撤@0.5%={dd:.4f} 终点逐槽值={[round(float(x),6) for x in ts]} 终点持仓={[syms[i] if i>=0 else None for i in oe]}')
    assert abs(float(ts.sum())-float(eq[-1]))<1e-12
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
print('ANCHOR-OK 5453锚点复现:base2.0441 zero2.0832 mean2.1006(@0.5%) 各117笔')

PAIRS=[('2025-02-28','2025-03-03',('sz002718','sz002730'),'3月对'),
       ('2025-04-07','2025-04-08',('sz002131','sz002369'),'4月对')]
EXPECT={('base','2025-02-28'):(2883,46/2883,46/2883),
        ('zero','2025-02-28'):(2906,47/2906,47/2906),
        ('mean','2025-02-28'):(2906,47/2906,47/2906),
        ('base','2025-04-07'):(2824,46/2824,45/2824),
        ('zero','2025-04-07'):(2844,47/2844,47/2844),
        ('mean','2025-04-07'):(2844,47/2844,48/2844)}
# 5453已知局部终值差(翻转/强制互换-冻结)@0.5%,6位小数
KNOWN_DIFF={('3月对','base'):-0.023682,('3月对','zero'):+0.017337,('3月对','mean'):-0.017337,
            ('4月对','base'):+0.052949,('4月对','zero'):-0.058781,('4月对','mean'):-0.052436}
for pday,eday,pair,lab in PAIRS:
    t=days.index(pday)
    ia,ib=(syms.index(s) for s in pair)
    for mode in ('base','zero','mean'):
        U,score=score_of(mode,t); eu,ea,eb=EXPECT[(mode,pday)]
        assert int(U.sum())==eu and abs(score[ia]-ea)<1e-15 and abs(score[ib]-eb)<1e-15,(mode,pday)
print('ASSERT-OK 5453/5448同分score复现:3月三口径全同分,4月zero同分、base/mean差1秩')

# ---- 逐槽构成 ----
print('\nDECOMP 逐对逐口径:冻结 vs 仅该恐慌日互换两股名次位(4月base/mean为非同分强制互换,非排序可达)')
summary=[]
for pday,eday,pair,lab in PAIRS:
    t=days.index(pday); et=days.index(eday)
    ia,ib=(syms.index(s) for s in pair)
    for mode in ('base','zero','mean'):
        eq0,tr0,ei0,ts0,oe0=res[mode][0.005]
        eqf,trf,eif,tsf,oef=run_panic(mode,swap_by_day={t:(ia,ib)})
        total=float(eqf[-1]-eq0[-1])
        known=KNOWN_DIFF[(lab,mode)]
        assert abs(round(total,6)-known)<5e-7,(lab,mode,total,known)
        # 成交集合全同、笔数117
        set0=Counter((k[0],k[1],k[2]) for k in tr0); setf=Counter((k[0],k[1],k[2]) for k in trf)
        assert set0==setf and len(trf)==117
        # pair两笔(冻结)
        kp={}
        for s,i in zip(pair,(ia,ib)):
            ks=[k for k in tr0 if k[2]==i and k[0]==et]
            assert len(ks)==1,(lab,mode,s,ks); kp[s]=ks[0]
        ka,kb=kp[pair[0]],kp[pair[1]]
        assert ka[1]==kb[1]  # 同出
        ja,jb=ka[4],kb[4]; assert ja!=jb
        a,b=ka[5],kb[5]; ra,rb=ka[3],kb[3]
        # 互换后pair两笔:槽互换、入场资本随槽、净收益随股
        kpf={}
        for s,i in zip(pair,(ia,ib)):
            ks=[k for k in trf if k[2]==i and k[0]==et]
            assert len(ks)==1; kpf[s]=ks[0]
        assert kpf[pair[0]][4]==jb and kpf[pair[1]][4]==ja
        assert abs(kpf[pair[0]][5]-b)<1e-12 and abs(kpf[pair[1]][5]-a)<1e-12
        assert abs(kpf[pair[0]][3]-ra)<1e-12 and abs(kpf[pair[1]][3]-rb)<1e-12
        # 其后逐槽序列全同(pair笔之后,按入场序):(入场,离场,股,净)
        for j in range(3):
            seq0=[(k[0],k[1],k[2],k[3]) for k in tr0 if k[4]==j and k[0]>et]
            seqf=[(k[0],k[1],k[2],k[3]) for k in trf if k[4]==j and k[0]>et]
            assert seq0==seqf,(lab,mode,j)
        # 逐槽:即时差(pair离场时点)/下游乘子G/终值差/下游增量
        slot_rows=[]
        for j in range(3):
            term_diff=float(tsf[j]-ts0[j])
            if j==ja:
                imm=a*(rb-ra); cap_exit0=a*(1+ra)
            elif j==jb:
                imm=b*(ra-rb); cap_exit0=b*(1+rb)
            else:
                imm=0.0; cap_exit0=None
            if cap_exit0 is not None:
                G=float(ts0[j]/cap_exit0)
                # G分解:其后各笔(1+净)连乘 x 终点盯市因子(终点持仓则=终值/(资本连乘),否则1)
                later=[k for k in tr0 if k[4]==j and k[0]>et]
                prod=float(np.prod([1+k[3] for k in later])) if later else 1.0
                mark=G/prod
                # 互换侧同G核对
                cap_exitf=(a*(1+rb) if j==ja else b*(1+ra))
                assert abs(float(tsf[j]/cap_exitf)-G)<1e-9,(lab,mode,j)
                assert abs(imm*G-term_diff)<1e-9,(lab,mode,j,imm,G,term_diff)
            else:
                G=prod=mark=None; later=[k for k in tr0 if k[4]==j and k[0]>et]
                assert abs(term_diff)<1e-12,(lab,mode,j,term_diff)
            slot_rows.append(dict(j=j,imm=imm,G=G,prod=prod,mark=mark,
                                  term_diff=term_diff,down=term_diff-imm,
                                  n_later=len(later),ts0=float(ts0[j]),tsf=float(tsf[j])))
        assert abs(sum(r['term_diff'] for r in slot_rows)-total)<1e-12
        assert abs(sum(r['imm'] for r in slot_rows)-(a-b)*(rb-ra))<1e-12
        analytic=(rb-ra)*(a*slot_rows[ja]['G']-b*slot_rows[jb]['G'])
        assert abs(analytic-total)<1e-9,(lab,mode,analytic,total)
        tied = score_of(mode,t)[1][ia]==score_of(mode,t)[1][ib]
        print(f'\n{lab} {mode} {"同分翻转" if tied else "非同分强制互换(非排序可达)"} 恐慌日{pday} 入场{eday} 离场{days[ka[1]]}')
        print(f'  PAIR 冻结:{pair[0]}槽{ja}资本{a:.6f}净{ra:+.4%} | {pair[1]}槽{jb}资本{b:.6f}净{rb:+.4%} '
              f'资本差a-b={a-b:+.6f} 净差rb-ra={rb-ra:+.4%} 入场日空槽/pool前6={ei0.get(et)}')
        for r in slot_rows:
            share=f"{r['term_diff']/total:+.2%}" if abs(total)>1e-12 else 'NA'
            if r['G'] is None:
                print(f"  SLOT{r['j']} 第三槽(未涉pair): 冻结终值{r['ts0']:.6f} 互换终值{r['tsf']:.6f} "
                      f"终值差{r['term_diff']:+.6f} 占总差{share} 其后{ r['n_later']}笔")
            else:
                print(f"  SLOT{r['j']} {'槽a('+pair[0]+')' if r['j']==ja else '槽b('+pair[1]+')'}: "
                      f"冻结终值{r['ts0']:.6f} 互换终值{r['tsf']:.6f} 终值差{r['term_diff']:+.6f} 占总差{share} "
                      f"即时差(pair离场){r['imm']:+.6f} 下游增量{r['down']:+.6f} "
                      f"G={r['G']:.6f}(其后{r['n_later']}笔连乘{r['prod']:.6f}x终点盯市{r['mark']:.6f})")
        imm_total=sum(r['imm'] for r in slot_rows); down_total=total-imm_total
        print(f'  TOTAL 终值差{total:+.6f}(5453已知{known:+.6f},断言复现) = 即时差合计{imm_total:+.6f}'
              f'(=(a-b)(rb-ra)) + 下游增量合计{down_total:+.6f}; '
              f'解析式(rb-ra)(a*Ga-b*Gb)={analytic:+.6f} 残差{analytic-total:+.2e}')
        print(f'  CHECK 成交集合全同=True 笔数117 两股同入{eday}同出{days[ka[1]]} '
              f'其后逐槽序列全同=True 第三槽差0=True')
        summary.append((lab,mode,tied,total,imm_total,down_total,slot_rows,ja,jb))

print('\nSUMMARY 逐槽构成汇总(终值差=槽a差+槽b差+第三槽0;即时 vs 下游)')
for lab,mode,tied,total,imm,down,rows,ja,jb in summary:
    print(f' {lab} {mode} {"同分" if tied else "强制"}: 总{total:+.6f} 槽{ja}差{rows[ja]["term_diff"]:+.6f}'
          f'({rows[ja]["term_diff"]/total:+.1%}) 槽{jb}差{rows[jb]["term_diff"]:+.6f}'
          f'({rows[jb]["term_diff"]/total:+.1%}) 第三槽+0.000000 '
          f'即时{imm:+.6f}({imm/total:+.1%}) 下游{down:+.6f}({down/total:+.1%}) '
          f'Ga={rows[ja]["G"]:.4f} Gb={rows[jb]["G"]:.4f}')
# 跨口径对照:3月zero vs mean(同对同槽资本?差在下游/资本)与4月三口径
print('\nNOTE 两槽终值差恒反号(即时差a(rb-ra)与b(ra-rb)反号,G>0),总差是两槽大额反向项的净额;'
      '占比可超100%/为负,不是同向分摊。下游增量只来自其后同序列交易的资本放大(G),不换交易。')
print('UNVERIFIED 修复真值(zero/mean孰真)/毒格与新入股vr真值/真实成交价与滑点/跨numpy版本同分顺序/'
      '只剩1空槽时翻转决定入选的情形(本样本未发生)/下游19项精确修正数/周等权t与差值t:未核实;'
      '换法差在0.25%/1%成本下未算(本项仅@0.5%);4月base/mean为强制互换量级、非排序可达')
print('formal_pass=0')
print('DONE 5458')
