"""补充：基准、严格首板（前20日无涨停）、次日溢价分解、情绪分桶对全主板的绝对收益。"""
import numpy as np, sys
sys.argv = ['x']
exec(open('/workspace/work/ashare/r18w_dragon/dragon_test.py').read().split('# ---------- 1 首板')[0].replace("print('== 晋级率", "if 0: print('== 晋级率").replace("    print(f'{k}", "    0 and print(f'{k}"))
ice = (yLU < 0) & ((nLUpct <= 0.2) | (maxH <= 3))
warm = np.zeros(T, bool)
for t in range(2, T): warm[t] = ice[t-1] & (yLU[t] > 0) & (nLU[t] > nLU[t-1])
R5, ok5, mk5 = FW[('open', 5)]
dd = np.arange(T) >= start
print('基准 全主板 次日开盘买持5日 按日平均', np.nanmean(mk5[dd]).round(4), ' 持3日', np.nanmean(FW[('open',3)][2][dd]).round(4))
for lab, g in (('冰点日', ice), ('转暖日', warm), ('昨涨停今均<-1%', yLU < -0.01), ('昨涨停今均>3%', yLU > 0.03),
               ('涨停家数低20%分位', nLUpct <= 0.2), ('涨停家数高20%分位', nLUpct >= 0.8), ('最高板≤3', maxH <= 3), ('跌停≥50家', nDN >= 50)):
    m = dd & g & np.isfinite(mk5)
    yrs = np.array([x[:4] for x in days[m]])
    v = mk5[m]
    print(f'{lab}: 天数{m.sum()} 全主板持5日均{v.mean():+.2%} 中位{np.median(v):+.2%} 日胜率{(v>0).mean():.0%} 分段21-23 {v[yrs<="2023"].mean():+.2%} 24-26 {v[yrs>="2024"].mean():+.2%}')
# 严格首板：前20日无涨停
lucs = np.vstack([np.zeros((1, N)), np.cumsum(lu, 0)])
prior20 = np.zeros((T, N), bool)
for t in range(21, T): prior20[t] = (lucs[t] - lucs[t-20]) > 0
strict = lu & (cb == 1) & ~prior20
B = lambda v: np.broadcast_to(v[:, None], (T, N))
for lab, s in (('严格首板(前20日无涨停)', strict), ('严格首板@转暖日', strict & B(warm)), ('严格首板@冰点日', strict & B(ice))):
    for h in (5, 3):
        print(fmt(f'{lab} [open 持{h}]', stats(s.copy(), 'open', h)))
# 次日溢价分解：首板/二板 次日开盘溢价、次日收盘、可买比例
for lab, s in (('首板', lu & (cb == 1)), ('二板', lu & (cb == 2)), ('3板+', lu & (cb >= 3))):
    tt, ii = np.nonzero(s & (np.arange(T) >= start)[:, None] & (np.arange(T) < T-1)[:, None])
    po = O[tt+1, ii] / C[tt, ii] - 1; pcl = C[tt+1, ii] / C[tt, ii] - 1
    f = np.isfinite(po) & np.isfinite(pcl) & (np.abs(pcl) < 0.25)
    buy = po[f] < 0.095
    intrad = (C[tt+1, ii] / O[tt+1, ii] - 1)[f]
    print(f'{lab}: n={f.sum()} 次日开盘溢价均{po[f].mean():+.2%} 次日收盘均{pcl[f].mean():+.2%} 开盘可买{buy.mean():.0%} 可买者开盘→收盘均{intrad[buy].mean():+.2%} 中位{np.median(intrad[buy]):+.2%}')
