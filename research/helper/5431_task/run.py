#!/usr/bin/env python3
"""5431 62中等负跳空两档构成审计(续5426): 只审计不立过滤, formal_pass=0.
口径复用5426/5421/5412: 62 T信号T+1收盘买(ent=T+1), 8槽持10日, 候选>20爆发日不进槽,
30种子池化逐笔, 信号日换手>=样本p95 7.7211%为top5%高换手组(hi), 净@0.5%=毛-0.005.
gap1=入场收盘->次日开盘(原始价,已捕获). 本项只拆5426固定档中中等负跳空两档
A=(-0.03,-0.01], B=(-0.01,0], 合并M=A+B: 逐年/两段构成(池化+去重唯一事件),
事件集中度(Top-k事件占合并净和)、复制倍数分布、事件级净收益分布.
份额分母: 池化=hi全组净和; 去重=hi唯一事件净和. 年份按入场日.
断言复现5426: hi 1381/108事件/净均-0.021189/净和-29.2619; A 392笔28事件份额0.5963;
B 479笔36事件份额0.5373; 合并871笔64事件份额1.1336."""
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
rest_seg = (1 + gross)/(1 + gap1) - 1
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

# unique events within hi; each event has single gap1/net (same ent,stock) - verify
ev = {}
for n in np.where(hi)[0]:
    ev.setdefault((int(ent[n]), int(idx[n])), []).append(n)
assert len(ev) == 108
for key, ns in ev.items():
    assert np.allclose(net[ns], net[ns[0]]) and np.allclose(gap1[ns], gap1[ns[0]])
uniq_n = np.array(sorted(v[0] for v in ev.values()))
uniq_sum = net[uniq_n].sum()
mult = {key: len(v) for key, v in ev.items()}
print(f"UNIQ hi_events=108 uniq_net_mean={net[uniq_n].mean():+.6f} uniq_net_sum={uniq_sum:+.4f} "
      f"mult_med={np.median(list(mult.values())):.1f} mult_max={max(mult.values())}")
assert abs(uniq_sum - (-1.8169)) < 5e-4

def line(tag, sel, denom):
    """sel: boolean over pooled trades. denom: net-sum denominator for share."""
    if sel.sum() == 0:
        print(f"{tag} n=0 uniq=0"); return
    u = len(set(zip(ent[sel].tolist(), idx[sel].tolist())))
    print(f"{tag} n={sel.sum()} uniq={u} net_mean={net[sel].mean():+.6f} net_med={np.median(net[sel]):+.6f} "
          f"win={(net[sel]>0).mean():.4f} net_sum={net[sel].sum():+.4f} share_of_denom={net[sel].sum()/denom:+.4f} "
          f"gap1_mean={gap1[sel].mean():+.6f} log_gap1={np.log1p(gap1[sel]).mean():+.6f} "
          f"log_rest={np.log1p(rest_seg[sel]).mean():+.6f} log_gross={np.log1p(gross[sel]).mean():+.6f}")

print("== TWO BUCKETS pooled (denom=hi net_sum) ==")
line('BUCKET A(-0.03,-0.01]', A, hi_sum)
line('BUCKET B(-0.01,0]', B, hi_sum)
line('BUCKET M(-0.03,0]', M, hi_sum)
shA, shB, shM = net[A].sum()/hi_sum, net[B].sum()/hi_sum, net[M].sum()/hi_sum
print(f"SHARES A={shA:.4f} B={shB:.4f} A+B={shA+shB:.4f} M={shM:.4f}")
assert A.sum() == 392 and B.sum() == 479 and M.sum() == 871
assert abs(shA - 0.5963) < 5e-4 and abs(shB - 0.5373) < 5e-4 and abs(shM - 1.1336) < 5e-4
assert abs(net[A].sum() - (-17.4494)) < 5e-4 and abs(net[B].sum() - (-15.7230)) < 5e-4

# dedup versions: boolean over pooled restricted to uniq representatives
is_uniq = np.zeros(len(idx), bool); is_uniq[uniq_n] = True
print("== TWO BUCKETS dedup (denom=uniq net_sum) ==")
line('UNIQ A', A & is_uniq, uniq_sum)
line('UNIQ B', B & is_uniq, uniq_sum)
line('UNIQ M', M & is_uniq, uniq_sum)
assert (A & is_uniq).sum() == 28 and (B & is_uniq).sum() == 36 and (M & is_uniq).sum() == 64
print(f"UNIQ-SHARES A={net[A&is_uniq].sum()/uniq_sum:.4f} B={net[B&is_uniq].sum()/uniq_sum:.4f} "
      f"M={net[M&is_uniq].sum()/uniq_sum:.4f}")

print("== BY YEAR pooled M (share_of_hi_total / share_of_M / share_of_hi_that_year) ==")
for y in range(2021, 2027):
    sel, hy = M & (yr == y), hi & (yr == y)
    if sel.sum():
        u = len(set(zip(ent[sel].tolist(), idx[sel].tolist())))
        print(f"YEAR {y} M n={sel.sum()} uniq={u} hi_n={hy.sum()} hi_uniq={len(set(zip(ent[hy].tolist(),idx[hy].tolist())))} "
              f"net_mean={net[sel].mean():+.6f} net_med={np.median(net[sel]):+.6f} win={(net[sel]>0).mean():.4f} "
              f"net_sum={net[sel].sum():+.4f} share_hi_total={net[sel].sum()/hi_sum:+.4f} "
              f"share_M={net[sel].sum()/net[M].sum():+.4f} share_hi_year={net[sel].sum()/net[hy].sum():+.4f} "
              f"hi_year_net_sum={net[hy].sum():+.4f} log_gap1={np.log1p(gap1[sel]).mean():+.6f} "
              f"log_rest={np.log1p(rest_seg[sel]).mean():+.6f}")
    for nm, S in [('A', A), ('B', B)]:
        s2 = S & (yr == y)
        if s2.sum():
            u2 = len(set(zip(ent[s2].tolist(), idx[s2].tolist())))
            print(f"YEAR {y} {nm} n={s2.sum()} uniq={u2} net_mean={net[s2].mean():+.6f} "
                  f"net_sum={net[s2].sum():+.4f} share_hi_total={net[s2].sum()/hi_sum:+.4f} "
                  f"share_M={net[s2].sum()/net[M].sum():+.4f}")
        else:
            print(f"YEAR {y} {nm} n=0 uniq=0")

print("== BY YEAR dedup M (share_of_uniq_total / share_of_uniq_M) ==")
for y in range(2021, 2027):
    sel = M & is_uniq & (yr == y)
    if sel.sum():
        print(f"YEAR-UNIQ {y} M uniq={sel.sum()} net_mean={net[sel].mean():+.6f} net_med={np.median(net[sel]):+.6f} "
              f"win={(net[sel]>0).mean():.4f} net_sum={net[sel].sum():+.4f} "
              f"share_uniq_total={net[sel].sum()/uniq_sum:+.4f} share_uniq_M={net[sel].sum()/net[M&is_uniq].sum():+.4f} "
              f"log_gap1={np.log1p(gap1[sel]).mean():+.6f} log_rest={np.log1p(rest_seg[sel]).mean():+.6f}")
    else:
        print(f"YEAR-UNIQ {y} M uniq=0")

print("== TWO SEGMENTS pooled+dedup M ==")
for tag, sy in [('2021-23', yr <= 2023), ('2024-26', yr >= 2024)]:
    line(f'SEG {tag} M pooled', M & sy, hi_sum)
    print(f"SEG {tag} M pooled share_M={net[M&sy].sum()/net[M].sum():+.4f}")
    line(f'SEG {tag} M uniq', M & sy & is_uniq, uniq_sum)
    print(f"SEG {tag} M uniq share_uniq_M={net[M&sy&is_uniq].sum()/net[M&is_uniq].sum():+.4f}")

# event-level composition of M
evM = [(key, mult[key], net[ev[key][0]], gap1[ev[key][0]], int(days[key[0]][:4]))
       for key in ev if -0.03 < gap1[ev[key][0]] <= 0.0]
assert len(evM) == 64 and sum(x[1] for x in evM) == 871
# pooled contribution per event = mult * event net
contrib = sorted(evM, key=lambda x: x[1] * x[2])  # most negative first
Msum = net[M].sum()
print("== EVENT CONCENTRATION (pooled contribution = mult x event net; denom=M net_sum) ==")
for k in [1, 3, 5, 10, 20]:
    top = sum(x[1]*x[2] for x in contrib[:k])
    print(f"TOP{k} pooled_contrib={top:+.4f} share_M={top/Msum:+.4f} share_hi={top/hi_sum:+.4f}")
for rank, (key, mu, nv, gv, yv) in enumerate(contrib[:10], 1):
    print(f"EV#{rank} year={yv} mult={mu} event_net={nv:+.6f} gap1={gv:+.6f} "
          f"pooled_contrib={mu*nv:+.4f} share_M={mu*nv/Msum:+.4f}")
pos = [x for x in evM if x[2] > 0]; neg = [x for x in evM if x[2] <= 0]
print(f"EVENTS M total=64 neg={len(neg)} pos={len(pos)} "
      f"neg_pooled_contrib={sum(x[1]*x[2] for x in neg):+.4f} pos_pooled_contrib={sum(x[1]*x[2] for x in pos):+.4f} "
      f"neg_uniq_sum={sum(x[2] for x in neg):+.4f} pos_uniq_sum={sum(x[2] for x in pos):+.4f}")
ev_net = np.array([x[2] for x in evM]); ev_mult = np.array([x[1] for x in evM])
print(f"EVENT-NET quantiles p10={np.percentile(ev_net,10):+.6f} p25={np.percentile(ev_net,25):+.6f} "
      f"med={np.median(ev_net):+.6f} p75={np.percentile(ev_net,75):+.6f} p90={np.percentile(ev_net,90):+.6f} "
      f"min={ev_net.min():+.6f} max={ev_net.max():+.6f}")
print(f"MULT M events med={np.median(ev_mult):.1f} mean={ev_mult.mean():.4f} max={ev_mult.max()} "
      f"dist={sorted(Counter(ev_mult.tolist()).items())}")
# multiplicity vs rest of hi
evR = [mult[key] for key in ev if not (-0.03 < gap1[ev[key][0]] <= 0.0)]
print(f"MULT rest-of-hi events n={len(evR)} med={np.median(evR):.1f} mean={np.mean(evR):.4f} max={max(evR)}")
# per-bucket event concentration
for nm, lo_e, hi_e in [('A', -0.03, -0.01), ('B', -0.01, 0.0)]:
    evX = sorted([x for x in evM if lo_e < x[3] <= hi_e], key=lambda x: x[1]*x[2])
    bsum = sum(x[1]*x[2] for x in evX)
    print(f"BUCKET-EV {nm} events={len(evX)} neg={sum(1 for x in evX if x[2]<=0)} "
          f"top1_share_bucket={evX[0][1]*evX[0][2]/bsum:+.4f} "
          f"top3_share_bucket={sum(x[1]*x[2] for x in evX[:3])/bsum:+.4f} "
          f"top5_share_bucket={sum(x[1]*x[2] for x in evX[:5])/bsum:+.4f} "
          f"mult_med={np.median([x[1] for x in evX]):.1f}")
# leave-top-out sensitivity (descriptive only)
for k in [1, 3, 5]:
    rest_sum = Msum - sum(x[1]*x[2] for x in contrib[:k])
    print(f"LEAVE-TOP{k}-OUT M_net_sum={rest_sum:+.4f} share_hi={rest_sum/hi_sum:+.4f}")
print("TRIALS: 0 new parameter sets (fixed 5426 buckets, descriptive composition audit, no selection/filter); cumulative historical trials unverified")
print("formal_pass=0 (two-bucket composition audit only, no filter, freeze unchanged, no pass report)")
