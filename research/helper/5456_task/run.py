#!/usr/bin/env python3
"""5456 62满复制事件逐年弱年构成审计(续5451): 2026净均-0.033350等负年份事件构成与正年份对照.
只审计不立过滤不扫阈值不改冻结, formal_pass=0. 口径复用5451/5446/5200: 62 T信号T+1收盘买,
8槽持10日, 候选>20爆发日不进槽, 30种子池化. 满复制=同一唯一(入场日,股票)事件被30/30种子
池化持有(已平仓). 净@0.5%=毛-0.005. 年份按入场日. 弱年=满复制事件净均值<0的年份
(2022/2023/2026, 事后描述分组), 正年=2021/2024/2025; 分组仅描述, 不作入场过滤读数."""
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

def detail(tag, m):
    """满复制子集事件层构成: m须为full子集掩码."""
    ne = net_e[m]; n = int(m.sum()); pooled = int(mult[m].sum())
    forced_n = int(sum(EV[j]['forced_n'] for j in np.where(m)[0]))
    pos = ne[ne>0]; neg = ne[ne<0]; srt = np.sort(ne)[::-1]
    evs = [EV[j] for j in np.where(m)[0]]
    day_cnt = Counter(x['t'] for x in evs); sym_cnt = Counter(x['i'] for x in evs)
    # 均值分解恒等式: mean = pos_share*pos_mean + neg_share*neg_mean (无零事件时)
    decomp = (len(pos)/n)*(pos.mean() if len(pos) else 0) + (len(neg)/n)*(neg.mean() if len(neg) else 0)
    assert abs(decomp - ne.mean()) < 1e-12
    print(f"{tag} events={n} share_of_270={n/270:.4f} pooled={pooled} "
          f"forced_share={forced_n/pooled:.4f} rng_n={pooled-forced_n} "
          f"events_all30_forced={sum(1 for x in evs if x['forced_n']==30)} "
          f"net_mean={ne.mean():+.6f} gross_mean={gross_e[m].mean():+.6f} net_med={np.median(ne):+.6f} "
          f"p10={np.percentile(ne,10):+.6f} p25={np.percentile(ne,25):+.6f} "
          f"p75={np.percentile(ne,75):+.6f} p90={np.percentile(ne,90):+.6f} "
          f"min={ne.min():+.6f} max={ne.max():+.6f} std={ne.std(ddof=1):.6f} "
          f"win={(ne>0).mean():.4f} pos={len(pos)} neg={len(neg)} "
          f"pos_mean={(pos.mean() if len(pos) else float('nan')):+.6f} pos_sum={pos.sum():+.4f} "
          f"neg_mean={(neg.mean() if len(neg) else float('nan')):+.6f} neg_sum={neg.sum():+.4f} "
          f"event_net_sum={ne.sum():+.4f} pooled_net_sum={float((mult[m]*ne).sum()):+.4f} "
          f"pool_mean={pool_e[m].mean():.4f} pool_med={np.median(pool_e[m]):.1f} "
          f"pool_le2_share={(pool_e[m]<=2).mean():.4f} pool_le4_share={(pool_e[m]<=4).mean():.4f} "
          f"cl_mean={np.mean([x['cl_mean'] for x in evs]):.4f} free_mean={np.mean([x['free_mean'] for x in evs]):.4f} "
          f"distinct_days={len(day_cnt)} events_per_day_max={max(day_cnt.values())} "
          f"days_ge2={sum(1 for v in day_cnt.values() if v>=2)} distinct_syms={len(sym_cnt)} "
          f"sym_repeat_max={max(sym_cnt.values())} syms_ge2={sum(1 for v in sym_cnt.values() if v>=2)} "
          f"top5_sum={srt[:5].sum():+.4f} bottom5_sum={srt[-5:].sum():+.4f} "
          f"mean_ex_top5={srt[5:].mean():+.6f} mean_ex_bottom5={srt[:-5].mean():+.6f} "
          f"mean_trim5each={srt[5:-5].mean():+.6f}")
    print(f"{tag}-POOL pool_dist={sorted(Counter(pool_e[m].astype(int).tolist()).items())}")
    # 净收益分箱(描述)
    edges = [(-np.inf,-0.10),(-0.10,-0.05),(-0.05,0.0),(0.0,0.05),(0.05,0.10),(0.10,0.20),(0.20,np.inf)]
    for lo,hi_ in edges:
        b = (ne<=hi_) if not np.isfinite(lo) else (ne>lo)&(ne<=hi_)
        print(f"{tag}-NETBIN ({lo:+.2f},{hi_:+.2f}] events={int(b.sum())} share={b.mean():.4f} event_net_sum={ne[b].sum():+.4f}")
    # 成本敏感性
    for c in (0.0025,0.005,0.01):
        print(f"{tag}-COST net_mean@{c:.4f}={gross_e[m].mean()-c:+.6f} win={((gross_e[m]-c)>0).mean():.4f}")
    return ne

# --- 逐年满复制 + 同年非满复制对照 ---
for y in range(2021,2027):
    detail(f"YEAR{y}", full & (year_e==y))
    mn = nonfull & (year_e==y); ma = year_e==y
    print(f"YEAR{y}-CONTRAST all_events={int(ma.sum())} full_share_events={(full&ma).sum()/ma.sum():.4f} "
          f"full_share_pooled={mult[full&ma].sum()/mult[ma].sum():.4f} "
          f"nonfull_events={int(mn.sum())} nonfull_net_mean={net_e[mn].mean():+.6f} "
          f"nonfull_net_med={np.median(net_e[mn]):+.6f} nonfull_win={(net_e[mn]>0).mean():.4f} "
          f"all_net_mean={net_e[ma].mean():+.6f} "
          f"gap_full_minus_nonfull={net_e[full&ma].mean()-net_e[mn].mean():+.6f}")

# --- 弱年 vs 正年 / 2026 vs 其余 ---
detail("WEAK2022-23-26", full & np.isin(year_e, weak_years))
detail("POS2021-24-25", full & np.isin(year_e, pos_years))
detail("Y2026", full & (year_e==2026))
detail("WEAK-EX2026", full & np.isin(year_e,[2022,2023]))
for tag, yrs in [('WEAK',weak_years),('POS',pos_years),('Y2026',[2026])]:
    mn = nonfull & np.isin(year_e,yrs)
    print(f"{tag}-NONFULL events={int(mn.sum())} net_mean={net_e[mn].mean():+.6f} "
          f"net_med={np.median(net_e[mn]):+.6f} win={(net_e[mn]>0).mean():.4f} "
          f"pos_mean={net_e[mn][net_e[mn]>0].mean():+.6f} neg_mean={net_e[mn][net_e[mn]<0].mean():+.6f}")
mw = full & np.isin(year_e,weak_years); mp = full & np.isin(year_e,pos_years)
print(f"GAP weak_minus_pos net_mean={net_e[mw].mean()-net_e[mp].mean():+.6f} "
      f"net_med={np.median(net_e[mw])-np.median(net_e[mp]):+.6f} "
      f"win={(net_e[mw]>0).mean()-(net_e[mp]>0).mean():+.4f} "
      f"pos_mean={net_e[mw][net_e[mw]>0].mean()-net_e[mp][net_e[mp]>0].mean():+.6f} "
      f"neg_mean={net_e[mw][net_e[mw]<0].mean()-net_e[mp][net_e[mp]<0].mean():+.6f} "
      f"pool_mean={pool_e[mw].mean()-pool_e[mp].mean():+.4f} "
      f"pool_le2_share={(pool_e[mw]<=2).mean()-(pool_e[mp]<=2).mean():+.4f} "
      f"forced_share_diff={np.mean([EV[j]['forced_share'] for j in np.where(mw)[0]])-np.mean([EV[j]['forced_share'] for j in np.where(mp)[0]]):+.6f}")
# 2026内部: 月份构成(描述) + 极端事件
for mo in range(1,13):
    m = full & (year_e==2026) & (month_e==mo)
    if m.sum():
        print(f"Y2026-MONTH {mo:02d} events={int(m.sum())} net_mean={net_e[m].mean():+.6f} "
              f"win={(net_e[m]>0).mean():.4f} event_net_sum={net_e[m].sum():+.4f}")
for tag, m in [('WEAK',mw),('POS',mp),('Y2026',full&(year_e==2026))]:
    evs = [EV[j] for j in np.where(m)[0]]; evs.sort(key=lambda x:-x['net'])
    for rank,x in enumerate(evs[:3],1):
        print(f"{tag}-TOP{rank} entry={days[x['t']]} sym={syms[x['i']]} net={x['net']:+.6f} pool={x['pool']} forced_n={x['forced_n']}")
    for rank,x in enumerate(evs[-3:][::-1],1):
        print(f"{tag}-BOTTOM{rank} entry={days[x['t']]} sym={syms[x['i']]} net={x['net']:+.6f} pool={x['pool']} forced_n={x['forced_n']}")
# 池大小分层内弱/正对照(描述, 非过滤)
for lo,hi_ in [(1,2),(3,4),(5,99)]:
    for tag, base in [('WEAK',mw),('POS',mp)]:
        m = base & (pool_e>=lo) & (pool_e<=hi_)
        print(f"POOLBIN {tag} pool{lo}-{hi_} events={int(m.sum())} share_in_group={m.sum()/base.sum():.4f} "
              f"net_mean={(net_e[m].mean() if m.sum() else float('nan')):+.6f} "
              f"win={((net_e[m]>0).mean() if m.sum() else float('nan')):.4f}")

print("TRIALS: 0 new parameter sets (descriptive weak-year composition audit, grouping/bins descriptive only, no selection/filter/threshold scan); cumulative historical trials unverified")
print("formal_pass=0 (weak-year composition audit only, no filter, freeze unchanged, no pass report)")
