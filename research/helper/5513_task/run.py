#!/usr/bin/env python3
"""5513 恐慌腿分母收缩逐槽构成审计(续5508):分母收缩+67.0987pp代表/去一槽两项逐槽构成,只审计,formal_pass=0,修复真值与去重独立样本含义未核实明说。以下为5508/5503原文:
5503 恐慌腿镜像去重份额构成审计(续5498):只计一槽代表份额92.8892% vs原96.31%双计的逐槽构成,只审计,formal_pass=0,修复真值与去重独立样本含义未核实明说。以下为5498原文:
5498 恐慌腿P2镜像对缺口构成审计(续5493):P2镜像对占低档缺口96.31%的逐槽/强制槽构成,只审计,formal_pass=0,修复真值未核实明说。以下为5493原文:
5493 恐慌腿低档毛缺口构成审计(续5488):低档3槽毛缺口合计0.011484占12槽毛1.61%的逐槽构成,只审计,formal_pass=0,修复真值未核实明说。以下为5488原文:
5488 恐慌腿槽资本档构成审计(续5483):槽资本不同档致路径等比缩放的逐槽构成。
5483已证5路径重数3/3/1/2/3、P2/P5类间分裂为槽资本缩放(比0.936646/0.987606)、
其余3路径单档。本项逐槽列12槽的资本档位(路径内档序/全局资本值)、相对路径
最高档的缩放比、所属路径/类,验证逐步|步|比恒定、毛/资本与毛/|即时差|路径内恒定、
(路径,档)与7类一一对应,并算低档槽按等比放大到最高档的毛缺口(纯算术量级)。
只审计,formal_pass=0,修复真值未核实明说;槽资本差上游成因未逐笔溯源、未核实。
数据来源(同5483脚本):本地 ~/workspace/18w-work/data/cache_full5_v2.npz
(OHLCV/日历/代码)与 ~/workspace/18w-work/bs_aligned_v2.npz(isST),冻结引擎重跑。
以下为5483原文:
5483 恐慌腿5路径构成审计(续5478):归一化5条路径逐条构成与分裂来源。
5478已证7类=5条归一化路径+2次缩放分裂。本项逐条拆5路径:步序列(归一化份额/
底层净序列)、重数与权重、净/毛/抵消、源于哪些等价类/槽/口径、分裂点在哪一步
(类间缩放比逐步恒定性、P3/P4首步分叉、P2为P3/P4后缀)、带符号归一化变体。
只审计,formal_pass=0,修复真值未核实明说。以下为5478原文:
5478 恐慌腿等价类构成审计(续5473):7个|步|等价类与10种带符号序列的
逐类构成。5473已证12槽仅7个|步|等价类、10种带符号步序列、5个G值、
5个抵消率取值。本项只把7类/10种逐类拆开审计:重数与重复/镜像型、
成员的对/口径/同分-强制构成、毛与被抵消额份额、类内净额相消、
去重(12槽->10种->7类->归一化路径)后的加权抵消、以及7类为何多于
5条归一化路径(同路径不同|即时差|缩放分裂)。
本项只审计该残差如何构成:每槽步增量拆正步和 P_j>=0 与负步和 N_j<=0,
毛_j=P_j+|N_j|、净_j=P_j+N_j、槽内抵消率=1-|净_j|/毛_j
=2*min(P_j,|N_j|)/毛_j;两槽合并同拆,并看正/负步数、均步、最大正/负步、
终点盯市步归属、top步占毛。步符号=步前资本差D_j符号x该笔净符号,
D_j符号全程不变(断言),故正步等价于(D_j>0且该笔净>0)或(D_j<0且净<0)。
只审计,formal_pass=0,不立过滤、不扫阈值、不改冻结、不选优。
口径同5463冻结:主板含退市、PIT isST、恐慌日(nDN>=50)收盘定score
=r20分位+vr分位、次日收盘买入空槽(3槽名次序配槽)、持10日收盘卖
(跌停顺延),成本@0.5%做构成(锚点另报0.25%/1%)。
未核实:修复真值/毒格与新入股vr真值/真实成交价滑点/跨numpy版本排序/
单空槽情形,明说。"""
import numpy as np
from collections import Counter

WS = '/home/hatch/workspace'
W = f'{WS}/18w-work'
d = np.load(f'{W}/data/cache_full5_v2.npz', allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in 'OCHLV']
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
bs = np.load(f'{W}/bs_aligned_v2.npz', allow_pickle=True)
ISST = bs['isST'].astype(bool)
T, N = C.shape
main = np.array([s[-6:][:3] in ('600', '601', '603', '605', '000', '001', '002', '003') for s in syms])
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C)
R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0
R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
r20 = np.full_like(C, np.nan)
r20[20:] = Cf[20:] / Cf[:-20] - 1
s0 = days.index('2021-01-04')
e0 = days.index('2026-11-30')
poison = valid & ~np.isfinite(V)
assert poison[:e0 + 1].sum() == 3098 and poison[:e0 + 1].any(0).sum() == 206
print(f'ENV numpy={np.__version__} 面板{T}x{N} 窗口{days[s0]}..{days[e0]} 毒格3098/206股(断言过)')


def vr_of(mode):
    if mode == 'base':
        src, den = np.where(valid, V, 0.), valid.astype(float)
    elif mode == 'zero':
        src, den = np.where(valid & np.isfinite(V), V, 0.), valid.astype(float)
    else:
        src, den = np.where(valid & np.isfinite(V), V, 0.), (valid & np.isfinite(V)).astype(float)
    cs, cn = np.cumsum(src, 0), np.cumsum(den, 0)
    V5 = np.full_like(C, np.nan)
    V60 = np.full_like(C, np.nan)
    V5[5:] = (cs[5:] - cs[:-5]) / np.maximum(cn[5:] - cn[:-5], 1)
    V60[60:] = (cs[60:] - cs[:-60]) / np.maximum(cn[60:] - cn[:-60], 1)
    with np.errstate(all='ignore'):
        return V5 / V60


VR = {m: vr_of(m) for m in ('base', 'zero', 'mean')}
LD = valid & (R <= -0.095)
nDN = (LD & ~ISST & valid).sum(1)


def qrank(X, mask):
    out = np.full(N, np.nan)
    idx = np.where(mask & np.isfinite(X))[0]
    if len(idx):
        out[idx] = (np.argsort(np.argsort(X[idx])) + 0.5) / len(idx)
    return out


def universe(vr, t):
    return main & valid[t] & ~ISST[t] & (Cf[t] >= 3) & np.isfinite(r20[t]) & np.isfinite(vr[t])


_cache = {}


def score_of(mode, t):
    if (mode, t) not in _cache:
        vr = VR[mode]
        U = universe(vr, t)
        _cache[(mode, t)] = (U, np.where(U, qrank(r20[t], U) + qrank(vr[t], U), np.inf))
    return _cache[(mode, t)]


def run_panic(mode, cost=0.005, K=3, hold=10, swap_by_day=None):
    """冻结引擎。swap_by_day:{恐慌日t:(i,j)}仅该日互换两股名次位。
    返回 eq,trades,entry_info,term_slot,open_end。
    trades:(入场t,离场t,股i,净收益,槽j,入场时槽资本)"""
    pdays = sorted(t for t in range(s0 - 1, e0) if nDN[t] >= 50)
    pset = set(pdays)
    pk = {}
    for t in pdays:
        if t < s0:
            continue
        _, score = score_of(mode, t)
        o = np.argsort(score)  # 默认quicksort=冻结
        lst = [int(i) for i in o if np.isfinite(score[i])]
        if swap_by_day and t in swap_by_day:
            i, j = swap_by_day[t]
            a, b = lst.index(i), lst.index(j)
            lst[a], lst[b] = lst[b], lst[a]
        pk[t] = lst
    cap = np.full(K, 1.0 / K)
    hi = [-1] * K
    ent = [0] * K
    exd = [0] * K
    entp = np.zeros(K)
    entcap = np.zeros(K)
    eq = np.zeros(e0 - s0 + 1)
    trades = []
    entry_info = {}
    for t in range(s0, e0 + 1):
        for j in range(K):
            i = hi[j]
            if i >= 0 and t >= exd[j] and ((valid[t, i] and R[t, i] > -0.095) or t == e0):
                r = (C[t, i] if np.isfinite(C[t, i]) else Cf[t, i]) / entp[j] - 1
                cap[j] *= (1 + r - cost)
                trades.append((ent[j], t, i, r - cost, j, float(entcap[j])))
                hi[j] = -1
        if (t - 1) in pset:
            free = [j for j in range(K) if hi[j] < 0]
            if free:
                pool = [i for i in pk.get(t - 1, []) if np.isfinite(C[t, i]) and R[t, i] < 0.095]
                entry_info[t] = (list(free), [syms[i] for i in pool[:6]])
                for j, i in zip(free, pool[:len(free)]):
                    hi[j] = int(i)
                    ent[j] = t
                    exd[j] = t + hold
                    entp[j] = C[t, i]
                    entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hi[j] >= 0:
                v[j] = cap[j] * Cf[t, hi[j]] / entp[j]
        eq[t - s0] = v.sum()
        if t == e0:
            term_slot = v.copy()
            open_end = list(hi)
    return eq, trades, entry_info, term_slot, open_end


# ---- 锚点:P2表全链数字(同5458) ----
res = {}
for m in ('base', 'zero', 'mean'):
    terms = {}
    for cost in (0.0025, 0.005, 0.01):
        terms[cost] = run_panic(m, cost=cost)
    res[m] = terms
    eq, tr, ei0, ts, oe = terms[0.005]
    dd = float((eq / np.maximum.accumulate(eq) - 1).min())
    print(f'PANIC {m}: 成交{len(tr)}笔 终值@0.25/0.5/1%={terms[0.0025][0][-1]:.4f}/{eq[-1]:.4f}/{terms[0.01][0][-1]:.4f} '
          f'最大回撤@0.5%={dd:.4f} 终点逐槽值={[round(float(x), 6) for x in ts]} 终点持仓={[syms[i] if i >= 0 else None for i in oe]}')
    assert abs(float(ts.sum()) - float(eq[-1])) < 1e-12
    for lab, a, b in (('2021-23', '2021-01-04', '2023-12-29'), ('2024-26', '2024-01-02', '2026-11-30')):
        ia, ib = days.index(a) - s0, days.index(b) - s0
        base = eq[ia - 1] if ia > 0 else 1.0
        print(f'  SEG {m} {lab}({a}..{b}): 净值{base:.4f}->{eq[ib]:.4f} 段收益{eq[ib] / base - 1:+.4%}')
    yr = []
    prev = 1.0
    for y in range(2021, 2027):
        idx = [t for t in range(s0, e0 + 1) if days[t].startswith(str(y))]
        v = eq[idx[-1] - s0]
        yr.append(f'{y}:{v / prev - 1:+.2%}')
        prev = v
    print(f'  YEAR {m} 逐年(年末净值比): ' + ' '.join(yr))
assert abs(res['base'][0.005][0][-1] - 2.0441) < 5e-5 and len(res['base'][0.005][1]) == 117
assert abs(res['zero'][0.005][0][-1] - 2.0832) < 5e-5 and abs(res['mean'][0.005][0][-1] - 2.1006) < 5e-5
assert len(res['zero'][0.005][1]) == 117 and len(res['mean'][0.005][1]) == 117
print('ANCHOR-OK 5463锚点复现:base2.0441 zero2.0832 mean2.1006(@0.5%) 各117笔')

PAIRS = [('2025-02-28', '2025-03-03', ('sz002718', 'sz002730'), '3月对'),
         ('2025-04-07', '2025-04-08', ('sz002131', 'sz002369'), '4月对')]
EXPECT = {('base', '2025-02-28'): (2883, 46 / 2883, 46 / 2883),
          ('zero', '2025-02-28'): (2906, 47 / 2906, 47 / 2906),
          ('mean', '2025-02-28'): (2906, 47 / 2906, 47 / 2906),
          ('base', '2025-04-07'): (2824, 46 / 2824, 45 / 2824),
          ('zero', '2025-04-07'): (2844, 47 / 2844, 47 / 2844),
          ('mean', '2025-04-07'): (2844, 47 / 2844, 48 / 2844)}
# 5463已知@0.5%:总差 / 即时差合计 / 下游增量合计(6位小数)
KNOWN = {('3月对', 'base'): (-0.023682, -0.033694, +0.010012),
         ('3月对', 'zero'): (+0.017337, +0.033694, -0.016357),
         ('3月对', 'mean'): (-0.017337, -0.033694, +0.016357),
         ('4月对', 'base'): (+0.052949, +0.024284, +0.028665),
         ('4月对', 'zero'): (-0.058781, -0.029119, -0.029662),
         ('4月对', 'mean'): (-0.052436, -0.023557, -0.028880)}
for pday, eday, pair, lab in PAIRS:
    t = days.index(pday)
    ia, ib = (syms.index(s) for s in pair)
    for mode in ('base', 'zero', 'mean'):
        U, score = score_of(mode, t)
        eu, ea, eb = EXPECT[(mode, pday)]
        assert int(U.sum()) == eu and abs(score[ia] - ea) < 1e-15 and abs(score[ib] - eb) < 1e-15, (mode, pday)
print('ASSERT-OK 同分score复现:3月三口径全同分,4月zero同分、base/mean差1秩')

# 5463已知毛/净:组毛,净/毛%;逐槽(槽,毛,净)按5463 SLOTGROSS顺序无关,用dict
KNOWN_GROSS = {('3月对','base'):(0.113379,8.8),('3月对','zero'):(0.124471,13.1),
               ('3月对','mean'):(0.124471,13.1),('4月对','base'):(0.115493,24.8),
               ('4月对','zero'):(0.121447,24.4),('4月对','mean'):(0.115917,24.9)}
KNOWN_SLOT = {('3月对','base'):{1:(0.040065,0.007116),0:(0.073315,0.002897)},
              ('3月对','zero'):{0:(0.073315,-0.002897),1:(0.051157,-0.013460)},
              ('3月对','mean'):{1:(0.051157,0.013460),0:(0.073315,0.002897)},
              ('4月对','base'):{2:(0.033734,0.017096),1:(0.081760,0.011569)},
              ('4月对','zero'):{1:(0.087290,-0.012352),2:(0.034157,-0.017310)},
              ('4月对','mean'):{1:(0.081760,-0.011569),2:(0.034157,-0.017310)}}

def posneg(steps):
    """steps: list of delta. 返回P,N,gross,net,抵消率,正/负数"""
    P=sum(x for x in steps if x>0); N=sum(x for x in steps if x<0)
    g=P-N; net=P+N
    assert abs(g-sum(abs(x) for x in steps))<1e-12
    assert abs((1-abs(net)/g)-2*min(P,-N)/g)<1e-12 if g else True
    return P,N,g,net,(1-abs(net)/g if g else 0.0),sum(1 for x in steps if x>0),sum(1 for x in steps if x<0)

SLOT_RECORDS=[]
print('\nPOSNEG 逐对逐口径:每槽步增量拆正步和P/负步和N(毛=P+|N|,净=P+N,抵消率=1-|净|/毛)')
summary=[]
for pday, eday, pair, lab in PAIRS:
    t=days.index(pday); et=days.index(eday)
    ia,ib=(syms.index(s) for s in pair)
    for mode in ('base','zero','mean'):
        eq0,tr0,ei0,ts0,oe0=res[mode][0.005]
        eqf,trf,eif,tsf,oef=run_panic(mode,swap_by_day={t:(ia,ib)})
        total=float(eqf[-1]-eq0[-1])
        k_tot,k_imm,k_down=KNOWN[(lab,mode)]
        assert abs(round(total,6)-k_tot)<5e-7
        assert Counter((k[0],k[1],k[2]) for k in tr0)==Counter((k[0],k[1],k[2]) for k in trf)
        assert len(trf)==117
        kp={}
        for s,i in zip(pair,(ia,ib)):
            ks=[k for k in tr0 if k[2]==i and k[0]==et]; assert len(ks)==1; kp[s]=ks[0]
        ka,kb=kp[pair[0]],kp[pair[1]]; assert ka[1]==kb[1]
        ja,jb=ka[4],kb[4]; assert ja!=jb
        a,b=ka[5],kb[5]; ra,rb=ka[3],kb[3]
        for j in range(3):
            seq0=[(k[0],k[1],k[2],k[3]) for k in tr0 if k[4]==j and k[0]>et]
            seqf=[(k[0],k[1],k[2],k[3]) for k in trf if k[4]==j and k[0]>et]
            assert seq0==seqf
        third=[j for j in range(3) if j not in (ja,jb)][0]
        assert abs(float(tsf[third]-ts0[third]))<1e-12
        slot={}; steps=[]
        for j,imm,cap_exit0 in ((ja,a*(rb-ra),a*(1+ra)),(jb,b*(ra-rb),b*(1+rb))):
            G=float(ts0[j]/cap_exit0)
            later=[k for k in tr0 if k[4]==j and k[0]>et]
            prod=float(np.prod([1+k[3] for k in later])) if later else 1.0
            mark=G/prod; term_diff=float(tsf[j]-ts0[j])
            assert abs(imm*G-term_diff)<1e-9
            D=imm; dsign=1 if D>0 else -1
            for k in later:
                assert (1 if D>0 else -1)==dsign  # D符号全程不变
                delta=D*k[3]
                assert (delta>0)==((dsign>0)==(k[3]>0)) or delta==0
                steps.append((k[1],j,syms[k[2]],k[3],D,delta,False))
                D*=(1+k[3])
            assert (1 if D>0 else -1)==dsign
            steps.append((e0,j,syms[oe0[j]] if oe0[j]>=0 else '-',mark-1,D,D*(mark-1),True))
            D*=mark; assert abs(D-term_diff)<1e-9
            slot[j]=dict(imm=imm,G=G,down=term_diff-imm,term_diff=term_diff,n_later=len(later),mark=mark)
        imm_total=slot[ja]['imm']+slot[jb]['imm']; down_total=total-imm_total
        assert abs(round(imm_total,6)-k_imm)<5e-7 and abs(round(down_total,6)-k_down)<5e-7
        assert abs(sum(s[5] for s in steps)-down_total)<1e-9
        P,N,gross,net,cancel,npos,nneg=posneg([s[5] for s in steps])
        kg,kr=KNOWN_GROSS[(lab,mode)]
        assert abs(round(gross,6)-kg)<5e-7,(lab,mode,gross)
        assert abs(round(abs(net)/gross*100,1)-kr)<0.05
        tied=score_of(mode,t)[1][ia]==score_of(mode,t)[1][ib]
        print(f'\n{lab} {mode} {"同分翻转" if tied else "非同分强制互换(非排序可达)"} 恐慌日{pday} 入场{eday} pair离场{days[ka[1]]}')
        print(f'  PAIR 冻结:{pair[0]}槽{ja}资本{a:.6f}净{ra:+.4%} | {pair[1]}槽{jb}资本{b:.6f}净{rb:+.4%} 即时{imm_total:+.6f} 下游{down_total:+.6f} 总差{total:+.6f}')
        slot_pn={}
        for j in (ja,jb):
            sj=[s for s in steps if s[1]==j]
            Pj,Nj,gj,netj,cj,npj,nnj=posneg([s[5] for s in sj])
            kgs,kns=KNOWN_SLOT[(lab,mode)][j]
            assert abs(round(gj,6)-kgs)<5e-7 and abs(round(netj,6)-kns)<5e-7,(lab,mode,j,gj,netj)
            assert abs(netj-slot[j]['down'])<1e-9
            pos=[s for s in sj if s[5]>0]; neg=[s for s in sj if s[5]<0]
            maxp=max(pos,key=lambda s:s[5]) if pos else None
            maxn=min(neg,key=lambda s:s[5]) if neg else None
            mark_step=sj[-1]
            # 该笔净正/负计数(含盯市步净)
            nwin=sum(1 for s in sj if s[3]>0); nloss=sum(1 for s in sj if s[3]<0)
            slot_pn[j]=(Pj,Nj,gj,netj,cj,npj,nnj)
            SLOT_RECORDS.append(dict(lab=lab,mode=mode,tied=tied,slot=j,G=slot[j]['G'],imm=slot[j]['imm'],
                P=Pj,N=Nj,gross=gj,net=netj,cancel=cj,npos=npj,nneg=nnj,steps=list(sj),
                group_gross=gross,group_cancelled=2*min(P,-N),cap=(a if j==ja else b),pair_diff=abs(ra-rb)))
            print(f'  SLOT{j} D初值(即时差){slot[j]["imm"]:+.6f} G={slot[j]["G"]:.6f} 步{len(sj)}(正步{npj}/负步{nnj};该笔净正{nwin}/净负{nloss}) '
                  f'P={Pj:+.6f} N={Nj:+.6f} 毛={gj:.6f} 净下游={netj:+.6f} 净/毛{abs(netj)/gj:.1%} 抵消率{cj:.1%} '
                  f'P/毛{Pj/gj:.1%} |N|/毛{-Nj/gj:.1%} 均正步{Pj/npj if npj else 0:+.6f} 均负步{Nj/nnj if nnj else 0:+.6f}')
            print(f'    最大正步{maxp[5]:+.6f}@{days[maxp[0]]}{maxp[2]}(净{maxp[3]:+.4%},占P{maxp[5]/Pj:.1%}) '
                  f'最大负步{maxn[5]:+.6f}@{days[maxn[0]]}{maxn[2]}(净{maxn[3]:+.4%},占|N|{-maxn[5]/-Nj:.1%}) '
                  f'盯市步{mark_step[5]:+.6f}({mark_step[2]},盯市净{mark_step[3]:+.4%},归{"P" if mark_step[5]>0 else "N"})')
            # 逐step正负清单(离场日:步增量)
            print('    STEPS '+' '.join(f'{days[s[0]][5:]}{s[2]}:{s[5]:+.6f}{"*" if s[6] else ""}' for s in sj)+' (*=终点盯市步)')
        # 合并两槽 + 槽间净额层
        top=sorted(steps,key=lambda s:-abs(s[5]))
        top1,top3=abs(top[0][5]),sum(abs(s[5]) for s in top[:3])
        # 若两槽净反号,槽间再抵消;同号则槽间不抵消
        nets=[slot_pn[ja][3],slot_pn[jb][3]]
        between = 1-abs(sum(nets))/(abs(nets[0])+abs(nets[1])) if sum(abs(x) for x in nets) else 0
        print(f'  TOTAL 步{len(steps)}(正步{npos}/负步{nneg}) P={P:+.6f} N={N:+.6f} 毛={gross:.6f} 净下游={net:+.6f} '
              f'净/毛{abs(net)/gross:.1%}(5463已知{kr:.1f}%,断言复现) 抵消率{cancel:.1%} 被抵消额{2*min(P,-N):.6f} '
              f'P/毛{P/gross:.1%} |N|/毛{-N/gross:.1%} 均正步{P/npos:+.6f} 均负步{N/nneg:+.6f}')
        print(f'  LAYERS 槽内毛合计{gross:.6f} -> 两槽净绝对值和{abs(nets[0])+abs(nets[1]):.6f}'
              f'(槽{ja}净{nets[0]:+.6f}/槽{jb}净{nets[1]:+.6f},{"同号" if nets[0]*nets[1]>0 else "反号"},槽间抵消率{between:.1%}) '
              f'-> 净下游绝对值{abs(net):.6f}; top1步占毛{top1/gross:.1%} top3步占毛{top3/gross:.1%} '
              f'top1={top[0][5]:+.6f}@{days[top[0][0]]}槽{top[0][1]}{top[0][2]}')
        summary.append((lab,mode,tied,P,N,gross,net,cancel,npos,nneg,slot_pn,ja,jb,between,top1/gross,top3/gross))

print('\nSUMMARY 毛步残差构成(净=P+N,毛=P+|N|,抵消率=1-|净|/毛)')
for lab,mode,tied,P,N,gross,net,cancel,npos,nneg,slot_pn,ja,jb,between,t1,t3 in summary:
    parts=' '.join(f'槽{j}:P{slot_pn[j][0]:+.6f}/N{slot_pn[j][1]:+.6f}/毛{slot_pn[j][2]:.6f}/净{slot_pn[j][3]:+.6f}/抵消{slot_pn[j][4]:.1%}(正{slot_pn[j][5]}/负{slot_pn[j][6]})' for j in (ja,jb))
    print(f' {lab} {mode} {"同分" if tied else "强制"}: {parts} | 合计P{P:+.6f} N{N:+.6f} 毛{gross:.6f} 净{net:+.6f} '
          f'净/毛{abs(net)/gross:.1%} 抵消{cancel:.1%} 正步{npos}/负步{nneg} 槽间抵消{between:.1%} top1占毛{t1:.1%} top3占毛{t3:.1%}')
# 跨组极值(仅描述本6组)
cancels=[s[7] for s in summary]
slot_cancels=[v[4] for s in summary for v in s[10].values()]
print(f'\nRANGE 6组合计抵消率{min(cancels):.1%}-{max(cancels):.1%}(净/毛{1-max(cancels):.1%}-{1-min(cancels):.1%}); '
      f'12个槽抵消率{min(slot_cancels):.1%}-{max(slot_cancels):.1%}; '
      f'槽间抵消率{sorted(set(round(s[13]*100,1) for s in summary))}%')

# ---- 5473 新增:12槽构成审计(只审计,不立过滤不扫阈值) ----
assert len(SLOT_RECORDS)==12 and len(summary)==6
assert abs(round(min(slot_cancels)*100,1)-49.3)<0.05 and abs(round(max(slot_cancels)*100,1)-96.0)<0.05
print('\nSLOT12 12槽逐槽构成(按抵消率降序;步数比x步幅比=P/|N|,净/毛=|G-1|/(毛/|即时差|))')
for r in sorted(SLOT_RECORDS,key=lambda x:-x['cancel']):
    cnt=r['npos']/r['nneg']; amp=(r['P']/r['npos'])/(-r['N']/r['nneg'])
    assert abs(cnt*amp-r['P']/-r['N'])<1e-9
    lev=r['gross']/abs(r['imm'])
    assert abs(abs(r['net'])/r['gross']-abs(r['G']-1)/lev)<1e-9
    assert abs(r['net']-r['imm']*(r['G']-1))<1e-9
    dom=max(r['P'],-r['N'])/r['gross']; cancelled=2*min(r['P'],-r['N'])
    mark=r['steps'][-1]; top=max(r['steps'],key=lambda x:abs(x[5]))
    top_side=r['P'] if top[5]>0 else -r['N']
    print(f" {r['lab']} {r['mode']} {'同分' if r['tied'] else '强制'} 槽{r['slot']} G={r['G']:.6f} |G-1|={abs(r['G']-1):.6f} "
          f"即时差{r['imm']:+.6f} 毛/|即时差|={lev:.4f} 正/负步{r['npos']}/{r['nneg']} P={r['P']:+.6f} N={r['N']:+.6f} "
          f"毛={r['gross']:.6f} 净={r['net']:+.6f} 抵消{r['cancel']:.1%} 主导边占毛{dom:.1%} 被抵消额{cancelled:.6f}"
          f"(占组被抵消额{cancelled/r['group_cancelled']:.1%}/占组毛{r['gross']/r['group_gross']:.1%}) "
          f"步数比{cnt:.4f} 步幅比{amp:.4f} P/|N|={r['P']/-r['N']:.4f} "
          f"盯市步{mark[5]:+.6f}归{'P' if mark[5]>0 else 'N'}(占该边{abs(mark[5])/(r['P'] if mark[5]>0 else -r['N']):.1%}) "
          f"最大步{top[5]:+.6f}@{days[top[0]]}{top[2]}(占毛{abs(top[5])/r['gross']:.1%}/占该边{abs(top[5])/top_side:.1%})")
# 重复/镜像等价类:按逐步|步增量|序列(6位)分组;同组内步增量逐一相等=完全重复,逐一反号=镜像
from collections import defaultdict
classes=defaultdict(list)
for r in SLOT_RECORDS:
    key=tuple(round(abs(x[5]),6) for x in r['steps'])
    classes[key].append(r)
print(f"\nCLASSES 12槽按逐步|步增量|序列归类:等价类{len(classes)}个(12槽非12个独立构成)")
for key,rs in sorted(classes.items(),key=lambda kv:-len(kv[1])):
    signs=[]
    for r in rs:
        seq=tuple(round(x[5],6) for x in r['steps'])
        signs.append('+' if seq==tuple(round(x[5],6) for x in rs[0]['steps']) else '-')
    desc='; '.join(f"{r['lab']}{r['mode']}槽{r['slot']}({sg}号,抵消{r['cancel']:.1%},净{r['net']:+.6f})" for r,sg in zip(rs,signs))
    print(f" 类毛={rs[0]['gross']:.6f} 步{len(key)} 成员{len(rs)}: {desc}")
assert sum(len(v) for v in classes.values())==12
signed_seqs={tuple(round(x[5],6) for x in r['steps']) for r in SLOT_RECORDS}
cancel_vals=sorted(set(round(r['cancel']*100,1) for r in SLOT_RECORDS))
g_vals=sorted(set(round(r['G'],6) for r in SLOT_RECORDS))
print(f"DISTINCT 12槽:带符号步序列{len(signed_seqs)}种、|步|等价类{len(classes)}个、G值{len(g_vals)}个{g_vals}、抵消率取值{len(cancel_vals)}个{cancel_vals}%")
# 极值与方向背离计数(仅描述本12槽)
mx=max(SLOT_RECORDS,key=lambda x:x['cancel']); mn=min(SLOT_RECORDS,key=lambda x:x['cancel'])
cnt_against=sum(1 for r in SLOT_RECORDS if (r['npos']-r['nneg'])*(r['net'])<0)
cnt_tie=sum(1 for r in SLOT_RECORDS if r['npos']==r['nneg'])
gross_tot=sum(r['gross'] for r in SLOT_RECORDS); canc_tot=sum(2*min(r['P'],-r['N']) for r in SLOT_RECORDS)
print(f"EXTREMES 最高抵消{mx['lab']}{mx['mode']}槽{mx['slot']} {mx['cancel']:.1%}(G={mx['G']:.6f},毛{mx['gross']:.6f},净{mx['net']:+.6f}); "
      f"最低抵消{mn['lab']}{mn['mode']}槽{mn['slot']} {mn['cancel']:.1%}(G={mn['G']:.6f},毛{mn['gross']:.6f},净{mn['net']:+.6f}); "
      f"12槽毛合计(跨组重复计){gross_tot:.6f} 被抵消额合计{canc_tot:.6f} 加权抵消{canc_tot/gross_tot:.1%}")
print(f"DIRECTION 步数多的一边与净方向相反的槽{cnt_against}/12,正负步数相等的槽{cnt_tie}/12,"
      f"其余{12-cnt_against-cnt_tie}/12步数多边与净同向(仅本样本计数,非规律)")
# G分层:同一G值的槽抵消率是否一致
by_g=defaultdict(list)
for r in SLOT_RECORDS: by_g[round(r['G'],6)].append(r)
print('BY-G 同一G的槽抵消率:'+' | '.join(
    f"G={g:.6f} 槽{len(rs)} 抵消{sorted(set(round(r['cancel']*100,1) for r in rs))}% 毛{sorted(set(round(r['gross'],6) for r in rs))}"
    for g,rs in sorted(by_g.items())))


# ---- 5478 新增:7个|步|等价类与10种带符号序列逐类构成(只审计) ----
assert len(classes)==7 and len(signed_seqs)==10
assert sorted((len(v) for v in classes.values()),reverse=True)==[3,2,2,2,1,1,1]
assert abs(round(gross_tot,6)-0.715179)<5e-7 and abs(round(canc_tot,6)-0.585246)<5e-7
# 类编号:按抵消率降序、同抵消按毛降序
class_list=sorted(classes.values(),key=lambda rs:(-rs[0]['cancel'],-rs[0]['gross']))
class_id={}
for ci,rs in enumerate(class_list,1):
    for r in rs: class_id[id(r)]=ci
print('\nCLASS7 7个|步|等价类逐类构成(类号按抵消率降序/同抵消毛降序;份额分母=12槽跨组重复计合计)')
for ci,rs in enumerate(class_list,1):
    r0=rs[0]
    # 类内恒同断言:G/抵消率/|即时差|/步的日期-股票序列
    assert len(set(round(r['G'],6) for r in rs))==1
    assert len(set(round(r['cancel']*100,1) for r in rs))==1
    assert len(set(round(abs(r['imm']),6) for r in rs))==1
    assert len(set(tuple((x[0],x[2]) for x in r['steps']) for r in rs))==1
    seqs=[tuple(round(x[5],6) for x in r['steps']) for r in rs]
    n_signed=len(set(seqs))
    typ=('单例' if len(rs)==1 else '完全重复' if n_signed==1 else
         '镜像对' if len(rs)==2 else '重复+镜像')
    cg=sum(r['gross'] for r in rs); cc=sum(2*min(r['P'],-r['N']) for r in rs)
    net_sum=sum(r['net'] for r in rs); absnet_sum=sum(abs(r['net']) for r in rs)
    abssteps=sorted((abs(x[5]) for x in r0['steps']),reverse=True)
    mark_abs=abs(r0['steps'][-1][5])
    members='; '.join(f"{r['lab']}{r['mode']}槽{r['slot']}{'同分' if r['tied'] else '强制'}"
                       f"(即时差{r['imm']:+.6f},正/负步{r['npos']}/{r['nneg']},P{r['P']:+.6f},N{r['N']:+.6f},净{r['net']:+.6f})" for r in rs)
    print(f" C{ci} 毛/槽={r0['gross']:.6f} 步{len(r0['steps'])} 重数{len(rs)} 带符号变体{n_signed} 型={typ} "
          f"G={r0['G']:.6f} 抵消{r0['cancel']:.1%} |即时差|={abs(r0['imm']):.6f} "
          f"类毛合计{cg:.6f}(占12槽毛{cg/gross_tot:.1%}) 类被抵消额{cc:.6f}(占12槽被抵消额{cc/canc_tot:.1%}) "
          f"类净和{net_sum:+.6f} 类|净|和{absnet_sum:.6f} 类内净相消率{(1-abs(net_sum)/absnet_sum if absnet_sum else 0):.1%} "
          f"top1|步|占毛{abssteps[0]/r0['gross']:.1%} top3|步|占毛{sum(abssteps[:3])/r0['gross']:.1%} "
          f"盯市|步|占毛{mark_abs/r0['gross']:.1%} 最大/最小|步|={abssteps[0]/abssteps[-1]:.1f}倍")
    print(f"    成员: {members}")
# 10种带符号序列
signed_map={}
for r in SLOT_RECORDS:
    signed_map.setdefault(tuple(round(x[5],6) for x in r['steps']),[]).append(r)
assert len(signed_map)==10
assert sorted((len(v) for v in signed_map.values()),reverse=True)==[2,2,1,1,1,1,1,1,1,1]
signed_list=sorted(signed_map.values(),key=lambda rs:(-rs[0]['cancel'],-rs[0]['gross'],-rs[0]['net']))
print('\nSIGNED10 10种带符号步序列逐种构成(按抵消率降序/同抵消毛降序/净降序)')
for si,rs in enumerate(signed_list,1):
    r0=rs[0]
    members='; '.join(f"{r['lab']}{r['mode']}槽{r['slot']}{'同分' if r['tied'] else '强制'}" for r in rs)
    print(f" S{si} 类C{class_id[id(r0)]} 重数{len(rs)} 毛={r0['gross']:.6f} G={r0['G']:.6f} 抵消{r0['cancel']:.1%} "
          f"正/负步{r0['npos']}/{r0['nneg']} P={r0['P']:+.6f} N={r0['N']:+.6f} 净={r0['net']:+.6f} 成员: {members}")
# 重数/构成计数
from collections import Counter as _C
print(f"\nMULTIPLICITY 类重数分布{sorted(_C(len(v) for v in classes.values()).items())}(重数:类数); "
      f"带符号序列重数分布{sorted(_C(len(v) for v in signed_map.values()).items())}(重数:种数); "
      f"12槽同分{sum(1 for r in SLOT_RECORDS if r['tied'])}/强制{sum(1 for r in SLOT_RECORDS if not r['tied'])}; "
      f"逐口径槽数{dict(_C(r['mode'] for r in SLOT_RECORDS))}; 逐对槽数{dict(_C(r['lab'] for r in SLOT_RECORDS))}")
# 归一化路径:逐步|步|/毛 归类,同路径不同缩放应合并
norm_map={}
for r in SLOT_RECORDS:
    key=tuple(round(abs(x[5])/r['gross'],6) for x in r['steps'])
    norm_map.setdefault(key,[]).append(r)
print(f"\nNORMPATH 按逐步|步|/毛归一化归类:路径{len(norm_map)}条(7类=5条路径+缩放分裂)")
for pi,rs in enumerate(sorted(norm_map.values(),key=lambda v:(-v[0]['cancel'],-max(r['gross'] for r in v))),1):
    cids=sorted(set(class_id[id(r)] for r in rs))
    grosses=sorted(set(round(r['gross'],6) for r in rs))
    imms=sorted(set(round(abs(r['imm']),6) for r in rs))
    assert len(set(round(r['G'],6) for r in rs))==1 and len(set(round(r['cancel']*100,1) for r in rs))==1
    assert len(set(tuple((x[0],x[2]) for x in r['steps']) for r in rs))==1
    if len(grosses)>1:
        assert abs(grosses[-1]/grosses[0]-imms[-1]/imms[0])<1e-4  # 毛比=|即时差|比(缩放)
    print(f" P{pi} 含类{[f'C{c}' for c in cids]} 槽{len(rs)} G={rs[0]['G']:.6f} 抵消{rs[0]['cancel']:.1%} "
          f"毛取值{grosses} |即时差|取值{imms} 毛比{grosses[-1]/grosses[0]:.4f} "
          f"成员{'; '.join(r['lab']+r['mode']+'槽'+str(r['slot']) for r in rs)}")
assert len(norm_map)==5
# 去重层级:12槽 / 10种带符号代表 / 7类代表 / 5路径代表(代表=该组首个成员,仅量级)
def dedup_stats(groups,label):
    reps=[rs[0] for rs in groups]
    g=sum(r['gross'] for r in reps); c=sum(2*min(r['P'],-r['N']) for r in reps)
    print(f" {label}: 代表{len(reps)} 毛合计{g:.6f} 被抵消额合计{c:.6f} 加权抵消{c/g:.1%} "
          f"抵消率简单均值{sum(r['cancel'] for r in reps)/len(reps):.1%} 净和{sum(r['net'] for r in reps):+.6f}")
    return g,c
print('\nDEDUP 去重层级量级(代表取组内首成员;跨组重复计,非独立样本统计)')
dedup_stats([[r] for r in SLOT_RECORDS],'12槽全计')
dedup_stats(list(signed_map.values()),'10种带符号去重')
dedup_stats(class_list,'7类去重')
dedup_stats(list(norm_map.values()),'5路径去重')
# 类份额集中度
class_shares=sorted((sum(r['gross'] for r in rs)/gross_tot for rs in class_list),reverse=True)
print(f"CONCENTRATION 类毛份额降序{[f'{x:.1%}' for x in class_shares]}; 最大类占{class_shares[0]:.1%},前3类合计{sum(class_shares[:3]):.1%}; "
      f"重数>=2的4类含{sum(len(rs) for rs in class_list if len(rs)>=2)}/12槽,单例3类含3/12槽")

# ---- 5483 新增:归一化5路径逐条构成与分裂来源(只审计) ----
path_list=sorted(norm_map.values(),key=lambda v:(-v[0]['cancel'],-max(r['gross'] for r in v)))
assert len(path_list)==5
assert [sorted(set(class_id[id(r)] for r in rs)) for rs in path_list]==[[1],[2,3],[4],[5],[6,7]]
assert [len(rs) for rs in path_list]==[3,3,1,2,3]
# 带符号归一化变体:逐步 delta/毛
signed_norm={}
for r in SLOT_RECORDS:
    signed_norm.setdefault(tuple(round(x[5]/r['gross'],6) for x in r['steps']),[]).append(r)
print(f"\nPATH5 归一化5路径逐条构成(路径号同5478 P1-P5:抵消降序;份额分母=12槽跨组重复计毛{gross_tot:.6f}/被抵消额{canc_tot:.6f})")
print(f"SIGNEDNORM 带符号归一化序列{len(signed_norm)}种(带符号未归一化10种;差额源于同符号型不同缩放,见下)")
assert len(signed_norm)==9
for pi,rs in enumerate(path_list,1):
    r0=rs[0]
    cids=sorted(set(class_id[id(r)] for r in rs))
    # 路径内恒同:底层净序列r、日期-股票、G、抵消、归一化|步|份额
    assert len(set(tuple(round(x[3],10) for x in r['steps']) for r in rs))==1
    assert len(set(tuple((x[0],x[2]) for x in r['steps']) for r in rs))==1
    assert len(set(round(r['G'],6) for r in rs))==1
    shares=[abs(x[5])/r0['gross'] for x in r0['steps']]
    assert abs(sum(shares)-1)<1e-12
    for r in rs:
        assert max(abs(abs(x[5])/r['gross']-sh) for x,sh in zip(r['steps'],shares))<1e-9
        # |即时差| = 槽资本 x pair两股净差(分裂来源恒等式)
        assert abs(abs(r['imm'])-r['cap']*r['pair_diff'])<1e-9
    # G = prod(1+r_later)*盯市因子,步r含盯市净为末步
    assert abs(float(np.prod([1+x[3] for x in r0['steps']]))-r0['G'])<1e-9
    srt=sorted(shares,reverse=True); hhi=sum(x*x for x in shares)
    cg=sum(r['gross'] for r in rs); cc=sum(2*min(r['P'],-r['N']) for r in rs)
    net_sum=sum(r['net'] for r in rs); absnet=sum(abs(r['net']) for r in rs)
    sign_pats={}
    for r in rs:
        sign_pats.setdefault(tuple(1 if x[5]>0 else -1 for x in r['steps']),[]).append(r)
    signed_vars=len(set(tuple(round(x[5],6) for x in r['steps']) for r in rs))
    rseq=[x[3] for x in r0['steps']]
    members='; '.join(f"{r['lab']}{r['mode']}槽{r['slot']}{'同分' if r['tied'] else '强制'}"
        f"(类C{class_id[id(r)]},槽资本{r['cap']:.6f},即时差{r['imm']:+.6f},毛{r['gross']:.6f},净{r['net']:+.6f})" for r in rs)
    print(f" P{pi} 含类{[f'C{c}' for c in cids]} 槽{len(rs)}/12({len(rs)/12:.1%}) 步{len(r0['steps'])} "
          f"G={r0['G']:.6f} 抵消{r0['cancel']:.1%} 净/毛{abs(r0['net'])/r0['gross']:.1%} "
          f"毛取值{sorted(set(round(r['gross'],6) for r in rs))} |即时差|取值{sorted(set(round(abs(r['imm']),6) for r in rs))} "
          f"槽资本取值{sorted(set(round(r['cap'],6) for r in rs))} pair净差{r0['pair_diff']:.4%}")
    print(f"    权重: 路径毛合计{cg:.6f}(占12槽毛{cg/gross_tot:.1%}) 被抵消额合计{cc:.6f}(占12槽{cc/canc_tot:.1%}) "
          f"净和{net_sum:+.6f} |净|和{absnet:.6f} 路径内净相消率{(1-abs(net_sum)/absnet if absnet else 0):.1%} "
          f"同分{sum(1 for r in rs if r['tied'])}/强制{sum(1 for r in rs if not r['tied'])} "
          f"带符号未归一化变体{signed_vars} 符号型{len(sign_pats)}({sorted(len(v) for v in sign_pats.values())}槽/型)")
    print(f"    步构成: 底层净正{sum(1 for x in rseq if x>0)}/净负{sum(1 for x in rseq if x<0)}(含末步盯市净{rseq[-1]:+.4%}) "
          f"归一化份额top1{srt[0]:.1%} top3{sum(srt[:3]):.1%} top5{sum(srt[:5]):.1%} HHI{hhi:.4f} 有效步数{1/hhi:.2f} "
          f"盯市份额{shares[-1]:.1%} 最大份额步@{days[r0['steps'][int(np.argmax(shares))][0]]}{r0['steps'][int(np.argmax(shares))][2]}")
    print("    STEPSEQ(离场日股票:底层净/归一化|步|份额) "+" ".join(
        f"{days[x[0]]}{x[2]}:{x[3]:+.2%}/{sh:.1%}{'*' if x[6] else ''}" for x,sh in zip(r0['steps'],shares))+" (*=盯市步)")
    print(f"    成员: {members}")
    # 类间分裂:逐步|步|比是否恒定、分裂自哪一步
    if len(cids)>1:
        reps=[next(r for r in rs if class_id[id(r)]==c) for c in cids]
        ratios=[abs(b[5])/abs(a[5]) for a,b in zip(reps[0]['steps'],reps[1]['steps'])]
        print(f"    SPLIT 类C{cids[0]}->C{cids[1]}: 逐步|步|比 min{min(ratios):.6f} max{max(ratios):.6f} "
              f"首步比{ratios[0]:.6f} 毛比{reps[1]['gross']/reps[0]['gross']:.6f} "
              f"|即时差|比{abs(reps[1]['imm'])/abs(reps[0]['imm']):.6f} 槽资本比{reps[1]['cap']/reps[0]['cap']:.6f} "
              f"-> 分裂自第1步起全程等比缩放,无单步分叉点;源=槽资本不同档(pair净差同为{r0['pair_diff']:.4%})")
        assert max(ratios)-min(ratios)<1e-6
        assert abs(ratios[0]-reps[1]['gross']/reps[0]['gross'])<1e-6
    else:
        print(f"    SPLIT 无类间分裂: {len(rs)}槽同类C{cids[0]},|即时差|单档{abs(r0['imm']):.6f}(槽资本单档{r0['cap']:.6f})")
# 跨路径分叉:P3 vs P4(同为3月槽1,首步不同股)与P2后缀关系
p3,p4,p2=path_list[2][0],path_list[3][0],path_list[1][0]
assert (p3['lab'],p3['slot'])==(p4['lab'],p4['slot'])==('3月对',1)
diff=[i for i,(a,b) in enumerate(zip(p3['steps'],p4['steps'])) if (a[0],a[2])!=(b[0],b[2]) or abs(a[3]-b[3])>1e-12]
print(f"\nCROSS P3(base槽1)vsP4(zero/mean槽1): 步序列差异步索引{diff}(0起,共{len(p3['steps'])}步) "
      f"首步P3 {days[p3['steps'][0][0]]}{p3['steps'][0][2]}净{p3['steps'][0][3]:+.4%} vs P4 {days[p4['steps'][0][0]]}{p4['steps'][0][2]}净{p4['steps'][0][3]:+.4%}; "
      f"其余{len(p3['steps'])-len(diff)}步日期/股票/底层净逐一相同; G比{p4['G']/p3['G']:.6f}=(1+首步净P4)/(1+首步净P3)={(1+p4['steps'][0][3])/(1+p3['steps'][0][3]):.6f}")
assert diff==[0] and abs(p4['G']/p3['G']-(1+p4['steps'][0][3])/(1+p3['steps'][0][3]))<1e-9
for lab,pp in (('P3',p3),('P4',p4)):
    assert [(x[0],x[2]) for x in p2['steps']]==[(x[0],x[2]) for x in pp['steps'][1:]]
    assert max(abs(a[3]-b[3]) for a,b in zip(p2['steps'],pp['steps'][1:]))<1e-12
print(f"CROSS P2(4月槽1,{len(p2['steps'])}步)步序列=P3/P4步序列去掉首步后的后缀(日期/股票/底层净逐一相同,断言过); "
      f"P1=3月槽0三口径,P5=4月槽2三口径; 5路径=4个(对x槽)位置中3月槽1因首步股不同拆2条,其余3位置各1条")
# 路径权重集中度与计数闭环
pw=sorted((sum(r['gross'] for r in rs)/gross_tot for rs in path_list),reverse=True)
pc=sorted((sum(2*min(r['P'],-r['N']) for r in rs)/canc_tot for rs in path_list),reverse=True)
print(f"PATHWEIGHT 路径毛份额降序{[f'{x:.1%}' for x in pw]} 前2合计{sum(pw[:2]):.1%}; 被抵消额份额降序{[f'{x:.1%}' for x in pc]} 前2合计{sum(pc[:2]):.1%}; "
      f"槽重数{[len(rs) for rs in path_list]}合计12; 类数{[len(set(class_id[id(r)] for r in rs)) for rs in path_list]}合计7=5路径+2缩放分裂; "
      f"符号型合计{sum(len(set(tuple(1 if x[5]>0 else -1 for x in r['steps']) for r in rs)) for rs in path_list)}=带符号归一化{len(signed_norm)}种,带符号未归一化10种多1种=P2负号型有2档缩放")


# ---- 5488 新增:槽资本档逐槽构成与等比缩放验证(只审计) ----
# 路径归属/档位:档序按路径内资本升序(低档=1);缩放比=本槽资本/路径最高档资本
path_of={}
for pi,rs in enumerate(path_list,1):
    for r in rs: path_of[id(r)]=pi
tier_of={}; scale_of={}
for pi,rs in enumerate(path_list,1):
    caps_sorted=sorted(set(round(r['cap'],6) for r in rs))
    for r in rs:
        tier_of[id(r)]=(caps_sorted.index(round(r['cap'],6))+1,len(caps_sorted))
        scale_of[id(r)]=r['cap']/max(x['cap'] for x in rs)
# (路径,档) 与7类一一对应;单档路径单类,双档路径双类
pt_pairs=sorted(set((path_of[id(r)],tier_of[id(r)][0]) for r in SLOT_RECORDS))
assert len(pt_pairs)==7
for pi,rs in enumerate(path_list,1):
    assert len(set(tier_of[id(r)][0] for r in rs))==len(set(class_id[id(r)] for r in rs))
    # 同(路径,档)必同类,同(路径,类)必同档
    for a in rs:
        for b in rs:
            assert (tier_of[id(a)][0]==tier_of[id(b)][0])==(class_id[id(a)]==class_id[id(b)])
# 全局资本值档:12槽 distinct 资本值及其槽数/路径分布
from collections import defaultdict as _dd
by_cap=_dd(list)
for r in SLOT_RECORDS: by_cap[round(r['cap'],6)].append(r)
print(f"\nCAPTIER 全局槽资本值{len(by_cap)}档(12槽): "+"; ".join(
    f"{c:.6f}x{len(rs)}槽(路径{sorted(set(path_of[id(r)] for r in rs))},"
    f"{'/'.join(r['lab']+r['mode']+'槽'+str(r['slot']) for r in rs)})"
    for c,rs in sorted(by_cap.items(),reverse=True)))
assert sorted(len(v) for v in by_cap.values())==[1,1,2,2,3,3]
print('SLOTCAP 12槽逐槽资本档构成(按路径P1-P5、路径内资本升序;缩放比=资本/路径最高档资本,'
      '预测毛=路径最高档毛x缩放比)')
for pi,rs in enumerate(path_list,1):
    ref=max(rs,key=lambda r:r['cap'])
    for r in sorted(rs,key=lambda r:(r['cap'],r['mode'])):
        ratios=[abs(x[5])/abs(y[5]) for x,y in zip(r['steps'],ref['steps'])]
        # 等比验证:逐步|步|比恒定且=缩放比=毛比=|即时差|比;带符号比=符号x缩放比恒定
        assert max(ratios)-min(ratios)<1e-6 and abs(ratios[0]-scale_of[id(r)])<1e-6
        assert abs(r['gross']/ref['gross']-scale_of[id(r)])<1e-6
        assert abs(abs(r['imm'])/abs(ref['imm'])-scale_of[id(r)])<1e-6
        sratios=[x[5]/y[5] for x,y in zip(r['steps'],ref['steps'])]
        assert max(sratios)-min(sratios)<1e-6 and abs(abs(sratios[0])-scale_of[id(r)])<1e-6
        # 路径内恒定量:毛/资本、毛/|即时差|、|净|/资本 与参照槽一致
        assert abs(r['gross']/r['cap']-ref['gross']/ref['cap'])<1e-6
        assert abs(r['gross']/abs(r['imm'])-ref['gross']/abs(ref['imm']))<1e-6
        assert abs(abs(r['net'])/r['cap']-abs(ref['net'])/ref['cap'])<1e-6
        ti,nt=tier_of[id(r)]
        print(f" P{pi} 类C{class_id[id(r)]} {r['lab']}{r['mode']}槽{r['slot']}{'同分' if r['tied'] else '强制'} "
              f"资本{r['cap']:.6f} 档{ti}/{nt}({'单档' if nt==1 else '低档' if ti==1 else '高档'}) "
              f"缩放比{scale_of[id(r)]:.6f}(逆比{1/scale_of[id(r)]:.4f}) 即时差{r['imm']:+.6f} 毛{r['gross']:.6f} "
              f"预测毛{ref['gross']*scale_of[id(r)]:.6f} 净{r['net']:+.6f} 毛/资本{r['gross']/r['cap']:.6f} "
              f"毛/|即时差|{r['gross']/abs(r['imm']):.4f} 逐步|步|比min{min(ratios):.6f}/max{max(ratios):.6f} "
              f"带符号步比{sratios[0]:+.6f}(全程恒定,断言过;参照槽={ref['lab']}{ref['mode']}槽{ref['slot']})")
print('\nTIERPATH 逐路径资本档构成(档间差/低档毛缺口=低档槽毛放大到最高档的算术差,非反事实收益)')
gap_tot=0.0
for pi,rs in enumerate(path_list,1):
    caps_sorted=sorted(set(r['cap'] for r in rs))  # 用未舍入资本算比,避免与SLOTCAP差末位
    hi=max(rs,key=lambda r:r['cap']); pg=sum(r['gross'] for r in rs)
    parts=[]
    for ci,c in enumerate(caps_sorted,1):
        trs=[r for r in rs if r['cap']==c]
        tg=sum(r['gross'] for r in trs); tc=sum(2*min(r['P'],-r['N']) for r in trs)
        parts.append(f"档{ci}资本{c:.6f} 缩放比{c/caps_sorted[-1]:.6f} 槽{len(trs)}"
                     f"({'/'.join(r['mode']+('同分' if r['tied'] else '强制') for r in trs)},类C{class_id[id(trs[0])]}) "
                     f"毛合计{tg:.6f}(占路径毛{tg/pg:.1%}/占12槽毛{tg/gross_tot:.1%}) "
                     f"被抵消额{tc:.6f} 净和{sum(r['net'] for r in trs):+.6f} "
                     f"即时差符号{''.join('+' if r['imm']>0 else '-' for r in trs)}")
    if len(caps_sorted)>1:
        lo=[r for r in rs if r['cap']==caps_sorted[0]]
        gap=sum(hi['gross']-r['gross'] for r in lo); gap_tot+=gap
        gap_txt=(f"档间资本差{caps_sorted[-1]-caps_sorted[0]:.6f}(高/低比{caps_sorted[-1]/caps_sorted[0]:.6f},"
                 f"低档为高档的{caps_sorted[0]/caps_sorted[-1]:.4%}); 低档{len(lo)}槽毛缺口{gap:.6f}"
                 f"(占路径毛{gap/pg:.2%}/占12槽毛{gap/gross_tot:.2%}); "
                 f"若全槽同最高档路径毛{hi['gross']*len(rs):.6f} vs 实际{pg:.6f}")
    else:
        gap_txt=f"单档无档间差; 全槽同档路径毛{pg:.6f}"
    print(f" P{pi} 档数{len(caps_sorted)} 槽{len(rs)} pair净差{rs[0]['pair_diff']:.4%} "
          f"毛/资本恒定值{rs[0]['gross']/rs[0]['cap']:.6f} 毛/|即时差|恒定值{rs[0]['gross']/abs(rs[0]['imm']):.4f}: "
          +"; ".join(parts)+f"; {gap_txt}")
print(f"TIERGAP 双档路径低档毛缺口合计{gap_tot:.6f}(占12槽毛{gap_tot/gross_tot:.2%}); "
      f"单档路径3条(P1/P3/P4)含{sum(len(path_list[i]) for i in (0,2,3))}槽,双档路径2条(P2/P5)含"
      f"{sum(len(path_list[i]) for i in (1,4))}槽; (路径,档)组合{len(pt_pairs)}个=7个|步|等价类(断言过)")
# 口径x档位分布:同一(对,槽)位置上三口径资本是否同档
print('MODETIER 逐(对,槽)位置三口径资本档(同位置跨口径比较)')
for lab in ('3月对','4月对'):
    for slot in sorted(set(r['slot'] for r in SLOT_RECORDS if r['lab']==lab)):
        rs=[r for r in SLOT_RECORDS if r['lab']==lab and r['slot']==slot]
        caps={r['mode']:r['cap'] for r in rs}
        print(f" {lab}槽{slot} 路径{sorted(set(path_of[id(r)] for r in rs))} "
              f"资本 base={caps['base']:.6f} zero={caps['zero']:.6f} mean={caps['mean']:.6f} "
              f"distinct档{len(set(round(c,6) for c in caps.values()))} 最大-最小{max(caps.values())-min(caps.values()):.6f} "
              f"高档口径{[m for m,c in caps.items() if c==max(caps.values())]} "
              f"低档口径{[m for m,c in caps.items() if c==min(caps.values())]}")
# 同资本跨路径:P3/P4同资本0.528238但路径不同(首步股不同),资本同档不等于同路径
same_cap_cross=[(c,sorted(set(path_of[id(r)] for r in rs))) for c,rs in by_cap.items()
                if len(set(path_of[id(r)] for r in rs))>1]
print(f"CROSSCAP 同一资本值跨多路径的档{same_cap_cross}(资本同档不等于同路径:P3/P4首步股不同,见5483 CROSS); "
      f"其余{len(by_cap)-len(same_cap_cross)}档各属单一路径")
assert same_cap_cross==[(0.528238,[3,4])]


# ---- 5493 新增:低档3槽毛缺口逐槽构成(只审计) ----
# 定义同5488:低档=双档路径(P2/P5)中资本较低档;单槽毛缺口=路径最高档毛-本槽毛
# =本槽毛x(逆比-1)=最高档毛x(1-缩放比)=档间资本差x(毛/资本),纯等比算术量。
low_slots=[]
for pi,rs in enumerate(path_list,1):
    caps_sorted=sorted(set(r['cap'] for r in rs))
    if len(caps_sorted)<2: continue
    ref=max(rs,key=lambda r:r['cap']); pg=sum(r['gross'] for r in rs)
    for r in sorted([x for x in rs if x['cap']==caps_sorted[0]],key=lambda x:x['mode']):
        gap=ref['gross']-r['gross']; sc=scale_of[id(r)]
        # 三种等价分解断言
        assert abs(gap-r['gross']*(1/sc-1))<1e-9
        assert abs(gap-ref['gross']*(1-sc))<1e-9
        assert abs(gap-(ref['cap']-r['cap'])*(r['gross']/r['cap']))<1e-9
        assert abs(gap-(abs(ref['imm'])-abs(r['imm']))*(r['gross']/abs(r['imm'])))<1e-9
        # 逐步缺口:|参照步|-|本槽步| 逐项=(1-缩放比)|参照步|,合计=毛缺口
        step_gaps=[abs(y[5])-abs(x[5]) for x,y in zip(r['steps'],ref['steps'])]
        assert abs(sum(step_gaps)-gap)<1e-9
        assert all(abs(g-(1-sc)*abs(y[5]))<1e-9 for g,y in zip(step_gaps,ref['steps']))
        low_slots.append(dict(pi=pi,r=r,ref=ref,gap=gap,sc=sc,pg=pg,step_gaps=step_gaps))
assert len(low_slots)==3
gap_total=sum(x['gap'] for x in low_slots)
# 核对题目数字
assert abs(round(gap_total,6)-0.011484)<5e-7, gap_total
assert abs(round(gap_total/gross_tot*100,2)-1.61)<0.005
assert abs(round(gross_tot,6)-0.715179)<5e-7
assert abs(gap_total-gap_tot)<1e-12  # 与5488 TIERGAP 合计一致
print(f"\nLOWGAP5493 低档{len(low_slots)}槽毛缺口逐槽构成(缺口=最高档毛-本槽毛;分母12槽毛{gross_tot:.6f},跨组重复计)")
for x in sorted(low_slots,key=lambda x:-x['gap']):
    r,ref,gap,sc=x['r'],x['ref'],x['gap'],x['sc']
    sg=sorted(zip(x['step_gaps'],r['steps']),reverse=True)
    # P/N/被抵消/|净| 缺口按绝对量等比:参照绝对量-本槽绝对量(镜像槽P/N互换,见下)
    print(f" P{x['pi']} 类C{class_id[id(r)]} {r['lab']}{r['mode']}槽{r['slot']}{'同分' if r['tied'] else '强制'} "
          f"资本{r['cap']:.6f}(最高档{ref['cap']:.6f},档差{ref['cap']-r['cap']:.6f}) 缩放比{sc:.6f} "
          f"毛{r['gross']:.6f}->最高档毛{ref['gross']:.6f} 缺口{gap:.6f} "
          f"占缺口合计{gap/gap_total:.2%} 占12槽毛{gap/gross_tot:.4%} 占路径毛{gap/x['pg']:.4%} "
          f"占本槽毛{gap/r['gross']:.4%}(=逆比-1) 占最高档毛{gap/ref['gross']:.4%}(=1-缩放比) "
          f"分解:档差x毛/资本{(ref['cap']-r['cap'])*(r['gross']/r['cap']):.6f} "
          f"|即时差|差{abs(ref['imm'])-abs(r['imm']):.6f}x毛/|即时差|{r['gross']/abs(r['imm']):.4f} "
          f"P缺口(绝对量){max(ref['P'],-ref['N'])-max(r['P'],-r['N']):.6f}/{min(ref['P'],-ref['N'])-min(r['P'],-r['N']):.6f}(主导边/次边) "
          f"被抵消额缺口{2*min(ref['P'],-ref['N'])-2*min(r['P'],-r['N']):.6f} |净|缺口{abs(ref['net'])-abs(r['net']):.6f} "
          f"盯市步缺口{x['step_gaps'][-1]:.6f}(占本槽缺口{x['step_gaps'][-1]/gap:.2%}) "
          f"最大步缺口{sg[0][0]:.6f}@{days[sg[0][1][0]]}{sg[0][1][2]}(占本槽缺口{sg[0][0]/gap:.2%}) "
          f"top3步缺口合计{sum(g for g,_ in sg[:3]):.6f}(占本槽缺口{sum(g for g,_ in sg[:3])/gap:.2%}) 步数{len(r['steps'])}")
    print("    STEPGAP(离场日股票:步缺口/占本槽缺口) "+" ".join(
        f"{days[st[0]]}{st[2]}:{g:.6f}/{g/gap:.1%}{'*' if st[6] else ''}" for g,st in zip(x['step_gaps'],r['steps']))+" (*=盯市步)")
# 合计与分组构成
from collections import defaultdict as _dd2
def _grp(keyfn,label):
    g=_dd2(float); n=_dd2(int)
    for x in low_slots: g[keyfn(x)]+=x['gap']; n[keyfn(x)]+=1
    print(f" {label}: "+"; ".join(f"{k} 槽{n[k]} 缺口{v:.6f}(占缺口合计{v/gap_total:.2%}/占12槽毛{v/gross_tot:.4%})" for k,v in sorted(g.items(),key=lambda kv:-kv[1])))
    assert abs(sum(g.values())-gap_total)<1e-12
print(f"LOWGAPTOTAL 低档3槽缺口合计{gap_total:.6f} 占12槽毛{gap_total/gross_tot:.4%}(题目0.011484/1.61%,断言复现); "
      f"低档3槽毛合计{sum(x['r']['gross'] for x in low_slots):.6f}(占12槽毛{sum(x['r']['gross'] for x in low_slots)/gross_tot:.2%}) "
      f"等比放大到最高档后{sum(x['ref']['gross'] for x in low_slots):.6f}; 缺口/低档毛合计{gap_total/sum(x['r']['gross'] for x in low_slots):.4%}; "
      f"若12槽全同最高档总毛{gross_tot+gap_total:.6f},缺口占该假想分母{gap_total/(gross_tot+gap_total):.4%}(纯算术,非反事实)")
_grp(lambda x:f"P{x['pi']}",'按路径')
_grp(lambda x:x['r']['mode'],'按口径')
_grp(lambda x:'同分' if x['r']['tied'] else '强制','按同分/强制')
shares=sorted((x['gap']/gap_total for x in low_slots),reverse=True)
hhi=sum(v*v for v in shares)
print(f"LOWGAPCONC 逐槽缺口份额降序{[f'{v:.2%}' for v in shares]} HHI{hhi:.4f} 有效槽数{1/hhi:.2f}; "
      f"P2两低档槽缺口逐槽相等(镜像对,同资本同毛):{abs(low_slots[0]['gap']-low_slots[1]['gap'])<1e-12 if low_slots[0]['pi']==low_slots[1]['pi']==2 else '见逐槽行'}; "
      f"最大单槽/最小单槽缺口比{max(x['gap'] for x in low_slots)/min(x['gap'] for x in low_slots):.2f}倍; "
      f"高档/单档共9槽缺口按定义为0")
print('UNVERIFIED5493 低档毛缺口为等比算术量级、非可实现反事实收益,其经济含义未核实;缺口构成的样本外稳定性未核实')

print('NOTE 步符号=D符号x该笔净符号,D符号全程不变(断言):D>0槽正步=盈利笔、负步=亏损笔;'
      'D<0槽正步=亏损笔、负步=盈利笔。净下游小不是步小,而是P与|N|接近;抵消率与净/毛互补。')
print('UNVERIFIED5488 槽资本不同档的上游成因(此前口径分叉如何累积到该资本差)未逐笔溯源/资本档构成的样本外稳定性/低档毛缺口为等比算术量级非可实现反事实:未核实')
print('UNVERIFIED 修复真值(zero/mean孰真)/毒格与新入股vr真值/真实成交价与滑点/跨numpy版本同分顺序/'
      '只剩1空槽时翻转决定入选的情形(本样本未发生)/下游19项精确修正数/周等权t与差值t:未核实;'
      '构成在0.25%/1%成本下未算(本项仅@0.5%);4月base/mean为强制互换量级、非排序可达;'
      '终点盯市步为未平仓盯市、非已实现离场,其后实现值未核实')

# ---- 5498 新增:P2镜像对占低档缺口96.31%的逐槽/强制槽构成(只审计) ----
# 定义同5493:低档缺口=路径最高档毛-本槽毛(等比算术量,非可实现反事实)。
# 本项只拆:P2两低档槽各自缺口/镜像恒等/强制属性,其余低档槽(P5一槽)占比,
# 以及12槽中强制槽的缺口分布;不扫阈值、不选优口径、修复真值未核实。
p2_low=sorted([x for x in low_slots if x['pi']==2],key=lambda x:x['r']['mode'])
rest_low=[x for x in low_slots if x['pi']!=2]
assert len(p2_low)==2 and len(rest_low)==1
assert [x['r']['mode'] for x in p2_low]==['base','mean']
assert all(x['r']['lab']=='4月对' and x['r']['slot']==1 for x in p2_low)
assert rest_low[0]['pi']==5 and rest_low[0]['r']['mode']=='base' and rest_low[0]['r']['slot']==2
# 强制属性:tied=False 即两股score非同分、强制互换(非排序可达);3个低档槽全强制
assert all(not x['r']['tied'] for x in low_slots)
p2_gap=sum(x['gap'] for x in p2_low); rest_gap=rest_low[0]['gap']
assert abs(p2_gap+rest_gap-gap_total)<1e-12
assert abs(round(p2_gap/gap_total*100,2)-96.31)<0.005  # 题目96.31%复算
assert abs(round(rest_gap/gap_total*100,2)-3.69)<0.005
# 镜像恒等:同资本/同毛/同缩放比/同缺口,净与即时差互为相反数,P/N互换,逐步带符号步逐一反号
a,b=p2_low[0]['r'],p2_low[1]['r']
assert abs(a['cap']-b['cap'])<1e-12 and abs(a['gross']-b['gross'])<1e-12
assert abs(p2_low[0]['gap']-p2_low[1]['gap'])<1e-12 and abs(p2_low[0]['sc']-p2_low[1]['sc'])<1e-12
assert abs(a['net']+b['net'])<1e-12 and abs(a['imm']+b['imm'])<1e-12
assert abs(a['P']+b['N'])<1e-12 and abs(a['N']+b['P'])<1e-12
assert len(a['steps'])==len(b['steps'])
assert all(abs(x[5]+y[5])<1e-12 for x,y in zip(a['steps'],b['steps']))
assert all(x[0]==y[0] and x[2]==y[2] for x,y in zip(a['steps'],b['steps']))
print(f"\nP2MIRROR5498 P2镜像对低档缺口构成(分母低档3槽缺口合计{gap_total:.6f};12槽毛{gross_tot:.6f}跨组重复计)")
for x in p2_low:
    r,ref=x['r'],x['ref']
    print(f" P2 {r['lab']}{r['mode']}槽{r['slot']}强制(非同分,score不等) 类C{class_id[id(r)]} "
          f"资本{r['cap']:.6f}(最高档{ref['cap']:.6f}=4月zero槽1同分,档差{ref['cap']-r['cap']:.6f}) 缩放比{x['sc']:.6f} "
          f"毛{r['gross']:.6f}->最高档毛{ref['gross']:.6f} 缺口{x['gap']:.6f} "
          f"占低档缺口合计{x['gap']/gap_total:.4%} 占P2对缺口{x['gap']/p2_gap:.2%} 占12槽毛{x['gap']/gross_tot:.4%} "
          f"占P2路径毛{x['gap']/x['pg']:.4%} 即时差{r['imm']:+.6f} 净{r['net']:+.6f} P{r['P']:+.6f}/N{r['N']:+.6f} 步{len(r['steps'])}")
print(f" P2对合计 缺口{p2_gap:.6f} 占低档缺口合计{p2_gap/gap_total:.4%}(题目96.31%,断言复现) "
      f"占12槽毛{p2_gap/gross_tot:.4%} 占P2路径毛{p2_gap/p2_low[0]['pg']:.4%}; "
      f"两槽缺口逐槽相等(各{p2_low[0]['gap']:.6f},各占对内50.00%),净和{a['net']+b['net']:+.6f}/即时差和{a['imm']+b['imm']:+.6f}(镜像相消,断言过)")
x=rest_low[0]; r,ref=x['r'],x['ref']
print(f" 其余低档槽 P5 {r['lab']}{r['mode']}槽{r['slot']}强制 类C{class_id[id(r)]} "
      f"资本{r['cap']:.6f}(最高档{ref['cap']:.6f},档差{ref['cap']-r['cap']:.6f}) 缩放比{x['sc']:.6f} "
      f"毛{r['gross']:.6f}->最高档毛{ref['gross']:.6f} 缺口{rest_gap:.6f} "
      f"占低档缺口合计{rest_gap/gap_total:.4%} 占12槽毛{rest_gap/gross_tot:.4%} 占P5路径毛{rest_gap/x['pg']:.4%} "
      f"即时差{r['imm']:+.6f} 净{r['net']:+.6f}")
# 集中倍数分解:P2对/rest = 槽数比 x 档差比 x (毛/资本)比,恒等断言
capdiff_ratio=(p2_low[0]['ref']['cap']-a['cap'])/(ref['cap']-r['cap'])
gcap_ratio=(a['gross']/a['cap'])/(r['gross']/r['cap'])
assert abs(p2_gap/rest_gap-2*capdiff_ratio*gcap_ratio)<1e-9
assert abs(p2_low[0]['gap']/rest_gap-capdiff_ratio*gcap_ratio)<1e-9
print(f"P2CONC5498 P2对缺口/其余低档缺口={p2_gap/rest_gap:.4f}倍 = 槽数2 x 档差比{capdiff_ratio:.4f}"
      f"({p2_low[0]['ref']['cap']-a['cap']:.6f}/{ref['cap']-r['cap']:.6f}) x 毛/资本比{gcap_ratio:.4f}"
      f"({a['gross']/a['cap']:.6f}/{r['gross']/r['cap']:.6f})(恒等断言过); "
      f"P2单槽/其余单槽={p2_low[0]['gap']/rest_gap:.4f}倍; "
      f"1-缩放比 P2={1-p2_low[0]['sc']:.4%} vs P5={1-x['sc']:.4%}(比{(1-p2_low[0]['sc'])/(1-x['sc']):.4f}倍)")
# 强制槽全景:12槽同分/强制 x 低档/非低档 的槽数与缺口(非低档缺口按定义0)
low_ids=set(id(x['r']) for x in low_slots)
gap_by_id={id(x['r']):x['gap'] for x in low_slots}
cells={}
for rr in SLOT_RECORDS:
    key=('同分' if rr['tied'] else '强制','低档' if id(rr) in low_ids else '高档/单档')
    n,g=cells.get(key,(0,0.0)); cells[key]=(n+1,g+gap_by_id.get(id(rr),0.0))
assert sum(n for n,_ in cells.values())==12 and abs(sum(g for _,g in cells.values())-gap_total)<1e-12
forced=[rr for rr in SLOT_RECORDS if not rr['tied']]
print(f"FORCED5498 12槽构成: "+" ; ".join(
    f"{k[0]}{k[1]} {n}槽 缺口{g:.6f}(占低档缺口合计{g/gap_total:.2%})"
    for k,(n,g) in sorted(cells.items()))+
    f"; 强制槽共{len(forced)}槽({';'.join(rr['lab']+rr['mode']+'槽'+str(rr['slot'])+('低档' if id(rr) in low_ids else '高档/单档') for rr in forced)}),"
    f"其中P2镜像对2槽占强制槽数{2/len(forced):.2%}、占低档缺口{p2_gap/gap_total:.4%}; "
    f"同分槽缺口0(低档无同分槽); 强制非低档槽缺口按定义0")
# 去重算术敏感性:P2镜像对只计一槽代表时(纯算术,非独立样本修正)
dedup_total=p2_low[0]['gap']+rest_gap
print(f"DEDUP5498 纯算术敏感性:P2镜像对只计一槽代表则低档缺口合计{dedup_total:.6f},"
      f"P2代表占{ p2_low[0]['gap']/dedup_total:.4%}、其余占{rest_gap/dedup_total:.4%}; "
      f"原口径96.31%含镜像对双计(两口径base/mean各一槽),分母为跨组重复计合计、非独立样本统计")
print('UNVERIFIED5498 修复真值(zero/mean孰真)未核实、不得据P2对构成选优;base/mean两槽均为强制互换(非排序可达),'
      '缺口为等比算术量级非可实现反事实收益,其经济含义未核实;镜像对双计的去重口径仅算术敏感性、独立样本含义未核实;'
      '构成样本外稳定性未核实')

# ---- 5503 新增:镜像去重(只计一槽代表)份额92.8892%的逐槽构成(只审计) ----
# 定义同5498:低档缺口=路径最高档毛-本槽毛(等比算术量,非可实现反事实)。
# 去重= P2镜像对(base/mean 4月槽1,缺口逐槽相等)只计一槽代表,分母同步只计一槽;
# 纯算术敏感性,去重的独立样本含义未核实,不作修正结论、不选优口径。
g1=p2_low[0]['gap']; g2=p2_low[1]['gap']
assert abs(g1-g2)<1e-12
g=g1; rr=rest_gap; T=gap_total; D=dedup_total
assert abs(T-(2*g+rr))<1e-12 and abs(D-(g+rr))<1e-12 and abs(p2_gap-2*g)<1e-12
s_dedup=g/D; s_orig=p2_gap/T; s_rest_d=rr/D; s_rest_o=rr/T; s_each_o=g/T
# 题目数字独立复算:92.8892% vs原96.31%(5498精确值96.3135%)
assert abs(round(s_dedup*100,4)-92.8892)<0.00005, s_dedup
assert abs(round(s_rest_d*100,4)-7.1108)<0.00005
assert abs(round(s_orig*100,4)-96.3135)<0.00005 and abs(round(s_orig*100,2)-96.31)<0.005
assert abs(round(s_rest_o*100,4)-3.6865)<0.00005
assert abs(s_dedup+s_rest_d-1)<1e-12 and abs(s_orig+s_rest_o-1)<1e-12
print(f"\nDEDUP5503 镜像去重份额构成(只计一槽代表;原双计分母低档3槽缺口合计{T:.6f},去重分母2槽代表合计{D:.6f})")
print(f" 原双计: P2对(2槽)缺口{p2_gap:.6f}占{s_orig:.4%} | 逐槽各{g:.6f}占{s_each_o:.4%} | "
      f"其余低档P5 base槽2缺口{rr:.6f}占{s_rest_o:.4%} | 高档/单档9槽缺口0占0.0000%")
print(f" 去重后: P2代表(1槽)缺口{g:.6f}占{s_dedup:.4%}(题目92.8892%,断言复现) | "
      f"其余低档P5 base槽2缺口{rr:.6f}占{s_rest_d:.4%} | 高档/单档9槽缺口0占0.0000%(保留集11槽口径)")
print(f" 合计变化: 缺口合计{T:.6f}->{D:.6f} 减少{g:.6f}(=-一槽代表缺口,占原合计{g/T:.4%},去重/原={D/T:.4%}); "
      f"P2份额{s_orig:.4%}->{s_dedup:.4%} 差{(s_orig-s_dedup)*100:+.4f}pp(原-去重); "
      f"其余份额{s_rest_o:.4%}->{s_rest_d:.4%} 差{(s_rest_d-s_rest_o)*100:+.4f}pp; 高档/单档份额差+0.0000pp; "
      f"代表份额相对原单槽{s_each_o:.4%}->{s_dedup:.4%}差{(s_dedup-s_each_o)*100:+.4f}pp(代表承载整对,非单槽增益)")
# 差额恒等分解:设k=g/rr,则s_dedup=k/(k+1),s_orig=2k/(2k+1),差=k/((2k+1)(k+1))=g*rr/(T*D)
k=g/rr; delta=s_orig-s_dedup
assert abs(s_dedup-k/(k+1))<1e-12 and abs(s_orig-2*k/(2*k+1))<1e-12
assert abs(delta-k/((2*k+1)*(k+1)))<1e-12 and abs(delta-g*rr/(T*D))<1e-12
assert abs(delta-(s_rest_d-s_rest_o))<1e-12  # 两份额差互为镜像(pp守恒)
# 相对恒等:原/去重=2D/T=1+rr/T;其余去重/原=T/D=1+g/D
assert abs(s_orig/s_dedup-2*D/T)<1e-12 and abs(2*D/T-(1+rr/T))<1e-12
assert abs(s_rest_d/s_rest_o-T/D)<1e-12 and abs(T/D-(1+g/D))<1e-12
print(f"IDENT5503 差额恒等分解: 单槽比k=g/rr={k:.4f}倍(对/其余={p2_gap/rr:.4f}倍=2k); "
      f"s去重=k/(k+1)={s_dedup:.4%},s原=2k/(2k+1)={s_orig:.4%},"
      f"差=k/((2k+1)(k+1))=g*rr/(T*D)={delta*100:.4f}pp(恒等断言过); "
      f"原份额相对去重高{s_orig/s_dedup-1:.4%}(=其余原份额{rr/T:.4%}); "
      f"其余份额去重/原={s_rest_d/s_rest_o:.4f}倍(相对增{s_rest_d/s_rest_o-1:.4%}=P2去重份额{g/D:.4%})")
# 顺序分解与对称(Shapley)分解:分子双计效应 vs 分母双计效应
num_first=2*g/D-s_dedup; den_after_num=s_orig-2*g/D
den_first=g/T-s_dedup; num_after_den=s_orig-g/T
assert abs(num_first+den_after_num-delta)<1e-12 and abs(den_first+num_after_den-delta)<1e-12
shap_num=(num_first+num_after_den)/2; shap_den=(den_after_num+den_first)/2
assert abs(shap_num+shap_den-delta)<1e-12
print(f"DECOMP5503 顺序分解: 先分子双计 {s_dedup:.4%}->{2*g/D:.4%}({num_first*100:+.4f}pp)再分母双计->{s_orig:.4%}({den_after_num*100:+.4f}pp); "
      f"先分母双计 {s_dedup:.4%}->{g/T:.4%}({den_first*100:+.4f}pp)再分子双计->{s_orig:.4%}({num_after_den*100:+.4f}pp); "
      f"对称平均:分子效应{shap_num*100:+.4f}pp+分母效应{shap_den*100:+.4f}pp=净差{delta*100:+.4f}pp(纯算术分解,中间量>100%非份额)")
# 集中度:HHI/有效槽数(原3槽 vs 去重2代表槽)
hhi_o=2*s_each_o**2+s_rest_o**2; hhi_d=s_dedup**2+s_rest_d**2
print(f"CONC5503 集中度: 原3槽份额[{s_each_o:.4%},{s_each_o:.4%},{s_rest_o:.4%}] HHI={hhi_o:.4f} 有效槽数{1/hhi_o:.4f}; "
      f"去重2代表份额[{s_dedup:.4%},{s_rest_d:.4%}] HHI={hhi_d:.4f} 有效槽数{1/hhi_d:.4f}; "
      f"P2/其余比{p2_gap/rr:.4f}倍->{g/rr:.4f}倍(恰减半)")
# 代表槽选择对称性:base代表 vs mean代表,缺口份额恒同、带符号量反号
rest_r=rest_low[0]['r']
rep_rows=[]
for xx in p2_low:
    rp=xx['r']
    assert abs(xx['gap']/D-s_dedup)<1e-12
    rep_rows.append((rp['mode'],rp['net']+rest_r['net'],rp['imm']+rest_r['imm'],
                     rp['P']+rest_r['P'],rp['N']+rest_r['N']))
    print(f"REP5503 代表={rp['mode']}槽1: 缺口{xx['gap']:.6f}占去重合计{s_dedup:.4%} 资本{rp['cap']:.6f} 毛{rp['gross']:.6f} "
          f"缩放比{xx['sc']:.6f} 即时差{rp['imm']:+.6f} 净{rp['net']:+.6f} P{rp['P']:+.6f}/N{rp['N']:+.6f}; "
          f"去重低档2槽带符号和: 净{rp['net']+rest_r['net']:+.6f} 即时差{rp['imm']+rest_r['imm']:+.6f} "
          f"P{rp['P']+rest_r['P']:+.6f}/N{rp['N']+rest_r['N']:+.6f}(含其余槽净{rest_r['net']:+.6f}/即时差{rest_r['imm']:+.6f})")
assert abs(rep_rows[0][1]-rep_rows[1][1]-2*a['net'])<1e-12
assert abs(rep_rows[0][2]-rep_rows[1][2]-2*a['imm'])<1e-12
# 半计对称权重:两槽各计0.5,总份额与只计一槽恒同,带符号量相消
half_share_each=0.5*g/D
assert abs(2*half_share_each-s_dedup)<1e-12
assert abs(0.5*(a['net']+b['net']))<1e-12 and abs(0.5*(a['imm']+b['imm']))<1e-12
print(f"SYMM5503 代表选择对称性: base/mean代表缺口份额差0.0000pp(同资本/同毛/同缩放比/同缺口,断言过),"
      f"但保留净符号相反({a['net']:+.6f} vs {b['net']:+.6f})、即时差相反({a['imm']:+.6f} vs {b['imm']:+.6f})、P/N互换;"
      f"两槽各半计(权重0.5/0.5)时各占{half_share_each:.4%}、合计{s_dedup:.4%}与只计一槽恒同,"
      f"带符号和净{rest_r['net']:+.6f}/即时差{rest_r['imm']:+.6f}(镜像相消,只剩其余槽);"
      f"份额对代表选择不敏感、带符号聚合对代表选择敏感,不得据此选优口径")
# 重数敏感性:s(m)=m*g/(m*g+rr),m=1去重/m=2双计;导数与弹性(纯算术,非阈值扫描)
for m in (1.0,2.0):
    s_m=m*g/(m*g+rr); ds=g*rr/(m*g+rr)**2; elas=m/s_m*ds
    assert abs(elas-rr/(m*g+rr))<1e-12
    print(f"WEIGHT5503 重数m={m:.1f}: P2份额{s_m:.4%} 其余{rr/(m*g+rr):.4%} "
          f"ds/dm={ds*100:.4f}pp/单位重数 弹性={elas:.4%}(=其余份额)")
# 分母口径敏感性:12槽毛不变 vs 毛亦去重一槽;P2路径毛同理
gross_dedup=gross_tot-a['gross']; p2_pg=p2_low[0]['pg']; p2_pg_dedup=p2_pg-a['gross']
print(f"DENOM5503 分母敏感性: 去重缺口合计{D:.6f}占原12槽毛{gross_tot:.6f}为{D/gross_tot:.4%}"
      f"(原{T/gross_tot:.4%};代表{g/gross_tot:.4%} vs 对{p2_gap/gross_tot:.4%},其余{rr/gross_tot:.4%}不变); "
      f"若12槽毛亦去重一镜像槽毛{a['gross']:.6f}则毛合计{gross_dedup:.6f},去重缺口占{D/gross_dedup:.4%}"
      f"(代表{g/gross_dedup:.4%}/其余{rr/gross_dedup:.4%}); "
      f"P2路径毛{p2_pg:.6f}口径代表占{g/p2_pg:.4%}(对占{p2_gap/p2_pg:.4%}),路径毛去重后{p2_pg_dedup:.6f}代表占{g/p2_pg_dedup:.4%}; "
      f"分母是否同步去重改变份额量级,口径须明说、不得混用")
# 强制构成(去重保留集):低档2代表全强制;保留11槽中强制3/同分8
assert all(not xx['r']['tied'] for xx in p2_low) and not rest_r['tied']
print(f"FORCED5503 去重后构成: 低档代表2槽(P2代表+P5 base槽2)全为强制槽,占去重缺口100.0000%"
      f"(P2代表{s_dedup:.4%}+其余{s_rest_d:.4%}); 保留集11槽(12-1镜像)强制3槽/同分8槽,"
      f"同分槽缺口0、高档/单档槽缺口按定义0,份额变化只发生在P2与其余低档槽之间")
print('UNVERIFIED5503 去重口径的独立样本含义未核实(只计一槽/各半计均为纯算术权重,非独立样本修正,不得报为修正后份额);'
      '修复真值(zero/mean孰真)未核实、不得据代表选择或份额选优;base/mean两槽均为强制互换(非排序可达),'
      '缺口为等比算术量级非可实现反事实收益,其经济含义未核实;份额构成样本外稳定性未核实;'
      '槽资本差上游成因未逐笔溯源未核实;毒格与新入股vr真值未核实;真实成交价/滑点未核实;'
      '跨numpy版本同分顺序未核实;构成在0.25%/1%成本下未算(仅@0.5%);互换回撤未算;'
      '终点盯市步实现值未核实;G同侧槽间抵消与单空槽情形本样本未发生未核实;下游19项精确修正数未核实;周t与差值t未重跑')

print('--- 5503 predecessor section end (formal_pass=0) ---')

# ---- 5508 新增:去重与双计差3.4243pp的逐槽恒等构成(续5503,只审计) ----
# 口径同5503:原双计分母T=低档3槽缺口合计(2g+rr),去重分母D=g+rr(只计一槽代表)。
# 本项把差额 delta=s_orig-s_dedup=3.4243pp 逐12槽分解:每槽份额变化(去重-原)
#   = 分子去一槽效应 + 分母同步收缩效应,两顺序 + 对称平均(Shapley),逐槽恒等断言。
# 纯算术记账;去重独立样本含义/修复真值未核实,不作修正结论、不选优。
assert abs(round(s_dedup*100,4)-92.8892)<0.00005
assert abs(round(s_orig*100,4)-96.3135)<0.00005
assert abs(round(delta*100,4)-3.4243)<0.00005
rep_r, rem_r = p2_low[0]['r'], p2_low[1]['r']  # 代表=base槽1,去一槽=mean槽1(交换见下)
rows5508=[]
for rec in SLOT_RECORDS:
    x=gap_by_id.get(id(rec),0.0)
    if id(rec)==id(rep_r): role,xp='P2代表(保留)',x
    elif id(rec)==id(rem_r): role,xp='P2去一槽(移除)',0.0
    elif id(rec)==id(rest_r): role,xp='其余低档P5(保留)',x
    else: role,xp='高档/单档(缺口0)',0.0
    s_o,s_d=x/T,xp/D
    # 顺序A 先分子(分母仍T)后分母;顺序B 先分母(分子仍x)后分子
    numA=(xp-x)/T; denA=xp/D-xp/T
    denB=x/D-x/T;  numB=(xp-x)/D
    numS=(numA+numB)/2; denS=(denA+denB)/2
    assert abs(numA+denA-(s_d-s_o))<1e-12 and abs(numB+denB-(s_d-s_o))<1e-12
    assert abs(numS+denS-(s_d-s_o))<1e-12
    rows5508.append(dict(rec=rec,role=role,x=x,xp=xp,s_o=s_o,s_d=s_d,
                         numA=numA,denA=denA,numB=numB,denB=denB,numS=numS,denS=denS))
assert len(rows5508)==12
tot=lambda key: sum(r[key] for r in rows5508)
# 全12槽守恒:份额变化合计0;分子/分母效应在两顺序与对称平均下各自相消
for key in ('numA','denA','numB','denB','numS','denS'):
    pass
assert abs(sum(r['s_d']-r['s_o'] for r in rows5508))<1e-12
assert abs(tot('numA')+tot('denA'))<1e-12 and abs(tot('numB')+tot('denB'))<1e-12
assert abs(tot('numS')+tot('denS'))<1e-12
# 闭式恒等:代表/其余只有分母效应 x*g/(T*D);去一槽对称分子=-(g/T+g/D)/2,分母=g^2/(2TD)
rep_row=[r for r in rows5508 if r['role'].startswith('P2代表')][0]
rem_row=[r for r in rows5508 if r['role'].startswith('P2去一槽')][0]
rest_row=[r for r in rows5508 if r['role'].startswith('其余')][0]
zero_rows=[r for r in rows5508 if r['role'].startswith('高档')]
assert len(zero_rows)==9 and all(r['x']==0 and r['numS']==0 and r['denS']==0 for r in zero_rows)
assert abs(rep_row['denS']-g*g/(T*D))<1e-12 and rep_row['numS']==0
assert abs(rest_row['denS']-rr*g/(T*D))<1e-12 and rest_row['numS']==0
assert abs(rest_row['denS']-delta)<1e-12  # 其余槽分母效应恰=差额3.4243pp
assert abs(rem_row['numS']+ (g/T+g/D)/2)<1e-12 and abs(rem_row['denS']-g*g/(2*T*D))<1e-12
# P2组(代表+去一槽)净变化=-delta;对称分子/分母与5503双计方向互为反号
p2_numS=rep_row['numS']+rem_row['numS']; p2_denS=rep_row['denS']+rem_row['denS']
assert abs((rep_row['s_d']+rem_row['s_d'])-(rep_row['s_o']+rem_row['s_o'])+delta)<1e-12
assert abs(p2_numS+shap_num)<1e-12 and abs(p2_denS+shap_den)<1e-12
# k闭式:k=g/rr;delta=k/((2k+1)(k+1));代表分母=k^2/((2k+1)(k+1));去一槽对称分母=其一半
assert abs(delta-k/((2*k+1)*(k+1)))<1e-12
assert abs(rep_row['denS']-k*k/((2*k+1)*(k+1)))<1e-12
assert abs(rem_row['denS']-k*k/(2*(2*k+1)*(k+1)))<1e-12
print(f"\nDIFF5508 差额逐槽恒等构成(去重-原;原分母T={T:.6f}=2g+rr,去重分母D={D:.6f}=g+rr,"
      f"g={g:.6f},rr={rr:.6f},k={k:.4f};s原={s_orig:.4%},s去重={s_dedup:.4%},差={delta*100:.4f}pp,断言复现92.8892/96.3135/3.4243)")
for r in rows5508:
    rec=r['rec']
    print(f" SLOT5508 {rec['lab']} {rec['mode']}槽{rec['slot']} {'同分' if rec['tied'] else '强制'} {r['role']}: "
          f"缺口{r['x']:.6f}->{r['xp']:.6f} 份额{r['s_o']:.4%}->{r['s_d']:.4%} 变化{(r['s_d']-r['s_o'])*100:+.4f}pp | "
          f"顺序A分子{r['numA']*100:+.4f}/分母{r['denA']*100:+.4f} | 顺序B分母{r['denB']*100:+.4f}/分子{r['numB']*100:+.4f} | "
          f"对称分子{r['numS']*100:+.4f}/分母{r['denS']*100:+.4f}pp")
print(f"SUM5508 12槽合计:份额变化{sum(r['s_d']-r['s_o'] for r in rows5508)*100:+.4f}pp; "
      f"顺序A分子合计{tot('numA')*100:+.4f}pp+分母合计{tot('denA')*100:+.4f}pp; "
      f"顺序B分母合计{tot('denB')*100:+.4f}pp+分子合计{tot('numB')*100:+.4f}pp; "
      f"对称分子合计{tot('numS')*100:+.4f}pp+分母合计{tot('denS')*100:+.4f}pp(各自相消,恒等断言过)")
print(f"GROUP5508 P2组(代表+去一槽):份额{s_orig:.4%}->{s_dedup:.4%} 变化{-delta*100:+.4f}pp = "
      f"对称分子去一槽{p2_numS*100:+.4f}pp + 对称分母收缩{p2_denS*100:+.4f}pp"
      f"(代表分母{rep_row['denS']*100:+.4f} + 去一槽分母{rem_row['denS']*100:+.4f}); "
      f"其余低档P5:变化{+delta*100:+.4f}pp = 分子{rest_row['numS']*100:+.4f}pp + 分母{rest_row['denS']*100:+.4f}pp"
      f"(=rr*g/(T*D),恰为差额本身);高档/单档9槽分子/分母/变化全0.0000pp")
print(f"GROSS5508 毛效应量级(对称口径):分子去一槽|{p2_numS*100:.4f}|pp={abs(p2_numS)/delta:.4f}倍差额, "
      f"P2分母收缩{p2_denS*100:.4f}pp={p2_denS/delta:.4f}倍差额,净残差{delta*100:.4f}pp;"
      f"顺序A分子{-g/T*100:.4f}pp/分母{g/T*100:+.4f}pp,顺序B分母{g/D*100:+.4f}pp/分子{-g/D*100:.4f}pp"
      f"(中间份额非100%归一,仅记账路径)")
# 不同步反事实:只去分子不缩分母 / 只缩分母不去分子(纯算术,份额合计≠100%)
num_only_sum=D/T; den_only_sum=T/D
assert abs(num_only_sum-(g/T+rr/T))<1e-12 and abs(den_only_sum-(2*g/D+rr/D))<1e-12
print(f"SYNC5508 同步必要性:只去分子(分母仍T)份额合计{num_only_sum:.4%}(代表{g/T:.4%}+其余{rr/T:.4%},缺{g/T:.4%});"
      f"只缩分母(分子仍双计)份额合计{den_only_sum:.4%}(P2对{2*g/D:.4%}+其余{rr/D:.4%});"
      f"分子分母同步去一槽才归一100.0000%(代表{s_dedup:.4%}+其余{s_rest_d:.4%})")
# 代表交换:mean作代表则代表/去一槽两行互换,组净变化与差额不变
assert abs(g1-g2)<1e-12
print(f"SWAP5508 代表交换(base<->mean):两槽缺口同{g:.6f},代表行与去一槽行逐项互换,"
      f"P2组净变化仍{-delta*100:+.4f}pp、差额仍{delta*100:.4f}pp(差0.0000pp);带符号量反号沿5503,不得选优")
print('UNVERIFIED5508 去重独立样本含义未核实(只计一槽为纯算术权重,非独立样本修正,不得报为修正后份额);'
      '修复真值(zero/mean孰真)未核实;低档毛缺口为等比算术量非可实现反事实、经济含义未核实;'
      '差额构成样本外稳定性未核实;0.25%/1%成本下构成未算(仅@0.5%);周t/差值t未重跑;'
      '槽资本差上游成因/毒格与vr真值/真实成交价滑点/跨版本排序/互换回撤/盯市实现值/下游19项沿5503未核实')

print('--- 5508 predecessor section end (formal_pass=0) ---')

# ---- 5513 新增:分母收缩+67.0987pp的代表/去一槽逐槽构成(续5508,只审计) ----
# 口径同5508:T=2g+rr(原双计),D=g+rr(去重),分母收缩量T-D=g。
# 对称分母效应:P2组+67.0987pp=代表+44.7325+去一槽+22.3662;本项逐12槽拆两顺序/对称,
# 并核对闭式、占比、倍数与代表交换。纯算术记账;顺序归属为约定、非可观测真值,
# 去重独立样本含义/修复真值未核实,不作修正结论、不选优。
assert abs(round(p2_denS*100,4)-67.0987)<0.00005, p2_denS*100
assert abs(round(rep_row['denS']*100,4)-44.7325)<0.00005
assert abs(round(rem_row['denS']*100,4)-22.3662)<0.00005
assert abs(round(rest_row['denS']*100,4)-3.4243)<0.00005
assert abs(round(tot('denS')*100,4)-70.5230)<0.00005
# 分母收缩本身:T->D,收缩量=g,相对收缩g/T,份额放大倍数T/D=1+g/D
assert abs((T-D)-g)<1e-12 and abs(T/D-(1+g/D))<1e-12 and abs(D/T-(1-g/T))<1e-12
unit=g/(T*D)  # 单位缺口的分母效应(保留槽 den=x*unit)
assert abs(unit-(1/D-1/T))<1e-12
# 保留槽(代表/其余):两顺序分母效应恒同=x*g/(T*D),顺序不变
for r in (rep_row,rest_row):
    assert abs(r['denA']-r['denB'])<1e-12 and abs(r['denS']-r['x']*unit)<1e-12
# 去一槽:顺序A(先去分子)分母效应0;顺序B(先缩分母)=g*g/(T*D),与代表同额;对称为其一半
assert rem_row['denA']==0.0
assert abs(rem_row['denB']-g*g/(T*D))<1e-12 and abs(rem_row['denB']-rep_row['denS'])<1e-12
assert abs(rem_row['denS']-rem_row['denB']/2)<1e-12
assert all(r['denA']==0 and r['denB']==0 and r['denS']==0 for r in zero_rows)
# P2组两顺序/对称与12槽合计
p2_denA=rep_row['denA']+rem_row['denA']; p2_denB=rep_row['denB']+rem_row['denB']
assert abs(p2_denS-(p2_denA+p2_denB)/2)<1e-12
assert abs(tot('denA')-(p2_denA+rest_row['denA']))<1e-12
assert abs(tot('denB')-(p2_denB+rest_row['denB']))<1e-12
assert abs(tot('denS')-(p2_denS+rest_row['denS']))<1e-12
# 占比恒等:代表占P2对称分母2/3、去一槽1/3、代表=去一槽2倍(因去一槽仅顺序B计入)
assert abs(rep_row['denS']/p2_denS-2/3)<1e-12 and abs(rem_row['denS']/p2_denS-1/3)<1e-12
assert abs(rep_row['denS']/rem_row['denS']-2)<1e-12
# 倍数恒等:代表/其余=k,去一槽/其余=k/2,P2组/其余=3k/2,12槽合计/其余=(3k+2)/2
assert abs(rep_row['denS']/rest_row['denS']-k)<1e-9
assert abs(rem_row['denS']/rest_row['denS']-k/2)<1e-9
assert abs(p2_denS/rest_row['denS']-1.5*k)<1e-9
assert abs(tot('denS')/rest_row['denS']-(3*k+2)/2)<1e-9
# k闭式:P2对称分母=3k^2/(2(2k+1)(k+1));12槽合计=k(3k+2)/(2(2k+1)(k+1))
assert abs(p2_denS-3*k*k/(2*(2*k+1)*(k+1)))<1e-12
assert abs(tot('denS')-k*(3*k+2)/(2*(2*k+1)*(k+1)))<1e-12
print(f"\nDEN5513 分母收缩逐槽构成(续5508;T={T:.6f}=2g+rr -> D={D:.6f}=g+rr,收缩量T-D=g={g:.6f},"
      f"相对收缩{g/T:.4%},D/T={D/T:.4%},份额放大倍数T/D={T/D:.6f}=1+g/D;g={g:.6f},rr={rr:.6f},k={k:.4f};"
      f"单位缺口分母效应g/(T*D)={unit:.6f}(保留槽分母效应=x*g/(T*D)))")
for r in rows5508:
    rec=r['rec']
    share_p2=(r['denS']/p2_denS if r['role'].startswith('P2') else 0.0)
    print(f" SLOT5513 {rec['lab']} {rec['mode']}槽{rec['slot']} {'同分' if rec['tied'] else '强制'} {r['role']}: "
          f"缺口{r['x']:.6f}->{r['xp']:.6f} 分母效应 顺序A{r['denA']*100:+.4f}pp 顺序B{r['denB']*100:+.4f}pp "
          f"对称{r['denS']*100:+.4f}pp(占P2对称分母{share_p2:.4%}/占12槽对称分母合计{r['denS']/tot('denS'):.4%}/"
          f"为差额3.4243pp的{r['denS']/delta:.4f}倍)")
print(f"SUM5513 P2组分母收缩:顺序A{p2_denA*100:+.4f}pp(代表{rep_row['denA']*100:+.4f}+去一槽{rem_row['denA']*100:+.4f}) "
      f"顺序B{p2_denB*100:+.4f}pp(代表{rep_row['denB']*100:+.4f}+去一槽{rem_row['denB']*100:+.4f}) "
      f"对称{p2_denS*100:+.4f}pp(代表{rep_row['denS']*100:+.4f}占{rep_row['denS']/p2_denS:.4%}+"
      f"去一槽{rem_row['denS']*100:+.4f}占{rem_row['denS']/p2_denS:.4%},代表为去一槽{rep_row['denS']/rem_row['denS']:.4f}倍;"
      f"题目+67.0987pp=代表44.7325+去一槽22.3662,断言复现)")
print(f"SUM5513 12槽分母收缩合计:顺序A{tot('denA')*100:+.4f}pp 顺序B{tot('denB')*100:+.4f}pp 对称{tot('denS')*100:+.4f}pp"
      f"(=P2组{p2_denS*100:+.4f}+其余低档{rest_row['denS']*100:+.4f}+高档/单档9槽0.0000);"
      f"其余低档占12槽对称合计{rest_row['denS']/tot('denS'):.4%},P2组占{p2_denS/tot('denS'):.4%}")
print(f"RATIO5513 倍数:代表/其余={rep_row['denS']/rest_row['denS']:.4f}倍(=k) 去一槽对称/其余={rem_row['denS']/rest_row['denS']:.4f}倍(=k/2) "
      f"P2组对称/其余={p2_denS/rest_row['denS']:.4f}倍(=3k/2,为差额的{p2_denS/delta:.4f}倍) "
      f"12槽合计/其余={tot('denS')/rest_row['denS']:.4f}倍(=(3k+2)/2);"
      f"k闭式P2对称分母=3k^2/(2(2k+1)(k+1))={3*k*k/(2*(2*k+1)*(k+1))*100:.4f}pp,"
      f"代表=k^2/((2k+1)(k+1))={k*k/((2*k+1)*(k+1))*100:.4f}pp,去一槽对称=其一半")
print(f"ORDER5513 顺序归属:保留槽(代表/其余)两顺序分母效应恒同(顺序不变,断言过);"
      f"去一槽顺序A{rem_row['denA']*100:+.4f}pp(先去分子后缩分母,已移除不沾分母效应) vs "
      f"顺序B{rem_row['denB']*100:+.4f}pp(先缩分母,与代表同额),对称{rem_row['denS']*100:+.4f}pp为两顺序平均、"
      f"属记账约定非可观测真值;P2组分母效应随顺序在{p2_denA*100:.4f}~{p2_denB*100:.4f}pp间摆动"
      f"(摆幅{(p2_denB-p2_denA)*100:.4f}pp=去一槽顺序B额),对称值居中")
# 代表交换:mean作代表则代表/去一槽两行分母效应互换,P2组合计不变
assert abs(g1-g2)<1e-12
print(f"SWAP5513 代表交换(base<->mean):代表行与去一槽行分母效应逐项互换"
      f"({rep_row['denS']*100:+.4f}<->{rem_row['denS']*100:+.4f}pp),P2组对称分母收缩仍{p2_denS*100:+.4f}pp"
      f"(差0.0000pp);带符号量反号沿5503/5508,不得据此选优")
print('UNVERIFIED5513 分母收缩效应的顺序归属(尤其去一槽对称+22.3662pp)为记账约定、非可观测真值,未核实;'
      '去重独立样本含义未核实(只计一槽为纯算术权重,非独立样本修正,不得报为修正后份额);'
      '修复真值(zero/mean孰真)未核实、不得选优;低档毛缺口为等比算术量非可实现反事实、经济含义未核实;'
      '构成样本外稳定性未核实;0.25%/1%成本下构成未算(仅@0.5%);周t/差值t未重跑;'
      '槽资本差上游成因/毒格与vr真值/真实成交价滑点/跨版本排序/互换回撤/盯市实现值/下游19项沿5508未核实')
print('formal_pass=0')
print('DONE 5513')
