#!/usr/bin/env python3
"""5491 62的2024单年关键构成审计(续5486): 剔2024后share差+0.0260的逐年/事件
构成与2024 within来源, 只审计不立过滤, formal_pass=0.
口径沿5486/5481/5200: 62 T信号T+1收盘买, 8槽持10日, 候选>20爆发日不进槽,
30种子池化. 满复制=同一唯一(入场日,股票)事件被30/30种子池化持有(已平仓),
非满复制=其余唯一事件. 净@0.5%=毛-0.005. 年份/季度按入场日.
share=净>0.05事件数/子集事件数 = 胜率(净>0占比) x 转化条件率(正事件中净>0.05占比);
0.05为5471固定事后描述阈值, 复制倍数亦为事后实现值, 均非入场信号.
本项新增: (1)剔2024残差池化share差复算与逐年贡献分解三口径(残差内权重重归一,
恒等式断言), 胜率/转化Shapley拆, 毛额/累计, 再留一年, 等年权重/重加权, 事件
构成(计数/gt集中/复制倍数档/净收益分布), 成本三档; (2)2024 within来源: 三口径
within/composition, 胜率/转化拆, 季度构成贡献分解, 净收益尾部构成, 以及
池化差->剔2024差的精确桥(重归一效应). 不立过滤不扫阈值不改冻结.
数据来源(本地, 沿5486脚本): ~/workspace/5200_task/run.py 冻结面板与62定义
(exec其stratification之前部分), ~/workspace/18w-work/turn_aligned_v2.npz 真换手
(与冻结面板同网格断言)."""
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
                   year=int(days[t][:4]), month=int(days[t][5:7])))
mult = np.array([x['mult'] for x in EV], float)
net_e = np.array([x['net'] for x in EV]); gross_e = np.array([x['gross'] for x in EV])
year_e = np.array([x['year'] for x in EV]); month_e = np.array([x['month'] for x in EV])
qtr_e = (month_e - 1) // 3 + 1
full = mult == 30; nonfull = ~full

def stats(m, netv=None):
    ne = (net_e if netv is None else netv)[m]
    n, p, k = len(ne), int((ne > 0).sum()), int((ne > 0.05).sum())
    return dict(n=n, pos=p, k=k, win=p/n if n else float('nan'),
                cond=k/p if p else float('nan'), share=k/n if n else float('nan'))

years = list(range(2021, 2027)); resid_years = [y for y in years if y != 2024]
F = {y: stats(full & (year_e == y)) for y in years}
N = {y: stats(nonfull & (year_e == y)) for y in years}
FA, NA = stats(full), stats(nonfull); D = FA['share'] - NA['share']
FR, NR = stats(full & (year_e != 2024)), stats(nonfull & (year_e != 2024))
DR = FR['share'] - NR['share']

# --- 复现5486锚点 + 题目数字核对 ---
print(f"REPLICA pooled={len(trades)} basket_med={np.median(fin62):.4f} uniq_events={len(EV)} "
      f"full30={int(full.sum())} nonfull={int(nonfull.sum())} terminal_open={terminal_open} "
      f"terminal_forced={terminal_forced} mult_nonfull_mean={mult[nonfull].mean():.4f} "
      f"mult_nonfull_med={np.median(mult[nonfull]):.1f}")
assert len(trades) == 27342 and len(EV) == 3123 and int(full.sum()) == 270
assert abs(np.median(fin62) - 2.7307) < 1.5e-4 and terminal_open == 90 and terminal_forced == 90
known_full = {2021:(67,35,16),2022:(41,18,6),2023:(37,16,9),2024:(64,32,24),2025:(25,18,13),2026:(36,9,5)}
known_non = {2021:(201,102,42),2022:(641,372,156),2023:(653,323,126),2024:(252,116,50),2025:(710,386,159),2026:(396,201,68)}
for y in years:
    assert (F[y]['n'], F[y]['pos'], F[y]['k']) == known_full[y], y
    assert (N[y]['n'], N[y]['pos'], N[y]['k']) == known_non[y], y
print(f"REPLICA5486 share_full={FA['share']:.6f} share_nonfull={NA['share']:.6f} share_diff={D:+.6f} (5486:+0.0597)")
assert abs(D - 0.0597) < 5e-5
print(f"DROP2024 FULL n={FR['n']} pos={FR['pos']} gt005={FR['k']} win={FR['win']:.4f} cond={FR['cond']:.4f} "
      f"share={FR['share']:.6f} | NONFULL n={NR['n']} pos={NR['pos']} gt005={NR['k']} win={NR['win']:.4f} "
      f"cond={NR['cond']:.4f} share={NR['share']:.6f} | share_diff={DR:+.6f} (题目:+0.0260) "
      f"change_vs_pooled={DR-D:+.4f} resid_over_pooled={DR/D:.4f}")
assert abs(DR - 0.0260) < 5e-5 and (FR['n'], FR['k'], NR['n'], NR['k']) == (206, 49, 2601, 551)
for st in (FA, NA, FR, NR):
    assert abs(st['win']*st['cond'] - st['share']) < 1e-12

# --- 剔2024残差: 逐年构成与贡献分解三口径(残差内权重) ---
def decomp(tag, ys, Fd, Nd, Ftot, Ntot, Dtot):
    tot = {}
    for name in ('REFNON', 'REFFULL', 'BENNET'):
        tot[name] = {}; wsum = csum = 0.0
        for y in ys:
            f, n = Fd[y], Nd[y]; wF, wN = f['n']/Ftot['n'], n['n']/Ntot['n']
            d = f['share'] - n['share']
            if name == 'REFNON':    within, comp = wF*d, (wF-wN)*n['share']
            elif name == 'REFFULL': within, comp = wN*d, (wF-wN)*f['share']
            else:                   within, comp = (wF+wN)/2*d, (wF-wN)*(f['share']+n['share'])/2
            tot[name][y] = within + comp; wsum += within; csum += comp
            print(f"{tag}-CONTRIB-{name} {y} within={within:+.4f} composition={comp:+.4f} "
                  f"total={within+comp:+.4f} total_over_diff={(within+comp)/Dtot:+.4f}")
        assert abs(wsum + csum - Dtot) < 1e-12, (tag, name)
        print(f"{tag}-CONTRIB-{name} POOLED diff={Dtot:+.4f} within_sum={wsum:+.4f} "
              f"composition_sum={csum:+.4f} sum_totals={sum(tot[name].values()):+.4f} CHECK_OK")
    return tot

for y in resid_years:
    f, n = F[y], N[y]
    print(f"RESID-YEAR {y} FULL n={f['n']} pos={f['pos']} gt005={f['k']} win={f['win']:.4f} cond={f['cond']:.4f} "
          f"share={f['share']:.4f} w_full_resid={f['n']/FR['n']:.4f} w_full_gt_resid={f['k']/FR['k']:.4f} | "
          f"NONFULL n={n['n']} pos={n['pos']} gt005={n['k']} win={n['win']:.4f} cond={n['cond']:.4f} "
          f"share={n['share']:.4f} w_nonfull_resid={n['n']/NR['n']:.4f} w_nonfull_gt_resid={n['k']/NR['k']:.4f} | "
          f"share_diff={f['share']-n['share']:+.4f} w_diff={f['n']/FR['n']-n['n']/NR['n']:+.4f}")
totR = decomp('RESID', resid_years, F, N, FR, NR, DR)
t = totR['REFNON']
pos_sum = sum(v for v in t.values() if v > 0); neg_sum = sum(v for v in t.values() if v < 0)
assert abs(pos_sum + neg_sum - DR) < 1e-12
print(f"RESID-GROSS positive_years={[y for y in resid_years if t[y]>0]} pos_sum={pos_sum:+.4f} "
      f"negative_years={[y for y in resid_years if t[y]<0]} neg_sum={neg_sum:+.4f} net={DR:+.4f} "
      f"pos_over_net={pos_sum/DR:.4f} neg_over_net={neg_sum/DR:+.4f}")
cum = 0.0
for y in resid_years:
    cum += t[y]; print(f"RESID-CUMUL {y} contrib={t[y]:+.4f} cumulative={cum:+.4f}")
assert abs(cum - DR) < 1e-12
print(f"RESID-SIGNS share_diff_positive={[y for y in resid_years if F[y]['share']>N[y]['share']]} "
      f"share_diff_negative={[y for y in resid_years if F[y]['share']<N[y]['share']]} "
      f"contrib_positive={[y for y in resid_years if t[y]>0]} contrib_negative={[y for y in resid_years if t[y]<0]}")

# 残差 within 再拆胜率/转化 (Shapley, REFNON满权重)
win_w = cond_w = 0.0
for y in resid_years:
    f, n = F[y], N[y]; wF = f['n']/FR['n']
    win_eff = (f['win']-n['win'])*(f['cond']+n['cond'])/2
    cond_eff = (f['cond']-n['cond'])*(f['win']+n['win'])/2
    assert abs(win_eff + cond_eff - (f['share']-n['share'])) < 1e-12
    win_w += wF*win_eff; cond_w += wF*cond_eff
    print(f"RESID-WINCOND {y} win_effect_yearly={win_eff:+.4f} cond_effect_yearly={cond_eff:+.4f} "
          f"win_contrib={wF*win_eff:+.4f} cond_contrib={wF*cond_eff:+.4f}")
compR = sum((F[y]['n']/FR['n']-N[y]['n']/NR['n'])*N[y]['share'] for y in resid_years)
assert abs(win_w + cond_w + compR - DR) < 1e-12
print(f"RESID-WINCOND POOLED diff={DR:+.4f} = win_within={win_w:+.4f} + cond_within={cond_w:+.4f} "
      f"+ composition={compR:+.4f} CHECK_OK")

# 残差再留一年(即同时剔2024与该年) + 等年权重/重加权
for y in resid_years:
    keep = [yy for yy in resid_years if yy != y]
    f = stats(full & np.isin(year_e, keep)); n = stats(nonfull & np.isin(year_e, keep))
    print(f"RESID-LOYO drop_also={y} FULL n={f['n']} gt005={f['k']} share={f['share']:.4f} | "
          f"NONFULL n={n['n']} gt005={n['k']} share={n['share']:.4f} | share_diff={f['share']-n['share']:+.4f} "
          f"change_vs_resid={f['share']-n['share']-DR:+.4f}")
yd = np.array([F[y]['share'] - N[y]['share'] for y in resid_years])
print(f"RESID-EQUALYEAR yearly_share_diffs={[f'{v:+.4f}' for v in yd]} mean={yd.mean():+.4f} "
      f"median={np.median(yd):+.4f} resid_pooled={DR:+.4f} "
      f"full_share_equalyear={np.mean([F[y]['share'] for y in resid_years]):.4f} "
      f"nonfull_share_equalyear={np.mean([N[y]['share'] for y in resid_years]):.4f}")
full_at_nonw = sum((N[y]['n']/NR['n'])*F[y]['share'] for y in resid_years)
non_at_fullw = sum((F[y]['n']/FR['n'])*N[y]['share'] for y in resid_years)
print(f"RESID-REWEIGHT full_share_at_nonfull_weights={full_at_nonw:.4f} diff={full_at_nonw-NR['share']:+.4f} | "
      f"nonfull_share_at_full_weights={non_at_fullw:.4f} diff={FR['share']-non_at_fullw:+.4f}")

# --- 事件构成: 残差 vs 2024 (复制倍数档/净收益分布/尾部) ---
def event_comp(tag, mF, mN):
    for lab, m in (('FULL', mF), ('NONFULL', mN)):
        ne, mu = net_e[m], mult[m]
        print(f"EVENT {tag} {lab} n={len(ne)} mult_mean={mu.mean():.4f} mult_med={np.median(mu):.1f} "
              f"net_mean={ne.mean():+.4f} net_med={np.median(ne):+.4f} net_p10={np.percentile(ne,10):+.4f} "
              f"net_p90={np.percentile(ne,90):+.4f} gt005={int((ne>0.05).sum())} "
              f"gt010={int((ne>0.10).sum())}({(ne>0.10).mean():.4f}) gt020={int((ne>0.20).sum())}({(ne>0.20).mean():.4f}) "
              f"pos_le005={int(((ne>0)&(ne<=0.05)).sum())} nonpos={int((ne<=0).sum())} "
              f"gt005_net_med={np.median(ne[ne>0.05]):+.4f} gt005_net_mean={ne[ne>0.05].mean():+.4f}")
event_comp('RESID-DROP2024', full & (year_e != 2024), nonfull & (year_e != 2024))
event_comp('Y2024', full & (year_e == 2024), nonfull & (year_e == 2024))
event_comp('POOLED', full, nonfull)
for tag, ym in (('RESID', year_e != 2024), ('Y2024', year_e == 2024)):
    for lo, hi in ((1,1),(2,5),(6,10),(11,20),(21,29)):
        m = nonfull & ym & (mult >= lo) & (mult <= hi); st = stats(m)
        print(f"MULTBIN {tag} NONFULL mult{lo}-{hi} n={st['n']} pos={st['pos']} gt005={st['k']} "
              f"win={st['win']:.4f} cond={st['cond']:.4f} share={st['share']:.4f}")

# --- 2024 within 来源 ---
f24, n24 = F[2024], N[2024]; d24 = f24['share'] - n24['share']
print(f"Y2024 FULL n={f24['n']} pos={f24['pos']} gt005={f24['k']} win={f24['win']:.4f} cond={f24['cond']:.4f} "
      f"share={f24['share']:.4f} w_full_pooled={f24['n']/FA['n']:.4f} w_full_gt_pooled={f24['k']/FA['k']:.4f} | "
      f"NONFULL n={n24['n']} pos={n24['pos']} gt005={n24['k']} win={n24['win']:.4f} cond={n24['cond']:.4f} "
      f"share={n24['share']:.4f} w_nonfull_pooled={n24['n']/NA['n']:.4f} w_nonfull_gt_pooled={n24['k']/NA['k']:.4f} | "
      f"share_diff={d24:+.4f} win_diff={f24['win']-n24['win']:+.4f} cond_diff={f24['cond']-n24['cond']:+.4f}")
win_eff24 = (f24['win']-n24['win'])*(f24['cond']+n24['cond'])/2
cond_eff24 = (f24['cond']-n24['cond'])*(f24['win']+n24['win'])/2
assert abs(win_eff24 + cond_eff24 - d24) < 1e-12
wF24, wN24 = f24['n']/FA['n'], n24['n']/NA['n']
for name, within, comp in (('REFNON', wF24*d24, (wF24-wN24)*n24['share']),
                           ('REFFULL', wN24*d24, (wF24-wN24)*f24['share']),
                           ('BENNET', (wF24+wN24)/2*d24, (wF24-wN24)*(f24['share']+n24['share'])/2)):
    print(f"Y2024-CONTRIB-{name} within={within:+.4f} composition={comp:+.4f} total={within+comp:+.4f} "
          f"within_over_pooled_diff={within/D:+.4f} total_over_pooled_diff={(within+comp)/D:+.4f}")
print(f"Y2024-WINCOND share_diff={d24:+.4f} = win_effect={win_eff24:+.4f} + cond_effect={cond_eff24:+.4f} "
      f"cond_frac_of_diff={cond_eff24/d24:.4f} | REFNON within={wF24*d24:+.4f} = "
      f"win_contrib={wF24*win_eff24:+.4f} + cond_contrib={wF24*cond_eff24:+.4f}")
# 池化差 -> 剔2024差 精确桥
a, b = FR['n']/FA['n'], NR['n']/NA['n']
bridge_full = (1-a)*(f24['share']-FR['share']); bridge_non = (1-b)*(NR['share']-n24['share'])
assert abs(bridge_full + bridge_non - (D-DR)) < 1e-12
print(f"BRIDGE pooled_diff={D:+.4f} resid_diff={DR:+.4f} drop={D-DR:+.4f} = "
      f"full2024_vs_resid_term={bridge_full:+.4f} ((64/270)*({f24['share']:.4f}-{FR['share']:.4f})) + "
      f"nonfull2024_vs_resid_term={bridge_non:+.4f} ((252/2853)*({NR['share']:.4f}-{n24['share']:.4f})) CHECK_OK")
# 2024 季度构成: 2024年内share差的季度贡献分解(2024内权重, 三口径总贡献恒等)
FQ = {q: stats(full & (year_e == 2024) & (qtr_e == q)) for q in (1,2,3,4)}
NQ = {q: stats(nonfull & (year_e == 2024) & (qtr_e == q)) for q in (1,2,3,4)}
for q in (1,2,3,4):
    f, n = FQ[q], NQ[q]
    print(f"Y2024-Q{q} FULL n={f['n']} pos={f['pos']} gt005={f['k']} win={f['win']:.4f} cond={f['cond']:.4f} "
          f"share={f['share']:.4f} w_full_2024={f['n']/f24['n']:.4f} | NONFULL n={n['n']} pos={n['pos']} "
          f"gt005={n['k']} win={n['win']:.4f} cond={n['cond']:.4f} share={n['share']:.4f} "
          f"w_nonfull_2024={n['n']/n24['n']:.4f} | share_diff={f['share']-n['share']:+.4f}")
# Q3满复制为空cell(n=0, share未定义): 季度只报总贡献 wF*sF-wN*sN(空cell项为0),
# within/composition拆分对Q3不可识别, 仅对非空季度报REFNON拆分.
qtot = {}
for q in (1,2,3,4):
    f, n = FQ[q], NQ[q]; wF, wN = f['n']/f24['n'], n['n']/n24['n']
    termF = wF*f['share'] if f['n'] else 0.0; termN = wN*n['share'] if n['n'] else 0.0
    qtot[q] = termF - termN
    if f['n'] and n['n']:
        within = wF*(f['share']-n['share']); comp = (wF-wN)*n['share']
        print(f"Y2024Q-CONTRIB Q{q} within_REFNON={within:+.4f} composition_REFNON={comp:+.4f} "
              f"total={qtot[q]:+.4f} total_over_2024diff={qtot[q]/d24:+.4f}")
    else:
        print(f"Y2024Q-CONTRIB Q{q} EMPTY_FULL_CELL within/composition=unidentified "
              f"total={qtot[q]:+.4f} total_over_2024diff={qtot[q]/d24:+.4f}")
assert abs(sum(qtot.values()) - d24) < 1e-12
print(f"Y2024Q-CONTRIB POOLED diff2024={d24:+.4f} sum_quarter_totals={sum(qtot.values()):+.4f} CHECK_OK "
      f"Q2plusQ4={qtot[2]+qtot[4]:+.4f} Q1plusQ3={qtot[1]+qtot[3]:+.4f}")
# 2024候选构成(描述性): 满复制为空的季度候选池规模/爆发日
for q in (1,2,3,4):
    tdays = [t for t in range(s, e) if int(days[t][:4]) == 2024 and (int(days[t][5:7])-1)//3+1 == q]
    cc = [int(mask[t-1].sum()) for t in tdays]
    elig_cc = [len(cands[t]) if cands[t] is not None else 0 for t in tdays]
    print(f"Y2024-CAND Q{q} signal_days={len(tdays)} burst_days_maskgt20={sum(1 for c in cc if c > 20)} "
          f"mask_cand_mean={np.mean(cc):.4f} mask_cand_med={np.median(cc):.1f} "
          f"entry_cand_mean_nonburst={np.mean(elig_cc):.4f} entry_days={sum(1 for c in elig_cc if c > 0)}")
# 2024 月度计数(仅计数构成, 满逐月小样本不作推断)
for mo in range(1, 13):
    f = stats(full & (year_e == 2024) & (month_e == mo)); n = stats(nonfull & (year_e == 2024) & (month_e == mo))
    print(f"Y2024-M{mo:02d} FULL n={f['n']} gt005={f['k']} | NONFULL n={n['n']} gt005={n['k']}")

# --- 敏感性 + 成本三档 ---
print(f"SENS resid_one_full_gt_step={1/FR['n']:.4f} resid_full_gt_needed_to_erase={DR*FR['n']:.4f} events "
      f"y2024_one_full_gt_step={1/f24['n']:.4f} pooled_one_full_gt_step={1/FA['n']:.4f}")
for c in (0.0025, 0.005, 0.01):
    nv = gross_e - c
    Fc = {y: stats(full & (year_e == y), nv) for y in years}
    Nc = {y: stats(nonfull & (year_e == y), nv) for y in years}
    FRc, NRc = stats(full & (year_e != 2024), nv), stats(nonfull & (year_e != 2024), nv)
    FAc, NAc = stats(full, nv), stats(nonfull, nv)
    drc, dc = FRc['share']-NRc['share'], FAc['share']-NAc['share']
    contribR = {}
    for y in resid_years:
        wF, wN = Fc[y]['n']/FRc['n'], Nc[y]['n']/NRc['n']
        contribR[y] = wF*(Fc[y]['share']-Nc[y]['share']) + (wF-wN)*Nc[y]['share']
    assert abs(sum(contribR.values()) - drc) < 1e-12
    wF24c = Fc[2024]['n']/FAc['n']
    print(f"COST cost={c:.4f} pooled_diff={dc:+.4f} drop2024_diff={drc:+.4f} "
          f"resid_share_full={FRc['share']:.4f} resid_share_nonfull={NRc['share']:.4f} "
          f"y2024_share_diff={Fc[2024]['share']-Nc[2024]['share']:+.4f} "
          f"y2024_within_REFNON={wF24c*(Fc[2024]['share']-Nc[2024]['share']):+.4f} "
          f"resid_yearly_diffs=" + ",".join(f"{y}:{Fc[y]['share']-Nc[y]['share']:+.4f}" for y in resid_years)
          + " resid_contrib=" + ",".join(f"{y}:{contribR[y]:+.4f}" for y in resid_years))

print("TRIALS: 0 new parameter sets (descriptive drop-2024 composition audit, fixed descriptive threshold only, no selection/filter/threshold scan); cumulative historical trials unverified")
print("formal_pass=0 (2024 single-year composition audit only, no filter, freeze unchanged, no pass report)")
