#!/usr/bin/env python3
"""5421 62高换手拖累构成审计(续5412): 信号日top5%净均-0.021189的年份/入场跳空构成.
只审计不立过滤: 不选阈值(沿5412样本内p95=7.7211%固定组)、不改冻结、不报过线, formal_pass=0.
口径复用5412: 62 T信号T+1收盘买(ent=T+1), 8槽持10日, 候选>20爆发日不进槽, 30种子池化逐笔,
真换手=turn_aligned_v2.npz turn(%), 净@0.5%=毛-0.005. 断言复现5412: thr7.7211/1381/27342/
净均-0.021189/剔后篮子2.7307->3.0877.
年份: 按入场日ent年份(信号日年份差仅跨年极少数, 一并打印核对).
跳空拆分(两段, 均对数精确可加):
 (A) 入场前未捕获段 sig收盘->ent收盘: pre=P[ent]/P[sig]-1 (P为冻结裁剪复权价),
     其中开盘跳空 gap_pre=O[ent]/C[sig]-1 (原始价), 日内残差因子=(1+pre)/(1+gap_pre)-1
     (含复权/裁剪差, 吸收项). 此段买入前发生, 不进持仓收益, 只解释追高位置.
 (B) 持仓段 ent收盘->exit: gross=P[exit]/P[ent]-1,
     首夜跳空 gap1=O[ent+1]/C[ent]-1 (原始价, 已捕获), 其余段因子=(1+gross)/(1+gap1)-1
     (ent+1开盘至exit收盘, 含复权/裁剪差). log(1+gross)=log(1+gap1)+log(1+rest)逐笔恒等.
原始O/C缺失或<=0的笔跳空记nan并报缺失数, 拆分均值在有限子集上算并报子集净均与全组对照."""
import numpy as np

src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}; exec(src[:src.index('# --- stratification')], g)
o, days, syms = g['o'], g['days'], g['syms']
traded, mask, elig = g['traded'], g['mask'], g['elig']
P, luS, dnS, O, C = g['P'], g['luS'], g['dnS'], g['O'], g['C']

tz = np.load('/home/hatch/workspace/18w-work/turn_aligned_v2.npz', allow_pickle=True)
TURN = tz['turn'].astype(float)
assert list(tz['days']) == days and list(tz['syms']) == syms

# ===== 62 slot replica (同5412) =====
s, e = o['s'], o['e']
cands = [None] * len(days)
for t in range(s, e):
    if int(mask[t-1].sum()) > 20: continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cands[t] = idx
trades = []; open62 = []; fin62 = np.zeros(30)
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
            r_open = P[e, hold[j]]/P[ent[j], hold[j]] - 1
            open62.append((k, j, ent[j], hold[j], r_open)); cap[j] *= (1 + r_open)
    fin62[k] = cap.sum()
seed = np.array([x[0] for x in trades]); slot = np.array([x[1] for x in trades])
ent = np.array([x[2] for x in trades]); ext = np.array([x[3] for x in trades])
idx = np.array([x[4] for x in trades]); gross = np.array([x[5] for x in trades])
net = gross - 0.005
sig = ent - 1
turn_sig = TURN[sig, idx]
thr = float(np.percentile(turn_sig[np.isfinite(turn_sig)], 95))
hi = np.isfinite(turn_sig) & (turn_sig >= thr); lo = ~hi
print(f"REPLICA pooled={len(trades)} basket_med={np.median(fin62):.4f} thr%={thr:.4f} "
      f"hi_n={hi.sum()} hi_net_mean={net[hi].mean():+.6f} hi_net_med={np.median(net[hi]):+.6f} "
      f"rest_n={lo.sum()} rest_net_mean={net[lo].mean():+.6f}")
assert len(trades) == 27342 and hi.sum() == 1381 and abs(thr - 7.7211) < 5e-4
assert abs(net[hi].mean() - (-0.021189)) < 5e-6 and abs(np.median(fin62) - 2.7307) < 5e-4
# basket drop hi (同5412: 该笔置现金不补位)
vals = []
for k in range(30):
    tot = 0.0
    for j in range(8):
        sel = (seed == k) & (slot == j) & ~hi
        v = (1/8) * float(np.prod(1 + gross[sel] - 0.005)) if sel.any() else 1/8
        for (kk, jj, ee, ii, rr) in open62:
            if kk == k and jj == j and not (np.isfinite(TURN[ee-1, ii]) and TURN[ee-1, ii] >= thr):
                v *= (1 + rr)
        tot += v
    vals.append(tot)
vals = np.array(vals)
print(f"BASKET-DROP top5% med={np.median(vals):.4f} per_seed_diff_med={np.median(vals-fin62):+.4f} "
      f"seeds_drop_gt_base={int((vals>fin62).sum())}/30")
assert abs(np.median(vals) - 3.0877) < 5e-4

# ===== gap segments =====
def raw_gap(num_t, den_t):
    a, b = O[num_t, idx], C[den_t, idx]
    ok = np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0)
    out = np.full(len(idx), np.nan); out[ok] = a[ok]/b[ok] - 1
    return out
pre = P[ent, idx]/P[sig, idx] - 1                 # sig close -> ent close (not captured)
gap_pre = raw_gap(ent, sig)                       # ent open vs sig close
intra_pre = (1 + pre)/(1 + gap_pre) - 1           # residual incl adj/clip
gap1 = raw_gap(ent + 1, ent)                      # first overnight after entry close (captured)
rest_seg = (1 + gross)/(1 + gap1) - 1             # ent+1 open -> exit close residual
for nm, x in [('gap_pre', gap_pre), ('gap1', gap1)]:
    print(f"GAPMISS {nm} hi_missing={int((hi & ~np.isfinite(x)).sum())}/{hi.sum()} "
          f"rest_missing={int((lo & ~np.isfinite(x)).sum())}/{lo.sum()}")
# log identity check on finite
m = np.isfinite(gap1)
assert np.max(np.abs(np.log1p(gross[m]) - np.log1p(gap1[m]) - np.log1p(rest_seg[m]))) < 1e-12

def decomp(tag, sel):
    mm = sel & np.isfinite(gap1) & np.isfinite(gap_pre)
    print(f"DECOMP {tag} n={sel.sum()} finite_n={mm.sum()} turn_med%={np.median(turn_sig[sel]):.4f} "
          f"net_mean={net[sel].mean():+.6f} net_mean_finite={net[mm].mean():+.6f} "
          f"pre_mean={pre[mm].mean():+.6f} pre_med={np.median(pre[mm]):+.6f} "
          f"gap_pre_mean={gap_pre[mm].mean():+.6f} gap_pre_med={np.median(gap_pre[mm]):+.6f} "
          f"intra_pre_mean={intra_pre[mm].mean():+.6f} "
          f"gap1_mean={gap1[mm].mean():+.6f} gap1_med={np.median(gap1[mm]):+.6f} "
          f"rest_seg_mean={rest_seg[mm].mean():+.6f} rest_seg_med={np.median(rest_seg[mm]):+.6f} "
          f"log_gross_mean={np.log1p(gross[mm]).mean():+.6f} log_gap1_mean={np.log1p(gap1[mm]).mean():+.6f} "
          f"log_rest_mean={np.log1p(rest_seg[mm]).mean():+.6f} "
          f"gap1_neg_frac={(gap1[mm]<0).mean():.4f} pre_pos_frac={(pre[mm]>0).mean():.4f}")
decomp('hi_top5', hi); decomp('rest', lo); decomp('all', np.ones(len(idx), bool))

# ===== year composition (entry year) =====
yr = np.array([int(days[t][:4]) for t in ent]); yr_sig = np.array([int(days[t][:4]) for t in sig])
print(f"YEAR basis entry; sig_year_differs_n={int((yr!=yr_sig).sum())} (hi {int((hi&(yr!=yr_sig)).sum())})")
hi_net_sum = net[hi].sum()
for y in range(2021, 2027):
    sy = yr == y; hy = hi & sy; ly = lo & sy
    uniq = len(set(zip(ent[hy].tolist(), idx[hy].tolist())))
    print(f"YEAR {y} all_n={sy.sum()} hi_n={hy.sum()} hi_share_of_year={hy.sum()/sy.sum():.4f} "
          f"hi_share_of_hi={hy.sum()/hi.sum():.4f} hi_uniq_ent_stock={uniq} "
          f"hi_turn_med%={np.median(turn_sig[hy]):.4f} hi_net_mean={net[hy].mean():+.6f} "
          f"hi_net_med={np.median(net[hy]):+.6f} hi_win={(net[hy]>0).mean():.4f} "
          f"hi_net_sum={net[hy].sum():+.4f} hi_netsum_share_of_hi={net[hy].sum()/hi_net_sum:+.4f} "
          f"rest_net_mean={net[ly].mean():+.6f} diff_hi_minus_rest={net[hy].mean()-net[ly].mean():+.6f}")
    decomp(f'hi_{y}', hy)
# half split for context
for tag, sy in [('2021-23', yr <= 2023), ('2024-26', yr >= 2024)]:
    hy, ly = hi & sy, lo & sy
    print(f"HALF {tag} hi_n={hy.sum()} hi_net_mean={net[hy].mean():+.6f} hi_net_sum={net[hy].sum():+.4f} "
          f"share_of_hi_netsum={net[hy].sum()/hi_net_sum:+.4f} rest_net_mean={net[ly].mean():+.6f}")

# ===== within-hi buckets: pre-entry move & first-night gap (descriptive, fixed edges) =====
for nm, x, edges in [('pre', pre, [-np.inf, -0.03, 0.0, 0.03, 0.06, np.inf]),
                     ('gap_pre', gap_pre, [-np.inf, -0.02, 0.0, 0.02, 0.05, np.inf]),
                     ('gap1', gap1, [-np.inf, -0.03, -0.01, 0.0, 0.01, 0.03, np.inf])]:
    for a, b in zip(edges[:-1], edges[1:]):
        sel = hi & np.isfinite(x) & (x > a) & (x <= b) if np.isfinite(a) else hi & np.isfinite(x) & (x <= b)
        if sel.sum() == 0: continue
        print(f"BUCKET hi {nm} ({a:+.2f},{b:+.2f}] n={sel.sum()} share={sel.sum()/hi.sum():.4f} "
              f"net_mean={net[sel].mean():+.6f} net_med={np.median(net[sel]):+.6f} win={(net[sel]>0).mean():.4f} "
              f"net_sum={net[sel].sum():+.4f}")
# correlation within hi / all
def spear(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    rx = np.argsort(np.argsort(x[m])).astype(float); ry = np.argsort(np.argsort(y[m])).astype(float)
    return float(np.corrcoef(rx, ry)[0, 1])
for nm, x in [('turn_sig', turn_sig), ('pre', pre), ('gap_pre', gap_pre), ('gap1', gap1)]:
    print(f"CORR {nm}_vs_net spearman hi={spear(x[hi], net[hi]):+.4f} all={spear(x, net):+.4f} "
          f"pearson hi={float(np.corrcoef(x[hi][np.isfinite(x[hi])], net[hi][np.isfinite(x[hi])])[0,1]):+.4f}")
# exit horizon check
print(f"HOLD days ent->exit hi med={np.median(ext[hi]-ent[hi]):.0f} max={int((ext[hi]-ent[hi]).max())} "
      f"deferred_gt10={int(((ext-ent)>10)[hi].sum())}/{hi.sum()} rest_deferred={int(((ext-ent)>10)[lo].sum())}/{lo.sum()}")
# ===== dedup unique (ent,stock) events: pooled seeds repeat same event =====
from collections import Counter
cnt = Counter(zip(ent[hi].tolist(), idx[hi].tolist()))
seen = {}; 
for n in np.where(hi)[0]:
    seen.setdefault((int(ent[n]), int(idx[n])), n)
uniq_n = np.array(sorted(seen.values()))
print(f"DEDUP hi unique_events={len(uniq_n)} pooled={hi.sum()} dup_mult_med={np.median(list(cnt.values())):.0f} "
      f"dup_mult_max={max(cnt.values())} uniq_net_mean={net[uniq_n].mean():+.6f} uniq_net_med={np.median(net[uniq_n]):+.6f} "
      f"uniq_win={(net[uniq_n]>0).mean():.4f} gap1_min={np.nanmin(gap1[hi]):+.6f} gap1_max={np.nanmax(gap1[hi]):+.6f} "
      f"gap1_rest_max={np.nanmax(gap1[lo]):+.6f} pre_max={pre[hi].max():+.6f}")
decomp('hi_uniq', np.isin(np.arange(len(idx)), uniq_n))
for y in range(2021, 2027):
    sel = uniq_n[yr[uniq_n] == y]
    if len(sel): print(f"DEDUP-YEAR {y} uniq_n={len(sel)} net_mean={net[sel].mean():+.6f} net_med={np.median(net[sel]):+.6f} win={(net[sel]>0).mean():.4f}")
top = sorted(cnt.items(), key=lambda kv: -kv[1])[:8]
for (ee, ii), c in top:
    n = seen[(ee, ii)]
    print(f"DEDUP-TOP ent={days[ee]} sym={syms[ii]} pooled_copies={c} turn_sig%={turn_sig[n]:.4f} net={net[n]:+.6f} pre={pre[n]:+.6f} gap1={gap1[n]:+.6f}")
print("TRIALS: 0 new parameter sets (fixed 5412 top5% group, descriptive year/gap decomposition, fixed bucket edges, no selection); cumulative historical trials unverified")
print("formal_pass=0 (drag-composition audit only, no filter, freeze unchanged, no pass report)")
