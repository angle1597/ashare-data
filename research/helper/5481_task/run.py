#!/usr/bin/env python3
"""5481 62满复制转化缺逐年构成审计(续5476): 满复制子集转化率逐年构成与非满复制对照.
只审计不立过滤不扫阈值不改冻结, formal_pass=0. 口径沿5476/5471/5200: 62 T信号T+1收盘买,
8槽持10日, 候选>20爆发日不进槽, 30种子池化. 满复制=同一唯一(入场日,股票)事件被30/30种子
池化持有(已平仓), 非满复制=其余唯一事件(复制倍数<30). 净@0.5%=毛-0.005. 年份按入场日.
转化=正事件(净>0)中净>0.05者占比(0.05为5471固定事后描述阈值, 非入场信号).
本项新增: 2021-2026逐年满/非满两子集的事件/正/小正/转化计数、胜率、转化条件率、
>0.05占子集share及三者差, share差的胜率/转化对称(Shapley)分解, 按同年非满条件率的
期望转化与缺口, 正事件固定分箱构成, 小正短缺与转化超出幅度, 池化转化差的逐年
within/composition贡献分解, 成本三档逐年条件率. 依赖5200+turn npz."""
import numpy as np
from collections import defaultdict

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
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; slot_forced[j] = forced
    for j in range(8):
        if hold[j] >= 0:
            terminal_open += 1; terminal_forced += int(slot_forced[j])
            cap[j] *= (1 + P[e, hold[j]]/P[ent[j], hold[j]] - 1)
    fin62[k] = cap.sum()

ent = np.array([x[2] for x in trades]); idx = np.array([x[4] for x in trades])
gross = np.array([x[5] for x in trades]); net = gross - 0.005
ev = defaultdict(list)
for n in range(len(trades)): ev[(int(ent[n]), int(idx[n]))].append(n)
EV = []
for (t, i), ns in ev.items():
    ns = np.array(ns)
    assert np.allclose(net[ns], net[ns[0]])
    assert len(set(trades[int(n)][3] for n in ns)) == 1
    EV.append(dict(t=t, i=i, mult=len(ns), net=float(net[ns[0]]), gross=float(gross[ns[0]]),
                   year=int(days[t][:4])))
mult = np.array([x['mult'] for x in EV], float)
net_e = np.array([x['net'] for x in EV]); gross_e = np.array([x['gross'] for x in EV])
year_e = np.array([x['year'] for x in EV])
full = mult == 30; nonfull = ~full
gt = net_e > 0.05; posm = net_e > 0; smallm = posm & ~gt

# --- 复现5476锚点 ---
print(f"REPLICA pooled={len(trades)} basket_med={np.median(fin62):.4f} uniq_events={len(EV)} "
      f"full30={int(full.sum())} nonfull={int(nonfull.sum())} terminal_open={terminal_open} "
      f"terminal_forced={terminal_forced} full_net_mean={net_e[full].mean():+.6f} "
      f"nonfull_net_mean={net_e[nonfull].mean():+.6f} mult_nonfull_mean={mult[nonfull].mean():.4f} "
      f"mult_nonfull_med={np.median(mult[nonfull]):.1f}")
assert len(trades) == 27342 and len(EV) == 3123 and int(full.sum()) == 270
assert abs(np.median(fin62) - 2.7307) < 1.5e-4 and terminal_open == 90 and terminal_forced == 90
known_full = {2021:(67,35,16),2022:(41,18,6),2023:(37,16,9),2024:(64,32,24),2025:(25,18,13),2026:(36,9,5)}
for y,(n,p,k) in known_full.items():
    m = full & (year_e == y)
    assert (int(m.sum()), int((m&posm).sum()), int((m&gt).sum())) == (n,p,k), y
for y,(n,p,k) in {2022:(641,372,156),2023:(653,323,126)}.items():
    m = nonfull & (year_e == y)
    assert (int(m.sum()), int((m&posm).sum()), int((m&gt).sum())) == (n,p,k), y
print("REPLICA5476 yearly full (n,pos,gt) and 2022/2023 nonfull anchors OK")

def stats(m):
    ne = net_e[m]; pos = ne[ne > 0]; small = ne[(ne > 0) & (ne <= 0.05)]; sub = ne[ne > 0.05]
    return dict(n=len(ne), pos=len(pos), small=len(small), k=len(sub), neg=int((ne < 0).sum()),
                win=len(pos)/len(ne), cond=len(sub)/len(pos), share=len(sub)/len(ne),
                net_mean=float(ne.mean()), net_med=float(np.median(ne)),
                pos_mean=float(pos.mean()), pos_med=float(np.median(pos)),
                small_mean=float(small.mean()), small_med=float(np.median(small)),
                small_short=float((0.05-small).mean()), gt_mean=float(sub.mean()),
                gt_med=float(np.median(sub)), gt_excess=float((sub-0.05).mean()),
                pos_sum=float(pos.sum()), small_sum=float(small.sum()), gt_sum=float(sub.sum()),
                gt_share_pos_sum=float(sub.sum()/pos.sum()))

years = list(range(2021, 2027))
F = {y: stats(full & (year_e == y)) for y in years}
N = {y: stats(nonfull & (year_e == y)) for y in years}
FA, NA = stats(full), stats(nonfull)

# --- 逐年两子集总览 ---
for y in years:
    for tag, st in [("FULL", F[y]), ("NONFULL", N[y])]:
        print(f"YEAR {y} {tag} n={st['n']} pos={st['pos']} small={st['small']} gt005={st['k']} "
              f"neg={st['neg']} win={st['win']:.4f} cond={st['cond']:.4f} share={st['share']:.4f} "
              f"win_x_cond={st['win']*st['cond']:.4f} net_mean={st['net_mean']:+.6f} net_med={st['net_med']:+.6f} "
              f"pos_mean={st['pos_mean']:+.6f} pos_med={st['pos_med']:+.6f} "
              f"small_mean={st['small_mean']:+.6f} small_med={st['small_med']:+.6f} "
              f"small_shortfall_mean={st['small_short']:.6f} gt_mean={st['gt_mean']:+.6f} "
              f"gt_med={st['gt_med']:+.6f} gt_excess_mean={st['gt_excess']:.6f} "
              f"pos_sum={st['pos_sum']:+.4f} small_sum={st['small_sum']:+.4f} gt_sum={st['gt_sum']:+.4f} "
              f"gt_share_pos_sum={st['gt_share_pos_sum']:.4f} one_event_cond_step={1/st['pos']:.4f}")
for tag, st in [("FULL", FA), ("NONFULL", NA)]:
    print(f"POOLED {tag} n={st['n']} pos={st['pos']} small={st['small']} gt005={st['k']} "
          f"win={st['win']:.4f} cond={st['cond']:.4f} share={st['share']:.4f} "
          f"net_mean={st['net_mean']:+.6f} pos_mean={st['pos_mean']:+.6f} "
          f"small_mean={st['small_mean']:+.6f} gt_mean={st['gt_mean']:+.6f} "
          f"gt_share_pos_sum={st['gt_share_pos_sum']:.4f}")

# --- 逐年差与 share 对称分解 + 期望缺口 ---
tot_deficit = 0.0
for y in years:
    f, n = F[y], N[y]
    d_share = f['share'] - n['share']
    win_eff = (f['win'] - n['win']) * (f['cond'] + n['cond']) / 2
    cond_eff = (f['cond'] - n['cond']) * (f['win'] + n['win']) / 2
    assert abs(win_eff + cond_eff - d_share) < 1e-12
    exp_gt = f['pos'] * n['cond']; deficit = f['k'] - exp_gt; tot_deficit += deficit
    print(f"DIFF {y} cond_diff_FminusN={f['cond']-n['cond']:+.4f} cond_ratio={f['cond']/n['cond']:.4f} "
          f"win_diff={f['win']-n['win']:+.4f} share_diff={d_share:+.4f} "
          f"win_effect={win_eff:+.4f} cond_effect={cond_eff:+.4f} "
          f"expected_full_gt_at_nonfull_cond={exp_gt:.4f} gt_minus_expected={deficit:+.4f} "
          f"full_share_of_year_events={f['n']/(f['n']+n['n']):.4f} "
          f"full_share_of_year_pos={f['pos']/(f['pos']+n['pos']):.4f} "
          f"full_share_of_year_gt={f['k']/(f['k']+n['k']):.4f} "
          f"year_share_of_full_pos={f['pos']/FA['pos']:.4f} year_share_of_full_gt={f['k']/FA['k']:.4f} "
          f"year_share_of_nonfull_pos={n['pos']/NA['pos']:.4f} year_share_of_nonfull_gt={n['k']/NA['k']:.4f}")
d_share = FA['share'] - NA['share']
win_eff = (FA['win'] - NA['win']) * (FA['cond'] + NA['cond']) / 2
cond_eff = (FA['cond'] - NA['cond']) * (FA['win'] + NA['win']) / 2
print(f"DIFF POOLED cond_diff={FA['cond']-NA['cond']:+.4f} cond_ratio={FA['cond']/NA['cond']:.4f} "
      f"win_diff={FA['win']-NA['win']:+.4f} share_diff={d_share:+.4f} win_effect={win_eff:+.4f} "
      f"cond_effect={cond_eff:+.4f} sum_yearly_gt_deficits={tot_deficit:+.4f} "
      f"pooled_expected_full_gt_at_nonfull_cond={FA['pos']*NA['cond']:.4f} "
      f"pooled_gt_minus_expected={FA['k']-FA['pos']*NA['cond']:+.4f}")
# 逐年 cond 差符号计数
signs = [np.sign(F[y]['cond'] - N[y]['cond']) for y in years]
print(f"SIGNS cond_diff_positive_years={[y for y in years if F[y]['cond']>N[y]['cond']]} "
      f"negative_years={[y for y in years if F[y]['cond']<N[y]['cond']]} "
      f"win_diff_positive_years={[y for y in years if F[y]['win']>N[y]['win']]} "
      f"share_diff_positive_years={[y for y in years if F[y]['share']>N[y]['share']]}")

# --- 池化 cond 差逐年贡献分解: within(同年cond差) + composition(正事件年份权重差) ---
# cond_F-cond_N = sum_y wF_y*(cF_y-cN_y) + sum_y (wF_y-wN_y)*cN_y, w=该年正/子集总正
within = comp = 0.0
for y in years:
    wF, wN = F[y]['pos']/FA['pos'], N[y]['pos']/NA['pos']
    w_in = wF * (F[y]['cond'] - N[y]['cond']); cp = (wF - wN) * N[y]['cond']
    within += w_in; comp += cp
    print(f"CONTRIB {y} w_full_pos={wF:.4f} w_nonfull_pos={wN:.4f} w_diff={wF-wN:+.4f} "
          f"within_contrib={w_in:+.4f} composition_contrib={cp:+.4f} total_contrib={w_in+cp:+.4f}")
assert abs(within + comp - (FA['cond'] - NA['cond'])) < 1e-12
print(f"CONTRIB POOLED cond_diff={FA['cond']-NA['cond']:+.4f} within_sum={within:+.4f} "
      f"composition_sum={comp:+.4f}")
# share 池化差逐年贡献: share=sum_y (n_y/N)*share_y
within_s = comp_s = 0.0
for y in years:
    wF, wN = F[y]['n']/FA['n'], N[y]['n']/NA['n']
    w_in = wF * (F[y]['share'] - N[y]['share']); cp = (wF - wN) * N[y]['share']
    within_s += w_in; comp_s += cp
    print(f"CONTRIB-SHARE {y} w_full_n={wF:.4f} w_nonfull_n={wN:.4f} within={w_in:+.4f} "
          f"composition={cp:+.4f} total={w_in+cp:+.4f}")
assert abs(within_s + comp_s - d_share) < 1e-12
print(f"CONTRIB-SHARE POOLED share_diff={d_share:+.4f} within_sum={within_s:+.4f} "
      f"composition_sum={comp_s:+.4f}")

# --- 正年/弱年组(5476事后分组)两子集 ---
for tag, ys in [("POSYEARS-212425", [2021,2024,2025]), ("WEAKYEARS-222326", [2022,2023,2026])]:
    mF = full & np.isin(year_e, ys); mN = nonfull & np.isin(year_e, ys)
    f, n = stats(mF), stats(mN)
    print(f"GROUP {tag} FULL n={f['n']} pos={f['pos']} gt005={f['k']} win={f['win']:.4f} "
          f"cond={f['cond']:.4f} share={f['share']:.4f} | NONFULL n={n['n']} pos={n['pos']} "
          f"gt005={n['k']} win={n['win']:.4f} cond={n['cond']:.4f} share={n['share']:.4f} "
          f"cond_diff={f['cond']-n['cond']:+.4f} win_diff={f['win']-n['win']:+.4f} "
          f"share_diff={f['share']-n['share']:+.4f}")

# --- 正事件固定分箱逐年两子集(5471固定描述分箱) ---
bins = [(0.0,0.03),(0.03,0.05),(0.05,0.10),(0.10,np.inf)]
for y in years:
    for tag, base, st in [("FULL", full, F[y]), ("NONFULL", nonfull, N[y])]:
        cells = []
        for lo, hi_ in bins:
            b = base & (year_e == y) & (net_e > lo) & (net_e <= hi_)
            cells.append(f"({lo:.2f},{hi_:.2f}]:{int(b.sum())}/{b.sum()/st['pos']:.4f}")
        print(f"POSBIN {y} {tag} pos={st['pos']} " + " ".join(cells))

# --- 成本三档逐年 cond 两子集 ---
for c in (0.0025, 0.005, 0.01):
    for y in years:
        out = []
        for tag, base in [("FULL", full), ("NONFULL", nonfull)]:
            ne = gross_e[base & (year_e == y)] - c
            npos = int((ne > 0).sum()); nk = int((ne > 0.05).sum())
            out.append(f"{tag} pos={npos} gt005={nk} cond={nk/npos:.4f}")
        print(f"COSTCOND cost={c:.4f} {y} " + " | ".join(out))
print("TRIALS: 0 new parameter sets (descriptive yearly full-vs-nonfull conversion composition audit, fixed descriptive threshold/bins only, no selection/filter/threshold scan); cumulative historical trials unverified")
print("formal_pass=0 (yearly conversion composition audit only, no filter, freeze unchanged, no pass report)")
