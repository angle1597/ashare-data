#!/usr/bin/env python3
"""4930 主板等权基准：周再平衡PIT(a) / 日再平衡PIT对账(b) / K2_FILT当日资格对账(c)。
冻结口径: 窗口2021-01-04..2026-11-30; valid=close有限且|R|<=0.25, R由前填Cf;
资格=valid且点时非ST且Cf>=3。(a)每周首个交易日前一交易日收盘定资格, 等权买入后权重漂移持有至周末;
(b)资格t-1, 当日收益在资格∩valid[t]上等权平均(复现1.3380口径), 另报严格分母敏感性;
(c)资格当日t。成本: 月单边换手法, 单边换手=0.5*sum|目标权重-漂移权重|, 按再平衡日所在月汇总,
月因子(1-rate*月换手)连乘, rate=0.25/0.5/1%(单边); 首日建仓成本不计(三口径一致)。
formal_pass=0 基准研究, 非策略。纸面, 无网络。"""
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
print(f'panel T={T} N={N} {days[0]}..{days[-1]} 主板含退市(全列保留, 退市后close缺失前填)')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
elig = valid & ~isST & (Cf >= 3)
s, e = days.index('2021-01-04'), days.index('2026-11-30')
yrs = np.array([int(x[:4]) for x in days])
print(f'window {days[s]}..{days[e]} 交易日={e-s+1}')
print(f'漏斗(窗内股日): 全列={(e-s+1)*N} valid={int(valid[s:e+1].sum())} '
      f'valid&非ST={int((valid&~isST)[s:e+1].sum())} 资格(valid&非ST&Cf>=3)={int(elig[s:e+1].sum())} '
      f'日均资格={elig[s:e+1].sum(1).mean():.1f} 日均ST={isST[s:e+1].sum(1).mean():.1f}')
print('试验数: 3口径x(毛+3成本)=12格 + 1敏感性(b严格分母); 无参数搜索')

def stats(name, daily, turn_by_month):
    eq = np.cumprod(1+daily); term = float(eq[-1])
    mdd = float((eq/np.maximum.accumulate(eq)-1).min())
    seg = {lab: float(np.prod(1+daily[msk])) for lab, msk in
           (('2021-23', yrs[s:e+1] <= 2023), ('2024-26', yrs[s:e+1] >= 2024))}
    byy = {y: float(np.prod(1+daily[yrs[s:e+1] == y])) for y in range(2021, 2027)}
    # 周log收益: ISO周聚合
    wk = {}
    for i, t in enumerate(range(s, e+1)):
        iso = datetime.strptime(days[t], '%Y-%m-%d').isocalendar()
        wk.setdefault((iso[0], iso[1]), []).append(np.log1p(daily[i]))
    wlog = np.array([sum(v) for v in wk.values()])
    wt = float(wlog.mean()/(wlog.std(ddof=1)/np.sqrt(len(wlog))))
    # 滚动252日终值(描述性, 无参数拟合)
    leq = np.concatenate([[0], np.cumsum(np.log1p(daily))])
    roll = np.exp(leq[252:]-leq[:-252])
    costs = {}
    for rate in (0.0025, 0.005, 0.01):
        f = float(np.prod([1-rate*v for v in turn_by_month.values()]))
        costs[rate] = term*f
    print(f'\n[{name}] 毛终值={term:.4f} MDD={mdd:.4f} 两段 2021-23={seg["2021-23"]:.4f} 2024-26={seg["2024-26"]:.4f}')
    print('  逐年 ' + ' '.join(f'{y}:{v:.4f}' for y, v in byy.items()))
    print(f'  周log n={len(wlog)} mean={wlog.mean()*100:.3f}% std={wlog.std(ddof=1)*100:.3f}% t_vs0={wt:.2f}')
    print(f'  滚动252日终值 p10={np.percentile(roll,10):.4f} 中位={np.median(roll):.4f} p90={np.percentile(roll,90):.4f} (描述性)')
    print(f'  换手 月数={len(turn_by_month)} 月均单边={np.mean(list(turn_by_month.values())):.4f} '
          f'总单边={sum(turn_by_month.values()):.4f}')
    print('  成本终值 ' + ' '.join(f'{r:.2%}->{v:.4f}' for r, v in costs.items()))
    return dict(term=term, mdd=mdd, seg=seg, byy=byy, wlog=wlog, wt=wt, costs=costs, daily=daily)

def daily_variant(shift, intersect_valid):
    daily = np.zeros(e-s+1); targets = []
    for i, t in enumerate(range(s, e+1)):
        m = elig[t-shift] & valid[t] if intersect_valid else elig[t-shift]
        daily[i] = Rc[t, m].mean(); targets.append(m)
    turn = {}
    prev_drift = None
    for i, t in enumerate(range(s, e+1)):
        m = targets[i]; w = np.zeros(N); w[m] = 1/m.sum()
        if prev_drift is not None:
            turn[days[t][:7]] = turn.get(days[t][:7], 0.0) + 0.5*np.abs(w-prev_drift).sum()
        drift = w*(1+Rc[t]); prev_drift = drift/drift.sum()
    return daily, turn

# (a) 周再平衡PIT, 权重漂移
weeks = []
for t in range(s, e+1):
    iso = datetime.strptime(days[t], '%Y-%m-%d').isocalendar()
    if not weeks or weeks[-1][0] != (iso[0], iso[1]):
        weeks.append(((iso[0], iso[1]), [t]))
    else:
        weeks[-1][1].append(t)
daily_a = np.zeros(e-s+1); turn_a = {}; prev_drift = None; elig_a = []
for _, ts in weeks:
    m = elig[ts[0]-1]; elig_a.append(int(m.sum()))
    w = np.zeros(N); w[m] = 1/m.sum()
    if prev_drift is not None:
        turn_a[days[ts[0]][:7]] = turn_a.get(days[ts[0]][:7], 0.0) + 0.5*np.abs(w-prev_drift).sum()
    for t in ts:
        daily_a[t-s] = float((w*Rc[t]).sum())
        w = w*(1+Rc[t]); w = w/w.sum()
    prev_drift = w
print(f'\n(a) 周数={len(weeks)} 每周资格数 mean={np.mean(elig_a):.1f} min={min(elig_a)} max={max(elig_a)}')
A = stats('a 周再平衡PIT(权重漂移)', daily_a, turn_a)
db, tb = daily_variant(1, True);  B = stats('b 日再平衡PIT(资格t-1∩valid[t])', db, tb)
dc, tc = daily_variant(0, False); Cc = stats('c K2_FILT当日资格', dc, tc)
ds_, _ = daily_variant(1, False)
print(f'\n敏感性 b严格分母(资格t-1全计, 停牌收益0): 毛终值={np.prod(1+ds_):.4f}')
print(f'对账: b={B["term"]:.4f}(目标1.3380) c毛={Cc["term"]:.4f}(目标1.5202) '
      f'c@0.5%={Cc["costs"][0.005]:.4f}(目标区间1.4123-1.4140; 1.4140为旧法漏末月换手, 本法含末月)')
for n1, X, n2, Y in (('a', A, 'b', B), ('a', A, 'c', Cc), ('b', B, 'c', Cc)):
    diff = X['wlog']-Y['wlog']
    t = float(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
    print(f'对照差 周log {n1}-{n2}: mean={diff.mean()*100:+.4f}%/周 t={t:.2f} 终值比={X["term"]/Y["term"]:.4f}')
print('结论: PIT周/日基准毛终值见上(a/b), 旧1.41-1.44非PIT基准, 系当日资格选择偏差(c)或旧宇宙口径; formal_pass=0')
