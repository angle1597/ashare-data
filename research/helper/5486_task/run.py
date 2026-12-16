#!/usr/bin/env python3
"""5486 62满复制share优势两年构成审计(续5481): share优势+0.0597由2021+2024撑起
与2022/2026为负的逐年构成, 只审计不立过滤, formal_pass=0.
口径沿5481/5476/5471/5200: 62 T信号T+1收盘买, 8槽持10日, 候选>20爆发日不进槽,
30种子池化. 满复制=同一唯一(入场日,股票)事件被30/30种子池化持有(已平仓),
非满复制=其余唯一事件. 净@0.5%=毛-0.005. 年份按入场日.
share=净>0.05事件数/子集事件数 = 胜率(净>0占比) x 转化条件率(正事件中净>0.05占比);
0.05为5471固定事后描述阈值, 复制倍数亦为事后实现值, 均非入场信号.
本项新增: 池化share差+0.0597的逐年贡献分解三口径(非满参照/满参照/对称Bennet,
恒等式逐一断言加总), 贡献权重与正负毛额, 2021+2024合并 vs 其余四年, 留一年/
留2021+2024的池化share差, 等年权重对照, within部分再拆胜率/转化(Shapley),
事件/gt计数集中度, 成本三档share差与贡献符号. 不立过滤不扫阈值不改冻结.
数据来源(本地, 沿5481脚本): ~/workspace/5200_task/run.py 冻结面板与62定义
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
                   year=int(days[t][:4])))
mult = np.array([x['mult'] for x in EV], float)
net_e = np.array([x['net'] for x in EV]); gross_e = np.array([x['gross'] for x in EV])
year_e = np.array([x['year'] for x in EV])
full = mult == 30; nonfull = ~full
gt = net_e > 0.05; posm = net_e > 0

def stats(m, netv=None):
    ne = (net_e if netv is None else netv)[m]
    n, p, k = len(ne), int((ne > 0).sum()), int((ne > 0.05).sum())
    return dict(n=n, pos=p, k=k, win=p/n, cond=k/p, share=k/n)

years = list(range(2021, 2027))
F = {y: stats(full & (year_e == y)) for y in years}
N = {y: stats(nonfull & (year_e == y)) for y in years}
FA, NA = stats(full), stats(nonfull)
D = FA['share'] - NA['share']

# --- 复现5481锚点 ---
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
assert (FA['n'], FA['pos'], FA['k'], NA['n'], NA['pos'], NA['k']) == (270, 128, 73, 2853, 1500, 601)
print(f"REPLICA5481 yearly full/nonfull (n,pos,gt) anchors OK share_full={FA['share']:.6f} "
      f"share_nonfull={NA['share']:.6f} share_diff={D:+.6f} (5481:+0.0597)")
assert abs(D - 0.0597) < 5e-5
# share=胜率x转化恒等式逐年+池化
for y in years:
    assert abs(F[y]['win']*F[y]['cond'] - F[y]['share']) < 1e-12
    assert abs(N[y]['win']*N[y]['cond'] - N[y]['share']) < 1e-12

# --- 逐年share与权重 ---
for y in years:
    f, n = F[y], N[y]
    print(f"YEAR {y} FULL n={f['n']} pos={f['pos']} gt005={f['k']} win={f['win']:.4f} "
          f"cond={f['cond']:.4f} share={f['share']:.4f} w_full_n={f['n']/FA['n']:.4f} "
          f"w_full_gt={f['k']/FA['k']:.4f} | NONFULL n={n['n']} pos={n['pos']} gt005={n['k']} "
          f"win={n['win']:.4f} cond={n['cond']:.4f} share={n['share']:.4f} "
          f"w_nonfull_n={n['n']/NA['n']:.4f} w_nonfull_gt={n['k']/NA['k']:.4f} | "
          f"share_diff={f['share']-n['share']:+.4f} win_diff={f['win']-n['win']:+.4f} "
          f"cond_diff={f['cond']-n['cond']:+.4f} w_diff={f['n']/FA['n']-n['n']/NA['n']:+.4f} "
          f"full_frac_of_year_events={f['n']/(f['n']+n['n']):.4f} "
          f"one_full_event_share_step={1/f['n']:.4f}")
print(f"POOLED FULL n={FA['n']} pos={FA['pos']} gt005={FA['k']} win={FA['win']:.4f} "
      f"cond={FA['cond']:.4f} share={FA['share']:.4f} | NONFULL n={NA['n']} pos={NA['pos']} "
      f"gt005={NA['k']} win={NA['win']:.4f} cond={NA['cond']:.4f} share={NA['share']:.4f} | "
      f"share_diff={D:+.4f} win_diff={FA['win']-NA['win']:+.4f} cond_diff={FA['cond']-NA['cond']:+.4f}")

# --- 逐年贡献分解三口径 ---
# 非满参照(5481): total_y = wF*(sF-sN) + (wF-wN)*sN
# 满参照:        total_y = wN*(sF-sN) + (wF-wN)*sF
# 对称Bennet:    total_y = (wF+wN)/2*(sF-sN) + (wF-wN)*(sF+sN)/2
tot = {}
for name in ('REFNON', 'REFFULL', 'BENNET'):
    tot[name] = {}
    wsum = csum = 0.0
    for y in years:
        f, n = F[y], N[y]
        wF, wN = f['n']/FA['n'], n['n']/NA['n']
        d = f['share'] - n['share']
        if name == 'REFNON':   within, comp = wF*d, (wF-wN)*n['share']
        elif name == 'REFFULL': within, comp = wN*d, (wF-wN)*f['share']
        else:                   within, comp = (wF+wN)/2*d, (wF-wN)*(f['share']+n['share'])/2
        tot[name][y] = within + comp; wsum += within; csum += comp
        print(f"CONTRIB-{name} {y} within={within:+.4f} composition={comp:+.4f} "
              f"total={within+comp:+.4f} total_over_pooled_diff={(within+comp)/D:+.4f}")
    assert abs(wsum + csum - D) < 1e-12, name
    print(f"CONTRIB-{name} POOLED share_diff={D:+.4f} within_sum={wsum:+.4f} "
          f"composition_sum={csum:+.4f} sum_year_totals={sum(tot[name].values()):+.4f} CHECK_OK")

# --- 贡献毛额/合并组(以非满参照为主口径, 三口径并报合并) ---
for name in ('REFNON', 'REFFULL', 'BENNET'):
    t = tot[name]
    pos_sum = sum(v for v in t.values() if v > 0); neg_sum = sum(v for v in t.values() if v < 0)
    assert abs(pos_sum + neg_sum - D) < 1e-12
    print(f"GROSS {name} positive_years={[y for y in years if t[y]>0]} pos_sum={pos_sum:+.4f} "
          f"negative_years={[y for y in years if t[y]<0]} neg_sum={neg_sum:+.4f} net={D:+.4f} "
          f"pos_sum_over_net={pos_sum/D:.4f} neg_sum_over_net={neg_sum/D:+.4f} "
          f"y2021plus2024={t[2021]+t[2024]:+.4f} over_net={(t[2021]+t[2024])/D:.4f} "
          f"other4={sum(t[y] for y in years if y not in (2021,2024)):+.4f} "
          f"y2022plus2026={t[2022]+t[2026]:+.4f} "
          f"top2_share_of_pos_sum={(t[2021]+t[2024])/pos_sum:.4f}")
# 逐年share差本身符号(非贡献): 2022/2026为负, 其余为正
print(f"SIGNS share_diff_positive_years={[y for y in years if F[y]['share']>N[y]['share']]} "
      f"share_diff_negative_years={[y for y in years if F[y]['share']<N[y]['share']]} "
      f"contrib_REFNON_positive_years={[y for y in years if tot['REFNON'][y]>0]} "
      f"contrib_REFNON_negative_years={[y for y in years if tot['REFNON'][y]<0]}")
# 2025年share差最大但贡献为负的原因量: 权重
print(f"NOTE2025 share_diff={F[2025]['share']-N[2025]['share']:+.4f} (max yearly) "
      f"w_full_n={F[2025]['n']/FA['n']:.4f} w_nonfull_n={N[2025]['n']/NA['n']:.4f} "
      f"contrib_REFNON={tot['REFNON'][2025]:+.4f} contrib_BENNET={tot['BENNET'][2025]:+.4f}")

# --- 累计贡献(时间序, 非满参照) ---
cum = 0.0
for y in years:
    cum += tot['REFNON'][y]
    print(f"CUMUL {y} contrib={tot['REFNON'][y]:+.4f} cumulative={cum:+.4f}")
assert abs(cum - D) < 1e-12

# --- 留一年 / 留2021+2024 池化share差 ---
def pooled_diff(keep_years):
    mF = full & np.isin(year_e, keep_years); mN = nonfull & np.isin(year_e, keep_years)
    f, n = stats(mF), stats(mN)
    return f, n, f['share'] - n['share']
for y in years:
    f, n, d = pooled_diff([yy for yy in years if yy != y])
    print(f"LOYO drop={y} FULL n={f['n']} gt005={f['k']} share={f['share']:.4f} | "
          f"NONFULL n={n['n']} gt005={n['k']} share={n['share']:.4f} | share_diff={d:+.4f} "
          f"change_vs_pooled={d-D:+.4f}")
for tag, keep in [("ONLY-2021+2024", [2021,2024]), ("DROP-2021+2024", [2022,2023,2025,2026]),
                  ("DROP-2022+2026", [2021,2023,2024,2025]), ("ONLY-2022+2026", [2022,2026])]:
    f, n, d = pooled_diff(keep)
    print(f"GROUP {tag} FULL n={f['n']} pos={f['pos']} gt005={f['k']} win={f['win']:.4f} "
          f"cond={f['cond']:.4f} share={f['share']:.4f} | NONFULL n={n['n']} pos={n['pos']} "
          f"gt005={n['k']} win={n['win']:.4f} cond={n['cond']:.4f} share={n['share']:.4f} | "
          f"share_diff={d:+.4f}")

# --- 等年权重对照 + 重加权反事实 ---
yd = np.array([F[y]['share'] - N[y]['share'] for y in years])
print(f"EQUALYEAR yearly_share_diffs={[f'{v:+.4f}' for v in yd]} mean={yd.mean():+.4f} "
      f"median={np.median(yd):+.4f} pooled={D:+.4f} "
      f"full_share_equalyear={np.mean([F[y]['share'] for y in years]):.4f} "
      f"nonfull_share_equalyear={np.mean([N[y]['share'] for y in years]):.4f}")
full_at_nonw = sum((N[y]['n']/NA['n'])*F[y]['share'] for y in years)
non_at_fullw = sum((F[y]['n']/FA['n'])*N[y]['share'] for y in years)
print(f"REWEIGHT full_share_at_nonfull_year_weights={full_at_nonw:.4f} "
      f"diff_vs_nonfull_pooled={full_at_nonw-NA['share']:+.4f} | "
      f"nonfull_share_at_full_year_weights={non_at_fullw:.4f} "
      f"diff_full_pooled_vs_it={FA['share']-non_at_fullw:+.4f}")

# --- within(非满参照)再拆胜率/转化: wF*(win_eff_y+cond_eff_y), Shapley ---
win_w = cond_w = 0.0
for y in years:
    f, n = F[y], N[y]; wF = f['n']/FA['n']
    win_eff = (f['win']-n['win'])*(f['cond']+n['cond'])/2
    cond_eff = (f['cond']-n['cond'])*(f['win']+n['win'])/2
    assert abs(win_eff + cond_eff - (f['share']-n['share'])) < 1e-12
    win_w += wF*win_eff; cond_w += wF*cond_eff
    print(f"WINCOND {y} win_effect_yearly={win_eff:+.4f} cond_effect_yearly={cond_eff:+.4f} "
          f"w_full_n={wF:.4f} win_contrib={wF*win_eff:+.4f} cond_contrib={wF*cond_eff:+.4f}")
comp_refnon = sum((F[y]['n']/FA['n']-N[y]['n']/NA['n'])*N[y]['share'] for y in years)
assert abs(win_w + cond_w + comp_refnon - D) < 1e-12
print(f"WINCOND POOLED share_diff={D:+.4f} = win_within={win_w:+.4f} + cond_within={cond_w:+.4f} "
      f"+ composition={comp_refnon:+.4f} CHECK_OK")

# --- 计数集中度 ---
for tag, ys in [("2021+2024", [2021,2024]), ("2022+2026", [2022,2026])]:
    fn = sum(F[y]['n'] for y in ys); fk = sum(F[y]['k'] for y in ys)
    nn = sum(N[y]['n'] for y in ys); nk = sum(N[y]['k'] for y in ys)
    print(f"CONC {tag} full_n={fn}/{FA['n']}={fn/FA['n']:.4f} full_gt={fk}/{FA['k']}={fk/FA['k']:.4f} "
          f"nonfull_n={nn}/{NA['n']}={nn/NA['n']:.4f} nonfull_gt={nk}/{NA['k']}={nk/NA['k']:.4f}")
print(f"SENS one_full_gt_event_pooled_share_step={1/FA['n']:.4f} "
      f"full_gt_needed_to_erase_diff={D*FA['n']:.4f} events")

# --- 成本三档 share差与2021+2024贡献(非满参照) ---
for c in (0.0025, 0.005, 0.01):
    nv = gross_e - c
    Fc = {y: stats(full & (year_e == y), nv) for y in years}
    Nc = {y: stats(nonfull & (year_e == y), nv) for y in years}
    FAc, NAc = stats(full, nv), stats(nonfull, nv)
    dc = FAc['share'] - NAc['share']
    contrib = {}
    for y in years:
        wF, wN = Fc[y]['n']/FAc['n'], Nc[y]['n']/NAc['n']
        contrib[y] = wF*(Fc[y]['share']-Nc[y]['share']) + (wF-wN)*Nc[y]['share']
    assert abs(sum(contrib.values()) - dc) < 1e-12
    print(f"COST cost={c:.4f} share_full={FAc['share']:.4f} share_nonfull={NAc['share']:.4f} "
          f"share_diff={dc:+.4f} yearly_share_diffs="
          + ",".join(f"{y}:{Fc[y]['share']-Nc[y]['share']:+.4f}" for y in years)
          + f" contrib2021={contrib[2021]:+.4f} contrib2024={contrib[2024]:+.4f} "
            f"contrib2021plus2024={contrib[2021]+contrib[2024]:+.4f} "
            f"contrib2022={contrib[2022]:+.4f} contrib2026={contrib[2026]:+.4f} "
            f"other4={sum(contrib[y] for y in years if y not in (2021,2024)):+.4f}")

print("TRIALS: 0 new parameter sets (descriptive share yearly-composition audit, fixed descriptive threshold only, no selection/filter/threshold scan); cumulative historical trials unverified")
print("formal_pass=0 (share yearly-composition audit only, no filter, freeze unchanged, no pass report)")
