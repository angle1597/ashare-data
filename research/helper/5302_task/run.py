#!/usr/bin/env python3
"""5302 双在场段级收益构成(续5297):12段双在场逐段两线收益与段长/月份构成. 只审计.
口径完全复用5297/5292:548/632沿冻结脚本build(5)事件+basket(30种子,单票序贯非重叠,
持仓期Cf/open盯市,成本离场日扣),中位曲线有变动日=在场代理(active),日收益t对应
win[t]->win[t+1],在场日期=win[t+1];EQW主板等权代理沿5200引擎仅作对照.
段=双在场日连续段(run,5297定义). 段收益主口径=段内日收益复利 prod(1+r)-1(@0.5%中位曲线),
并列简单和(sum,5297 BOTH-RUN口径)/log和/日均;同向=段收益同号,另报段内逐日同向天数.
月份构成:段可跨月,按日所属年月拆分段内天数与各月部分复利收益.
对账断言:双在场40日/12段/独立期望12.4/双在场相关+0.4712/同向0.7250/
双在场均值548+0.006857,632+0.002858/5297各段sum548/sum632逐段一致.
formal_pass=0(只审计,不调权,不报过线)."""
import datetime as dt
import numpy as np
from collections import Counter, defaultdict

COSTS = [0.0025, 0.005, 0.01]
NAMES = ['62', '548', '632']
YEARS = list(range(2021, 2027))
# 5297 output.txt [BOTH-RUN] 逐段 (起,止,长,sum548,sum632) 对账基准
SEG_5297 = [
    ('2021-08-04', '2021-08-05', 2, +0.0642, +0.0212),
    ('2021-08-09', '2021-08-10', 2, +0.0278, +0.0244),
    ('2022-05-09', '2022-05-11', 3, +0.0452, +0.0550),
    ('2022-10-27', '2022-10-28', 2, -0.0192, -0.0586),
    ('2023-08-28', '2023-09-01', 5, +0.0211, +0.0964),
    ('2023-10-23', '2023-11-02', 9, +0.0178, +0.0165),
    ('2024-07-31', '2024-08-02', 3, +0.0054, +0.0157),
    ('2024-08-21', '2024-08-22', 2, -0.0014, -0.0673),
    ('2024-08-27', '2024-09-02', 5, -0.0108, -0.0320),
    ('2025-04-28', '2025-04-28', 1, +0.0728, -0.0311),
    ('2026-04-27', '2026-04-30', 4, +0.0123, +0.0939),
    ('2026-11-05', '2026-11-06', 2, +0.0392, -0.0197),
]

def mdd_of(curve):
    curve = np.asarray(curve, float)
    return float((curve / np.maximum.accumulate(curve) - 1).min())

def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 and x.std(ddof=1) > 0 else float('nan')

def corr(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3 or x.std(ddof=1) == 0 or y.std(ddof=1) == 0:
        return float('nan')
    return float(np.corrcoef(x, y)[0, 1])

def fmt_counter(c):
    return " ".join(f"{k}:{c[k]}" for k in sorted(c))

def comp(r):
    return float(np.prod(1 + np.asarray(r, float)) - 1)

# ---------- 三线曲线:与5297逐字同口径 ----------
src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}
exec(src[:src.index('# --- stratification')], g)
o, days_all = g['o'], g['days']
win = days_all[o['s']:o['e'] + 1]
cur62 = np.transpose(o['curves'], (0, 2, 1))
mret = g['mret'][o['s']:o['e'] + 1]
assert abs(float(np.median(o['fin'][:, 1])) - 2.7307) < 5e-4

lines = {'62': cur62}
for name, path, expect_n, expect_med in [
        ('548', '/home/hatch/workspace/18w-work/548_qturn_lowcold.py', 153, 1.9259),
        ('632', '/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py', 35, 1.5274)]:
    s2 = open(path).read()
    gg = {}
    exec(s2[:s2.index('out=dict(funnel=funnel')], gg)
    by, sk = gg['build'](5)
    ev = [x for v in by.values() for x in v]
    assert len(ev) == expect_n
    assert gg['days'][gg['s']:gg['e'] + 1] == win, f'{name} window misalign'
    basket, Cf, O = gg['basket'], gg['Cf'], gg['O']
    s_idx, e_idx = gg['s'], gg['e']
    runs = [basket(by, sd) for sd in range(30)]
    curves = np.ones((30, 3, e_idx - s_idx + 1))
    for si, r in enumerate(runs):
        for ci, cost in enumerate(COSTS):
            eq = curves[si, ci]; cap = 1.0; pos = s_idx
            for x in r['trades']:
                en, ex, i = x['en'], x['ex'], x['i']
                eq[pos - s_idx:en - s_idx] = cap
                for t in range(en, ex):
                    eq[t - s_idx] = cap * (1 + x['f'] * (Cf[t, i] / O[en, i] - 1))
                cap *= 1 + x['f'] * (x['r'] - cost)
                eq[ex - s_idx] = cap; pos = ex + 1
            eq[pos - s_idx:] = cap
    assert abs(float(np.median(curves[:, 1, -1])) - expect_med) < 5e-4
    lines[name] = curves
    print(f"[{name}] events={len(ev)} taken_med={np.median([len(r['trades']) for r in runs]):.0f} "
          f"signal_days_buyable={len(by)} funnel={gg['funnel']}")

nd = len(win)
med = {n: np.median(lines[n], axis=0) for n in NAMES}
print(f"window {win[0]}..{win[-1]} trading_days={nd} daily_rets={nd-1} (three lines date-aligned, asserted)")

def rets_of(curves3):
    return np.array([np.diff(c) / c[:-1] for c in curves3])

R05 = rets_of([med[n][1] for n in NAMES])
mkt = mret[1:]

# ---------- 成本三列 + 双在场对账 ----------
for ci, c in enumerate(COSTS):
    R = rets_of([med[n][ci] for n in NAMES])
    a548, a632 = np.abs(R[1]) > 1e-12, np.abs(R[2]) > 1e-12
    both_c = a548 & a632
    for n in ['548', '632']:
        fin = lines[n][:, ci, -1]
        print(f"[COST {n} {c*100:.2f}%] term_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
              f"p90={np.percentile(fin,90):.4f} medcurve_mdd={mdd_of(med[n][ci]):.4f} "
              f"seed_mdd_med={np.median([mdd_of(lines[n][si,ci]) for si in range(30)]):.4f}")
    print(f"[COST both-active {c*100:.2f}%] n548={int(a548.sum())} n632={int(a632.sum())} n_both={int(both_c.sum())} "
          f"expected_indep={a548.mean()*a632.mean()*len(R[1]):.1f} corr_both={corr(R[1][both_c],R[2][both_c]):+.4f}")

R = R05
act548, act632 = np.abs(R[1]) > 1e-12, np.abs(R[2]) > 1e-12
both = act548 & act632
bt = np.where(both)[0]
exp_indep = act548.mean() * act632.mean() * len(R[1])
same = float((np.sign(R[1][both]) == np.sign(R[2][both])).mean())
print(f"[RECON 5297 @0.5%] n548={int(act548.sum())} n632={int(act632.sum())} n_both={int(both.sum())} "
      f"expected_indep={exp_indep:.1f} corr_both={corr(R[1][both],R[2][both]):+.4f} same_sign={same:.4f} "
      f"mean548_both={R[1][both].mean():+.6f} mean632_both={R[2][both].mean():+.6f}")
assert int(both.sum()) == 40 and abs(exp_indep - 12.4) < 0.05
assert abs(corr(R[1][both], R[2][both]) - 0.4712) < 5e-4 and abs(same - 0.7250) < 1e-9
assert abs(R[1][both].mean() - 0.006857) < 5e-6 and abs(R[2][both].mean() - 0.002858) < 5e-6

# ---------- 12段逐段 ----------
def runs_of(mask):
    out, start = [], None
    for t in range(len(mask)):
        if mask[t] and start is None:
            start = t
        if start is not None and (not mask[t] or t == len(mask) - 1):
            end = t if (mask[t] and t == len(mask) - 1) else t - 1
            out.append((start, end)); start = None
    return out

bruns = runs_of(both)
assert len(bruns) == 12 and sum(e - s + 1 for s, e in bruns) == 40
lens = Counter(e - s + 1 for s, e in bruns)
print(f"[RUNS both] n_runs={len(bruns)} total_days=40 len_dist={fmt_counter(lens)} "
      f"max_len={max(e-s+1 for s,e in bruns)} mean_len={40/len(bruns):.4f} median_len={np.median([e-s+1 for s,e in bruns]):.1f}")

segs = []
for k, (s, e) in enumerate(bruns, 1):
    dates = [win[t + 1] for t in range(s, e + 1)]
    r5, r6, rm = R[1][s:e+1], R[2][s:e+1], mkt[s:e+1]
    d0, d1, ln, s5_5297, s6_5297 = SEG_5297[k - 1]
    assert dates[0] == d0 and dates[-1] == d1 and len(dates) == ln
    assert abs(r5.sum() - s5_5297) < 5e-5 and abs(r6.sum() - s6_5297) < 5e-5, (k, r5.sum(), r6.sum())
    months = Counter(d[:7] for d in dates)
    # 月份拆分:各年月部分天数+部分复利
    parts = []
    for ym in sorted(months):
        idx = [i for i, d in enumerate(dates) if d[:7] == ym]
        parts.append((ym, len(idx), comp(r5[idx]), comp(r6[idx])))
    seg = dict(k=k, s=s, e=e, dates=dates, ln=len(dates), r5=r5, r6=r6, rm=rm,
               c5=comp(r5), c6=comp(r6), cm=comp(rm),
               sum5=float(r5.sum()), sum6=float(r6.sum()),
               log5=float(np.log1p(r5).sum()), log6=float(np.log1p(r6).sum()),
               same_days=int((np.sign(r5) == np.sign(r6)).sum()),
               up5=int((r5 > 0).sum()), up6=int((r6 > 0).sum()),
               months=months, parts=parts)
    seg['dir'] = 'same' if np.sign(seg['c5']) == np.sign(seg['c6']) else 'opp'
    seg['quad'] = ('both_up' if seg['c5'] > 0 and seg['c6'] > 0 else
                   'both_dn' if seg['c5'] < 0 and seg['c6'] < 0 else
                   '548up632dn' if seg['c5'] > 0 else '548dn632up')
    segs.append(seg)
    print(f"[SEG {k:02d}] {dates[0]}..{dates[-1]} len={seg['ln']} months={fmt_counter(months)} "
          f"comp548={seg['c5']:+.4f} comp632={seg['c6']:+.4f} compEQW={seg['cm']:+.4f} "
          f"sum548={seg['sum5']:+.4f} sum632={seg['sum6']:+.4f} log548={seg['log5']:+.4f} log632={seg['log6']:+.4f} "
          f"mean548={r5.mean():+.4f} mean632={r6.mean():+.4f} dir={seg['dir']} quad={seg['quad']} "
          f"same_sign_days={seg['same_days']}/{seg['ln']} up_days548={seg['up5']}/{seg['ln']} up_days632={seg['up6']}/{seg['ln']} "
          f"gap_comp548minus632={seg['c5']-seg['c6']:+.4f}")
    for ym, n_d, p5, p6 in parts:
        print(f"[SEG-MONTH {k:02d} {ym}] days={n_d} comp548_part={p5:+.4f} comp632_part={p6:+.4f}")
print("[RECON 5297 segments] 12/12 start/end/len match, sum548/sum632 match within 5e-5 (5297 printed 4dp)")

# ---------- 段级汇总:方向/符号/集中度 ----------
tot_log5 = sum(sg['log5'] for sg in segs); tot_log6 = sum(sg['log6'] for sg in segs)
tot_comp5, tot_comp6 = comp(R[1][both]), comp(R[2][both])
print(f"[SEG-TOTAL both40d] comp548={tot_comp5:+.4f} comp632={tot_comp6:+.4f} compEQW={comp(mkt[both]):+.4f} "
      f"log548={tot_log5:+.4f} log632={tot_log6:+.4f} sum548={R[1][both].sum():+.4f} sum632={R[2][both].sum():+.4f}")
quad = Counter(sg['quad'] for sg in segs)
print(f"[SEG-DIR] same={sum(1 for sg in segs if sg['dir']=='same')}/12 opp={sum(1 for sg in segs if sg['dir']=='opp')}/12 "
      f"quad={fmt_counter(quad)} seg_comp_corr={corr([sg['c5'] for sg in segs],[sg['c6'] for sg in segs]):+.4f} "
      f"seg_log_corr={corr([sg['log5'] for sg in segs],[sg['log6'] for sg in segs]):+.4f} "
      f"daily_same_sign_days={sum(sg['same_days'] for sg in segs)}/40")
for lab, key in [('548', 'c5'), ('632', 'c6')]:
    vals = np.array([sg[key] for sg in segs])
    order = np.argsort(-np.abs(vals))
    print(f"[SEG-{lab}] pos_segs={int((vals>0).sum())}/12 neg_segs={int((vals<0).sum())}/12 "
          f"mean_seg_comp={vals.mean():+.4f} median_seg_comp={np.median(vals):+.4f} "
          f"max_seg={vals.max():+.4f}(seg{int(np.argmax(vals))+1:02d}) min_seg={vals.min():+.4f}(seg{int(np.argmin(vals))+1:02d}) "
          f"top_abs_segs={','.join(f'seg{int(i)+1:02d}:{vals[i]:+.4f}' for i in order[:4])}")
    # log贡献集中度(带符号份额与绝对份额)
    logs = np.array([sg['log5' if lab == '548' else 'log6'] for sg in segs])
    tot = logs.sum()
    print(f"[SEG-{lab} log-contrib] total_log={tot:+.4f} "
          f"shares={','.join(f'seg{sg['k']:02d}:{sg['log5' if lab=='548' else 'log6']/tot:+.3f}' for sg in segs)} "
          f"top1_abs_share={np.abs(logs).max()/np.abs(logs).sum():.4f} "
          f"top3_abs_share={np.sort(np.abs(logs))[-3:].sum()/np.abs(logs).sum():.4f} "
          f"pos_log_sum={logs[logs>0].sum():+.4f} neg_log_sum={logs[logs<0].sum():+.4f}")
# 剔除最大段敏感性(只描述,不调权)
for lab, key in [('548', 'log5'), ('632', 'log6')]:
    logs = np.array([sg[key] for sg in segs])
    for drop in [1, 2, 3]:
        keep = np.ones(12, bool); keep[np.argsort(-np.abs(logs))[:drop]] = False
        print(f"[SEG-{lab} drop_top{drop}_abs] remaining_log={logs[keep].sum():+.4f} remaining_comp={np.exp(logs[keep].sum())-1:+.4f} "
              f"dropped={','.join(f'seg{int(i)+1:02d}' for i in np.argsort(-np.abs(logs))[:drop])}")
# 两线段收益差与等权段
gaps = np.array([sg['c5'] - sg['c6'] for sg in segs])
print(f"[SEG-GAP 548minus632] mean={gaps.mean():+.4f} median={np.median(gaps):+.4f} "
      f"548_gt_632_segs={int((gaps>0).sum())}/12 max_gap={gaps.max():+.4f}(seg{int(np.argmax(gaps))+1:02d}) "
      f"min_gap={gaps.min():+.4f}(seg{int(np.argmin(gaps))+1:02d})")
eqw_seg = np.array([sg['cm'] for sg in segs])
print(f"[SEG-EQW] pos_segs={int((eqw_seg>0).sum())}/12 corr_seg548_EQW={corr([sg['c5'] for sg in segs],eqw_seg):+.4f} "
      f"corr_seg632_EQW={corr([sg['c6'] for sg in segs],eqw_seg):+.4f} "
      f"same_sign_as_EQW_548={sum(1 for sg in segs if np.sign(sg['c5'])==np.sign(sg['cm']))}/12 "
      f"same_sign_as_EQW_632={sum(1 for sg in segs if np.sign(sg['c6'])==np.sign(sg['cm']))}/12")

# ---------- 段长构成 ----------
for ln in sorted(lens):
    grp = [sg for sg in segs if sg['ln'] == ln]
    print(f"[LEN {ln}] n_segs={len(grp)} days={ln*len(grp)} share_days={ln*len(grp)/40:.4f} "
          f"segs={','.join(f'{sg['k']:02d}' for sg in grp)} "
          f"comp548_pooled={np.exp(sum(sg['log5'] for sg in grp))-1:+.4f} comp632_pooled={np.exp(sum(sg['log6'] for sg in grp))-1:+.4f} "
          f"mean_seg_comp548={np.mean([sg['c5'] for sg in grp]):+.4f} mean_seg_comp632={np.mean([sg['c6'] for sg in grp]):+.4f} "
          f"same_dir={sum(1 for sg in grp if sg['dir']=='same')}/{len(grp)}")
for lab, grp in [('len<=2', [sg for sg in segs if sg['ln'] <= 2]),
                 ('len3-4', [sg for sg in segs if 3 <= sg['ln'] <= 4]),
                 ('len>=5', [sg for sg in segs if sg['ln'] >= 5])]:
    print(f"[LENGRP {lab}] n_segs={len(grp)} days={sum(sg['ln'] for sg in grp)} "
          f"comp548_pooled={np.exp(sum(sg['log5'] for sg in grp))-1:+.4f} comp632_pooled={np.exp(sum(sg['log6'] for sg in grp))-1:+.4f} "
          f"same_dir={sum(1 for sg in grp if sg['dir']=='same')}/{len(grp)} "
          f"log_share548={sum(sg['log5'] for sg in grp)/tot_log5:+.4f} log_share632={sum(sg['log6'] for sg in grp)/tot_log6:+.4f}")
print(f"[LEN-CORR] corr_len_segcomp548={corr([sg['ln'] for sg in segs],[sg['c5'] for sg in segs]):+.4f} "
      f"corr_len_segcomp632={corr([sg['ln'] for sg in segs],[sg['c6'] for sg in segs]):+.4f} "
      f"corr_len_abs_segcomp548={corr([sg['ln'] for sg in segs],[abs(sg['c5']) for sg in segs]):+.4f} "
      f"corr_len_abs_segcomp632={corr([sg['ln'] for sg in segs],[abs(sg['c6']) for sg in segs]):+.4f}")

# ---------- 月份构成(按日归属年月/历月) ----------
ret_dates = win[1:]
yr = np.array([int(d[:4]) for d in ret_dates]); mo = np.array([int(d[5:7]) for d in ret_dates])
cross = [sg for sg in segs if len(sg['months']) > 1]
cross_str = ','.join('%02d:%s' % (sg['k'], '/'.join(sorted(sg['months']))) for sg in cross)
print(f"[MONTH cross-month segs]={len(cross)}/12 segs={cross_str}")
for mmth in range(1, 13):
    m = both & (mo == mmth)
    if m.sum():
        seg_ids = sorted(set(sg['k'] for sg in segs for d in sg['dates'] if int(d[5:7]) == mmth))
        print(f"[MONTH {mmth:02d}] both_days={int(m.sum())} share={m.sum()/40:.4f} segs_touching={seg_ids} "
              f"comp548={comp(R[1][m]):+.4f} comp632={comp(R[2][m]):+.4f} compEQW={comp(mkt[m]):+.4f} "
              f"log_share548={np.log1p(R[1][m]).sum()/tot_log5:+.4f} log_share632={np.log1p(R[2][m]).sum()/tot_log6:+.4f}")
    else:
        print(f"[MONTH {mmth:02d}] both_days=0 share=0.0000")
for y in YEARS:
    m = both & (yr == y); grp = [sg for sg in segs if int(sg['dates'][0][:4]) == y]
    print(f"[YEAR {y}] both_days={int(m.sum())} segs_starting={len(grp)} seg_ids={[sg['k'] for sg in grp]} "
          f"comp548_days={comp(R[1][m]) if m.sum() else float('nan'):+.4f} comp632_days={comp(R[2][m]) if m.sum() else float('nan'):+.4f} "
          f"same_dir_segs={sum(1 for sg in grp if sg['dir']=='same')}/{len(grp)}")
for tag, yrs in [('2021-23', (2021, 2023)), ('2024-26', (2024, 2026))]:
    m = both & (yr >= yrs[0]) & (yr <= yrs[1])
    grp = [sg for sg in segs if yrs[0] <= int(sg['dates'][0][:4]) <= yrs[1]]
    print(f"[SEG-HALF {tag}] both_days={int(m.sum())} n_segs={len(grp)} seg_ids={[sg['k'] for sg in grp]} "
          f"comp548={comp(R[1][m]):+.4f} comp632={comp(R[2][m]):+.4f} compEQW={comp(mkt[m]):+.4f} "
          f"corr_both_days={corr(R[1][m],R[2][m]):+.4f} mean548={R[1][m].mean():+.6f} mean632={R[2][m].mean():+.6f} "
          f"same_dir_segs={sum(1 for sg in grp if sg['dir']=='same')}/{len(grp)} quad={fmt_counter(Counter(sg['quad'] for sg in grp))}")
# 段起始月
start_mo = Counter(int(sg['dates'][0][5:7]) for sg in segs)
print(f"[SEG start-month] {fmt_counter(start_mo)}")

# ---------- 成本敏感性:段方向是否随成本变 ----------
for ci, c in enumerate(COSTS):
    Rc = rets_of([med[n][ci] for n in NAMES])
    dirs = []
    for s, e in bruns:  # 段界固定@0.5%口径,仅换段内收益成本
        dirs.append('same' if np.sign(comp(Rc[1][s:e+1])) == np.sign(comp(Rc[2][s:e+1])) else 'opp')
    print(f"[COST-SEG {c*100:.2f}%] same_dir={dirs.count('same')}/12 opp={dirs.count('opp')}/12 "
          f"comp548_both40={comp(Rc[1][both]):+.4f} comp632_both40={comp(Rc[2][both]):+.4f} dirs={','.join(dirs)}")

# ---------- 周口径(P2) ----------
wk_ret = {n: defaultdict(float) for n in NAMES}; wk_mkt = defaultdict(float)
for t, d in enumerate(win[1:]):
    k = dt.date.fromisoformat(d).isocalendar()[:2]
    for j, n in enumerate(NAMES):
        wk_ret[n][k] += np.log1p(R[j][t])
    wk_mkt[k] += np.log1p(mkt[t])
keys = sorted(wk_mkt)
W = {n: np.array([wk_ret[n][k] for k in keys]) for n in NAMES}
wmkt = np.array([wk_mkt[k] for k in keys])
for n in NAMES:
    print(f"[WEEKLY {n} @0.5%] n_wk={len(keys)} mean_wk={W[n].mean():+.6f} t={tstat(W[n]):+.4f} "
          f"diff_vs_EQW_mean={W[n].mean()-wmkt.mean():+.6f} diff_t={tstat(W[n]-wmkt):+.4f}")
print(f"[WEEKLY EQWproxy] n_wk={len(keys)} mean_wk={wmkt.mean():+.6f} t={tstat(wmkt):+.4f} term={np.exp(wmkt.sum()):.4f}")
for lab, m in [('both', both), ('548only', act548 & ~act632), ('632only', act632 & ~act548),
               ('neither', ~act548 & ~act632)]:
    print(f"[GROUP {lab}] n={int(m.sum())} mean_EQWproxy={mkt[m].mean():+.6f} EQW_up_share={float((mkt[m]>0).mean()):.4f}")

print("formal_pass=0 (both-active segment-level return composition audit only; no weight tuning, no pass claim)")
print("rolling_OOS=UNVERIFIED(not run; no true OOS, paper 0/30)")
print("random_control_diff_t=UNVERIFIED(no random-stock control in this audit; EQW proxy diff t reported)")
