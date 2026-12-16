#!/usr/bin/env python3
"""5412 换手率分组拆分: 检验62/548/632收益是否集中于极端高换手票, 只审计不立过滤.
真换手字段: ~/workspace/18w-work/turn_aligned_v2.npz 的 turn (1500x3446, 与冻结面板同网格),
来源链: 27_rebuild_universe.py 自本地 daily_bs.parquet(baostock) 的 turn 列对齐重建, 单位=换手率%.
(5353称本地无真换手系漏查此文件; 本项核覆盖率并与 data-3y csv 的 turnover 列交叉核对.)
时点: 主读数=入场前一交易日换手(62即信号日T=ent-1; 548/632 en-1, 入场开盘前已知);
辅读数=入场日全天换手(62收盘买近似同刻、548/632开盘买属未来信息, 仅审计不可事前用).
分组: 样本内五分位 + 极端组 top5%/top10%(>=样本p95/p90) vs 其余; 切点含全样本信息, 不可作事前过滤.
样本: 62=30种子池化逐笔(持10日, 含种子重复); 548/632=全部可买事件(持5日, 非篮子选中).
净收益@0.5% = 毛收益-0.005(加性, 同5353). 剔极端组篮子终值=同一种子原篮子去掉极端组
成交笔(该笔因子置1/该槽该笔置现金, 其余成交不变, 不补位不重选), 30种子中位; 缺失换手笔保留.
冻结口径复用5200(62)/18w-work 548/632 build(5); formal_pass=0, 不改冻结不报过线."""
import numpy as np, pandas as pd

def ranks(x):
    return np.argsort(np.argsort(x)).astype(float)
def spear(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    return float(np.corrcoef(ranks(x[m]), ranks(y[m]))[0, 1]), int(m.sum())
def stat(tag, x, gross):
    m = np.isfinite(x); xx, gg = x[m], gross[m]
    print(f"[{tag}] n={len(xx)}/{len(x)} missing={len(x)-len(xx)} turn% p10={np.percentile(xx,10):.4f} "
          f"p50={np.percentile(xx,50):.4f} p90={np.percentile(xx,90):.4f} p95={np.percentile(xx,95):.4f} "
          f"max={xx.max():.4f} spearman_vs_gross={spear(xx,gg)[0]:+.4f} "
          f"net_mean@0.5%={gg.mean()-0.005:+.6f} net_med@0.5%={np.median(gg)-0.005:+.6f}")
    return m
def quintile(tag, x, gross):
    m = np.isfinite(x); xx, gg = x[m], gross[m]
    qs = np.percentile(xx, [20, 40, 60, 80])
    grp = np.searchsorted(qs, xx, side='left')
    print(f"QUINTILE {tag} cuts%=" + " ".join(f"{q:.4f}" for q in qs))
    for g in range(5):
        sel = grp == g; v = gg[sel]
        print(f"  q{g+1} n={sel.sum()} turn_med%={np.median(xx[sel]):.4f} net_mean@0.5%={v.mean()-0.005:+.6f} "
              f"net_med@0.5%={np.median(v)-0.005:+.6f} win@0.5%={(v>0.005).mean():.4f}")
def extreme(tag, x, gross):
    """return dict pct->(threshold, extreme_mask_on_full_x)"""
    out = {}
    m = np.isfinite(x); xx, gg = x[m], gross[m]
    tot_net = (gg - 0.005).sum()
    for pct in (95, 90):
        thr = float(np.percentile(xx, pct))
        hi = xx >= thr; lo = ~hi
        share = (gg[hi] - 0.005).sum() / tot_net if tot_net != 0 else np.nan
        print(f"EXTREME {tag} top{100-pct}% thr%={thr:.4f} "
              f"hi n={hi.sum()}({hi.mean():.4f}) turn_med%={np.median(xx[hi]):.4f} net_mean@0.5%={gg[hi].mean()-0.005:+.6f} "
              f"net_med@0.5%={np.median(gg[hi])-0.005:+.6f} win@0.5%={(gg[hi]>0.005).mean():.4f} net_sum_share={share:+.4f} | "
              f"rest n={lo.sum()} turn_med%={np.median(xx[lo]):.4f} net_mean@0.5%={gg[lo].mean()-0.005:+.6f} "
              f"net_med@0.5%={np.median(gg[lo])-0.005:+.6f} win@0.5%={(gg[lo]>0.005).mean():.4f}")
        full = np.zeros(len(x), bool); full[np.where(m)[0][hi]] = True
        out[pct] = (thr, full)
    return out

# ===== 62 engine (5200, prints panel/replica/seg/year/weekly) =====
src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}; exec(src[:src.index('# --- stratification')], g)
o, days, syms = g['o'], g['days'], g['syms']
traded, mask, elig = g['traded'], g['mask'], g['elig']

# ===== true turnover field + coverage =====
tz = np.load('/home/hatch/workspace/18w-work/turn_aligned_v2.npz', allow_pickle=True)
TURN = tz['turn'].astype(float)
assert list(tz['days']) == days and list(tz['syms']) == syms, "turn grid mismatch"
fin = np.isfinite(TURN)
print(f"TURN field turn_aligned_v2.npz shape={TURN.shape} finite={fin.sum()}/{TURN.size}({fin.mean():.4f}) "
      f"zero={int((TURN==0).sum())} neg={int((TURN<0).sum())}")
print(f"TURN coverage among traded(C finite&V>0): {fin[traded].mean():.4f} n_traded={int(traded.sum())} "
      f"missing_traded={int((traded&~fin).sum())}")
for y in range(2020, 2027):
    rows = np.array([d.startswith(str(y)) for d in days])
    if rows.sum() == 0: continue
    sub_t, sub_f = traded[rows], fin[rows]
    vals = TURN[rows][sub_t & sub_f]
    print(f"TURN year {y} days={int(rows.sum())} traded_cov={sub_f[sub_t].mean():.4f} "
          f"turn%_traded p50={np.percentile(vals,50):.4f} p90={np.percentile(vals,90):.4f} p99={np.percentile(vals,99):.4f}")
# cross-check vs data-3y csv turnover (overlap period; same local_v2_cache origin possible, independence unverified)
df = pd.read_csv('/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz',
                 usecols=['date', 'code', 'turnover', 'source'])
df = df[df['turnover'].notna() & df['date'].isin(set(days))]
didx = {d: i for i, d in enumerate(days)}; sidx = {s[-6:]: i for i, s in enumerate(syms)}
ti = df['date'].map(didx).to_numpy(); si = df['code'].astype(str).str.zfill(6).map(sidx)
ok = si.notna().to_numpy(); ti, si = ti[ok], si[ok].astype(int).to_numpy()
a = TURN[ti, si]; b = df['turnover'].to_numpy()[ok]
both = np.isfinite(a)
print(f"TURN xcheck data-3y turnover: overlap_rows={len(b)} both_finite={int(both.sum())} "
      f"csv_only={int((~both).sum())} exact_eq_frac={float((a[both]==b[both]).mean()):.4f} "
      f"median_abs_diff={float(np.median(np.abs(a[both]-b[both]))):.6f} "
      f"p99_abs_diff={float(np.percentile(np.abs(a[both]-b[both]),99)):.6f} corr={float(np.corrcoef(a[both],b[both])[0,1]):.6f}")
del df

# ===== 62 slot replica (collect slot id for drop-extreme basket) =====
P, luS, dnS = g['P'], g['luS'], g['dnS']
s, e = o['s'], o['e']
cands = [None] * len(days)
for t in range(s, e):
    if int(mask[t-1].sum()) > 20: continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cands[t] = idx
trades62 = []  # seed, slot, ent, exit, i, r (closed)
open62 = []  # seed, slot, ent, i, r_open (still holding at e, marked in engine fin)
fin62 = np.zeros(30)
for k in range(30):
    rng = np.random.default_rng(k); cap = np.full(8, 1/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8
    for t in range(s, e+1):
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                r = P[t, i]/P[ent[j], i] - 1; cap[j] *= (1 + r - 0.005); hold[j] = -1
                trades62.append((k, j, ent[j], t, i, r))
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
seed = np.array([x[0] for x in trades62]); slot = np.array([x[1] for x in trades62])
ent62 = np.array([x[2] for x in trades62]); idx62 = np.array([x[4] for x in trades62])
gross62 = np.array([x[5] for x in trades62])
print(f"[62 SLOT REPLICA] pooled n={len(trades62)} (5200 pooled={len(o['trades'])}) "
      f"basket@0.5% med={np.median(fin62):.4f} p10={np.percentile(fin62,10):.4f} p90={np.percentile(fin62,90):.4f}")
assert len(trades62) == len(o['trades']) and abs(np.median(fin62) - 2.7307) < 5e-4
def basket62_drop(drop_mask, thr, offset):
    vals = []
    for k in range(30):
        tot = 0.0
        for j in range(8):
            sel = (seed == k) & (slot == j) & ~drop_mask
            v = (1/8) * float(np.prod(1 + gross62[sel] - 0.005)) if sel.any() else 1/8
            for (kk, jj, ee, ii, rr) in open62:
                if kk == k and jj == j and not (np.isfinite(TURN[ee+offset, ii]) and TURN[ee+offset, ii] >= thr):
                    v *= (1 + rr)
            tot += v
        vals.append(tot)
    return np.array(vals)
for when, tt, offset in [("62 pre(sig=T)", ent62 - 1, -1), ("62 entryday", ent62, 0)]:
    x = TURN[tt, idx62]
    stat(when, x, gross62); quintile(when, x, gross62)
    ex = extreme(when, x, gross62)
    for pct in (95, 90):
        vals = basket62_drop(ex[pct][1], ex[pct][0], offset)
        print(f"BASKET-DROP {when} top{100-pct}% med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} "
              f"p90={np.percentile(vals,90):.4f} vs_base_med={np.median(fin62):.4f} "
              f"per_seed_diff_med={np.median(vals-fin62):+.4f} seeds_drop_gt_base={int((vals>fin62).sum())}/30 "
              f"dropped_pooled={int(ex[pct][1].sum())}")

# ===== 548 / 632 events + basket =====
for name, path, expect_n, expect_med in [
        ('548', '/home/hatch/workspace/18w-work/548_qturn_lowcold.py', 153, 1.9259),
        ('632', '/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py', 35, 1.5274)]:
    src2 = open(path).read(); gg = {}
    exec(src2[:src2.index('out=dict(funnel=funnel')], gg)
    assert gg['days'] == days
    by, sk = gg['build'](5); ev = [x for v in by.values() for x in v]
    assert len(ev) == expect_n, (name, len(ev))
    runs = [gg['basket'](by, sd) for sd in range(30)]
    base = np.array([r['terminal'] for r in runs])
    assert abs(float(np.median(base)) - expect_med) < 5e-4
    for c in (0.0025, 0.005, 0.01):
        vals = [float(np.prod([1 + x['f']*(x['r']-c) for x in r['trades']])) if r['trades'] else 1.0 for r in runs]
        print(f"[{name} BASKET] cost{c*100:.2f}% med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} p90={np.percentile(vals,90):.4f}")
    en = np.array([x['en'] for x in ev]); ii = np.array([x['i'] for x in ev]); r = np.array([x['r'] for x in ev])
    # map each basket trade back to event index for drop mask
    evkey = {(int(x['en']), int(x['i'])): n for n, x in enumerate(ev)}
    for when, tt in [(f"{name} pre(en-1)", en - 1), (f"{name} entryday", en)]:
        x = TURN[tt, ii]
        stat(when, x, r); quintile(when, x, r)
        ex = extreme(when, x, r)
        for pct in (95, 90):
            dmask = ex[pct][1]; vals = []; dropped = []
            for run in runs:
                keep = [t for t in run['trades'] if not dmask[evkey[(int(t['en']), int(t['i']))]]]
                dropped.append(len(run['trades']) - len(keep))
                vals.append(float(np.prod([1 + t['f']*(t['r']-0.005) for t in keep])) if keep else 1.0)
            vals = np.array(vals)
            print(f"BASKET-DROP {when} top{100-pct}% med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} "
                  f"p90={np.percentile(vals,90):.4f} vs_base_med={np.median(base):.4f} "
                  f"per_seed_diff_med={np.median(vals-base):+.4f} seeds_drop_gt_base={int((vals>base).sum())}/30 "
                  f"dropped_per_seed_med={np.median(dropped):.0f} dropped_events={int(dmask.sum())}/{len(ev)}")
print("TRIALS: 0 new parameter sets (descriptive quintile/extreme audit only, cuts from sample quantiles, no selection); cumulative historical trials unverified")
print("formal_pass=0 (turnover concentration audit only, no filter, freeze unchanged, no pass report)")
