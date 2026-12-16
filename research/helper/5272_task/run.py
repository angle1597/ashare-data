#!/usr/bin/env python3
"""5272 按周等权t值Newey-West修正:三主线62/548/632重算.
62: 沿5200既有周序列=中位曲线周log收益-主板等权周收益和(n=303日历周),复现t=1.2985.
548/632: 无既有周序列,按5267事件周口径=入场ISO周内可买事件净收益(r-0.5%)等权均值,
仅事件周、按时间排序(周间隔不规则,NW滞后以事件周为步,明示).
NW: Bartlett核,主报L=4周,敏感L=1/8,不调参选优. gamma_l=(1/n)sum e_t e_{t-l};
var(mean)=[gamma0+2*sum_{l=1..L}(1-l/(L+1))gamma_l]/n.
普通t=mean/(sd_ddof1/sqrt(n)). 只审计显著性,不改冻结定义/不报过线."""
import datetime as dt
import numpy as np
from collections import defaultdict

def nw(x, L):
    x = np.asarray(x, float); n = len(x); e = x - x.mean()
    g = [float(e[l:] @ e[:n-l]) / n for l in range(L+1)]
    lrv = g[0] + 2 * sum((1 - l/(L+1)) * g[l] for l in range(1, L+1))
    se = np.sqrt(max(lrv, 0) / n)
    return dict(L=L, lrv=lrv, se=float(se), t=float(x.mean()/se) if se > 0 else float('nan'))

def report(name, x, note):
    x = np.asarray(x, float); n = len(x)
    t_ord = x.mean() / (x.std(ddof=1) / np.sqrt(n))
    e = x - x.mean()
    ac = [float(e[l:] @ e[:-l] / (e @ e)) for l in range(1, 5)]
    print(f"[{name}] {note}")
    print(f"  n_weeks={n} mean={x.mean():+.6f} sd={x.std(ddof=1):.6f} t_ordinary={t_ord:+.4f}")
    print(f"  autocorr lag1-4: " + " ".join(f"{a:+.3f}" for a in ac))
    for L in (1, 4, 8):
        r = nw(x, L)
        print(f"  NW L={L}: t={r['t']:+.4f} se={r['se']:.6f} lrv={r['lrv']:.8f} se_ratio_vs_ord={r['se']/(x.std(ddof=1)/np.sqrt(n)):.3f}")
    return t_ord

# --- 62: exec 5200 engine truncated before stratification (keeps replica assert + weekly ex) ---
src = open('/home/hatch/workspace/5200_task/run.py').read()
cut = src.index('# --- stratification')
g62 = {}
exec(src[:cut], g62)
ex62 = g62['ex']
t62 = report('62 burst-day', ex62, 'median-curve weekly log ret minus mainboard-EW weekly sum, calendar weeks')
assert abs(t62 - 1.2985) < 5e-4, f'62 weekly t replica fail {t62}'
print('REPLICA 62 weekly t=1.2985 OK; terminal med 2.7307 asserted in 5200 engine')

# --- 548 / 632: exec frozen scripts truncated before evaluate, build(5) events ---
for name, path, expect_n in [('548 qturn-lowcold', '/home/hatch/workspace/18w-work/548_qturn_lowcold.py', 153),
                             ('632 bidincseq-lowcold', '/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py', 35)]:
    src = open(path).read()
    cut = src.index('out=dict(funnel=funnel')
    g = {}
    exec(src[:cut], g)
    by, sk = g['build'](5)
    ev = [x for v in by.values() for x in v]
    assert len(ev) == expect_n, f'{name} events {len(ev)} != {expect_n}'
    wk = defaultdict(list)
    for x in ev:
        d = dt.date.fromisoformat(x['date'])
        wk[d.isocalendar()[:2]].append(x['r'] - 0.005)
    series = np.array([np.mean(wk[k]) for k in sorted(wk)])
    print(f"FUNNEL {name}: buyable_events={len(ev)} event_weeks={len(series)} skips={sk}")
    report(name, series, 'event-week equal-weight mean net ret (r-0.5%), event weeks only, irregular spacing')

print('formal_pass=0 (NW significance audit only; no new trials, no definition change, no pass claim)')
