#!/usr/bin/env python3
"""5501 62双剔后2021单正年构成审计(续5496): 双剔(剔2024+2025)残差账面
2021正贡献+0.0662对2022/2023/2026合计-0.0746的逐年/事件构成,
只审计不立过滤, formal_pass=0.
口径沿5496/5491/5200: 62 T信号T+1收盘买, 8槽持10日, 候选>20爆发日不进槽,
30种子池化. 满复制=同一唯一(入场日,股票)事件被30/30种子池化持有(已平仓),
非满复制=其余唯一事件. 净@0.5%=毛-0.005. 年份/季度/月按入场日.
share=净>0.05事件数/子集事件数 = 胜率(净>0占比) x 转化条件率(正事件中净>0.05占比);
0.05为5471固定事后描述阈值, 复制倍数亦为事后实现值, 均非入场信号/入场读数.
本项新增: (1)双剔残差内2021 vs 其余三年(2022/2023/2026)合计的逐年贡献分解
三口径(within/composition, 逐年总贡献与参照无关恒等)与胜率/转化Shapley拆,
并区分"逐年贡献分量加总"与"其余三年池化"两本账; (2)2021事件构成:
满/非满计数、权重差来源(满复制率/候选池规模/复制倍数档/净收益分布/季度月度);
(3)敏感性: 抹平净差与抹平2021正贡献所需事件数、三档成本符号、再留一年对照
(沿5496复算). 不立过滤不扫阈值不改冻结不报过线.
数据来源(本地, 沿5496脚本): ~/workspace/5200_task/run.py 冻结面板与62定义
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
resid2_years = [2021, 2022, 2023, 2026]   # 双剔: 剔2024+2025
rest_years = [2022, 2023, 2026]
F = {y: stats(full & (year_e == y)) for y in years}
N = {y: stats(nonfull & (year_e == y)) for y in years}
FA, NA = stats(full), stats(nonfull); D = FA['share'] - NA['share']
FR, NR = stats(full & (year_e != 2024)), stats(nonfull & (year_e != 2024))
DR = FR['share'] - NR['share']
m2 = np.isin(year_e, resid2_years); mrest = np.isin(year_e, rest_years); m21 = year_e == 2021
F2, N2 = stats(full & m2), stats(nonfull & m2); D2 = F2['share'] - N2['share']
F21, N21 = F[2021], N[2021]
FREST, NREST = stats(full & mrest), stats(nonfull & mrest)
D21 = F21['share'] - N21['share']; DREST = FREST['share'] - NREST['share']

# --- 复现5496锚点 + 题目数字核对 ---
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
print(f"REPLICA5496 pooled_diff={D:+.6f} drop2024_diff={DR:+.6f} drop2024_2025_diff={D2:+.6f} "
      f"(5496:+0.0597/+0.0260/-0.0084)")
assert abs(D - 0.059715) < 5e-6 and abs(DR - 0.026022) < 5e-6 and abs(D2 - (-0.008403)) < 5e-6
assert (F2['n'], F2['pos'], F2['k'], N2['n'], N2['pos'], N2['k']) == (181, 78, 36, 1891, 998, 392)
for st in (FA, NA, FR, NR, F2, N2, F21, N21, FREST, NREST):
    assert abs(st['win']*st['cond'] - st['share']) < 1e-12

# --- 双剔逐年贡献三口径 + 2021 vs 其余三年合计 ---
def contrib(y, name, Fd=F, Nd=N, Ftot=F2, Ntot=N2):
    f, n = Fd[y], Nd[y]; wF, wN = f['n']/Ftot['n'], n['n']/Ntot['n']
    d = f['share'] - n['share']
    if name == 'REFNON':    within, comp = wF*d, (wF-wN)*n['share']
    elif name == 'REFFULL': within, comp = wN*d, (wF-wN)*f['share']
    else:                   within, comp = (wF+wN)/2*d, (wF-wN)*(f['share']+n['share'])/2
    return within, comp, within + comp

for y in resid2_years:
    f, n = F[y], N[y]
    print(f"RESID2-YEAR {y} FULL n={f['n']} pos={f['pos']} gt005={f['k']} win={f['win']:.4f} cond={f['cond']:.4f} "
          f"share={f['share']:.4f} w_full_resid2={f['n']/F2['n']:.4f} w_full_gt_resid2={f['k']/F2['k']:.4f} | "
          f"NONFULL n={n['n']} pos={n['pos']} gt005={n['k']} win={n['win']:.4f} cond={n['cond']:.4f} "
          f"share={n['share']:.4f} w_nonfull_resid2={n['n']/N2['n']:.4f} w_nonfull_gt_resid2={n['k']/N2['k']:.4f} | "
          f"share_diff={f['share']-n['share']:+.4f} w_diff={f['n']/F2['n']-n['n']/N2['n']:+.4f} "
          f"uniq={f['n']+n['n']} full_rate_uniq={f['n']/(f['n']+n['n']):.4f}")
# 5496逐年贡献锚点
known_contrib = {2021: 0.0662, 2022: -0.0493, 2023: -0.0169, 2026: -0.0083}
for name in ('REFNON', 'REFFULL', 'BENNET'):
    parts = {y: contrib(y, name) for y in resid2_years}
    for y in resid2_years:
        assert abs(parts[y][2] - known_contrib[y]) < 5e-5, (name, y)
    w21, c21, t21 = parts[2021]
    wr = sum(parts[y][0] for y in rest_years); cr = sum(parts[y][1] for y in rest_years)
    tr = sum(parts[y][2] for y in rest_years)
    assert abs(t21 + tr - D2) < 1e-12
    print(f"CONTRIB-{name} 2021 within={w21:+.4f} composition={c21:+.4f} total={t21:+.4f} "
          f"comp_frac_of_total={c21/t21:.4f} within_frac_of_total={w21/t21:.4f} | "
          f"REST2022_2023_2026 within_sum={wr:+.4f} composition_sum={cr:+.4f} total={tr:+.4f} | "
          f"net={t21+tr:+.4f} CHECK_OK")
    for y in rest_years:
        w, c, t = parts[y]
        print(f"CONTRIB-{name} {y} within={w:+.4f} composition={c:+.4f} total={t:+.4f}")
t21 = contrib(2021, 'REFNON')[2]; trest = sum(contrib(y, 'REFNON')[2] for y in rest_years)
print(f"TITLE-CHECK contrib2021={t21:+.4f} (题目:+0.0662) contrib_rest={trest:+.4f} (题目:-0.0746) "
      f"net={D2:+.4f} ratio_abs_rest_over_2021={abs(trest)/t21:.4f} "
      f"2021_over_absnet={t21/abs(D2):.4f} rest_over_absnet={trest/abs(D2):+.4f}")
assert abs(t21 - 0.0662) < 5e-5 and abs(trest - (-0.0746)) < 5e-5

# 胜率/转化Shapley拆(REFNON满权重): 2021 vs 其余三年逐年加总
win_c = {}; cond_c = {}
for y in resid2_years:
    f, n = F[y], N[y]; wF = f['n']/F2['n']
    win_eff = (f['win']-n['win'])*(f['cond']+n['cond'])/2
    cond_eff = (f['cond']-n['cond'])*(f['win']+n['win'])/2
    assert abs(win_eff + cond_eff - (f['share']-n['share'])) < 1e-12
    win_c[y], cond_c[y] = wF*win_eff, wF*cond_eff
    print(f"WINCOND {y} win_diff={f['win']-n['win']:+.4f} cond_diff={f['cond']-n['cond']:+.4f} "
          f"win_effect_yearly={win_eff:+.4f} cond_effect_yearly={cond_eff:+.4f} "
          f"win_contrib={win_c[y]:+.4f} cond_contrib={cond_c[y]:+.4f}")
comp2 = sum((F[y]['n']/F2['n']-N[y]['n']/N2['n'])*N[y]['share'] for y in resid2_years)
assert abs(sum(win_c.values()) + sum(cond_c.values()) + comp2 - D2) < 1e-12
print(f"WINCOND-SUM 2021 win={win_c[2021]:+.4f} cond={cond_c[2021]:+.4f} within={win_c[2021]+cond_c[2021]:+.4f} | "
      f"REST win_sum={sum(win_c[y] for y in rest_years):+.4f} cond_sum={sum(cond_c[y] for y in rest_years):+.4f} "
      f"within_sum={sum(win_c[y]+cond_c[y] for y in rest_years):+.4f} | "
      f"POOLED diff={D2:+.4f} = win_within={sum(win_c.values()):+.4f} + cond_within={sum(cond_c.values()):+.4f} "
      f"+ composition_REFNON={comp2:+.4f} CHECK_OK")

# 其余三年池化(另一本账: 与逐年贡献加总不同, =再剔2021的LOYO差)
print(f"POOLED-REST FULL n={FREST['n']} pos={FREST['pos']} gt005={FREST['k']} win={FREST['win']:.4f} "
      f"cond={FREST['cond']:.4f} share={FREST['share']:.4f} | NONFULL n={NREST['n']} pos={NREST['pos']} "
      f"gt005={NREST['k']} win={NREST['win']:.4f} cond={NREST['cond']:.4f} share={NREST['share']:.4f} | "
      f"share_diff={DREST:+.4f}")
print(f"POOLED-2021 FULL n={F21['n']} pos={F21['pos']} gt005={F21['k']} win={F21['win']:.4f} cond={F21['cond']:.4f} "
      f"share={F21['share']:.4f} | NONFULL n={N21['n']} pos={N21['pos']} gt005={N21['k']} win={N21['win']:.4f} "
      f"cond={N21['cond']:.4f} share={N21['share']:.4f} | share_diff={D21:+.4f}")
# 2021 vs 其余三年: share差的胜率/转化拆(各自池化口径, 描述性)
for tag, f, n in (('2021', F21, N21), ('REST', FREST, NREST)):
    we = (f['win']-n['win'])*(f['cond']+n['cond'])/2
    ce = (f['cond']-n['cond'])*(f['win']+n['win'])/2
    assert abs(we + ce - (f['share']-n['share'])) < 1e-12
    print(f"POOLED-WINCOND {tag} share_diff={f['share']-n['share']:+.4f} = win_effect={we:+.4f} + cond_effect={ce:+.4f}")

# --- 2021权重差来源 ---
uniq2 = F2['n'] + N2['n']; uniq21 = F21['n'] + N21['n']; uniqrest = FREST['n'] + NREST['n']
print(f"WEIGHT-SOURCE resid2_uniq={uniq2} 2021_uniq={uniq21} share_of_resid2_uniq={uniq21/uniq2:.4f} "
      f"rest_uniq={uniqrest} | full2021_w={F21['n']/F2['n']:.4f} nonfull2021_w={N21['n']/N2['n']:.4f} "
      f"w_diff={F21['n']/F2['n']-N21['n']/N2['n']:+.4f} w_ratio={(F21['n']/F2['n'])/(N21['n']/N2['n']):.4f} | "
      f"full_rate_uniq2021={F21['n']/uniq21:.4f} full_rate_uniq_rest={FREST['n']/uniqrest:.4f} "
      f"full_rate_uniq_resid2={F2['n']/uniq2:.4f}")
for y in resid2_years:
    print(f"WEIGHT-YEAR {y} full_n={F[y]['n']} nonfull_n={N[y]['n']} uniq={F[y]['n']+N[y]['n']} "
          f"full_w={F[y]['n']/F2['n']:.4f} nonfull_w={N[y]['n']/N2['n']:.4f} "
          f"full_rate={F[y]['n']/(F[y]['n']+N[y]['n']):.4f}")
# 反事实: 2021构成项对权重差的机械依赖(描述性, 非过滤)
wF21, wN21 = F21['n']/F2['n'], N21['n']/N2['n']
print(f"WEIGHT-COUNTERFACTUAL 2021_total={t21:+.4f} within_REFNON={wF21*D21:+.4f} "
      f"composition_REFNON={(wF21-wN21)*N21['share']:+.4f} | if_wN_eq_wF composition=0 total={wF21*D21:+.4f} | "
      f"if_wF_eq_uniq_share({uniq21/uniq2:.4f}) total={(uniq21/uniq2)*D21+((uniq21/uniq2)-wN21)*N21['share']:+.4f} | "
      f"if_full2021_share_eq_nonfull2021 total={((wF21-wN21)*N21['share']):+.4f} (纯构成)")

# 候选池构成(描述性): 为何2021满复制率高/非满事件少
for y in years:
    tdays = [t for t in range(s, e) if int(days[t][:4]) == y]
    cc = [int(mask[t-1].sum()) for t in tdays]
    elig_cc = [len(cands[t]) if cands[t] is not None else 0 for t in tdays]
    nb = [c for c in elig_cc if c > 0]
    fu, nu = F[y]['n'], N[y]['n']
    print(f"CAND {y} signal_days={len(tdays)} burst_days_maskgt20={sum(1 for c in cc if c > 20)} "
          f"mask_cand_mean={np.mean(cc):.4f} mask_cand_med={np.median(cc):.1f} "
          f"entry_cand_mean_nonburst={np.mean(elig_cc):.4f} entry_days={len(nb)} "
          f"entry_cand_le8_days={sum(1 for c in nb if c <= 8)} entry_cand_le8_frac={np.mean([c <= 8 for c in nb]):.4f} "
          f"uniq_events={fu+nu} full={fu} nonfull={nu} full_rate={fu/(fu+nu):.4f} "
          f"nonfull_mult_mean={mult[nonfull & (year_e==y)].mean():.4f} "
          f"nonfull_mult_med={np.median(mult[nonfull & (year_e==y)]):.1f}")

# --- 事件构成: 2021 vs 其余三年 vs 双剔 ---
def event_comp(tag, mF, mN):
    for lab, m in (('FULL', mF), ('NONFULL', mN)):
        ne, mu = net_e[m], mult[m]
        print(f"EVENT {tag} {lab} n={len(ne)} mult_mean={mu.mean():.4f} mult_med={np.median(mu):.1f} "
              f"net_mean={ne.mean():+.4f} net_med={np.median(ne):+.4f} net_p10={np.percentile(ne,10):+.4f} "
              f"net_p90={np.percentile(ne,90):+.4f} gt005={int((ne>0.05).sum())} "
              f"gt010={int((ne>0.10).sum())}({(ne>0.10).mean():.4f}) gt020={int((ne>0.20).sum())}({(ne>0.20).mean():.4f}) "
              f"pos_le005={int(((ne>0)&(ne<=0.05)).sum())} nonpos={int((ne<=0).sum())} "
              f"gt005_net_med={np.median(ne[ne>0.05]):+.4f} gt005_net_mean={ne[ne>0.05].mean():+.4f}")
event_comp('Y2021', full & m21, nonfull & m21)
event_comp('REST2022_2023_2026', full & mrest, nonfull & mrest)
event_comp('RESID2', full & m2, nonfull & m2)
for tag, ym in (('Y2021', m21), ('REST', mrest)):
    for lo, hi in ((1,1),(2,5),(6,10),(11,20),(21,29)):
        m = nonfull & ym & (mult >= lo) & (mult <= hi); st = stats(m)
        if st['n']:
            print(f"MULTBIN {tag} NONFULL mult{lo}-{hi} n={st['n']} pos={st['pos']} gt005={st['k']} "
                  f"win={st['win']:.4f} cond={st['cond']:.4f} share={st['share']:.4f}")
        else:
            print(f"MULTBIN {tag} NONFULL mult{lo}-{hi} n=0")
# 2021季度/月度构成
for q in (1,2,3,4):
    f = stats(full & m21 & (qtr_e == q)); n = stats(nonfull & m21 & (qtr_e == q))
    print(f"Y2021-Q{q} FULL n={f['n']} pos={f['pos']} gt005={f['k']} share={f['share']:.4f} "
          f"w_full_2021={f['n']/F21['n']:.4f} | NONFULL n={n['n']} pos={n['pos']} gt005={n['k']} "
          f"share={n['share']:.4f} w_nonfull_2021={n['n']/N21['n']:.4f} | share_diff={f['share']-n['share']:+.4f} "
          f"full_rate_uniq={f['n']/(f['n']+n['n']):.4f}")
for mo in range(1, 13):
    f = stats(full & m21 & (month_e == mo)); n = stats(nonfull & m21 & (month_e == mo))
    print(f"Y2021-M{mo:02d} FULL n={f['n']} pos={f['pos']} gt005={f['k']} | NONFULL n={n['n']} pos={n['pos']} gt005={n['k']}")

# 入场日候选数分布(事件层面, 描述性): 满复制事件是否落在小候选池日
cand_n_e = np.array([len(cands[x['t']]) if cands[x['t']] is not None else 0 for x in EV], float)
entday_e = np.array([x['t'] for x in EV])
for tag, ym in (('Y2021', m21), ('REST', mrest), ('RESID2', m2)):
    for lab, gm in (('FULL', full), ('NONFULL', nonfull)):
        m = ym & gm; cn = cand_n_e[m]
        print(f"ENTRYCAND {tag} {lab} n={int(m.sum())} distinct_entry_days={len(set(entday_e[m].tolist()))} "
              f"cand_mean={cn.mean():.4f} cand_med={np.median(cn):.1f} cand_le8_frac={(cn<=8).mean():.4f} "
              f"cand_le4_frac={(cn<=4).mean():.4f}")

# --- 敏感性 + 再留一年 + 成本三档 ---
print(f"SENS resid2_one_full_gt_step={1/F2['n']:.4f} full_gt_needed_to_erase_absnet={abs(D2)*F2['n']:.4f} events "
      f"full_gt2021_needed_to_erase_2021contrib={t21*F2['n']:.4f} events (2021 full gt005={F21['k']}) "
      f"nonfull_gt_step={1/N2['n']:.6f} nonfull_gt_needed_to_erase_absnet={abs(D2)*N2['n']:.4f} events "
      f"one_full2021_gt_frac_of_2021contrib={(1/F2['n'])/t21:.4f}")
for y in resid2_years:
    keep = [yy for yy in resid2_years if yy != y]
    f = stats(full & np.isin(year_e, keep)); n = stats(nonfull & np.isin(year_e, keep))
    print(f"RESID2-LOYO drop_also={y} FULL n={f['n']} gt005={f['k']} share={f['share']:.4f} | "
          f"NONFULL n={n['n']} gt005={n['k']} share={n['share']:.4f} | share_diff={f['share']-n['share']:+.4f} "
          f"change_vs_resid2={f['share']-n['share']-D2:+.4f}")
yd = np.array([F[y]['share'] - N[y]['share'] for y in resid2_years])
print(f"RESID2-EQUALYEAR yearly_share_diffs={[f'{v:+.4f}' for v in yd]} mean={yd.mean():+.4f} "
      f"median={np.median(yd):+.4f} resid2_pooled={D2:+.4f}")
for c in (0.0025, 0.005, 0.01):
    nv = gross_e - c
    Fc = {y: stats(full & (year_e == y), nv) for y in years}
    Nc = {y: stats(nonfull & (year_e == y), nv) for y in years}
    F2c, N2c = stats(full & m2, nv), stats(nonfull & m2, nv)
    d2c = F2c['share'] - N2c['share']
    contrib_c = {}
    for y in resid2_years:
        wF, wN = Fc[y]['n']/F2c['n'], Nc[y]['n']/N2c['n']
        contrib_c[y] = wF*(Fc[y]['share']-Nc[y]['share']) + (wF-wN)*Nc[y]['share']
    assert abs(sum(contrib_c.values()) - d2c) < 1e-12
    print(f"COST cost={c:.4f} resid2_diff={d2c:+.4f} resid2_share_full={F2c['share']:.4f} "
          f"resid2_share_nonfull={N2c['share']:.4f} contrib2021={contrib_c[2021]:+.4f} "
          f"contrib_rest={sum(contrib_c[y] for y in rest_years):+.4f} "
          f"yearly_contrib=" + ",".join(f"{y}:{contrib_c[y]:+.4f}" for y in resid2_years)
          + " yearly_share_diffs=" + ",".join(f"{y}:{Fc[y]['share']-Nc[y]['share']:+.4f}" for y in resid2_years))

print("TRIALS: 0 new parameter sets (descriptive 2021-vs-rest composition audit, fixed descriptive threshold only, no selection/filter/threshold scan); cumulative historical trials unverified")
print("formal_pass=0 (2021 single-positive-year composition audit only, no filter, freeze unchanged, no pass report)")
