#!/usr/bin/env python3
"""5446 62强制全取机制构成审计(续5441): 可选集<=空槽数时全取占比与复制倍数关系全样本构成.
只审计不立过滤, formal_pass=0. 口径复用5441/5436/5200: 62 T信号T+1收盘买, 8槽持10日,
候选>20爆发日不进槽, 30种子池化. 机制: 入场日每种子 free=空槽数, cl=候选池减已持有;
free>0且0<cl<=free => 强制全取(不抽签, cl全部进槽); cl>free>0 => rng无放回抽free只.
本项全样本(全部池化笔/全部唯一事件/全部种子-入场日)拆: 强制占比、与复制倍数(同一唯一
(入场日,股票)事件被30种子持有笔数, 上限30)的关系、池子大小/cl/free构成、逐年两段.
不扫阈值(分箱仅描述)、不立过滤、不改冻结."""
import numpy as np
from collections import Counter, defaultdict

src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}; exec(src[:src.index('# --- stratification')], g)
o, days, syms = g['o'], g['days'], g['syms']
traded, mask, elig = g['traded'], g['mask'], g['elig']
P, luS, dnS, O, C = g['P'], g['luS'], g['dnS'], g['O'], g['C']

tz = np.load('/home/hatch/workspace/18w-work/turn_aligned_v2.npz', allow_pickle=True)
TURN = tz['turn'].astype(float)
assert list(tz['days']) == days and list(tz['syms']) == syms

s, e = o['s'], o['e']
cands = [None] * len(days)
for t in range(s, e):
    if int(mask[t-1].sum()) > 20: continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cands[t] = idx

trades = []; fin62 = np.zeros(30); terminal_open = 0; terminal_forced = 0
entry_state = {}  # (seed,t)->dict(free,cl,pool,forced,picks=[(slot,sym)])
for k in range(30):
    rng = np.random.default_rng(k); cap = np.full(8, 1/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8; slot_forced=[False]*8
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
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; slot_forced[j]=forced
                    entry_state[(k, t)]['picks'].append((j, int(i)))
    for j in range(8):
        if hold[j] >= 0:
            terminal_open += 1; terminal_forced += int(slot_forced[j])
            cap[j] *= (1 + P[e, hold[j]]/P[ent[j], hold[j]] - 1)
    fin62[k] = cap.sum()

seed = np.array([x[0] for x in trades]); ent = np.array([x[2] for x in trades])
idx = np.array([x[4] for x in trades]); gross = np.array([x[5] for x in trades])
net = gross - 0.005; sig = ent - 1
year = np.array([int(days[t][:4]) for t in ent])
# per-trade mechanism label from entry_state (assert pick present)
is_forced = np.zeros(len(trades), bool)
cl_of = np.zeros(len(trades), int); free_of = np.zeros(len(trades), int); pool_of = np.zeros(len(trades), int)
for n in range(len(trades)):
    st = entry_state[(int(seed[n]), int(ent[n]))]
    assert any(ii == int(idx[n]) for _, ii in st['picks'])
    is_forced[n] = st['forced']; cl_of[n] = st['cl']; free_of[n] = st['free']; pool_of[n] = st['pool']
# multiplicity per trade / unique events
ev = defaultdict(list)
for n in range(len(trades)): ev[(int(ent[n]), int(idx[n]))].append(n)
mult_of = np.array([len(ev[(int(ent[n]), int(idx[n]))]) for n in range(len(trades))])

print(f"REPLICA pooled={len(trades)} basket_med={np.median(fin62):.4f} uniq_events={len(ev)} "
      f"mult_mean_pooled={mult_of.mean():.4f}")
assert len(trades) == 27342 and abs(np.median(fin62) - 2.7307) < 5e-4
# continuity anchor 5441: hi/B/top3 forced 83/87
turn_sig = TURN[sig, idx]
thr = float(np.percentile(turn_sig[np.isfinite(turn_sig)], 95))
hi = np.isfinite(turn_sig) & (turn_sig >= thr)
gap1 = np.full(len(idx), np.nan)
ok = np.isfinite(O[ent+1, idx]) & np.isfinite(C[ent, idx]) & (O[ent+1, idx] > 0) & (C[ent, idx] > 0)
gap1[ok] = O[ent+1, idx][ok]/C[ent, idx][ok] - 1
B = hi & (gap1 > -0.01) & (gap1 <= 0.0)
print(f"ANCHOR5441 thr%={thr:.4f} hi_n={hi.sum()} hi_forced={int((hi&is_forced).sum())} "
      f"hi_forced_share={is_forced[hi].mean():.4f} B_n={B.sum()} B_forced={int((B&is_forced).sum())} "
      f"B_forced_share={is_forced[B].mean():.4f}")
assert hi.sum() == 1381 and B.sum() == 479

# --- seed-entry-day composition ---
sd = list(entry_state.values())
n_sd = len(sd)
cat = Counter()
picks_by_cat = Counter()
for st in sd:
    if st['free'] == 0: c = 'no_free'
    elif st['cl'] == 0: c = 'cl_empty_all_held'
    elif st['forced']: c = 'forced_take_all'
    else: c = 'rng_draw'
    cat[c] += 1; picks_by_cat[c] += len(st['picks'])
print(f"SEEDDAY total={n_sd} entry_days_with_cands={sum(1 for t in range(s,e) if cands[t] is not None)} "
      f"x30seeds={30*sum(1 for t in range(s,e) if cands[t] is not None)}")
for c in ['forced_take_all','rng_draw','no_free','cl_empty_all_held']:
    print(f"SEEDDAY {c} days={cat[c]} share={cat[c]/n_sd:.4f} picks={picks_by_cat[c]} "
          f"picks_per_day={(picks_by_cat[c]/cat[c] if cat[c] else float('nan')):.4f}")
print(f"TERMINAL open_at_end={terminal_open} forced={terminal_forced} rng={terminal_open-terminal_forced} "
      f"picks_total={picks_by_cat['forced_take_all']+picks_by_cat['rng_draw']} closed_pooled={len(trades)}")
assert picks_by_cat['forced_take_all'] + picks_by_cat['rng_draw'] == len(trades) + terminal_open
assert picks_by_cat['forced_take_all'] == int(is_forced.sum()) + terminal_forced

# --- pooled-trade composition ---
for tag, m in [('ALL', np.ones(len(trades), bool)), ('forced', is_forced), ('rng', ~is_forced)]:
    print(f"POOLED {tag} n={int(m.sum())} share={m.mean():.4f} net_mean={net[m].mean():+.6f} "
          f"net_med={np.median(net[m]):+.6f} win={(net[m]>0).mean():.4f} net_sum={net[m].sum():+.4f} "
          f"mult_mean={mult_of[m].mean():.4f} mult_med={np.median(mult_of[m]):.1f} "
          f"cl_mean={cl_of[m].mean():.4f} free_mean={free_of[m].mean():.4f} pool_mean={pool_of[m].mean():.4f} "
          f"pool_med={np.median(pool_of[m]):.1f}")

# --- unique-event composition & multiplicity relation ---
EV = []
for (t, i), ns in ev.items():
    ns = np.array(ns)
    EV.append(dict(t=t, i=i, mult=len(ns), forced_n=int(is_forced[ns].sum()),
                   forced_share=float(is_forced[ns].mean()), net=float(net[ns[0]]),
                   pool=int(pool_of[ns[0]]), year=int(days[t][:4]),
                   cl_mean=float(cl_of[ns].mean()), free_mean=float(free_of[ns].mean())))
mult = np.array([x['mult'] for x in EV], float)
fsh = np.array([x['forced_share'] for x in EV])
pool_e = np.array([x['pool'] for x in EV], float)
net_e = np.array([x['net'] for x in EV])
print(f"EVENT uniq={len(EV)} mult_mean={mult.mean():.4f} mult_med={np.median(mult):.1f} "
      f"mult_p10={np.percentile(mult,10):.1f} mult_p90={np.percentile(mult,90):.1f} mult_max={int(mult.max())} "
      f"forced_share_event_mean={fsh.mean():.4f} forced_share_event_med={np.median(fsh):.4f} "
      f"events_all_forced={int((fsh==1).sum())} share={(fsh==1).mean():.4f} "
      f"events_none_forced={int((fsh==0).sum())} share={(fsh==0).mean():.4f} "
      f"events_mixed={int(((fsh>0)&(fsh<1)).sum())} share={((fsh>0)&(fsh<1)).mean():.4f}")
print(f"CORR event mult_vs_forced_share_pearson={np.corrcoef(mult,fsh)[0,1]:+.4f} "
      f"mult_vs_pool_pearson={np.corrcoef(mult,pool_e)[0,1]:+.4f} "
      f"forced_share_vs_pool_pearson={np.corrcoef(fsh,pool_e)[0,1]:+.4f} "
      f"mult_vs_event_net_pearson={np.corrcoef(mult,net_e)[0,1]:+.4f} "
      f"forced_share_vs_event_net_pearson={np.corrcoef(fsh,net_e)[0,1]:+.4f} (descriptive, significance unverified)")
# Spearman via rank corr
def spear(a, b):
    ra = np.argsort(np.argsort(a)); rb = np.argsort(np.argsort(b))
    return np.corrcoef(ra, rb)[0, 1]
print(f"CORR-SPEARMAN mult_vs_forced_share={spear(mult,fsh):+.4f} mult_vs_pool={spear(mult,pool_e):+.4f} "
      f"forced_share_vs_pool={spear(fsh,pool_e):+.4f}")

bins = [(1,1),(2,5),(6,9),(10,19),(20,29),(30,30)]
for lo, hi_ in bins:
    m = (mult >= lo) & (mult <= hi_)
    if m.sum() == 0: continue
    pooled_n = int(mult[m].sum()); forced_n = int(sum(EV[j]['forced_n'] for j in np.where(m)[0]))
    print(f"MULTBIN {lo}-{hi_} events={int(m.sum())} event_share={m.mean():.4f} pooled_n={pooled_n} "
          f"pooled_share={pooled_n/len(trades):.4f} forced_pooled_n={forced_n} "
          f"forced_share_pooled={forced_n/pooled_n:.4f} forced_share_event_mean={fsh[m].mean():.4f} "
          f"pool_mean={pool_e[m].mean():.4f} pool_med={np.median(pool_e[m]):.1f} "
          f"cl_mean={np.mean([EV[j]['cl_mean'] for j in np.where(m)[0]]):.4f} "
          f"free_mean={np.mean([EV[j]['free_mean'] for j in np.where(m)[0]]):.4f} "
          f"event_net_mean={net_e[m].mean():+.6f} event_net_sum={net_e[m].sum():+.4f} "
          f"pooled_net_sum={float((mult[m]*net_e[m]).sum()):+.4f}")

# pool-size bins (entry day candidate pool)
for lo, hi_ in [(1,2),(3,4),(5,8),(9,12),(13,20)]:
    m = (pool_e >= lo) & (pool_e <= hi_)
    if m.sum() == 0: continue
    pooled_n = int(mult[m].sum()); forced_n = int(sum(EV[j]['forced_n'] for j in np.where(m)[0]))
    print(f"POOLBIN {lo}-{hi_} events={int(m.sum())} pooled_n={pooled_n} pooled_share={pooled_n/len(trades):.4f} "
          f"mult_mean={mult[m].mean():.4f} mult_med={np.median(mult[m]):.1f} "
          f"forced_share_pooled={forced_n/pooled_n:.4f} forced_share_event_mean={fsh[m].mean():.4f} "
          f"event_net_mean={net_e[m].mean():+.6f}")

# cl/free state distribution on seed-days with picks
for tag, cond in [('forced', lambda st: st['forced']), ('rng', lambda st: st['free']>0 and st['cl']>st['free'])]:
    sts = [st for st in sd if cond(st)]
    print(f"STATE {tag} seeddays={len(sts)} cl_mean={np.mean([st['cl'] for st in sts]):.4f} "
          f"cl_med={np.median([st['cl'] for st in sts]):.1f} free_mean={np.mean([st['free'] for st in sts]):.4f} "
          f"free_med={np.median([st['free'] for st in sts]):.1f} pool_mean={np.mean([st['pool'] for st in sts]):.4f} "
          f"cl_minus_free_mean={np.mean([st['cl']-st['free'] for st in sts]):+.4f} "
          f"unused_free_slots_mean={np.mean([st['free']-len(st['picks']) for st in sts]):.4f} "
          f"free_dist={sorted(Counter(st['free'] for st in sts).items())}")

# deterministic ceiling: expected mult if every seed forced/no-free logic, vs actual (per event p_pick sum)
# p_pick per seed-day for event stock: 0 if no free/already held(not in cl), 1 if forced&in cl, free/cl if rng&in cl
# reconstruct cl membership: held not stored; use picks+forced logic approximation via entry_state only for picked seeds.
# Instead report: seeds not picking an event = 30-mult, split by that day state category
nonpick = Counter(); pickcat = Counter()
ev_by_day = defaultdict(list)
for x in EV: ev_by_day[x['t']].append(x)
for t, xs in ev_by_day.items():
    for x in xs:
        picked_seeds = set(int(seed[n]) for n in ev[(x['t'], x['i'])])
        for k in range(30):
            st = entry_state[(k, t)]
            if k in picked_seeds:
                pickcat['forced' if st['forced'] else 'rng'] += 1
            elif st['free'] == 0: nonpick['no_free'] += 1
            elif st['cl'] == 0: nonpick['cl_empty'] += 1
            elif st['forced']: nonpick['forced_not_in_cl_already_held'] += 1
            else: nonpick['rng_not_chosen_or_already_held'] += 1
print(f"EVENT-SEEDGRID total_cells={len(EV)*30} picked_forced={pickcat['forced']} picked_rng={pickcat['rng']} "
      f"nonpick={sorted(nonpick.items())} nonpick_total={sum(nonpick.values())}")
assert pickcat['forced'] + pickcat['rng'] == len(trades)
assert sum(nonpick.values()) == len(EV)*30 - len(trades)

# yearly / segments (pooled)
for tag, yrs in [('SEG2021-23', (2021,2022,2023)), ('SEG2024-26', (2024,2025,2026))]:
    m = np.isin(year, yrs)
    print(f"{tag} pooled_n={int(m.sum())} forced_n={int((m&is_forced).sum())} forced_share={is_forced[m].mean():.4f} "
          f"mult_mean_pooled={mult_of[m].mean():.4f} pool_mean={pool_of[m].mean():.4f} "
          f"net_mean_forced={net[m&is_forced].mean():+.6f} net_mean_rng={net[m&~is_forced].mean():+.6f}")
for y in range(2021, 2027):
    m = year == y
    print(f"YEAR {y} pooled_n={int(m.sum())} forced_share={is_forced[m].mean():.4f} "
          f"mult_mean_pooled={mult_of[m].mean():.4f} pool_mean={pool_of[m].mean():.4f} "
          f"net_mean_forced={net[m&is_forced].mean():+.6f} net_mean_rng={net[m&~is_forced].mean():+.6f}")

# hi/B continuity in mult terms
for tag, m in [('hi', hi), ('B', B), ('nonhi', ~hi)]:
    print(f"SUBSET {tag} pooled_n={int(m.sum())} forced_share={is_forced[m].mean():.4f} "
          f"mult_mean_pooled={mult_of[m].mean():.4f} mult_med_pooled={np.median(mult_of[m]):.1f} "
          f"net_mean={net[m].mean():+.6f} net_mean_forced={net[m&is_forced].mean():+.6f} "
          f"net_mean_rng={(net[m&~is_forced].mean() if (m&~is_forced).sum() else float('nan')):+.6f} "
          f"rng_n={int((m&~is_forced).sum())}")

print("TRIALS: 0 new parameter sets (full-sample descriptive mechanism audit, bins descriptive only, no selection/filter); cumulative historical trials unverified")
print("formal_pass=0 (forced take-all mechanism composition audit only, no filter, freeze unchanged, no pass report)")
