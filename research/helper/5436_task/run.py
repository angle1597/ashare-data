#!/usr/bin/env python3
"""5436 62 B档复制塌缩构成审计(续5431): 只审计不立过滤, formal_pass=0.
口径复用5431/5426/5200: 62 T信号T+1收盘买(ent=T+1), 8槽持10日, 候选>20爆发日不进槽,
30种子池化逐笔, 信号日换手>=样本p95 7.7211%为top5%高换手组(hi), 净@0.5%=毛-0.005.
gap1=入场收盘->次日开盘(原始价). 本项只拆 B=(-0.01,0] 份额池化0.5373->去重0.2644 的塌缩构成:
有效复制倍数分解(份额比=(B池化/B去重)/(hi池化/hi去重))、负/正事件复制不对称、
Top-k高复制事件构成、复制倍数固定分带(描述性,非过滤)、逐年/两段、等复制反事实与协方差分解.
份额分母: 池化=hi全组净和; 去重=hi唯一事件净和. 年份按入场日. 不扫阈值、不立过滤."""
import numpy as np
from collections import Counter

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
trades = []; fin62 = np.zeros(30)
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
            if free:
                held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t + 10
    for j in range(8):
        if hold[j] >= 0:
            cap[j] *= (1 + P[e, hold[j]]/P[ent[j], hold[j]] - 1)
    fin62[k] = cap.sum()
ent = np.array([x[2] for x in trades]); idx = np.array([x[4] for x in trades])
gross = np.array([x[5] for x in trades]); net = gross - 0.005; sig = ent - 1
turn_sig = TURN[sig, idx]
thr = float(np.percentile(turn_sig[np.isfinite(turn_sig)], 95))
hi = np.isfinite(turn_sig) & (turn_sig >= thr)

def raw_gap(num_t, den_t):
    a, b = O[num_t, idx], C[den_t, idx]
    ok = np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0)
    out = np.full(len(idx), np.nan); out[ok] = a[ok]/b[ok] - 1
    return out
gap1 = raw_gap(ent + 1, ent)
yr = np.array([int(days[t][:4]) for t in ent])

A = hi & (gap1 > -0.03) & (gap1 <= -0.01)
B = hi & (gap1 > -0.01) & (gap1 <= 0.0)
M = A | B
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

# --- reproduce 5431 B collapse ---
shB_pool, shB_uniq = net[B].sum()/hi_sum, net[B & is_uniq].sum()/uniq_sum
print(f"REPLICA-B pooled n={B.sum()} uniq={(B&is_uniq).sum()} net_mean={net[B].mean():+.6f} "
      f"net_sum={net[B].sum():+.4f} share={shB_pool:.4f} | dedup net_mean={net[B&is_uniq].mean():+.6f} "
      f"net_med={np.median(net[B&is_uniq]):+.6f} win={(net[B&is_uniq]>0).mean():.4f} "
      f"net_sum={net[B&is_uniq].sum():+.4f} share={shB_uniq:.4f}")
assert B.sum() == 479 and (B & is_uniq).sum() == 36
assert abs(shB_pool - 0.5373) < 5e-4 and abs(shB_uniq - 0.2644) < 5e-4
assert abs(net[B].sum() - (-15.7230)) < 5e-4 and abs(net[B & is_uniq].sum() - (-0.4804)) < 5e-4
print(f"REPLICA-A pooled_share={net[A].sum()/hi_sum:.4f} dedup_share={net[A&is_uniq].sum()/uniq_sum:.4f} "
      f"M pooled_share={net[M].sum()/hi_sum:.4f} dedup_share={net[M&is_uniq].sum()/uniq_sum:.4f}")

# event table
EV = []
for key, ns in ev.items():
    n0 = ns[0]; gv = gap1[n0]
    bucket = 'A' if -0.03 < gv <= -0.01 else ('B' if -0.01 < gv <= 0.0 else 'R')
    EV.append(dict(key=key, mult=len(ns), net=float(net[n0]), gap1=float(gv),
                   year=int(days[key[0]][:4]), bucket=bucket))
EVB = [x for x in EV if x['bucket'] == 'B']
assert len(EVB) == 36 and sum(x['mult'] for x in EVB) == 479

def eff(events):
    """effective replication = pooled_sum/uniq_sum (signed; >30 possible when pos/neg mix)."""
    ps = sum(x['mult']*x['net'] for x in events); us = sum(x['net'] for x in events)
    return ps, us, (ps/us if us != 0 else float('nan'))

print("== EFFECTIVE REPLICATION DECOMPOSITION share_pool/share_uniq = eff_B/eff_hi ==")
for tag, evs in [('hi', EV), ('A', [x for x in EV if x['bucket']=='A']),
                 ('B', EVB), ('M', [x for x in EV if x['bucket'] in 'AB']),
                 ('rest', [x for x in EV if x['bucket']=='R'])]:
    ps, us, ef = eff(evs)
    print(f"EFF {tag} events={len(evs)} pooled_n={sum(x['mult'] for x in evs)} "
          f"mult_mean={np.mean([x['mult'] for x in evs]):.4f} mult_med={np.median([x['mult'] for x in evs]):.1f} "
          f"pooled_sum={ps:+.4f} uniq_sum={us:+.4f} eff_replication={ef:.4f}")
psB, usB, efB = eff(EVB); psH, usH, efH = eff(EV)
print(f"DECOMP B share_ratio={shB_pool/shB_uniq:.4f} eff_B/eff_hi={efB/efH:.4f} "
      f"share_pool={shB_pool:.4f} share_uniq={shB_uniq:.4f} abs_drop={shB_pool-shB_uniq:.4f} "
      f"rel_drop={(shB_pool-shB_uniq)/shB_pool:.4f}")
assert abs(shB_pool/shB_uniq - efB/efH) < 1e-9

print("== B NEG/POS ASYMMETRY (replication of losers vs winners) ==")
for tag, evs in [('B-neg', [x for x in EVB if x['net'] <= 0]), ('B-pos', [x for x in EVB if x['net'] > 0]),
                 ('hi-neg', [x for x in EV if x['net'] <= 0]), ('hi-pos', [x for x in EV if x['net'] > 0]),
                 ('A-neg', [x for x in EV if x['bucket']=='A' and x['net'] <= 0]),
                 ('A-pos', [x for x in EV if x['bucket']=='A' and x['net'] > 0])]:
    ps, us, ef = eff(evs); mu = np.array([x['mult'] for x in evs], float); nv = np.array([x['net'] for x in evs])
    print(f"ASYM {tag} events={len(evs)} pooled_n={int(mu.sum())} mult_mean={mu.mean():.4f} mult_med={np.median(mu):.1f} "
          f"mult_max={int(mu.max())} net_mean={nv.mean():+.6f} net_med={np.median(nv):+.6f} "
          f"uniq_sum={us:+.4f} pooled_sum={ps:+.4f} eff={ef:.4f} "
          f"absnet_weighted_mult={np.sum(mu*np.abs(nv))/np.sum(np.abs(nv)):.4f}")

for tag, evs in [('B', EVB), ('hi', EV), ('A', [x for x in EV if x['bucket']=='A'])]:
    ng = [x for x in evs if x['net'] <= 0]; ps_ = [x for x in evs if x['net'] > 0]
    print(f"OFFSET {tag} pos_offset_uniq={sum(x['net'] for x in ps_)/abs(sum(x['net'] for x in ng)):.4f} "
          f"pos_offset_pool={sum(x['mult']*x['net'] for x in ps_)/abs(sum(x['mult']*x['net'] for x in ng)):.4f}")
muB = np.array([x['mult'] for x in EVB], float); nvB = np.array([x['net'] for x in EVB])
def ranks(a):
    order = np.argsort(np.argsort(a)); return order.astype(float)
pear = np.corrcoef(muB, nvB)[0, 1]; spear = np.corrcoef(ranks(muB), ranks(nvB))[0, 1]
muH = np.array([x['mult'] for x in EV], float); nvH = np.array([x['net'] for x in EV])
print(f"CORR B mult-vs-net pearson={pear:+.4f} spearman={spear:+.4f} | hi pearson={np.corrcoef(muH,nvH)[0,1]:+.4f} "
      f"spearman={np.corrcoef(ranks(muH),ranks(nvH))[0,1]:+.4f}")
print(f"MULT-B dist={sorted(Counter(muB.astype(int).tolist()).items())} "
      f"events_mult>=20={int((muB>=20).sum())} events_mult30={int((muB==30).sum())} "
      f"events_mult<=9={int((muB<=9).sum())}")
# covariance decomposition: pooled = n*(mean_mu*mean_net + cov_pop)
for tag, mu, nv in [('B', muB, nvB), ('hi', muH, nvH)]:
    cov = np.mean((mu-mu.mean())*(nv-nv.mean()))
    print(f"COVDECOMP {tag} n={len(mu)} mean_mu={mu.mean():.4f} mean_net={nv.mean():+.6f} "
          f"n*mean_mu*mean_net={len(mu)*mu.mean()*nv.mean():+.4f} n*cov_pop={len(mu)*cov:+.4f} "
          f"pooled_sum={np.sum(mu*nv):+.4f} cov_pop={cov:+.6f}")
# equal-replication counterfactuals (descriptive arithmetic, not a filter/strategy)
for tag, mu_eq in [('B-mean-mult', muB.mean()), ('hi-mean-mult', muH.mean())]:
    cf = mu_eq * usB
    print(f"EQUAL-REP {tag} mult={mu_eq:.4f} cf_pooled_sum={cf:+.4f} cf_share_of_hi_pool={cf/hi_sum:+.4f} "
          f"actual_pooled_sum={psB:+.4f} actual_share={shB_pool:.4f} excess={psB-cf:+.4f}")

print("== B TOP-K BY POOLED CONTRIBUTION (mult x net, most negative first) ==")
contrib = sorted(EVB, key=lambda x: x['mult']*x['net'])
for k in [1, 2, 3, 5, 10]:
    top = contrib[:k]; ps, us, ef = eff(top)
    print(f"BTOP{k} pooled_contrib={ps:+.4f} share_B_pool={ps/psB:+.4f} share_hi_pool={ps/hi_sum:+.4f} "
          f"uniq_sum={us:+.4f} share_B_uniq={us/usB:+.4f} share_hi_uniq={us/uniq_sum:+.4f} "
          f"mults={[x['mult'] for x in top]} years={[x['year'] for x in top]}")
for rank, x in enumerate(contrib[:10], 1):
    print(f"BEV#{rank} year={x['year']} mult={x['mult']} event_net={x['net']:+.6f} gap1={x['gap1']:+.6f} "
          f"pooled_contrib={x['mult']*x['net']:+.4f} share_B_pool={x['mult']*x['net']/psB:+.4f} "
          f"share_B_uniq={x['net']/usB:+.4f}")
# top by uniq net vs top by pooled: overlap
by_uniq = sorted(EVB, key=lambda x: x['net'])
for k in [1, 3, 5]:
    a = set(id(x) for x in contrib[:k]); b = set(id(x) for x in by_uniq[:k])
    ps, us, ef = eff(by_uniq[:k])
    print(f"BTOP-UNIQ{k} uniq_sum={us:+.4f} share_B_uniq={us/usB:+.4f} pooled_contrib={ps:+.4f} "
          f"share_B_pool={ps/psB:+.4f} overlap_with_pooled_top{k}={len(a&b)}/{k} mults={[x['mult'] for x in by_uniq[:k]]}")
for k in [1, 3, 5]:
    rest_pool = psB - sum(x['mult']*x['net'] for x in contrib[:k])
    rest_uniq = usB - sum(x['net'] for x in contrib[:k])
    print(f"BLEAVE-TOP{k}-OUT B_pool_sum={rest_pool:+.4f} share_hi_pool_denom_unchanged={rest_pool/hi_sum:+.4f} "
          f"B_uniq_sum={rest_uniq:+.4f} share_hi_uniq_denom_unchanged={rest_uniq/uniq_sum:+.4f}")

print("== B MULT BANDS (fixed descriptive bands, NOT a filter) ==")
for lo, hi_b in [(1, 9), (10, 19), (20, 29), (30, 30)]:
    evs = [x for x in EVB if lo <= x['mult'] <= hi_b]
    if not evs:
        print(f"BAND mult{lo}-{hi_b} events=0"); continue
    ps, us, ef = eff(evs)
    print(f"BAND mult{lo}-{hi_b} events={len(evs)} neg={sum(1 for x in evs if x['net']<=0)} "
          f"pooled_n={sum(x['mult'] for x in evs)} uniq_net_mean={np.mean([x['net'] for x in evs]):+.6f} "
          f"uniq_sum={us:+.4f} share_B_uniq={us/usB:+.4f} pooled_sum={ps:+.4f} share_B_pool={ps/psB:+.4f} eff={ef:.4f}")

evs = [x for x in EVB if x['mult'] >= 20]; ps, us, ef = eff(evs)
print(f"BAND mult>=20-combined events={len(evs)} neg={sum(1 for x in evs if x['net']<=0)} "
      f"pooled_n={sum(x['mult'] for x in evs)} uniq_sum={us:+.4f} share_B_uniq={us/usB:+.4f} "
      f"pooled_sum={ps:+.4f} share_B_pool={ps/psB:+.4f} eff={ef:.4f}")
print("== B BY YEAR pooled vs dedup ==")
for y in range(2021, 2027):
    evs = [x for x in EVB if x['year'] == y]
    if not evs:
        print(f"BYEAR {y} events=0"); continue
    ps, us, ef = eff(evs)
    print(f"BYEAR {y} events={len(evs)} neg={sum(1 for x in evs if x['net']<=0)} pooled_n={sum(x['mult'] for x in evs)} "
          f"mult_mean={np.mean([x['mult'] for x in evs]):.4f} mult_max={max(x['mult'] for x in evs)} "
          f"uniq_net_mean={np.mean([x['net'] for x in evs]):+.6f} uniq_sum={us:+.4f} share_hi_uniq={us/uniq_sum:+.4f} "
          f"pooled_sum={ps:+.4f} share_hi_pool={ps/hi_sum:+.4f} eff={ef:.4f}")
print("== B TWO SEGMENTS ==")
for tag, cond in [('2021-23', lambda y: y <= 2023), ('2024-26', lambda y: y >= 2024)]:
    evs = [x for x in EVB if cond(x['year'])]; ps, us, ef = eff(evs)
    print(f"BSEG {tag} events={len(evs)} pooled_n={sum(x['mult'] for x in evs)} uniq_sum={us:+.4f} "
          f"share_hi_uniq={us/uniq_sum:+.4f} share_B_uniq={us/usB:+.4f} pooled_sum={ps:+.4f} "
          f"share_hi_pool={ps/hi_sum:+.4f} share_B_pool={ps/psB:+.4f} eff={ef:.4f}")

print("== ALL B EVENTS sorted by pooled contribution ==")
cum = 0.0
for rank, x in enumerate(contrib, 1):
    cum += x['mult']*x['net']
    print(f"BALL#{rank} year={x['year']} mult={x['mult']} net={x['net']:+.6f} gap1={x['gap1']:+.6f} "
          f"pooled={x['mult']*x['net']:+.4f} cum_share_B_pool={cum/psB:+.4f}")
print("TRIALS: 0 new parameter sets (fixed 5431 B bucket, descriptive replication audit, no selection/filter); cumulative historical trials unverified")
print("formal_pass=0 (B replication-collapse audit only, no filter, freeze unchanged, no pass report)")
