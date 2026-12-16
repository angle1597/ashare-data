#!/usr/bin/env python3
"""5496 62残差支点2025构成审计(续5491): 剔2024残差(+0.0260)再剔2025翻负
(-0.0084)的逐年/事件构成与2025 within来源, 只审计不立过滤, formal_pass=0.
口径沿5491/5486/5200: 62 T信号T+1收盘买, 8槽持10日, 候选>20爆发日不进槽,
30种子池化. 满复制=同一唯一(入场日,股票)事件被30/30种子池化持有(已平仓),
非满复制=其余唯一事件. 净@0.5%=毛-0.005. 年份/季度/月按入场日.
share=净>0.05事件数/子集事件数 = 胜率(净>0占比) x 转化条件率(正事件中净>0.05占比);
0.05为5471固定事后描述阈值, 复制倍数亦为事后实现值, 均非入场信号.
本项新增: (1)剔2024+2025双剔残差池化share差复算与逐年(2021/2022/2023/2026)
贡献分解三口径(双剔残差内权重重归一, 恒等式断言), 胜率/转化Shapley拆,
毛额/累计, 再留一年, 等年权重/重加权, 事件构成(计数/复制倍数档/净收益分布),
成本三档; (2)2025 within来源: 2025年share差胜率/转化拆, 其在剔2024残差内
三口径within/composition, 季度构成贡献分解, 候选构成, 以及剔2024残差->
双剔残差的精确桥(重归一效应). 不立过滤不扫阈值不改冻结.
数据来源(本地, 沿5491脚本): ~/workspace/5200_task/run.py 冻结面板与62定义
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

years = list(range(2021, 2027))
resid_years = [y for y in years if y != 2024]          # 剔2024
resid2_years = [y for y in years if y not in (2024, 2025)]  # 再剔2025
F = {y: stats(full & (year_e == y)) for y in years}
N = {y: stats(nonfull & (year_e == y)) for y in years}
FA, NA = stats(full), stats(nonfull); D = FA['share'] - NA['share']
FR, NR = stats(full & (year_e != 2024)), stats(nonfull & (year_e != 2024))
DR = FR['share'] - NR['share']
m2 = np.isin(year_e, resid2_years)
F2, N2 = stats(full & m2), stats(nonfull & m2); D2 = F2['share'] - N2['share']

# --- 复现5491锚点 + 题目数字核对 ---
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
print(f"REPLICA5491 share_full={FA['share']:.6f} share_nonfull={NA['share']:.6f} share_diff={D:+.6f} (5491:+0.0597)")
assert abs(D - 0.0597) < 5e-5
print(f"DROP2024 FULL n={FR['n']} pos={FR['pos']} gt005={FR['k']} win={FR['win']:.4f} cond={FR['cond']:.4f} "
      f"share={FR['share']:.6f} | NONFULL n={NR['n']} pos={NR['pos']} gt005={NR['k']} win={NR['win']:.4f} "
      f"cond={NR['cond']:.4f} share={NR['share']:.6f} | share_diff={DR:+.6f} (5491:+0.0260)")
assert abs(DR - 0.0260) < 5e-5 and (FR['n'], FR['k'], NR['n'], NR['k']) == (206, 49, 2601, 551)
print(f"DROP2024_2025 FULL n={F2['n']} pos={F2['pos']} gt005={F2['k']} win={F2['win']:.4f} cond={F2['cond']:.4f} "
      f"share={F2['share']:.6f} | NONFULL n={N2['n']} pos={N2['pos']} gt005={N2['k']} win={N2['win']:.4f} "
      f"cond={N2['cond']:.4f} share={N2['share']:.6f} | share_diff={D2:+.6f} (题目:-0.0084) "
      f"change_vs_drop2024={D2-DR:+.4f} change_vs_pooled={D2-D:+.4f}")
assert abs(D2 - (-0.0084)) < 5e-5 and (F2['n'], F2['pos'], F2['k'], N2['n'], N2['pos'], N2['k']) == (181, 78, 36, 1891, 998, 392)
for st in (FA, NA, FR, NR, F2, N2):
    assert abs(st['win']*st['cond'] - st['share']) < 1e-12

# --- 双剔残差: 逐年构成与贡献分解三口径(双剔残差内权重) ---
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

for y in resid2_years:
    f, n = F[y], N[y]
    print(f"RESID2-YEAR {y} FULL n={f['n']} pos={f['pos']} gt005={f['k']} win={f['win']:.4f} cond={f['cond']:.4f} "
          f"share={f['share']:.4f} w_full_resid2={f['n']/F2['n']:.4f} w_full_gt_resid2={f['k']/F2['k']:.4f} | "
          f"NONFULL n={n['n']} pos={n['pos']} gt005={n['k']} win={n['win']:.4f} cond={n['cond']:.4f} "
          f"share={n['share']:.4f} w_nonfull_resid2={n['n']/N2['n']:.4f} w_nonfull_gt_resid2={n['k']/N2['k']:.4f} | "
          f"share_diff={f['share']-n['share']:+.4f} w_diff={f['n']/F2['n']-n['n']/N2['n']:+.4f}")
tot2 = decomp('RESID2', resid2_years, F, N, F2, N2, D2)
t = tot2['REFNON']
pos_sum = sum(v for v in t.values() if v > 0); neg_sum = sum(v for v in t.values() if v < 0)
assert abs(pos_sum + neg_sum - D2) < 1e-12
print(f"RESID2-GROSS positive_years={[y for y in resid2_years if t[y]>0]} pos_sum={pos_sum:+.4f} "
      f"negative_years={[y for y in resid2_years if t[y]<0]} neg_sum={neg_sum:+.4f} net={D2:+.4f} "
      f"pos_over_absnet={pos_sum/abs(D2):.4f} neg_over_absnet={neg_sum/abs(D2):+.4f}")
cum = 0.0
for y in resid2_years:
    cum += t[y]; print(f"RESID2-CUMUL {y} contrib={t[y]:+.4f} cumulative={cum:+.4f}")
assert abs(cum - D2) < 1e-12
print(f"RESID2-SIGNS share_diff_positive={[y for y in resid2_years if F[y]['share']>N[y]['share']]} "
      f"share_diff_negative={[y for y in resid2_years if F[y]['share']<N[y]['share']]} "
      f"contrib_positive={[y for y in resid2_years if t[y]>0]} contrib_negative={[y for y in resid2_years if t[y]<0]}")

# 双剔残差 within 再拆胜率/转化 (Shapley, REFNON满权重)
win_w = cond_w = 0.0
for y in resid2_years:
    f, n = F[y], N[y]; wF = f['n']/F2['n']
    win_eff = (f['win']-n['win'])*(f['cond']+n['cond'])/2
    cond_eff = (f['cond']-n['cond'])*(f['win']+n['win'])/2
    assert abs(win_eff + cond_eff - (f['share']-n['share'])) < 1e-12
    win_w += wF*win_eff; cond_w += wF*cond_eff
    print(f"RESID2-WINCOND {y} win_effect_yearly={win_eff:+.4f} cond_effect_yearly={cond_eff:+.4f} "
          f"win_contrib={wF*win_eff:+.4f} cond_contrib={wF*cond_eff:+.4f}")
comp2 = sum((F[y]['n']/F2['n']-N[y]['n']/N2['n'])*N[y]['share'] for y in resid2_years)
assert abs(win_w + cond_w + comp2 - D2) < 1e-12
print(f"RESID2-WINCOND POOLED diff={D2:+.4f} = win_within={win_w:+.4f} + cond_within={cond_w:+.4f} "
      f"+ composition={comp2:+.4f} CHECK_OK")

# 双剔残差再留一年(同时剔2024/2025与该年) + 等年权重/重加权
for y in resid2_years:
    keep = [yy for yy in resid2_years if yy != y]
    f = stats(full & np.isin(year_e, keep)); n = stats(nonfull & np.isin(year_e, keep))
    print(f"RESID2-LOYO drop_also={y} FULL n={f['n']} gt005={f['k']} share={f['share']:.4f} | "
          f"NONFULL n={n['n']} gt005={n['k']} share={n['share']:.4f} | share_diff={f['share']-n['share']:+.4f} "
          f"change_vs_resid2={f['share']-n['share']-D2:+.4f}")
yd = np.array([F[y]['share'] - N[y]['share'] for y in resid2_years])
print(f"RESID2-EQUALYEAR yearly_share_diffs={[f'{v:+.4f}' for v in yd]} mean={yd.mean():+.4f} "
      f"median={np.median(yd):+.4f} resid2_pooled={D2:+.4f} "
      f"full_share_equalyear={np.mean([F[y]['share'] for y in resid2_years]):.4f} "
      f"nonfull_share_equalyear={np.mean([N[y]['share'] for y in resid2_years]):.4f}")
full_at_nonw = sum((N[y]['n']/N2['n'])*F[y]['share'] for y in resid2_years)
non_at_fullw = sum((F[y]['n']/F2['n'])*N[y]['share'] for y in resid2_years)
print(f"RESID2-REWEIGHT full_share_at_nonfull_weights={full_at_nonw:.4f} diff={full_at_nonw-N2['share']:+.4f} | "
      f"nonfull_share_at_full_weights={non_at_fullw:.4f} diff={F2['share']-non_at_fullw:+.4f}")

# --- 事件构成: 双剔残差 vs 2025 vs 剔2024残差 ---
def event_comp(tag, mF, mN):
    for lab, m in (('FULL', mF), ('NONFULL', mN)):
        ne, mu = net_e[m], mult[m]
        print(f"EVENT {tag} {lab} n={len(ne)} mult_mean={mu.mean():.4f} mult_med={np.median(mu):.1f} "
              f"net_mean={ne.mean():+.4f} net_med={np.median(ne):+.4f} net_p10={np.percentile(ne,10):+.4f} "
              f"net_p90={np.percentile(ne,90):+.4f} gt005={int((ne>0.05).sum())} "
              f"gt010={int((ne>0.10).sum())}({(ne>0.10).mean():.4f}) gt020={int((ne>0.20).sum())}({(ne>0.20).mean():.4f}) "
              f"pos_le005={int(((ne>0)&(ne<=0.05)).sum())} nonpos={int((ne<=0).sum())} "
              f"gt005_net_med={np.median(ne[ne>0.05]):+.4f} gt005_net_mean={ne[ne>0.05].mean():+.4f}")
event_comp('RESID2-DROP2024_2025', full & m2, nonfull & m2)
event_comp('Y2025', full & (year_e == 2025), nonfull & (year_e == 2025))
event_comp('RESID-DROP2024', full & (year_e != 2024), nonfull & (year_e != 2024))
for tag, ym in (('RESID2', m2), ('Y2025', year_e == 2025)):
    for lo, hi in ((1,1),(2,5),(6,10),(11,20),(21,29)):
        m = nonfull & ym & (mult >= lo) & (mult <= hi); st = stats(m)
        print(f"MULTBIN {tag} NONFULL mult{lo}-{hi} n={st['n']} pos={st['pos']} gt005={st['k']} "
              f"win={st['win']:.4f} cond={st['cond']:.4f} share={st['share']:.4f}")

# --- 2025 within 来源 ---
f25, n25 = F[2025], N[2025]; d25 = f25['share'] - n25['share']
print(f"Y2025 FULL n={f25['n']} pos={f25['pos']} gt005={f25['k']} win={f25['win']:.4f} cond={f25['cond']:.4f} "
      f"share={f25['share']:.4f} w_full_resid={f25['n']/FR['n']:.4f} w_full_gt_resid={f25['k']/FR['k']:.4f} "
      f"w_full_pooled={f25['n']/FA['n']:.4f} | NONFULL n={n25['n']} pos={n25['pos']} gt005={n25['k']} "
      f"win={n25['win']:.4f} cond={n25['cond']:.4f} share={n25['share']:.4f} "
      f"w_nonfull_resid={n25['n']/NR['n']:.4f} w_nonfull_gt_resid={n25['k']/NR['k']:.4f} "
      f"w_nonfull_pooled={n25['n']/NA['n']:.4f} | share_diff={d25:+.4f} "
      f"win_diff={f25['win']-n25['win']:+.4f} cond_diff={f25['cond']-n25['cond']:+.4f}")
win_eff25 = (f25['win']-n25['win'])*(f25['cond']+n25['cond'])/2
cond_eff25 = (f25['cond']-n25['cond'])*(f25['win']+n25['win'])/2
assert abs(win_eff25 + cond_eff25 - d25) < 1e-12
wF25, wN25 = f25['n']/FR['n'], n25['n']/NR['n']  # 剔2024残差内权重
for name, within, comp in (('REFNON', wF25*d25, (wF25-wN25)*n25['share']),
                           ('REFFULL', wN25*d25, (wF25-wN25)*f25['share']),
                           ('BENNET', (wF25+wN25)/2*d25, (wF25-wN25)*(f25['share']+n25['share'])/2)):
    print(f"Y2025-IN-RESID-CONTRIB-{name} within={within:+.4f} composition={comp:+.4f} total={within+comp:+.4f} "
          f"within_over_resid_diff={within/DR:+.4f} total_over_resid_diff={(within+comp)/DR:+.4f}")
print(f"Y2025-WINCOND share_diff={d25:+.4f} = win_effect={win_eff25:+.4f} + cond_effect={cond_eff25:+.4f} "
      f"cond_frac_of_diff={cond_eff25/d25:.4f} win_frac_of_diff={win_eff25/d25:.4f} | "
      f"REFNON within_in_resid={wF25*d25:+.4f} = win_contrib={wF25*win_eff25:+.4f} + cond_contrib={wF25*cond_eff25:+.4f}")
# 剔2024残差差 -> 双剔残差差 精确桥
a, b = F2['n']/FR['n'], N2['n']/NR['n']
bridge_full = (1-a)*(f25['share']-F2['share']); bridge_non = (1-b)*(N2['share']-n25['share'])
assert abs(bridge_full + bridge_non - (DR-D2)) < 1e-12
print(f"BRIDGE resid_diff={DR:+.4f} resid2_diff={D2:+.4f} drop={DR-D2:+.4f} = "
      f"full2025_vs_resid2_term={bridge_full:+.4f} ((25/206)*({f25['share']:.4f}-{F2['share']:.4f})) + "
      f"nonfull2025_vs_resid2_term={bridge_non:+.4f} ((710/2601)*({N2['share']:.4f}-{n25['share']:.4f})) CHECK_OK "
      f"full_term_over_drop={bridge_full/(DR-D2):.4f} nonfull_term_over_drop={bridge_non/(DR-D2):.4f}")
# 2025 季度构成: 2025年内share差的季度贡献分解(2025内权重, 总贡献恒等)
FQ = {q: stats(full & (year_e == 2025) & (qtr_e == q)) for q in (1,2,3,4)}
NQ = {q: stats(nonfull & (year_e == 2025) & (qtr_e == q)) for q in (1,2,3,4)}
for q in (1,2,3,4):
    f, n = FQ[q], NQ[q]
    print(f"Y2025-Q{q} FULL n={f['n']} pos={f['pos']} gt005={f['k']} win={f['win']:.4f} cond={f['cond']:.4f} "
          f"share={f['share']:.4f} w_full_2025={f['n']/f25['n']:.4f} | NONFULL n={n['n']} pos={n['pos']} "
          f"gt005={n['k']} win={n['win']:.4f} cond={n['cond']:.4f} share={n['share']:.4f} "
          f"w_nonfull_2025={n['n']/n25['n']:.4f} | share_diff={f['share']-n['share']:+.4f}")
qtot = {}
for q in (1,2,3,4):
    f, n = FQ[q], NQ[q]; wF, wN = f['n']/f25['n'], n['n']/n25['n']
    termF = wF*f['share'] if f['n'] else 0.0; termN = wN*n['share'] if n['n'] else 0.0
    qtot[q] = termF - termN
    if f['n'] and n['n']:
        within = wF*(f['share']-n['share']); comp = (wF-wN)*n['share']
        print(f"Y2025Q-CONTRIB Q{q} within_REFNON={within:+.4f} composition_REFNON={comp:+.4f} "
              f"total={qtot[q]:+.4f} total_over_2025diff={qtot[q]/d25:+.4f}")
    else:
        print(f"Y2025Q-CONTRIB Q{q} EMPTY_CELL within/composition=unidentified "
              f"total={qtot[q]:+.4f} total_over_2025diff={qtot[q]/d25:+.4f}")
assert abs(sum(qtot.values()) - d25) < 1e-12
print(f"Y2025Q-CONTRIB POOLED diff2025={d25:+.4f} sum_quarter_totals={sum(qtot.values()):+.4f} CHECK_OK")
# 2025候选构成(描述性)
for q in (1,2,3,4):
    tdays = [t for t in range(s, e) if int(days[t][:4]) == 2025 and (int(days[t][5:7])-1)//3+1 == q]
    cc = [int(mask[t-1].sum()) for t in tdays]
    elig_cc = [len(cands[t]) if cands[t] is not None else 0 for t in tdays]
    print(f"Y2025-CAND Q{q} signal_days={len(tdays)} burst_days_maskgt20={sum(1 for c in cc if c > 20)} "
          f"mask_cand_mean={np.mean(cc):.4f} mask_cand_med={np.median(cc):.1f} "
          f"entry_cand_mean_nonburst={np.mean(elig_cc):.4f} entry_days={sum(1 for c in elig_cc if c > 0)}")
for mo in range(1, 13):
    f = stats(full & (year_e == 2025) & (month_e == mo)); n = stats(nonfull & (year_e == 2025) & (month_e == mo))
    print(f"Y2025-M{mo:02d} FULL n={f['n']} pos={f['pos']} gt005={f['k']} | NONFULL n={n['n']} pos={n['pos']} gt005={n['k']}")

# --- 敏感性 + 成本三档 ---
print(f"SENS resid2_one_full_gt_step={1/F2['n']:.4f} resid2_full_gt_needed_to_erase_abs={abs(D2)*F2['n']:.4f} events "
      f"resid_one_full_gt_step={1/FR['n']:.4f} y2025_one_full_gt_step={1/f25['n']:.4f}")
for c in (0.0025, 0.005, 0.01):
    nv = gross_e - c
    Fc = {y: stats(full & (year_e == y), nv) for y in years}
    Nc = {y: stats(nonfull & (year_e == y), nv) for y in years}
    FRc, NRc = stats(full & (year_e != 2024), nv), stats(nonfull & (year_e != 2024), nv)
    F2c, N2c = stats(full & m2, nv), stats(nonfull & m2, nv)
    FAc, NAc = stats(full, nv), stats(nonfull, nv)
    drc, d2c, dc = FRc['share']-NRc['share'], F2c['share']-N2c['share'], FAc['share']-NAc['share']
    contrib2 = {}
    for y in resid2_years:
        wF, wN = Fc[y]['n']/F2c['n'], Nc[y]['n']/N2c['n']
        contrib2[y] = wF*(Fc[y]['share']-Nc[y]['share']) + (wF-wN)*Nc[y]['share']
    assert abs(sum(contrib2.values()) - d2c) < 1e-12
    wF25c = Fc[2025]['n']/FRc['n']
    print(f"COST cost={c:.4f} pooled_diff={dc:+.4f} drop2024_diff={drc:+.4f} drop2024_2025_diff={d2c:+.4f} "
          f"resid2_share_full={F2c['share']:.4f} resid2_share_nonfull={N2c['share']:.4f} "
          f"y2025_share_diff={Fc[2025]['share']-Nc[2025]['share']:+.4f} "
          f"y2025_within_in_resid_REFNON={wF25c*(Fc[2025]['share']-Nc[2025]['share']):+.4f} "
          f"resid2_yearly_diffs=" + ",".join(f"{y}:{Fc[y]['share']-Nc[y]['share']:+.4f}" for y in resid2_years)
          + " resid2_contrib=" + ",".join(f"{y}:{contrib2[y]:+.4f}" for y in resid2_years))

print("TRIALS: 0 new parameter sets (descriptive drop-2024/2025 composition audit, fixed descriptive threshold only, no selection/filter/threshold scan); cumulative historical trials unverified")
print("formal_pass=0 (2025 pivot composition audit only, no filter, freeze unchanged, no pass report)")
