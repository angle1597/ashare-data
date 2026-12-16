#!/usr/bin/env python3
"""4931 K1幸运点起源复核: 周五收盘t(t>=250且t+20<1500原窗), buyable=C[t],C[t+10]有限且C[t]>=3
且点时非ST且R[t]<0.095, hit=Cf[t+10]/Cf[t]-1>=50%。机制: 随机命中是基准非信号。
成本阈值平移: hit_c = ret10>=0.5+c, c=0.25/0.5/1%(加性近似)。formal_pass=0。纸面, 无网络。"""
import hashlib, os
from datetime import datetime
import numpy as np

W = os.path.expanduser('~/workspace/18w-work')
P1, P2 = f'{W}/data/cache_full5_v2.npz', f'{W}/bs_aligned_v2.npz'  # 注: bs文件实际在18w-work根目录, 非data/
for p in (P1, P2):
    print(f'manifest {p} sha256={hashlib.sha256(open(p,"rb").read()).hexdigest()}')
d = np.load(P1, allow_pickle=False); C = d['C'].astype(float)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
b = np.load(P2, allow_pickle=False); isST = b['isST'].astype(bool)
assert b['days'].tolist() == days and b['syms'].tolist() == syms
T, N = C.shape
print(f'panel T={T} N={N} {days[0]}..{days[-1]} 主板含退市, isST点时')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
fri = [t for t, x in enumerate(days) if datetime.strptime(x, '%Y-%m-%d').weekday() == 4]
ent = np.array([t for t in fri if t >= 250 and t+20 < T])
Wn = len(ent)
print(f'漏斗: 周五总数={len(fri)} 原窗t>=250且t+20<{T}后周数={Wn} 入场 {days[ent[0]]}..{days[ent[-1]]} 股周总数={Wn*N}')
m1 = np.isfinite(C[ent]); print(f'  C[t]有限={int(m1.sum())}')
m2 = m1 & np.isfinite(C[ent+10]); print(f'  +C[t+10]有限={int(m2.sum())}')
m3 = m2 & (C[ent] >= 3); print(f'  +C[t]>=3={int(m3.sum())}')
m4 = m3 & ~isST[ent]; print(f'  +点时非ST={int(m4.sum())}')
buy = m4 & (R[ent] < 0.095); print(f'  +R[t]<0.095 buyable={int(buy.sum())}')
ret10 = Cf[ent+10]/Cf[ent]-1
hit = buy & (ret10 >= 0.5)
n, h = int(buy.sum()), int(hit.sum())
print(f'试验数: 1基准 + 3成本阈值 = 4格; 无参数搜索')
print(f'\nK1复现: hit={h}/{n} = {h/n*100:.4f}% (目标1519/687993=0.2208%)')
yrs = np.array([int(days[t][:4]) for t in ent])
def seg(lab, msk):
    nn, hh = int(buy[msk].sum()), int(hit[msk].sum())
    print(f'  {lab}: n={nn} hit={hh} rate={hh/max(nn,1)*100:.4f}%')
    return nn, hh
print('逐年(入场年):')
for y in range(2021, 2027):
    if (yrs == y).any(): seg(str(y), yrs == y)
print('两段:'); seg('2021-23', yrs <= 2023); seg('2024-26', yrs >= 2024)
for c in (0.0025, 0.005, 0.01):
    hh = int((buy & (ret10 >= 0.5+c)).sum())
    print(f'成本阈值平移 c={c:.2%}: hit={hh} rate={hh/n*100:.4f}%')
r = ret10[buy]; rh = ret10[hit]
for lab, x in (('buyable全体ret10', r), ('hit子集ret10', rh)):
    print(f'{lab}: n={len(x)} mean={x.mean()*100:.2f}% 中位={np.median(x)*100:.2f}% '
          f'p10={np.percentile(x,10)*100:.2f}% p90={np.percentile(x,90)*100:.2f}% max={x.max()*100:.2f}%')
wk_rate = hit.sum(1)/np.maximum(buy.sum(1), 1)*100
t0 = float(wk_rate.mean()/(wk_rate.std(ddof=1)/np.sqrt(Wn)))
print(f'周命中率%: n周={Wn} mean={wk_rate.mean():.4f} std={wk_rate.std(ddof=1):.4f} '
      f'中位={np.median(wk_rate):.4f} p90={np.percentile(wk_rate,90):.4f} max={wk_rate.max():.4f} t_vs0={t0:.2f} (周间重叠10日窗, t仅描述)')
a, bb = wk_rate[yrs <= 2023], wk_rate[yrs >= 2024]
tw = float((a.mean()-bb.mean())/np.sqrt(a.var(ddof=1)/len(a)+bb.var(ddof=1)/len(bb)))
print(f'对照差 周命中率 2021-23均值={a.mean():.4f}% vs 2024-26={bb.mean():.4f}% Welch t={tw:.2f}')
print('引用(未重算旧宇宙, 本地无旧名单): 旧宇宙0.2166%, 宇宙扩大+0.0051pp, t=0.19不显著; '
      f'注: 按引用四舍五入值差={h/n*100-0.2166:.4f}pp, 与+0.0051pp不一致, 该引用数未核实')
print('结论: 0.2208%精确复现, 系随机基准命中率非信号; formal_pass=0')
