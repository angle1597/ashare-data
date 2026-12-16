#!/usr/bin/env python3
"""5451 62复制30倍事件构成审计(续5446): 270个满复制(30/30种子全取)事件年份/净收益与强制全取构成.
只审计不立过滤不扫阈值不改冻结, formal_pass=0. 口径复用5446/5441/5200: 62 T信号T+1收盘买,
8槽持10日, 候选>20爆发日不进槽, 30种子池化. 复制倍数=同一唯一(入场日,股票)事件被30种子
池化持有的已平仓笔数(上限30); 满复制=倍数==30. 机制: free=空槽数, cl=候选池减已持有;
free>0且0<cl<=free => 强制全取; cl>free>0 => rng无放回抽free只. 净@0.5%=毛-0.005.
本项聚焦满复制270事件: 逐年/两段分布、净收益分布与正负构成、强制占比、占池化笔份额,
并与非满复制(<30)事件对照. 分箱仅描述, 不作入场过滤读数(复制倍数为事后实现值)."""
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
year = np.array([int(days[t][:4]) for t in ent])
is_forced = np.zeros(len(trades), bool)
cl_of = np.zeros(len(trades), int); free_of = np.zeros(len(trades), int); pool_of = np.zeros(len(trades), int)
for n in range(len(trades)):
    st = entry_state[(int(seed[n]), int(ent[n]))]
    assert any(ii == int(idx[n]) for _, ii in st['picks'])
    is_forced[n] = st['forced']; cl_of[n] = st['cl']; free_of[n] = st['free']; pool_of[n] = st['pool']
ev = defaultdict(list)
for n in range(len(trades)): ev[(int(ent[n]), int(idx[n]))].append(n)
mult_of = np.array([len(ev[(int(ent[n]), int(idx[n]))]) for n in range(len(trades))])

# --- unique events ---
EV = []
for (t, i), ns in ev.items():
    ns = np.array(ns)
    assert np.allclose(net[ns], net[ns[0]])  # 同事件各种子同入场同离场价, 净收益恒等
    EV.append(dict(t=t, i=i, mult=len(ns), forced_n=int(is_forced[ns].sum()),
                   forced_share=float(is_forced[ns].mean()), net=float(net[ns[0]]),
                   gross=float(gross[ns[0]]), pool=int(pool_of[ns[0]]),
                   year=int(days[t][:4]), cl_mean=float(cl_of[ns].mean()),
                   free_mean=float(free_of[ns].mean())))
mult = np.array([x['mult'] for x in EV], float)
fsh = np.array([x['forced_share'] for x in EV])
pool_e = np.array([x['pool'] for x in EV], float)
net_e = np.array([x['net'] for x in EV])
year_e = np.array([x['year'] for x in EV])
full = mult == 30
nonfull = ~full

# --- 复现5446关键数断言(容差1e-4级) ---
pooled_full = int(mult[full].sum()); forced_full = int(sum(x['forced_n'] for x in EV if x['mult'] == 30))
print(f"REPLICA pooled={len(trades)} basket_med={np.median(fin62):.4f} uniq_events={len(EV)} "
      f"terminal_open={terminal_open} terminal_forced={terminal_forced}")
print(f"REPLICA5446 full30_events={int(full.sum())} full30_pooled={pooled_full} "
      f"full30_pooled_share={pooled_full/len(trades):.4f} full30_forced_n={forced_full} "
      f"full30_forced_share={forced_full/pooled_full:.4f} full30_event_share={full.mean():.4f} "
      f"all_forced_share_pooled={is_forced.mean():.4f} full30_pool_mean={pool_e[full].mean():.4f} "
      f"full30_pool_med={np.median(pool_e[full]):.1f} full30_event_net_mean={net_e[full].mean():+.6f} "
      f"full30_pooled_net_sum={float((mult[full]*net_e[full]).sum()):+.4f}")
assert len(trades) == 27342 and len(EV) == 3123
assert abs(np.median(fin62) - 2.7307) < 1e-4 + 5e-5
assert int(full.sum()) == 270 and pooled_full == 8100
assert abs(pooled_full/len(trades) - 0.2962) < 1e-4
assert abs(forced_full/pooled_full - 0.9985) < 1e-4
assert abs(full.mean() - 0.0865) < 1e-4
assert abs(is_forced.mean() - 0.4539) < 1e-4
assert abs(pool_e[full].mean() - 2.9630) < 1e-4 and np.median(pool_e[full]) == 3.0
assert abs(net_e[full].mean() - 0.007669) < 1e-5
assert abs(float((mult[full]*net_e[full]).sum()) - 62.1202) < 1e-3
assert terminal_open == 90 and terminal_forced == 90

def stats(tag, m):
    """事件层统计: m为事件布尔掩码."""
    ne = net_e[m]; pooled = int(mult[m].sum())
    forced_n = int(sum(EV[j]['forced_n'] for j in np.where(m)[0]))
    print(f"{tag} events={int(m.sum())} event_share={m.mean():.4f} pooled={pooled} "
          f"pooled_share={pooled/len(trades):.4f} forced_n={forced_n} rng_n={pooled-forced_n} "
          f"forced_share_pooled={(forced_n/pooled if pooled else float('nan')):.4f} "
          f"forced_share_event_mean={fsh[m].mean():.4f} "
          f"net_mean={ne.mean():+.6f} net_med={np.median(ne):+.6f} "
          f"net_p10={np.percentile(ne,10):+.6f} net_p25={np.percentile(ne,25):+.6f} "
          f"net_p75={np.percentile(ne,75):+.6f} net_p90={np.percentile(ne,90):+.6f} "
          f"net_min={ne.min():+.6f} net_max={ne.max():+.6f} win={(ne>0).mean():.4f} "
          f"pos={int((ne>0).sum())} neg={int((ne<0).sum())} zero={int((ne==0).sum())} "
          f"event_net_sum={ne.sum():+.4f} pooled_net_sum={float((mult[m]*ne).sum()):+.4f} "
          f"pool_mean={pool_e[m].mean():.4f} pool_med={np.median(pool_e[m]):.1f} "
          f"cl_mean={np.mean([EV[j]['cl_mean'] for j in np.where(m)[0]]):.4f} "
          f"free_mean={np.mean([EV[j]['free_mean'] for j in np.where(m)[0]]):.4f} "
          f"mult_mean={mult[m].mean():.4f}")
    return ne

# --- 满复制 vs 非满复制对照 ---
stats("FULL30", full)
stats("NONFULL", nonfull)
stats("ALL", np.ones(len(EV), bool))
for lo, hi_ in [(1, 9), (10, 19), (20, 29)]:
    stats(f"NONFULL-MULT{lo}-{hi_}", (mult >= lo) & (mult <= hi_))
# 成本敏感性(事件净均值): 毛-成本
for c in (0.0025, 0.005, 0.01):
    gf = np.array([x['gross'] for x in EV])
    print(f"COST net_mean@{c:.4f} full30={gf[full].mean()-c:+.6f} nonfull={gf[nonfull].mean()-c:+.6f} "
          f"full30_win={((gf[full]-c)>0).mean():.4f} nonfull_win={((gf[nonfull]-c)>0).mean():.4f}")

# --- 满复制强制构成细节 ---
fn_full = np.array([x['forced_n'] for x in EV if x['mult'] == 30])
print(f"FULL30-FORCED forced_n_dist={sorted(Counter(fn_full.tolist()).items(), reverse=True)} "
      f"events_all30_forced={int((fn_full==30).sum())} share={(fn_full==30).mean():.4f} "
      f"events_with_any_rng={int((fn_full<30).sum())} rng_picks={int((30-fn_full).sum())} "
      f"forced_share_event_med={np.median(fsh[full]):.4f} forced_share_event_min={fsh[full].min():.4f}")
print(f"FULL30-POOL pool_dist={sorted(Counter(pool_e[full].astype(int).tolist()).items())} "
      f"pool_le2_share={(pool_e[full]<=2).mean():.4f} pool_le4_share={(pool_e[full]<=4).mean():.4f} "
      f"pool_gt8_events={int((pool_e[full]>8).sum())}")
print(f"NONFULL-POOL pool_le2_share={(pool_e[nonfull]<=2).mean():.4f} "
      f"pool_le4_share={(pool_e[nonfull]<=4).mean():.4f} pool_gt8_share={(pool_e[nonfull]>8).mean():.4f}")
# 满复制事件的入场日/股票集中度
full_ev = [x for x in EV if x['mult'] == 30]
day_cnt = Counter(x['t'] for x in full_ev); sym_cnt = Counter(x['i'] for x in full_ev)
print(f"FULL30-CONC distinct_entry_days={len(day_cnt)} events_per_day_max={max(day_cnt.values())} "
      f"days_with_ge2={sum(1 for v in day_cnt.values() if v>=2)} distinct_syms={len(sym_cnt)} "
      f"sym_repeat_max={max(sym_cnt.values())} syms_repeat_ge2={sum(1 for v in sym_cnt.values() if v>=2)}")

# --- 满复制净收益分布分箱(事件层, 描述) ---
edges = [(-np.inf, -0.10), (-0.10, -0.05), (-0.05, 0.0), (0.0, 0.05), (0.05, 0.10), (0.10, 0.20), (0.20, np.inf)]
for tag, m in [('FULL30', full), ('NONFULL', nonfull)]:
    ne = net_e[m]
    for lo, hi_ in edges:
        b = (ne > lo) & (ne <= hi_) if np.isfinite(lo) else (ne <= hi_)
        if lo == 0.0: b = (ne > 0.0) & (ne <= hi_)
        print(f"NETBIN {tag} ({lo:+.2f},{hi_:+.2f}] events={int(b.sum())} share={b.mean():.4f} "
              f"event_net_sum={ne[b].sum():+.4f} pooled_net_sum={float((mult[m][b]*ne[b]).sum()):+.4f}")
# 正负构成与尾部集中
for tag, m in [('FULL30', full), ('NONFULL', nonfull)]:
    ne = net_e[m]; pos = ne[ne > 0]; neg = ne[ne < 0]
    srt = np.sort(ne)[::-1]
    print(f"POSNEG {tag} pos_n={len(pos)} pos_mean={pos.mean():+.6f} pos_sum={pos.sum():+.4f} "
          f"neg_n={len(neg)} neg_mean={neg.mean():+.6f} neg_sum={neg.sum():+.4f} "
          f"top5_event_net_sum={srt[:5].sum():+.4f} top10_event_net_sum={srt[:10].sum():+.4f} "
          f"top10_share_of_pos_sum={srt[:10].sum()/pos.sum():.4f} "
          f"bottom5_event_net_sum={srt[-5:].sum():+.4f} bottom10_share_of_neg_sum={srt[-10:].sum()/neg.sum():.4f} "
          f"pooled_net_sum={float((mult[m]*ne).sum()):+.4f} "
          f"pooled_share_of_all_pooled_net_sum={float((mult[m]*ne).sum()/net.sum()):.4f}")
# 极端事件清单(描述)
order = np.argsort(net_e[full])[::-1]
fe = [full_ev[j] for j in order]
for rank, x in enumerate(fe[:5], 1):
    print(f"FULL30-TOP{rank} entry={days[x['t']]} sym={syms[x['i']]} net={x['net']:+.6f} pool={x['pool']} forced_n={x['forced_n']}")
for rank, x in enumerate(fe[-5:][::-1], 1):
    print(f"FULL30-BOTTOM{rank} entry={days[x['t']]} sym={syms[x['i']]} net={x['net']:+.6f} pool={x['pool']} forced_n={x['forced_n']}")

# --- 逐年 / 两段 ---
for y in range(2021, 2027):
    mf = full & (year_e == y); ma = year_e == y
    pooled_y = int(mult[ma].sum()); pooled_fy = int(mult[mf].sum())
    forced_fy = int(sum(EV[j]['forced_n'] for j in np.where(mf)[0]))
    print(f"YEAR {y} full30_events={int(mf.sum())} share_of_270={mf.sum()/full.sum():.4f} "
          f"all_events={int(ma.sum())} full30_share_of_year_events={mf.sum()/ma.sum():.4f} "
          f"full30_pooled={pooled_fy} year_pooled={pooled_y} full30_share_year_pooled={pooled_fy/pooled_y:.4f} "
          f"full30_forced_share={(forced_fy/pooled_fy if pooled_fy else float('nan')):.4f} "
          f"full30_net_mean={(net_e[mf].mean() if mf.sum() else float('nan')):+.6f} "
          f"full30_net_med={(np.median(net_e[mf]) if mf.sum() else float('nan')):+.6f} "
          f"full30_win={((net_e[mf]>0).mean() if mf.sum() else float('nan')):.4f} "
          f"full30_pos={int((net_e[mf]>0).sum())} full30_neg={int((net_e[mf]<0).sum())} "
          f"full30_event_net_sum={net_e[mf].sum():+.4f} full30_pooled_net_sum={float((mult[mf]*net_e[mf]).sum()):+.4f} "
          f"nonfull_net_mean={net_e[ma&nonfull].mean():+.6f} all_net_mean={net_e[ma].mean():+.6f} "
          f"full30_pool_mean={(pool_e[mf].mean() if mf.sum() else float('nan')):.4f}")
for tag, yrs in [('SEG2021-23', (2021, 2022, 2023)), ('SEG2024-26', (2024, 2025, 2026))]:
    mf = full & np.isin(year_e, yrs); ma = np.isin(year_e, yrs)
    pooled_f = int(mult[mf].sum()); forced_f = int(sum(EV[j]['forced_n'] for j in np.where(mf)[0]))
    print(f"{tag} full30_events={int(mf.sum())} share_of_270={mf.sum()/full.sum():.4f} "
          f"all_events={int(ma.sum())} full30_share_seg_events={mf.sum()/ma.sum():.4f} "
          f"full30_pooled={pooled_f} seg_pooled={int(mult[ma].sum())} "
          f"full30_share_seg_pooled={pooled_f/int(mult[ma].sum()):.4f} "
          f"full30_forced_share={forced_f/pooled_f:.4f} full30_net_mean={net_e[mf].mean():+.6f} "
          f"full30_net_med={np.median(net_e[mf]):+.6f} full30_win={(net_e[mf]>0).mean():.4f} "
          f"full30_pos={int((net_e[mf]>0).sum())} full30_neg={int((net_e[mf]<0).sum())} "
          f"full30_pooled_net_sum={float((mult[mf]*net_e[mf]).sum()):+.4f} "
          f"nonfull_net_mean={net_e[ma&nonfull].mean():+.6f}")

print("TRIALS: 0 new parameter sets (descriptive composition audit of full-copy events, bins descriptive only, no selection/filter/threshold scan); cumulative historical trials unverified")
print("formal_pass=0 (full-copy event composition audit only, no filter, freeze unchanged, no pass report)")
