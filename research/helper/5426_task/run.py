#!/usr/bin/env python3
"""5426 62高换手首夜跳空构成审计(续5421): 只审计不立过滤, formal_pass=0.
口径复用5421/5412: 62 T信号T+1收盘买(ent=T+1), 8槽持10日, 候选>20爆发日不进槽,
30种子池化逐笔, 信号日换手>=样本p95 7.7211%为top5%高换手组, 净@0.5%=毛-0.005.
定义澄清(与5421一致): 5421中占log拖累约62%的"首夜跳空"gap1=入场日收盘->入场次日开盘
(原始价, 已捕获, 属持仓收益); 信号收盘->入场开盘是gap_pre(入场前未捕获, 不进持仓收益),
本项两段都报, 不混同. 持仓分解: log(1+gross)=log(1+gap1)+log(1+rest_seg),
rest_seg=(1+gross)/(1+gap1)-1(入场次日开盘->离场收盘, 含复权/裁剪差);
算术分解: gross=gap1+rest_seg+gap1*rest_seg.
分档固定写明(不扫阈值): gap1与gap_pre同用 (-inf,-0.03],(-0.03,-0.01],(-0.01,0],(0,0.01],(0.01,+inf).
年份按入场日ent年份. 断言复现5421: thr7.7211/1381/27342/净均-0.021189/log gap1 -0.012621/
log gross -0.020304/占比约62%/唯一事件108."""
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
ent = np.array([x[2] for x in trades]); ext = np.array([x[3] for x in trades])
idx = np.array([x[4] for x in trades]); gross = np.array([x[5] for x in trades])
net = gross - 0.005; sig = ent - 1
turn_sig = TURN[sig, idx]
thr = float(np.percentile(turn_sig[np.isfinite(turn_sig)], 95))
hi = np.isfinite(turn_sig) & (turn_sig >= thr); lo = ~hi
print(f"REPLICA pooled={len(trades)} basket_med={np.median(fin62):.4f} thr%={thr:.4f} "
      f"hi_n={hi.sum()} hi_net_mean={net[hi].mean():+.6f} hi_net_med={np.median(net[hi]):+.6f} "
      f"rest_n={lo.sum()} rest_net_mean={net[lo].mean():+.6f}")
assert len(trades) == 27342 and hi.sum() == 1381 and abs(thr - 7.7211) < 5e-4
assert abs(net[hi].mean() - (-0.021189)) < 5e-6 and abs(np.median(fin62) - 2.7307) < 5e-4

def raw_gap(num_t, den_t):
    a, b = O[num_t, idx], C[den_t, idx]
    ok = np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0)
    out = np.full(len(idx), np.nan); out[ok] = a[ok]/b[ok] - 1
    return out
pre = P[ent, idx]/P[sig, idx] - 1
gap_pre = raw_gap(ent, sig)          # 信号收盘->入场开盘, 未捕获
gap1 = raw_gap(ent + 1, ent)         # 入场收盘->次日开盘, 首夜跳空(已捕获)
rest_seg = (1 + gross)/(1 + gap1) - 1
cross = gap1 * rest_seg
for nm, x in [('gap_pre', gap_pre), ('gap1', gap1)]:
    print(f"GAPMISS {nm} hi_missing={int((hi & ~np.isfinite(x)).sum())}/{hi.sum()} "
          f"rest_missing={int((lo & ~np.isfinite(x)).sum())}/{lo.sum()}")
m = np.isfinite(gap1)
assert np.max(np.abs(np.log1p(gross[m]) - np.log1p(gap1[m]) - np.log1p(rest_seg[m]))) < 1e-12
assert np.max(np.abs(gross[m] - gap1[m] - rest_seg[m] - cross[m])) < 1e-12

yr = np.array([int(days[t][:4]) for t in ent])
uniq_of = {}
for n in np.where(hi)[0]:
    uniq_of.setdefault((int(ent[n]), int(idx[n])), n)
uniq_n = np.array(sorted(uniq_of.values()))
assert len(uniq_n) == 108

def share(a, b):
    return a/b if b != 0 else float('nan')

def decomp(tag, sel):
    mm = sel & np.isfinite(gap1) & np.isfinite(gap_pre)
    uniq = len(set(zip(ent[sel].tolist(), idx[sel].tolist()))) if sel.sum() else 0
    lg, l1, lr = np.log1p(gross[mm]).mean(), np.log1p(gap1[mm]).mean(), np.log1p(rest_seg[mm]).mean()
    print(f"DECOMP {tag} n={sel.sum()} uniq_events={uniq} finite_n={mm.sum()} "
          f"net_mean={net[sel].mean():+.6f} net_med={np.median(net[sel]):+.6f} win={(net[sel]>0).mean():.4f} "
          f"net_sum={net[sel].sum():+.4f} gross_mean={gross[mm].mean():+.6f} "
          f"gap1_mean={gap1[mm].mean():+.6f} gap1_med={np.median(gap1[mm]):+.6f} "
          f"rest_mean={rest_seg[mm].mean():+.6f} rest_med={np.median(rest_seg[mm]):+.6f} "
          f"cross_mean={cross[mm].mean():+.6f} "
          f"log_gross={lg:+.6f} log_gap1={l1:+.6f} log_rest={lr:+.6f} "
          f"log_gap1_share_of_log_gross={share(l1,lg):+.4f} log_rest_share={share(lr,lg):+.4f} "
          f"gap_pre_mean={gap_pre[mm].mean():+.6f} gap_pre_med={np.median(gap_pre[mm]):+.6f} "
          f"pre_mean={pre[mm].mean():+.6f} gap1_neg_frac={(gap1[mm]<0).mean():.4f}")
    return lg, l1, lr

lg, l1, lr = decomp('hi_top5', hi)
decomp('rest', lo)
decomp('hi_uniq', np.isin(np.arange(len(idx)), uniq_n))
# 5421 consistency
assert abs(l1 - (-0.012621)) < 5e-6 and abs(lg - (-0.020304)) < 5e-6 and abs(lr - (-0.007683)) < 5e-6
print(f"CHECK5421 log_gap1_share={l1/lg:.4f} (5421 about 0.62) hi_net_mean={net[hi].mean():+.6f} uniq={len(uniq_n)}")

print("YEAR basis entry")
for y in range(2021, 2027):
    decomp(f'hi_{y}', hi & (yr == y))
    decomp(f'hi_uniq_{y}', np.isin(np.arange(len(idx)), uniq_n[yr[uniq_n] == y]))
for tag, sy in [('2021-23', yr <= 2023), ('2024-26', yr >= 2024)]:
    decomp(f'hi_{tag}', hi & sy)

EDGES = [-np.inf, -0.03, -0.01, 0.0, 0.01, np.inf]
print("BUCKET-EDGES fixed (-inf,-0.03],(-0.03,-0.01],(-0.01,0],(0,0.01],(0.01,+inf) for gap1 and gap_pre")
hi_net_sum = net[hi].sum()
for nm, x in [('gap1', gap1), ('gap_pre', gap_pre)]:
    for a, b in zip(EDGES[:-1], EDGES[1:]):
        sel = hi & np.isfinite(x) & (x <= b) if not np.isfinite(a) else hi & np.isfinite(x) & (x > a) & (x <= b)
        if sel.sum() == 0:
            print(f"BUCKET hi {nm} ({a:+.2f},{b:+.2f}] n=0"); continue
        uniq = len(set(zip(ent[sel].tolist(), idx[sel].tolist())))
        print(f"BUCKET hi {nm} ({a:+.2f},{b:+.2f}] n={sel.sum()} share={sel.sum()/hi.sum():.4f} uniq_events={uniq} "
              f"net_mean={net[sel].mean():+.6f} net_med={np.median(net[sel]):+.6f} win={(net[sel]>0).mean():.4f} "
              f"net_sum={net[sel].sum():+.4f} net_sum_share_of_hi={net[sel].sum()/hi_net_sum:+.4f} "
              f"{nm}_mean={x[sel].mean():+.6f} {nm}_med={np.median(x[sel]):+.6f} "
              f"gap1_mean={gap1[sel].mean():+.6f} log_gap1={np.log1p(gap1[sel]).mean():+.6f} "
              f"rest_mean={rest_seg[sel].mean():+.6f} log_rest={np.log1p(rest_seg[sel]).mean():+.6f} "
              f"log_gross={np.log1p(gross[sel]).mean():+.6f} gap_pre_mean={gap_pre[sel].mean():+.6f}")
# dedup buckets gap1
for a, b in zip(EDGES[:-1], EDGES[1:]):
    sel = uniq_n[(gap1[uniq_n] <= b)] if not np.isfinite(a) else uniq_n[(gap1[uniq_n] > a) & (gap1[uniq_n] <= b)]
    if len(sel):
        print(f"BUCKET-UNIQ hi gap1 ({a:+.2f},{b:+.2f}] uniq_n={len(sel)} share={len(sel)/len(uniq_n):.4f} "
              f"net_mean={net[sel].mean():+.6f} gap1_mean={gap1[sel].mean():+.6f} log_gap1={np.log1p(gap1[sel]).mean():+.6f} "
              f"log_rest={np.log1p(rest_seg[sel]).mean():+.6f} log_gross={np.log1p(gross[sel]).mean():+.6f}")
print("TRIALS: 0 new parameter sets (fixed 5421 top5% group, fixed bucket edges, descriptive decomposition, no selection/filter); cumulative historical trials unverified")
print("formal_pass=0 (gap-composition audit only, no filter, freeze unchanged, no pass report)")
