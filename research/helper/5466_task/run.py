#!/usr/bin/env python3
"""5466 62中大正事件缺失逐年构成审计(续5461): 弱年>0.05事件20 vs正年53的逐年/幅度构成.
只审计不立过滤不扫阈值不改冻结, formal_pass=0. 口径复用5461/5456/5451/5200: 62 T信号T+1收盘买,
8槽持10日, 候选>20爆发日不进槽, 30种子池化. 满复制=同一唯一(入场日,股票)事件被30/30种子
池化持有(已平仓). 净@0.5%=毛-0.005. 年份按入场日. 弱年=2022/2023/2026(事后按满复制净均值
符号分组,仅描述), 正年=2021/2024/2025. 中大正事件=满复制事件净>0.05(5461固定描述阈值,非入场
信号). 本项新增: >0.05事件逐年计数/占比(占满复制、占正事件)/幅度分箱/均值中位/贡献分解
(贡献=占比x>0.05均值; 占比=胜率x正事件中>0.05条件率, Oaxaca式单项替换纯描述), 非满复制对照,
池大小构成, 成本三档下计数. 依赖 ~/workspace/5200_task/run.py + turn_aligned_v2.npz (同5461)."""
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
    EV.append(dict(t=t, i=i, mult=len(ns), forced_n=int(is_forced[ns].sum()),
                   forced_share=float(is_forced[ns].mean()), net=float(net[ns[0]]),
                   gross=float(gross[ns[0]]), pool=int(pool_of[ns[0]]),
                   year=int(days[t][:4]), month=int(days[t][5:7]),
                   cl_mean=float(cl_of[ns].mean()), free_mean=float(free_of[ns].mean())))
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

forced_n_e = np.array([x['forced_n'] for x in EV], float)
cl_e = np.array([x['cl_mean'] for x in EV]); free_e = np.array([x['free_mean'] for x in EV])
t_e = np.array([x['t'] for x in EV]); i_e = np.array([x['i'] for x in EV])

def gtstats(tag, m):
    ne = net_e[m]; sub = net_e[m&gt]; pos = ne[ne>0]; small = ne[(ne>0)&(ne<=0.05)]
    n = int(m.sum()); k = len(sub)
    print(f"{tag} full30={n} pos={len(pos)} win={len(pos)/n:.4f} small_pos_0_005={len(small)} "
          f"small_pos_mean={(small.mean() if len(small) else float('nan')):+.6f} "
          f"gt005={k} gt005_share_full={k/n:.4f} gt005_share_pos={(k/len(pos) if len(pos) else float('nan')):.4f} "
          f"gt005_sum={sub.sum():+.4f} gt005_contrib={sub.sum()/n:+.6f} "
          f"gt005_mean={(sub.mean() if k else float('nan')):+.6f} gt005_med={(np.median(sub) if k else float('nan')):+.6f} "
          f"gt005_p25={(np.percentile(sub,25) if k else float('nan')):+.6f} "
          f"gt005_p75={(np.percentile(sub,75) if k else float('nan')):+.6f} "
          f"gt005_p90={(np.percentile(sub,90) if k else float('nan')):+.6f} "
          f"gt005_max={(sub.max() if k else float('nan')):+.6f} "
          f"gt005_share_pos_sum={(sub.sum()/pos.sum() if len(pos) else float('nan')):.4f} "
          f"pool_mean_gt005={(pool_e[m&gt].mean() if k else float('nan')):.4f} "
          f"pool_mean_full={pool_e[m].mean():.4f} "
          f"forced_share_gt005={(forced_n_e[m&gt].sum()/(30*k) if k else float('nan')):.4f} "
          f"cl_mean_gt005={(cl_e[m&gt].mean() if k else float('nan')):.4f} "
          f"free_mean_gt005={(free_e[m&gt].mean() if k else float('nan')):.4f} "
          f"distinct_days_gt005={len(set(t_e[m&gt].tolist()))} distinct_syms_gt005={len(set(i_e[m&gt].tolist()))}")
    # 幅度分箱 (固定描述分箱)
    for lo,hi_ in [(0.05,0.10),(0.10,0.15),(0.15,0.20),(0.20,np.inf)]:
        b = m & (net_e>lo) & (net_e<=hi_)
        bb = net_e[b]
        print(f"{tag}-MAGBIN ({lo:.2f},{hi_:.2f}] events={int(b.sum())} "
              f"share_gt005={(b.sum()/k if k else float('nan')):.4f} share_full={b.sum()/n:.4f} "
              f"net_sum={bb.sum():+.4f} contrib={bb.sum()/n:+.6f} "
              f"bin_mean={(bb.mean() if len(bb) else float('nan')):+.6f}")
    for kk in (1,3,5):
        if k>=kk:
            top = np.sort(sub)[::-1][:kk].sum()
            print(f"{tag}-GT005TOP{kk} sum={top:+.4f} share_gt005_sum={top/sub.sum():.4f} "
                  f"contrib={top/n:+.6f}")
    return dict(n=n,k=k,share=k/n,mean=float(sub.mean()) if k else float('nan'),
                win=len(pos)/n,cond=k/len(pos) if len(pos) else float('nan'),
                contrib=float(sub.sum()/n))

stats = {}
for y in range(2021,2027):
    stats[y] = gtstats(f"YEAR{y}", full&(year_e==y))
stats['WEAK'] = gtstats("WEAK2022-23-26", mw)
stats['POS'] = gtstats("POS2021-24-25", mp)
stats['WEAKEX'] = gtstats("WEAK-EX2026", full&np.isin(year_e,[2022,2023]))
stats['Y2026'] = gtstats("Y2026", full&(year_e==2026))

# 逐年对组内>0.05计数/净和的构成 + 以正年组占比/均值为事后基准的缺口(纯算术描述)
for tag, years, gm in [("WEAK",weak_years,mw),("POS",pos_years,mp)]:
    gk = int((gm&gt).sum()); gsum = net_e[gm&gt].sum()
    for y in years:
        m = full&(year_e==y); k = int((m&gt).sum())
        print(f"{tag}-YEARCOMP {y} gt005={k} share_group_gt005={k/gk:.4f} "
              f"gt005_sum={net_e[m&gt].sum():+.4f} share_group_gt005_sum={net_e[m&gt].sum()/gsum:.4f} "
              f"full30={int(m.sum())} share_group_full30={m.sum()/gm.sum():.4f}")
for y in weak_years:
    st = stats[y]
    exp_k = st['n']*stats['POS']['share']
    print(f"WEAKYEAR-DEFICIT {y} gt005={st['k']} expected_at_pos_share={exp_k:.2f} "
          f"count_deficit={st['k']-exp_k:+.2f} gt005_mean={st['mean']:+.6f} "
          f"pos_gt005_mean={stats['POS']['mean']:+.6f} mean_gap={st['mean']-stats['POS']['mean']:+.6f} "
          f"contrib={st['contrib']:+.6f} contrib_at_pos_share_x_own_mean={stats['POS']['share']*st['mean']:+.6f} "
          f"contrib_at_own_share_x_pos_mean={st['share']*stats['POS']['mean']:+.6f}")

# 贡献分解: contrib = share_full x gt005_mean; share_full = win x cond(gt005|pos)
w_,p_ = stats['WEAK'], stats['POS']
assert abs(w_['share']*w_['mean']-w_['contrib'])<1e-12
assert abs(w_['win']*w_['cond']-w_['share'])<1e-12 and abs(p_['win']*p_['cond']-p_['share'])<1e-12
gap_c = w_['contrib']-p_['contrib']
print(f"DECOMP weak share={w_['share']:.4f} gt005_mean={w_['mean']:+.6f} contrib={w_['contrib']:+.6f} "
      f"pos share={p_['share']:.4f} gt005_mean={p_['mean']:+.6f} contrib={p_['contrib']:+.6f} "
      f"contrib_gap={gap_c:+.6f} share_ratio={w_['share']/p_['share']:.4f} "
      f"mean_ratio={w_['mean']/p_['mean']:.4f} contrib_ratio={w_['contrib']/p_['contrib']:.4f}")
for tag,val in [("swap_share_only",p_['share']*w_['mean']),
                ("swap_gt005_mean_only",w_['share']*p_['mean'])]:
    print(f"DECOMP {tag} counterfactual_contrib={val:+.6f} delta_vs_weak={val-w_['contrib']:+.6f} "
          f"share_of_contrib_gap_closed={(val-w_['contrib'])/(-gap_c):.4f}")
print(f"DECOMP-SHARE weak win={w_['win']:.4f} cond_gt005_given_pos={w_['cond']:.4f} share={w_['share']:.4f} "
      f"pos win={p_['win']:.4f} cond_gt005_given_pos={p_['cond']:.4f} share={p_['share']:.4f} "
      f"win_ratio={w_['win']/p_['win']:.4f} cond_ratio={w_['cond']/p_['cond']:.4f}")
for tag,sh in [("swap_win_only",p_['win']*w_['cond']),("swap_cond_only",w_['win']*p_['cond'])]:
    print(f"DECOMP-SHARE {tag} counterfactual_share={sh:.4f} delta_vs_weak={sh-w_['share']:+.4f} "
          f"share_of_share_gap_closed={(sh-w_['share'])/(p_['share']-w_['share']):.4f} "
          f"counterfactual_contrib_at_weak_mean={sh*w_['mean']:+.6f}")

for lo,hi_ in [(0.05,0.10),(0.10,0.15),(0.15,0.20),(0.20,np.inf)]:
    cw = net_e[mw&(net_e>lo)&(net_e<=hi_)].sum()/mw.sum()
    cp = net_e[mp&(net_e>lo)&(net_e<=hi_)].sum()/mp.sum()
    print(f"GAP-MAGBIN ({lo:.2f},{hi_:.2f}] weak_contrib={cw:+.6f} pos_contrib={cp:+.6f} "
          f"gap={cw-cp:+.6f} gap_share_of_gt005_contrib_gap={(cw-cp)/gap_c:.4f}")

# 非满复制对照: >0.05率是否只在满复制子集缺失(描述)
for tag,m in [(f"YEAR{y}-NONFULL",nonfull&(year_e==y)) for y in range(2021,2027)] + \
             [("WEAK-NONFULL",nonfull&np.isin(year_e,weak_years)),
              ("POS-NONFULL",nonfull&np.isin(year_e,pos_years))]:
    ne = net_e[m]; sub = ne[ne>0.05]
    print(f"{tag} events={int(m.sum())} win={(ne>0).mean():.4f} gt005={len(sub)} "
          f"gt005_share={len(sub)/len(ne):.4f} gt005_mean={(sub.mean() if len(sub) else float('nan')):+.6f} "
          f"gt005_contrib={sub.sum()/len(ne):+.6f} net_mean={ne.mean():+.6f}")

# 池大小构成: 各池档满复制分母与>0.05率(描述,小格不立过滤)
for tag,m in [("WEAK",mw),("POS",mp)]:
    for lo,hi_ in [(1,2),(3,4),(5,99)]:
        mm = m&(pool_e>=lo)&(pool_e<=hi_)
        print(f"POOLBIN {tag} pool{lo}-{hi_} full30={int(mm.sum())} gt005={int((mm&gt).sum())} "
              f"gt005_share={(mm&gt).sum()/mm.sum():.4f} "
              f"gt005_mean={(net_e[mm&gt].mean() if (mm&gt).sum() else float('nan')):+.6f}")

# 极端>0.05事件(弱/正各top5)
for tag,m in [("WEAK",mw),("POS",mp)]:
    idxs = np.where(m&gt)[0]; idxs = idxs[np.argsort(-net_e[idxs])][:5]
    for r,j in enumerate(idxs,1):
        x = EV[j]
        print(f"{tag}-GT005TOP{r} entry={days[x['t']]} sym={syms[x['i']]} net={x['net']:+.6f} "
              f"pool={x['pool']} forced_n={x['forced_n']}")

# 成本三档下>0.05计数(净=毛-成本,阈值固定描述)
for c in (0.0025,0.005,0.01):
    for tag,m in [("WEAK",mw),("POS",mp)]+[(f"YEAR{y}",full&(year_e==y)) for y in range(2021,2027)]:
        ne = gross_e[m]-c; sub = ne[ne>0.05]
        print(f"COST {tag} cost={c:.4f} gt005={len(sub)} gt005_share={len(sub)/len(ne):.4f} "
              f"gt005_contrib={sub.sum()/len(ne):+.6f} net_mean={ne.mean():+.6f}")
print("TRIALS: 0 new parameter sets (descriptive >0.05 yearly/magnitude composition audit, fixed descriptive threshold/bins only, no selection/filter/threshold scan); cumulative historical trials unverified")
print("formal_pass=0 (>0.05 composition audit only, no filter, freeze unchanged, no pass report)")
