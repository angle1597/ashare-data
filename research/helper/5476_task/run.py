#!/usr/bin/env python3
"""5476 62的2022转化缺构成审计(续5471): 正事件转化条件率0.3333 vs 0.5625逐事件构成.
只审计不立过滤不扫阈值不改冻结, formal_pass=0. 口径复用5471/5466/5200: 62 T信号T+1收盘买,
8槽持10日, 候选>20爆发日不进槽, 30种子池化. 满复制=同一唯一(入场日,股票)事件被30/30种子
池化持有(已平仓). 净@0.5%=毛-0.005. 年份按入场日. 转化=正事件(净>0)中净>0.05者占比
(0.05为5471固定描述阈值, 非入场信号). 本项新增: 两年全部正事件逐个清单(转化标记/距0.05
距离/入场离场/股票/池/cl/free/强制数), share=win x cond分解, 正事件分布与小正短缺,
入场日批次与股票重复构成, 转化vs未转化特征, 逐年月份构成, 非满复制与逐年转化对照, 成本三档.
分箱沿5471固定描述分箱. 依赖5200+turn npz."""
import numpy as np
from collections import Counter, defaultdict

src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}; exec(src[:src.index('# --- stratification')], g)
o, days, syms = g['o'], g['days'], g['syms']
traded, mask, elig = g['traded'], g['mask'], g['elig']
P, luS, dnS = g['P'], g['luS'], g['dnS']

tz = np.load('/home/hatch/workspace/18w-work/turn_aligned_v2.npz', allow_pickle=True)
assert list(tz['days']) == days and list(tz['syms']) == syms

s, e = o['s'], o['e']
cands = [None] * len(days)
for t in range(s, e):
    if int(mask[t-1].sum()) > 20: continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cands[t] = idx

trades = []; fin62 = np.zeros(30); terminal_open = 0; terminal_forced = 0
entry_state = {}
for k in range(30):
    rng = np.random.default_rng(k); cap = np.full(8, 1/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8; slot_forced = [False]*8
    for t in range(s, e+1):
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                r = P[t, i]/P[ent[j], i] - 1; cap[j] *= (1 + r - 0.005); hold[j] = -1
                trades.append((k, j, ent[j], t, i, r))
        if t < e and cands[t] is not None:
            free = [j for j in range(8) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            forced = bool(free) and 0 < len(cl) <= len(free)
            entry_state[(k, t)] = dict(free=len(free), cl=len(cl), pool=len(cands[t]),
                                       forced=forced, picks=[])
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; slot_forced[j] = forced
                    entry_state[(k, t)]['picks'].append((j, int(i)))
    for j in range(8):
        if hold[j] >= 0:
            terminal_open += 1; terminal_forced += int(slot_forced[j])
            cap[j] *= (1 + P[e, hold[j]]/P[ent[j], hold[j]] - 1)
    fin62[k] = cap.sum()

seed = np.array([x[0] for x in trades]); ent = np.array([x[2] for x in trades])
idx = np.array([x[4] for x in trades]); gross = np.array([x[5] for x in trades])
net = gross - 0.005
is_forced = np.zeros(len(trades), bool)
cl_of = np.zeros(len(trades), int); free_of = np.zeros(len(trades), int); pool_of = np.zeros(len(trades), int)
for n in range(len(trades)):
    st = entry_state[(int(seed[n]), int(ent[n]))]
    assert any(ii == int(idx[n]) for _, ii in st['picks'])
    is_forced[n] = st['forced']; cl_of[n] = st['cl']; free_of[n] = st['free']; pool_of[n] = st['pool']
ev = defaultdict(list)
for n in range(len(trades)): ev[(int(ent[n]), int(idx[n]))].append(n)

EV = []
for (t, i), ns in ev.items():
    ns = np.array(ns)
    assert np.allclose(net[ns], net[ns[0]])
    assert len(set(trades[int(n)][3] for n in ns))==1
    EV.append(dict(t=t, i=i, mult=len(ns), forced_n=int(is_forced[ns].sum()),
                   forced_share=float(is_forced[ns].mean()), net=float(net[ns[0]]),
                   gross=float(gross[ns[0]]), pool=int(pool_of[ns[0]]),
                   year=int(days[t][:4]), month=int(days[t][5:7]),
                   cl_mean=float(cl_of[ns].mean()), free_mean=float(free_of[ns].mean()),
                   exit_t=int(trades[int(ns[0])][3])))
mult = np.array([x['mult'] for x in EV], float)
fsh = np.array([x['forced_share'] for x in EV])
pool_e = np.array([x['pool'] for x in EV], float)
net_e = np.array([x['net'] for x in EV]); gross_e = np.array([x['gross'] for x in EV])
year_e = np.array([x['year'] for x in EV]); month_e = np.array([x['month'] for x in EV])
full = mult == 30; nonfull = ~full

# --- 复现5451已知数断言 ---
pooled_full = int(mult[full].sum())
print(f"REPLICA pooled={len(trades)} basket_med={np.median(fin62):.4f} uniq_events={len(EV)} "
      f"terminal_open={terminal_open} terminal_forced={terminal_forced}")
print(f"REPLICA5451 full30_events={int(full.sum())} full30_pooled={pooled_full} "
      f"full30_pooled_share={pooled_full/len(trades):.4f} full30_event_net_mean={net_e[full].mean():+.6f} "
      f"full30_event_net_med={np.median(net_e[full]):+.6f} full30_win={(net_e[full]>0).mean():.4f} "
      f"nonfull_net_mean={net_e[nonfull].mean():+.6f}")
assert len(trades) == 27342 and len(EV) == 3123 and int(full.sum()) == 270 and pooled_full == 8100
assert abs(np.median(fin62) - 2.7307) < 1.5e-4
assert abs(net_e[full].mean() - 0.007669) < 1e-5
assert terminal_open == 90 and terminal_forced == 90
known_year = {2021:(67,0.025388),2022:(41,-0.011838),2023:(37,-0.010024),
              2024:(64,0.020677),2025:(25,0.044127),2026:(36,-0.033350)}
for y,(n,mu) in known_year.items():
    m = full & (year_e==y)
    print(f"REPLICA-YEAR {y} full30_events={int(m.sum())} full30_net_mean={net_e[m].mean():+.6f} "
          f"full30_net_med={np.median(net_e[m]):+.6f} full30_win={(net_e[m]>0).mean():.4f} "
          f"pos={int((net_e[m]>0).sum())} neg={int((net_e[m]<0).sum())}")
    assert int(m.sum())==n and abs(net_e[m].mean()-mu)<1e-5, y

weak_years = [y for y in range(2021,2027) if net_e[full&(year_e==y)].mean() < 0]
pos_years = [y for y in range(2021,2027) if net_e[full&(year_e==y)].mean() >= 0]
print(f"GROUPS weak_years={weak_years} pos_years={pos_years} (事后按满复制净均值符号分组,仅描述)")
assert weak_years == [2022,2023,2026] and pos_years == [2021,2024,2025]



# --- 5466 新增: >0.05 中大正事件逐年/幅度构成 ---
mw = full & np.isin(year_e, weak_years); mp = full & np.isin(year_e, pos_years)
assert int(mw.sum())==114 and int(mp.sum())==156
gt = net_e > 0.05
# 复现5461关键数断言
known_gt = {2021:16,2022:6,2023:9,2024:24,2025:13,2026:5}
for y,n in known_gt.items():
    assert int((full&(year_e==y)&gt).sum())==n, y
assert int((mw&gt).sum())==20 and int((mp&gt).sum())==53
assert abs((mw&gt).sum()/mw.sum()-0.1754)<5e-5 and abs((mp&gt).sum()/mp.sum()-0.3397)<5e-5
assert abs(net_e[mw&gt].sum()/mw.sum()-0.017618)<1e-5
assert abs(net_e[mp&gt].sum()/mp.sum()-0.045142)<1e-5
assert abs((net_e[mw]>0).mean()-0.3772)<5e-5 and abs((net_e[mp]>0).mean()-0.5449)<5e-5
print(f"REPLICA5461 weak_events={int(mw.sum())} weak_win={(net_e[mw]>0).mean():.4f} "
      f"weak_net_mean={net_e[mw].mean():+.6f} pos_events={int(mp.sum())} "
      f"pos_win={(net_e[mp]>0).mean():.4f} pos_net_mean={net_e[mp].mean():+.6f} "
      f"gap={net_e[mw].mean()-net_e[mp].mean():+.6f} "
      f"weak_gt005={int((mw&gt).sum())} weak_gt005_share={(mw&gt).sum()/mw.sum():.4f} "
      f"weak_gt005_contrib={net_e[mw&gt].sum()/mw.sum():+.6f} "
      f"pos_gt005={int((mp&gt).sum())} pos_gt005_share={(mp&gt).sum()/mp.sum():.4f} "
      f"pos_gt005_contrib={net_e[mp&gt].sum()/mp.sum():+.6f}")


# --- 5476 新增: 2022转化缺构成审计(续5471) ---
forced_n_e = np.array([x['forced_n'] for x in EV], float)
cl_e = np.array([x['cl_mean'] for x in EV]); free_e = np.array([x['free_mean'] for x in EV])
t_e = np.array([x['t'] for x in EV]); i_e = np.array([x['i'] for x in EV])
exit_e = np.array([x['exit_t'] for x in EV])

m22 = full & (year_e == 2022); m23 = full & (year_e == 2023)
pos_share = (mp & gt).sum() / mp.sum(); pos_gt_mean = net_e[mp & gt].mean()

def ystats(m):
    ne = net_e[m]; sub = ne[ne > 0.05]; pos = ne[ne > 0]; small = ne[(ne > 0) & (ne <= 0.05)]
    return dict(n=int(m.sum()), pos=len(pos), small=len(small), k=len(sub), neg=int((ne < 0).sum()),
                win=len(pos)/len(ne), share=len(sub)/len(ne),
                cond=len(sub)/len(pos) if len(pos) else float('nan'),
                gt_mean=float(sub.mean()), gt_med=float(np.median(sub)),
                contrib=float(sub.sum()/len(ne)), net_mean=float(ne.mean()),
                net_med=float(np.median(ne)), gt_sum=float(sub.sum()))

s22, s23 = ystats(m22), ystats(m23)
# 复现5466关键数断言
assert (s22['n'], s22['k'], s23['n'], s23['k']) == (41, 6, 37, 9)
assert abs(s22['share']-0.1463) < 5e-5 and abs(s23['share']-0.2432) < 5e-5
assert abs(s22['gt_mean']-0.131576) < 1e-5 and abs(s23['gt_mean']-0.078458) < 1e-5
assert abs(s22['contrib']-0.019255) < 1e-5 and abs(s23['contrib']-0.019084) < 1e-5
assert int((m23 & (net_e > 0.05) & (net_e <= 0.10)).sum()) == 8
assert int((m22 & (net_e > 0.20)).sum()) == 1 and int((m23 & (net_e > 0.20)).sum()) == 0
assert abs(s22['n']*pos_share - 13.93) < 0.01 and abs(s23['n']*pos_share - 12.57) < 0.01
assert abs((s22['gt_mean']-pos_gt_mean) - (-0.001296)) < 1e-5
assert abs((s23['gt_mean']-pos_gt_mean) - (-0.054414)) < 1e-5
top1_22 = net_e[m22 & gt].max() / net_e[m22 & gt].sum()
assert abs(top1_22 - 0.3906) < 5e-5
# 5466弱/正分解复现
w_share, w_mean = (mw & gt).sum()/mw.sum(), net_e[mw & gt].mean()
gap_c = w_share*w_mean - pos_share*pos_gt_mean
assert abs((pos_share*w_mean - w_share*w_mean)/(-gap_c) - 0.5995) < 5e-5
assert abs((w_share*pos_gt_mean - w_share*w_mean)/(-gap_c) - 0.2068) < 5e-5
print(f"REPLICA5466 y2022 full30={s22['n']} gt005={s22['k']} share={s22['share']:.4f} "
      f"gt005_mean={s22['gt_mean']:+.6f} contrib={s22['contrib']:+.6f} "
      f"expected_at_pos_share={s22['n']*pos_share:.2f} count_deficit={s22['k']-s22['n']*pos_share:+.2f} "
      f"mean_gap_vs_pos={s22['gt_mean']-pos_gt_mean:+.6f} top1_share_gt_sum={top1_22:.4f} | "
      f"y2023 full30={s23['n']} gt005={s23['k']} share={s23['share']:.4f} "
      f"gt005_mean={s23['gt_mean']:+.6f} contrib={s23['contrib']:+.6f} "
      f"expected_at_pos_share={s23['n']*pos_share:.2f} count_deficit={s23['k']-s23['n']*pos_share:+.2f} "
      f"mean_gap_vs_pos={s23['gt_mean']-pos_gt_mean:+.6f} "
      f"in_005_010={int((m23&(net_e>0.05)&(net_e<=0.10)).sum())}/{s23['k']} | "
      f"weak_pos_swap_share_closed={(pos_share*w_mean-w_share*w_mean)/(-gap_c):.4f} "
      f"swap_mean_closed={(w_share*pos_gt_mean-w_share*w_mean)/(-gap_c):.4f}")


# --- 复现5471转化锚点断言 ---
assert (s22['pos'], s22['small'], s22['k']) == (18, 12, 6)
assert (s23['pos'], s23['small'], s23['k']) == (16, 7, 9)
assert abs(s22['cond'] - 0.3333) < 5e-5 and abs(s23['cond'] - 0.5625) < 5e-5
assert abs(s22['win'] - 0.4390) < 5e-5 and abs(s23['win'] - 0.4324) < 5e-5
assert abs(net_e[m22 & (net_e > 0) & (net_e <= 0.05)].mean() - 0.022912) < 1e-5
assert abs(net_e[m23 & (net_e > 0) & (net_e <= 0.05)].mean() - 0.027726) < 1e-5
assert abs(net_e[m22 & (net_e > 0) & (net_e <= 0.05)].max() - 0.047434) < 1e-5
assert abs(net_e[m23 & (net_e > 0) & (net_e <= 0.05)].max() - 0.049795) < 1e-5
assert abs(net_e[m22 & gt].min() - 0.065670) < 1e-5
assert abs(net_e[m23 & gt].min() - 0.052869) < 1e-5
# 5471固定分箱正事件部分复现: (0,0.03]/(0.03,0.05]/(0.05,0.10]/>0.10
for m, exp in [(m22, (7, 5, 2, 4)), (m23, (3, 4, 8, 1))]:
    got = (int((m & (net_e > 0) & (net_e <= 0.03)).sum()),
           int((m & (net_e > 0.03) & (net_e <= 0.05)).sum()),
           int((m & (net_e > 0.05) & (net_e <= 0.10)).sum()),
           int((m & (net_e > 0.10)).sum()))
    assert got == exp, (got, exp)
print(f"REPLICA5471 y2022 pos={s22['pos']} small={s22['small']} gt005={s22['k']} "
      f"cond={s22['cond']:.4f} win={s22['win']:.4f} small_mean="
      f"{net_e[m22&(net_e>0)&(net_e<=0.05)].mean():+.6f} small_max="
      f"{net_e[m22&(net_e>0)&(net_e<=0.05)].max():+.6f} gt005_min={net_e[m22&gt].min():+.6f} | "
      f"y2023 pos={s23['pos']} small={s23['small']} gt005={s23['k']} "
      f"cond={s23['cond']:.4f} win={s23['win']:.4f} small_mean="
      f"{net_e[m23&(net_e>0)&(net_e<=0.05)].mean():+.6f} small_max="
      f"{net_e[m23&(net_e>0)&(net_e<=0.05)].max():+.6f} gt005_min={net_e[m23&gt].min():+.6f} "
      f"cond_diff={s22['cond']-s23['cond']:+.4f} cond_ratio={s22['cond']/s23['cond']:.4f}")

# --- 转化总览与 share = win x cond 分解(纯算术描述) ---
for tag, m, st, other in [("Y2022", m22, s22, s23), ("Y2023", m23, s23, s22)]:
    ne = net_e[m]; pos = ne[ne > 0]; small = ne[(ne > 0) & (ne <= 0.05)]; sub = ne[ne > 0.05]
    print(f"CONV {tag} full30={st['n']} pos={st['pos']} small={st['small']} gt005={st['k']} "
          f"win={st['win']:.4f} cond={st['cond']:.4f} small_share_pos={st['small']/st['pos']:.4f} "
          f"share_full={st['share']:.4f} win_x_cond={st['win']*st['cond']:.4f} "
          f"expected_gt_at_other_cond={st['pos']*other['cond']:.4f} "
          f"gt_minus_expected={st['k']-st['pos']*other['cond']:+.4f} "
          f"expected_small_at_other_cond={st['pos']*(1-other['cond']):.4f} "
          f"one_event_cond_step={1/st['pos']:.4f} "
          f"pos_mean={pos.mean():+.6f} pos_med={np.median(pos):+.6f} "
          f"pos_p25={np.percentile(pos,25):+.6f} pos_p75={np.percentile(pos,75):+.6f} "
          f"pos_sum={pos.sum():+.4f} small_sum={small.sum():+.4f} gt005_sum={sub.sum():+.4f} "
          f"gt005_share_pos_sum={sub.sum()/pos.sum():.4f} "
          f"small_mean={small.mean():+.6f} small_med={np.median(small):+.6f} "
          f"small_shortfall_mean={(0.05-small).mean():.6f} small_shortfall_sum={(0.05-small).sum():.6f} "
          f"gt005_excess_mean={(sub-0.05).mean():.6f} "
          f"gap_smallmax_to_gtmin={sub.min()-small.max():.6f}")
# share差分解: 对称(Shapley) win效应 + cond效应
d_share = s22['share'] - s23['share']
win_eff = (s22['win'] - s23['win']) * (s22['cond'] + s23['cond']) / 2
cond_eff = (s22['cond'] - s23['cond']) * (s22['win'] + s23['win']) / 2
assert abs(win_eff + cond_eff - d_share) < 1e-12
print(f"CONV-DECOMP share_diff_22minus23={d_share:+.4f} win_effect={win_eff:+.4f} "
      f"cond_effect={cond_eff:+.4f} cond_effect_share_of_diff={cond_eff/d_share:.4f} "
      f"win_diff={s22['win']-s23['win']:+.4f} cond_diff={s22['cond']-s23['cond']:+.4f} "
      f"2022_share_at_2023cond={s22['win']*s23['cond']:.4f} "
      f"2023_share_at_2022cond={s23['win']*s22['cond']:.4f} "
      f"flips_2022_to_reach_2023cond={int(np.ceil(s23['cond']*s22['pos']))-s22['k']} "
      f"(cond_after={(s22['k']+int(np.ceil(s23['cond']*s22['pos']))-s22['k'])/s22['pos']:.4f}) "
      f"flips_2023_down_to_2022cond={s23['k']-int(np.floor(s22['cond']*s23['pos']))} "
      f"(cond_after={int(np.floor(s22['cond']*s23['pos']))/s23['pos']:.4f})")

# 固定描述分箱(沿5471, 正事件内构成)
bins = [(0.0, 0.03), (0.03, 0.05), (0.05, 0.10), (0.10, 0.15), (0.15, 0.20), (0.20, np.inf)]
for tag, m, st in [("Y2022", m22, s22), ("Y2023", m23, s23)]:
    tot = 0
    for lo, hi_ in bins:
        b = m & (net_e > lo) & (net_e <= hi_); bb = net_e[b]; tot += int(b.sum())
        print(f"POSBIN {tag} ({lo:.2f},{hi_:.2f}] events={int(b.sum())} "
              f"share_pos={b.sum()/st['pos']:.4f} share_full={b.sum()/st['n']:.4f} "
              f"net_sum={bb.sum():+.4f} bin_mean={(bb.mean() if len(bb) else float('nan')):+.6f}")
    assert tot == st['pos']

# --- 全部正事件逐个清单(转化标记, 按净降序) ---
for tag, m in [("Y2022", m22), ("Y2023", m23)]:
    idxs = np.where(m & (net_e > 0))[0]; idxs = idxs[np.argsort(-net_e[idxs])]
    for r, j in enumerate(idxs, 1):
        x = EV[j]
        print(f"{tag}-POS rank={r}/{len(idxs)} converted={int(x['net']>0.05)} "
              f"entry={days[x['t']]} exit={days[x['exit_t']]} hold_td={x['exit_t']-x['t']} "
              f"sym={syms[x['i']]} net={x['net']:+.6f} dist_to_005={x['net']-0.05:+.6f} "
              f"pool={x['pool']} cl_mean={x['cl_mean']:.4f} free_mean={x['free_mean']:.4f} "
              f"forced_n={x['forced_n']} month={x['month']}")

# --- 入场日批次构成: 正事件同日聚集与同日混合转化 ---
for tag, m, st in [("Y2022", m22, s22), ("Y2023", m23, s23)]:
    pm = m & (net_e > 0)
    by_day = defaultdict(list)
    for j in np.where(pm)[0]: by_day[int(t_e[j])].append(j)
    sizes = Counter(len(v) for v in by_day.values())
    mixed = sum(1 for v in by_day.values()
                if any(net_e[j] > 0.05 for j in v) and any(net_e[j] <= 0.05 for j in v))
    allconv = sum(1 for v in by_day.values() if all(net_e[j] > 0.05 for j in v))
    nonconv = sum(1 for v in by_day.values() if all(net_e[j] <= 0.05 for j in v))
    multi = {d: v for d, v in by_day.items() if len(v) > 1}
    print(f"DAYBATCH {tag} pos={st['pos']} pos_entry_days={len(by_day)} "
          f"day_size_counts={dict(sorted(sizes.items()))} mixed_days={mixed} "
          f"all_converted_days={allconv} none_converted_days={nonconv} "
          f"pos_in_multi_days={sum(len(v) for v in multi.values())} "
          f"converted_in_multi_days={sum(int(net_e[j]>0.05) for v in multi.values() for j in v)} "
          f"pos_singleton_days={sum(1 for v in by_day.values() if len(v)==1)} "
          f"converted_singleton={sum(int(net_e[v[0]]>0.05) for v in by_day.values() if len(v)==1)}")
    for d in sorted(multi):
        cells = " ".join(f"{syms[i_e[j]]}:{net_e[j]:+.4f}{'C' if net_e[j]>0.05 else 's'}"
                         for j in sorted(multi[d], key=lambda j: -net_e[j]))
        print(f"DAYBATCH {tag} multi_day={days[d]} pos={len(multi[d])} "
              f"converted={sum(int(net_e[j]>0.05) for j in multi[d])} "
              f"full30_that_day={int((m&(t_e==d)).sum())} [{cells}]")
    # 股票重复
    sym_counts = Counter(int(i_e[j]) for j in np.where(pm)[0])
    reps = {syms[s_]: c for s_, c in sym_counts.items() if c > 1}
    full_sym = Counter(int(i_e[j]) for j in np.where(m)[0])
    print(f"SYMREP {tag} pos_distinct_syms={len(sym_counts)} pos_repeat_syms={reps} "
          f"full30_distinct_syms={len(full_sym)} "
          f"gt005_distinct_syms={len(set(i_e[m&gt].tolist()))} "
          f"small_distinct_syms={len(set(i_e[m&(net_e>0)&(net_e<=0.05)].tolist()))} "
          f"sym_in_both_gt_and_small={sorted(set(syms[s_] for s_ in i_e[m&gt]) & set(syms[s_] for s_ in i_e[m&(net_e>0)&(net_e<=0.05)]))}")

# --- 转化 vs 未转化特征(格子小, 只描述不立过滤) ---
for tag, m in [("Y2022", m22), ("Y2023", m23), ("Y2223-POOL", m22 | m23)]:
    for gtag, gm in [("CONVERTED", m & gt),
                     ("SMALLPOS", m & (net_e > 0) & (net_e <= 0.05)),
                     ("POS", m & (net_e > 0)), ("NONPOS", m & (net_e <= 0))]:
        k = int(gm.sum()); months = Counter(int(x) for x in month_e[gm])
        print(f"CHAR {tag}-{gtag} events={k} net_mean={net_e[gm].mean():+.6f} "
              f"pool_mean={pool_e[gm].mean():.4f} pool_med={np.median(pool_e[gm]):.4f} "
              f"cl_mean={cl_e[gm].mean():.4f} free_mean={free_e[gm].mean():.4f} "
              f"forced_share={forced_n_e[gm].sum()/(30*k):.4f} "
              f"hold_td_mean={(exit_e[gm]-t_e[gm]).mean():.4f} "
              f"months={dict(sorted(months.items()))} "
              f"distinct_days={len(set(t_e[gm].tolist()))} distinct_syms={len(set(i_e[gm].tolist()))}")

# 月份转化构成(与年份构成混杂, 只记录)
for tag, m in [("Y2022", m22), ("Y2023", m23)]:
    for mo in sorted(set(int(x) for x in month_e[m])):
        mm = m & (month_e == mo); pm = mm & (net_e > 0)
        print(f"MONTH {tag} month={mo} full30={int(mm.sum())} pos={int(pm.sum())} "
              f"converted={int((mm&gt).sum())} "
              f"cond={(int((mm&gt).sum())/int(pm.sum()) if pm.sum() else float('nan')):.4f}")

# --- 逐年转化对照与正年/弱年组(事后分组, 仅描述) ---
for y in range(2021, 2027):
    m = full & (year_e == y); st = ystats(m)
    print(f"YEARCONV {y} full30={st['n']} pos={st['pos']} small={st['small']} gt005={st['k']} "
          f"win={st['win']:.4f} cond={st['cond']:.4f} share_full={st['share']:.4f} "
          f"gt005_mean={st['gt_mean']:+.6f} net_mean={st['net_mean']:+.6f}")
for tag, m in [("POSYEARS-212425", mp), ("WEAKYEARS-222326", mw)]:
    st = ystats(m)
    print(f"GROUPCONV {tag} full30={st['n']} pos={st['pos']} small={st['small']} gt005={st['k']} "
          f"win={st['win']:.4f} cond={st['cond']:.4f} share_full={st['share']:.4f}")

# --- 同年非满复制转化对照 ---
for y, m, st in [(2022, m22, s22), (2023, m23, s23)]:
    nm = nonfull & (year_e == y); ne = net_e[nm]
    npos = int((ne > 0).sum()); nk = int((ne > 0.05).sum())
    print(f"NONFULLCONV Y{y} events={int(nm.sum())} pos={npos} small={npos-nk} gt005={nk} "
          f"win={npos/len(ne):.4f} cond={nk/npos:.4f} share_full={nk/len(ne):.4f} "
          f"full_minus_nonfull_cond={st['cond']-nk/npos:+.4f} "
          f"full_minus_nonfull_win={st['win']-npos/len(ne):+.4f} "
          f"expected_full_gt_at_nonfull_cond={st['pos']*nk/npos:.4f} "
          f"gt_minus_expected={st['k']-st['pos']*nk/npos:+.4f}")
assert abs((nonfull & (year_e == 2022) & gt).sum() /
           (nonfull & (year_e == 2022) & (net_e > 0)).sum() - 0.4194) < 5e-4

# --- 成本三档转化(逐笔净=毛-成本, 阈值固定) ---
for c in (0.0025, 0.005, 0.01):
    for tag, m in [("Y2022", m22), ("Y2023", m23)]:
        ne = gross_e[m] - c; npos = int((ne > 0).sum()); nk = int((ne > 0.05).sum())
        print(f"COSTCONV {tag} cost={c:.4f} pos={npos} small={npos-nk} gt005={nk} "
              f"win={npos/len(ne):.4f} cond={nk/npos:.4f} share_full={nk/len(ne):.4f}")
print("TRIALS: 0 new parameter sets (descriptive 2022 conversion-missing per-event composition audit, fixed descriptive threshold/bins only, no selection/filter/threshold scan); cumulative historical trials unverified")
print("formal_pass=0 (conversion composition audit only, no filter, freeze unchanged, no pass report)")
