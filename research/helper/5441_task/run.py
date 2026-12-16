#!/usr/bin/env python3
"""5441 62 B档Top3高复制负事件构成审计(续5436): 只审计不立过滤, formal_pass=0.
口径复用5436/5431/5200: 62 T信号T+1收盘买(ent=T+1), 8槽持10日, 候选>20爆发日不进槽,
30种子池化逐笔, 信号日换手>=样本p95 7.7211%为top5%高换手组(hi), 净@0.5%=毛-0.005,
B=gap1 in (-0.01,0], gap1=入场收盘->次日开盘(原始价).
本项只逐笔拆5436的B档Top3高复制负事件(占B池化0.9288): 代码/日期、复制次数与来源
(哪几个种子/槽位、入场日候选池大小、空槽数、强制全取 vs rng抽取、未复制种子原因)、
单笔净收益、池化与去重贡献、为何高复制. 不扫阈值、不立过滤、不改冻结."""
import numpy as np
from collections import Counter

src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}; exec(src[:src.index('# --- stratification')], g)
o, days, syms = g['o'], g['days'], g['syms']
traded, mask, elig = g['traded'], g['mask'], g['elig']
P, luS, dnS, O, C = g['P'], g['luS'], g['dnS'], g['O'], g['C']
r20, off60 = g['r20'], g['off60']

tz = np.load('/home/hatch/workspace/18w-work/turn_aligned_v2.npz', allow_pickle=True)
TURN = tz['turn'].astype(float)
assert list(tz['days']) == days and list(tz['syms']) == syms

s, e = o['s'], o['e']
cands = [None] * len(days)
for t in range(s, e):
    if int(mask[t-1].sum()) > 20: continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cands[t] = idx
# instrumented replica of 5436 simulation: record per-seed entry-day state
trades = []; fin62 = np.zeros(30)
entry_state = {}  # (seed, t) -> dict(free, cl_size, held_syms, forced, picks)
for k in range(30):
    rng = np.random.default_rng(k); cap = np.full(8, 1/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8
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
            forced = bool(free) and len(cl) <= len(free)
            entry_state[(k, t)] = dict(free=len(free), cl=len(cl), held=set(held),
                                       forced=forced, picks=[])
            if free:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10
                    entry_state[(k, t)]['picks'].append((j, int(i)))
    for j in range(8):
        if hold[j] >= 0:
            cap[j] *= (1 + P[e, hold[j]]/P[ent[j], hold[j]] - 1)
    fin62[k] = cap.sum()
seed = np.array([x[0] for x in trades]); slot = np.array([x[1] for x in trades])
ent = np.array([x[2] for x in trades]); ext = np.array([x[3] for x in trades])
idx = np.array([x[4] for x in trades]); gross = np.array([x[5] for x in trades])
net = gross - 0.005; sig = ent - 1
turn_sig = TURN[sig, idx]
thr = float(np.percentile(turn_sig[np.isfinite(turn_sig)], 95))
hi = np.isfinite(turn_sig) & (turn_sig >= thr)

def raw_gap(num_t, den_t):
    a, b = O[num_t, idx], C[den_t, idx]
    ok = np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0)
    out = np.full(len(idx), np.nan); out[ok] = a[ok]/b[ok] - 1
    return out
gap1 = raw_gap(ent + 1, ent)
A = hi & (gap1 > -0.03) & (gap1 <= -0.01)
B = hi & (gap1 > -0.01) & (gap1 <= 0.0)
hi_sum = net[hi].sum()

print(f"REPLICA pooled={len(trades)} basket_med={np.median(fin62):.4f} thr%={thr:.4f} "
      f"hi_n={hi.sum()} hi_net_mean={net[hi].mean():+.6f} hi_net_sum={hi_sum:+.4f} "
      f"gap1_missing_hi={int((hi & ~np.isfinite(gap1)).sum())}")
assert len(trades) == 27342 and hi.sum() == 1381 and abs(thr - 7.7211) < 5e-4
assert abs(net[hi].mean() - (-0.021189)) < 5e-6 and abs(hi_sum - (-29.2619)) < 5e-4
assert abs(np.median(fin62) - 2.7307) < 5e-4

ev = {}
for n in np.where(hi)[0]:
    ev.setdefault((int(ent[n]), int(idx[n])), []).append(n)
assert len(ev) == 108
for key, ns in ev.items():
    assert np.allclose(net[ns], net[ns[0]]) and np.allclose(gap1[ns], gap1[ns[0]])
uniq_n = np.array(sorted(v[0] for v in ev.values()))
uniq_sum = net[uniq_n].sum()
is_uniq = np.zeros(len(idx), bool); is_uniq[uniq_n] = True
print(f"UNIQ hi_events=108 uniq_net_mean={net[uniq_n].mean():+.6f} uniq_net_sum={uniq_sum:+.4f}")
assert abs(uniq_sum - (-1.8169)) < 5e-4

shB_pool, shB_uniq = net[B].sum()/hi_sum, net[B & is_uniq].sum()/uniq_sum
psB, usB = net[B].sum(), net[B & is_uniq].sum()
print(f"REPLICA-B pooled n={B.sum()} uniq={(B&is_uniq).sum()} net_mean={net[B].mean():+.6f} "
      f"net_sum={psB:+.4f} share={shB_pool:.4f} | dedup net_mean={net[B&is_uniq].mean():+.6f} "
      f"net_med={np.median(net[B&is_uniq]):+.6f} win={(net[B&is_uniq]>0).mean():.4f} "
      f"net_sum={usB:+.4f} share={shB_uniq:.4f}")
assert B.sum() == 479 and (B & is_uniq).sum() == 36
assert abs(shB_pool - 0.5373) < 5e-4 and abs(shB_uniq - 0.2644) < 5e-4
assert abs(psB - (-15.7230)) < 5e-4 and abs(usB - (-0.4804)) < 5e-4
print(f"REPLICA-A pooled_share={net[A].sum()/hi_sum:.4f} dedup_share={net[A&is_uniq].sum()/uniq_sum:.4f}")

EV = []
for key, ns in ev.items():
    n0 = ns[0]; gv = gap1[n0]
    bucket = 'A' if -0.03 < gv <= -0.01 else ('B' if -0.01 < gv <= 0.0 else 'R')
    EV.append(dict(key=key, ns=ns, mult=len(ns), net=float(net[n0]), gross=float(gross[n0]),
                   gap1=float(gv), year=int(days[key[0]][:4]), bucket=bucket))
EVB = [x for x in EV if x['bucket'] == 'B']
assert len(EVB) == 36 and sum(x['mult'] for x in EVB) == 479
contrib = sorted(EVB, key=lambda x: x['mult']*x['net'])
top3 = contrib[:3]
top3_pool = sum(x['mult']*x['net'] for x in top3)
top3_uniq = sum(x['net'] for x in top3)
print(f"REPLICA-TOP3 pooled_contrib={top3_pool:+.4f} share_B_pool={top3_pool/psB:+.4f} "
      f"share_hi_pool={top3_pool/hi_sum:+.4f} uniq_sum={top3_uniq:+.4f} "
      f"share_B_uniq={top3_uniq/usB:+.4f} share_hi_uniq={top3_uniq/uniq_sum:+.4f} "
      f"mults={[x['mult'] for x in top3]} years={[x['year'] for x in top3]}")
assert abs(top3_pool - (-14.6043)) < 5e-4 and abs(top3_pool/psB - 0.9288) < 5e-4
assert [x['mult'] for x in top3] == [27, 30, 30] and [x['year'] for x in top3] == [2026, 2024, 2022]
for rank, x in enumerate(top3, 1):
    print(f"REPLICA-BEV#{rank} year={x['year']} mult={x['mult']} event_net={x['net']:+.6f} "
          f"gap1={x['gap1']:+.6f} pooled_contrib={x['mult']*x['net']:+.4f} "
          f"share_B_pool={x['mult']*x['net']/psB:+.4f} share_B_uniq={x['net']/usB:+.4f}")
assert abs(top3[0]['net'] - (-0.238448)) < 5e-6 and abs(top3[1]['net'] - (-0.170187)) < 5e-6
assert abs(top3[2]['net'] - (-0.102019)) < 5e-6
# rest-of-B after top3 (5436 BLEAVE-TOP3-OUT)
print(f"REPLICA-LEAVE-TOP3-OUT B_pool_sum={psB-top3_pool:+.4f} "
      f"share_hi_pool_denom_unchanged={(psB-top3_pool)/hi_sum:+.4f} "
      f"B_uniq_sum={usB-top3_uniq:+.4f} share_hi_uniq_denom_unchanged={(usB-top3_uniq)/uniq_sum:+.4f}")
assert abs(psB-top3_pool - (-1.1187)) < 5e-4 and abs(usB-top3_uniq - 0.0302) < 5e-4

# --- replication mechanism context: candidate-pool size vs multiplicity ---
pool_size = {t: (len(cands[t]) if cands[t] is not None else 0) for t in range(s, e)}
all_pool = np.array([pool_size[t] for t in range(s, e) if cands[t] is not None], float)
print(f"POOL entry_days_with_cands={len(all_pool)} pool_size_med={np.median(all_pool):.1f} "
      f"mean={all_pool.mean():.4f} p10={np.percentile(all_pool,10):.1f} p90={np.percentile(all_pool,90):.1f} "
      f"days_pool<=3={int((all_pool<=3).sum())} days_pool<=8={int((all_pool<=8).sum())} "
      f"burst_or_empty_days={(e-s)-len(all_pool)}")
for tag, evs in [('B', EVB), ('hi', EV)]:
    mu = np.array([x['mult'] for x in evs], float)
    ps_ = np.array([pool_size[x['key'][0]] for x in evs], float)
    print(f"POOL-CORR {tag} events={len(evs)} mult_vs_poolsize_pearson={np.corrcoef(mu,ps_)[0,1]:+.4f} "
          f"pool_med={np.median(ps_):.1f} pool_mean={ps_.mean():.4f} "
          f"pool_med_mult>=20={np.median(ps_[mu>=20]):.1f}(n={int((mu>=20).sum())}) "
          f"pool_med_mult<=9={np.median(ps_[mu<=9]):.1f}(n={int((mu<=9).sum())})")

print("== TOP3 EVENT-BY-EVENT AUDIT ==")
cum_pool = 0.0
for rank, x in enumerate(top3, 1):
    t, i = x['key']; ns = x['ns']; cum_pool += x['mult']*x['net']
    seeds_in = sorted(int(seed[n]) for n in ns)
    seeds_out = [k for k in range(30) if k not in seeds_in]
    slots = Counter(int(slot[n]) for n in ns)
    exits = Counter(days[int(ext[n])] for n in ns)
    rest = (1 + x['gross'])/(1 + x['gap1']) - 1
    path = P[t:int(ext[ns[0]])+1, i]/P[t, i] - 1
    print(f"TOP{rank} code={syms[i]} signal_day={days[t-1]} entry_day={days[t]} "
          f"planned_exit={days[t+10]} exit_days={sorted(exits.items())} hold_trading_days={int(ext[ns[0]])-t}")
    print(f"TOP{rank}-PX entry_close_raw={C[t,i]:.4f} next_open_raw={O[t+1,i]:.4f} "
          f"exit_close_raw={C[int(ext[ns[0]]),i]:.4f} turn_signal%={TURN[t-1,i]:.4f} "
          f"turn/thr={TURN[t-1,i]/thr:.4f} r20_signal={r20[t-1,i]:+.4f} off60_signal={off60[t-1,i]:+.4f}")
    print(f"TOP{rank}-RET gross={x['gross']:+.6f} net@0.5%={x['net']:+.6f} gap1={x['gap1']:+.6f} "
          f"rest_after_gap1={rest:+.6f} log_gross={np.log1p(x['gross']):+.6f} "
          f"log_gap1={np.log1p(x['gap1']):+.6f} path_min={path.min():+.4f} path_max={path.max():+.4f} "
          f"down_days_in_hold={int((np.diff(P[t:int(ext[ns[0]])+1,i])<0).sum())}/{len(path)-1}")
    print(f"TOP{rank}-CONTRIB mult={x['mult']} pooled_contrib={x['mult']*x['net']:+.4f} "
          f"(gross_part={x['mult']*x['gross']:+.4f} cost_part={-x['mult']*0.005:+.4f}) "
          f"share_B_pool={x['mult']*x['net']/psB:+.4f} cum_share_B_pool={cum_pool/psB:+.4f} "
          f"share_hi_pool={x['mult']*x['net']/hi_sum:+.4f} uniq_contrib={x['net']:+.4f} "
          f"share_B_uniq={x['net']/usB:+.4f} share_hi_uniq={x['net']/uniq_sum:+.4f} "
          f"amplification_vs_uniq={x['mult']}x")
    print(f"TOP{rank}-LEAVE-ONE-OUT B_pool_sum={psB-x['mult']*x['net']:+.4f} "
          f"share_hi_pool_denom_unchanged={(psB-x['mult']*x['net'])/hi_sum:+.4f} "
          f"B_uniq_sum={usB-x['net']:+.4f} share_hi_uniq_denom_unchanged={(usB-x['net'])/uniq_sum:+.4f}")
    print(f"TOP{rank}-SEEDS in({len(seeds_in)})={seeds_in} out({len(seeds_out)})={seeds_out} "
          f"slot_dist={sorted(slots.items())}")
    # replication source: candidate pool + per-seed free/cl/forced state on entry day
    cand_codes = [syms[int(c)] for c in cands[t]]
    print(f"TOP{rank}-POOL signal_mask_count={int(mask[t-1].sum())} cand_pool_size={len(cands[t])} "
          f"cand_codes={cand_codes}")
    n_forced_in = n_rng_in = 0; exp_mult = 0.0; reasons = Counter()
    free_in, free_out, cl_in, cl_out = [], [], [], []
    for k in range(30):
        st = entry_state.get((k, t))
        if st is None:
            reasons['no_entry_state'] += 1; continue
        picked = any(ii == i for _, ii in st['picks'])
        if st['free'] == 0:
            p_pick = 0.0
        elif i in st['held']:
            p_pick = 0.0
        elif st['cl'] <= st['free']:
            p_pick = 1.0
        else:
            p_pick = st['free']/st['cl']
        exp_mult += p_pick
        if picked:
            free_in.append(st['free']); cl_in.append(st['cl'])
            if st['forced']: n_forced_in += 1
            else: n_rng_in += 1
        else:
            free_out.append(st['free']); cl_out.append(st['cl'])
            if st['free'] == 0: reasons['no_free_slot'] += 1
            elif i in st['held']: reasons['already_held_same_stock'] += 1
            elif st['forced']: reasons['forced_but_not_picked_IMPOSSIBLE'] += 1
            else: reasons['rng_not_chosen'] += 1
    assert n_forced_in + n_rng_in == x['mult']
    assert reasons.get('forced_but_not_picked_IMPOSSIBLE', 0) == 0
    print(f"TOP{rank}-SOURCE forced_take_all_seeds={n_forced_in} rng_chosen_seeds={n_rng_in} "
          f"expected_mult_sum_p_pick={exp_mult:.4f} actual_mult={x['mult']} "
          f"free_slots_in_mean={np.mean(free_in):.4f} free_dist_in={sorted(Counter(free_in).items())} "
          f"cl_size_in_dist={sorted(Counter(cl_in).items())}")
    print(f"TOP{rank}-NONPICK reasons={sorted(reasons.items())} "
          f"free_slots_out={free_out} cl_size_out={cl_out}")
    # same-stock other pooled entries (any seed) within +-15 trading days of entry
    same = [n for n in range(len(idx)) if idx[n] == i and abs(int(ent[n]) - t) <= 15 and int(ent[n]) != t]
    same_ev = Counter(days[int(ent[n])] for n in same)
    print(f"TOP{rank}-SAMESTOCK other_entry_days_pm15={sorted(same_ev.items())} "
          f"total_other_pooled={len(same)}")

# combined source summary
tot_forced = tot_rng = 0
for x in top3:
    t, i = x['key']
    for k in range(30):
        st = entry_state[(k, t)]
        if any(ii == i for _, ii in st['picks']):
            if st['forced']: tot_forced += 1
            else: tot_rng += 1
print(f"TOP3-SOURCE-TOTAL pooled_n={sum(x['mult'] for x in top3)} forced={tot_forced} rng={tot_rng} "
      f"forced_share={tot_forced/sum(x['mult'] for x in top3):.4f} "
      f"uniq_events=3 share_of_B_events={3/36:.4f} share_of_B_pooled_n={sum(x['mult'] for x in top3)/479:.4f} "
      f"share_of_hi_pooled_n={sum(x['mult'] for x in top3)/1381:.4f}")
seg_pool = sum(x['mult']*x['net'] for x in top3 if x['year'] >= 2024)
print(f"TOP3-SEG 2021-23_pool={top3_pool-seg_pool:+.4f} 2024-26_pool={seg_pool:+.4f} "
      f"share_2024-26_of_top3={seg_pool/top3_pool:.4f}")
print("TRIALS: 0 new parameter sets (fixed 5436 Top3 descriptive audit, no selection/filter); cumulative historical trials unverified")
print("formal_pass=0 (Top3 high-replication negative-event audit only, no filter, freeze unchanged, no pass report)")
