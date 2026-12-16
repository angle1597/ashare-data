#!/usr/bin/env python3
"""5346 按周等权t值复算:三主线62/548/632重算普通周t并核对报告值,只记录事实.
口径复用冻结:62事件层沿5336(可买可评6256笔,net=P[en+10]/P[en]-1-0.5%,入场ISO周等权均值);
62中位曲线周超额沿5200/5272(中位曲线周log收益-主板等权周收益和,303日历周,@0.5%);
548/632沿5272/5267事件周(入场ISO周内可买事件净收益r-0.5%等权均值,仅事件周).
普通t=mean/(sd_ddof1/sqrt(n));p为正态近似双侧(仅描述).NW修正见5272,本项不重跑.
报告值核对:62事件1.8004(5336/5341)/62中位超额1.2985(5200/5272)/548 3.0091/632 1.6451(5272/5341);
另核0.5554出处=5214总成本0.80%压力档周t(非0.5%基线),本脚本未重算该压力档,标未核实.
formal_pass=0,只审计不报过线不改冻结,新增试验0."""
import contextlib, datetime as dt, io, math
import numpy as np
from collections import defaultdict

def stats(name, x, reported, src):
    x = np.asarray(x, float); n = len(x)
    mean = float(x.mean()); sd = float(x.std(ddof=1)); se = sd / math.sqrt(n)
    t = mean / se; p = math.erfc(abs(t) / math.sqrt(2))
    diff = t - reported; ok = abs(diff) < 5e-4
    print(f"CHECK {name}: n_weeks={n} weekly_mean={mean:+.6f} sd={sd:.6f} se={se:.6f} "
          f"t_recomputed={t:+.4f} t_reported={reported:+.4f} diff={diff:+.6f} match={ok} "
          f"p_norm_approx={p:.4f} sig196={abs(t) >= 1.96} source={src}")
    assert ok, f"{name} t mismatch {t} vs {reported}"
    return t

def exec_capture(path, cut_marker):
    src = open(path).read(); cut = src.index(cut_marker)
    g = {}; buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(src[:cut], g)
    return g, buf.getvalue()

# --- 62 event layer: exec 5336 truncated before P2 basket ---
g, out = exec_capture('/home/hatch/workspace/5336_task/run.py', '# ---- P2 basket')
for line in out.splitlines():
    if line.startswith(('SHA', 'panel', 'FUNNEL', 'WEEKS', 'WEEKLY_T')):
        print('[5336]', line)
buy_eval = g['buy_eval']; wm62 = g['wm']
print(f"62 event: buyable_evaluable={len(buy_eval)} ev_mean_net={np.mean([x[4] for x in buy_eval]):.6f} "
      f"hits={sum(x[3] for x in buy_eval)}")
stats('62_event_week', wm62, 1.8004, '5336/5341')

# --- 62 median-curve weekly excess @0.5%: exec 5200 truncated (as 5272) ---
g62, out62 = exec_capture('/home/hatch/workspace/5200_task/run.py', '# --- stratification')
for line in out62.splitlines():
    if line.startswith(('panel', '[FULL', 'REPLICA', 'WEEKLY')) or 'cost0.50%' in line:
        print('[5200]', line)
stats('62_median_excess_week', g62['ex'], 1.2985, '5200/5272')

# --- 548 / 632 event weeks: exec frozen scripts truncated (as 5272) ---
for name, path, expect_n, reported in [
        ('548_event_week', '/home/hatch/workspace/18w-work/548_qturn_lowcold.py', 153, 3.0091),
        ('632_event_week', '/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py', 35, 1.6451)]:
    g, out = exec_capture(path, 'out=dict(funnel=funnel')
    for line in out.splitlines():
        if line.startswith(('SHA', 'LOWCOLD', 'FUNNEL', 'hold5')):
            print(f'[{name}]', line)
    by, sk = g['build'](5)
    ev = [x for v in by.values() for x in v]
    assert len(ev) == expect_n, f'{name} events {len(ev)} != {expect_n}'
    wk = defaultdict(list)
    for x in ev:
        d = dt.date.fromisoformat(x['date'])
        wk[d.isocalendar()[:2]].append(x['r'] - 0.005)
    series = np.array([np.mean(wk[k]) for k in sorted(wk)])
    print(f"{name}: buyable_events={len(ev)} event_weeks={len(series)} "
          f"ev_mean_net={np.mean([x['r'] - 0.005 for x in ev]):.6f} skips={sk}")
    stats(name, series, reported, '5272/5341')

print("NOTE t=0.5554 cited in some reports as 62 existing t: source=5214 total-cost0.80% "
      "stress column (median-curve weekly excess, n=303), NOT 0.5% baseline; "
      "not recomputed in this script = unverified here")
print("NOTE objects differ: 62_event=all buyable candidates (overlapping 10d holds, no slot limit) "
      "vs 62_median_excess=8-slot median curve excess vs mainboard EW; 548/632=event weeks only, "
      "irregular spacing, net mean not excess; t values not directly comparable across calibers")
print("REPORTED_P2 (along 5341, not rerun here): costs_med 62=3.5975/2.7307/1.5725 "
      "548=2.0577/1.9259/1.6865 632=1.6237/1.5274/1.3511; p10p90@0.5% 62=2.1614/3.7849 "
      "548=1.7610/2.4331 632=1.4683/1.5959; mdd 62=-0.2797 548=-0.0834 632=-0.1209; "
      "seg 62=1.5217/1.7074 548=1.3065/1.4433 632=1.1941/1.2830")
print('formal_pass=0 (weekly-t audit only; no new trials, no definition change, no pass claim)')
print('DONE 5346')
