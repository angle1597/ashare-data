#!/usr/bin/env python3
"""5312 中位秩切换放大12段分布审计(续5307):548/632双在场12段,中位曲线段log收益
减种子段复利中位log收益之差(秩切换放大项)逐段分布与符号翻转段. 只审计.
口径完全复用5307/5302:548/632沿冻结脚本build(5)事件+basket(30种子,单票序贯非重叠,
持仓期Cf/open盯市,成本离场日扣@0.5%主口径),中位曲线(30种子逐日水平中位)有变动日
=在场代理,段=双在场连续段(40日/12段),段收益=段内日收益复利.
放大项diff_log = log1p(中位曲线段复利) - log1p(30种子各自段复利的中位)
(log1p单调,等价于种子段log收益中位). 符号翻转=sign(中位曲线段)!=sign(种子中位段).
在场种子分散度:种子段log收益std/IQR/p90-p10、段内被选中事件数、最大事件频次.
关系只描述(corr,n=12),不立过滤/规则,不扫阈值.
对账断言:段12的548中位曲线+0.0393、种子段中位-0.0099(容差1e-3);双在场40日/12段.
formal_pass=0(只审计,不改冻结,不报过线)."""
import csv
import datetime as dt
import numpy as np
from collections import Counter, defaultdict

COSTS = [0.0025, 0.005, 0.01]
NAMES = ['62', '548', '632']

def mdd_of(curve):
    curve = np.asarray(curve, float)
    return float((curve / np.maximum.accumulate(curve) - 1).min())

def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 and x.std(ddof=1) > 0 else float('nan')

def corr(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    return float(np.corrcoef(x, y)[0, 1]) if len(x) >= 3 and x.std(ddof=1) > 0 and y.std(ddof=1) > 0 else float('nan')

def comp(r):
    return float(np.prod(1 + np.asarray(r, float)) - 1)

def sgn(x):
    return '+' if x > 1e-12 else ('-' if x < -1e-12 else '0')

# ---------- 三线曲线:与5307/5302逐字同口径 ----------
src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}
exec(src[:src.index('# --- stratification')], g)
o, days_all = g['o'], g['days']
win = days_all[o['s']:o['e'] + 1]
cur62 = np.transpose(o['curves'], (0, 2, 1))
mret = g['mret'][o['s']:o['e'] + 1]
assert abs(float(np.median(o['fin'][:, 1])) - 2.7307) < 5e-4

lines = {'62': cur62}
store = {}
for name, path, expect_n, expect_med in [
        ('548', '/home/hatch/workspace/18w-work/548_qturn_lowcold.py', 153, 1.9259),
        ('632', '/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py', 35, 1.5274)]:
    s2 = open(path).read()
    gg = {}
    exec(s2[:s2.index('out=dict(funnel=funnel')], gg)
    by, sk = gg['build'](5)
    ev = [x for v in by.values() for x in v]
    assert len(ev) == expect_n
    assert gg['days'][gg['s']:gg['e'] + 1] == win, f'{name} window misalign'
    basket, Cf, O = gg['basket'], gg['Cf'], gg['O']
    s_idx, e_idx = gg['s'], gg['e']
    runs = [basket(by, sd) for sd in range(30)]
    curves = np.ones((30, 3, e_idx - s_idx + 1))
    for si, r in enumerate(runs):
        for ci, cost in enumerate(COSTS):
            eq = curves[si, ci]; cap = 1.0; pos = s_idx
            for x in r['trades']:
                en, ex, i = x['en'], x['ex'], x['i']
                eq[pos - s_idx:en - s_idx] = cap
                for t in range(en, ex):
                    eq[t - s_idx] = cap * (1 + x['f'] * (Cf[t, i] / O[en, i] - 1))
                cap *= 1 + x['f'] * (x['r'] - cost)
                eq[ex - s_idx] = cap; pos = ex + 1
            eq[pos - s_idx:] = cap
    assert abs(float(np.median(curves[:, 1, -1])) - expect_med) < 5e-4
    lines[name] = curves
    store[name] = dict(by=by, runs=runs, curves=curves, Cf=Cf, O=O, s=s_idx,
                       days=gg['days'], syms=gg['syms'])
    print(f"[{name}] events={len(ev)} taken_med={np.median([len(r['trades']) for r in runs]):.0f} "
          f"signal_days_buyable={len(by)} funnel={gg['funnel']}")

nd = len(win)
med = {n: np.median(lines[n], axis=0) for n in NAMES}
print(f"window {win[0]}..{win[-1]} trading_days={nd} daily_rets={nd-1} (three lines date-aligned, asserted)")

def rets_of(curves3):
    return np.array([np.diff(c) / c[:-1] for c in curves3])

R = rets_of([med[n][1] for n in NAMES])
mkt = mret[1:]
act548, act632 = np.abs(R[1]) > 1e-12, np.abs(R[2]) > 1e-12
both = act548 & act632
exp_indep = act548.mean() * act632.mean() * len(R[1])
same = float((np.sign(R[1][both]) == np.sign(R[2][both])).mean())
print(f"[RECON 5302 @0.5%] n548={int(act548.sum())} n632={int(act632.sum())} n_both={int(both.sum())} "
      f"expected_indep={exp_indep:.1f} corr_both={corr(R[1][both],R[2][both]):+.4f} same_sign={same:.4f} "
      f"mean548_both={R[1][both].mean():+.6f} mean632_both={R[2][both].mean():+.6f}")
assert int(both.sum()) == 40 and abs(exp_indep - 12.4) < 0.05
assert abs(corr(R[1][both], R[2][both]) - 0.4712) < 5e-4 and abs(same - 0.7250) < 1e-9

def runs_of(mask):
    out, start = [], None
    for t in range(len(mask)):
        if mask[t] and start is None:
            start = t
        if start is not None and (not mask[t] or t == len(mask) - 1):
            end = t if (mask[t] and t == len(mask) - 1) else t - 1
            out.append((start, end)); start = None
    return out

bruns = runs_of(both)
assert len(bruns) == 12 and sum(e - s + 1 for s, e in bruns) == 40
print(f"[RUNS both] n_runs=12 total_days=40 (5302 recon asserted)")
seg_comp = {}
for k, (s, e) in enumerate(bruns, 1):
    seg_comp[k] = (comp(R[1][s:e+1]), comp(R[2][s:e+1]), comp(mkt[s:e+1]))
opp = [k for k in seg_comp if np.sign(seg_comp[k][0]) != np.sign(seg_comp[k][1])]
assert opp == [10, 12], opp
print(f"[SEG-DIR] same={12-len(opp)}/12 opp_segs={opp} (both 548up632dn, asserted)")

# ---------- P2 基础数(与5307同) ----------
for ci, c in enumerate(COSTS):
    Rc = rets_of([med[n][ci] for n in NAMES])
    for n in ['548', '632']:
        fin = lines[n][:, ci, -1]
        print(f"[COST {n} {c*100:.2f}%] term_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
              f"p90={np.percentile(fin,90):.4f} medcurve_mdd={mdd_of(med[n][ci]):.4f} "
              f"seed_mdd_med={np.median([mdd_of(lines[n][si,ci]) for si in range(30)]):.4f}")
    print(f"[COST both40 {c*100:.2f}%] comp548={comp(Rc[1][both]):+.4f} comp632={comp(Rc[2][both]):+.4f} "
          f"seg10_548={comp(Rc[1][bruns[9][0]:bruns[9][1]+1]):+.4f} seg10_632={comp(Rc[2][bruns[9][0]:bruns[9][1]+1]):+.4f} "
          f"seg12_548={comp(Rc[1][bruns[11][0]:bruns[11][1]+1]):+.4f} seg12_632={comp(Rc[2][bruns[11][0]:bruns[11][1]+1]):+.4f}")
ret_dates = win[1:]
yr = np.array([int(d[:4]) for d in ret_dates])
for tag, yrs in [('2021-23', (2021, 2023)), ('2024-26', (2024, 2026))]:
    m = both & (yr >= yrs[0]) & (yr <= yrs[1])
    print(f"[HALF {tag}] both_days={int(m.sum())} comp548={comp(R[1][m]):+.4f} comp632={comp(R[2][m]):+.4f} compEQW={comp(mkt[m]):+.4f}")
for y in range(2021, 2027):
    m = both & (yr == y)
    if m.sum():
        print(f"[YEAR {y}] both_days={int(m.sum())} comp548={comp(R[1][m]):+.4f} comp632={comp(R[2][m]):+.4f}")
wk_ret = {n: defaultdict(float) for n in NAMES}; wk_mkt = defaultdict(float)
for t, d in enumerate(ret_dates):
    k = dt.date.fromisoformat(d).isocalendar()[:2]
    for j, n in enumerate(NAMES):
        wk_ret[n][k] += np.log1p(R[j][t])
    wk_mkt[k] += np.log1p(mkt[t])
keys = sorted(wk_mkt)
W = {n: np.array([wk_ret[n][k] for k in keys]) for n in NAMES}
wmkt = np.array([wk_mkt[k] for k in keys])
for n in NAMES:
    print(f"[WEEKLY {n} @0.5%] n_wk={len(keys)} t={tstat(W[n]):+.4f} diff_vs_EQW_t={tstat(W[n]-wmkt):+.4f}")
print(f"[WEEKLY EQWproxy] n_wk={len(keys)} t={tstat(wmkt):+.4f} term={np.exp(wmkt.sum()):.4f}")

# ---------- 本项新算:12段放大项 diff_log ----------
def event_key(x, days):
    return (x['sym'], days[x['en']], days[x['ex']])

results = {}
for name, j in [('548', 1), ('632', 2)]:
    st = store[name]; days = st['days']
    rows = []
    for k, (s, e) in enumerate(bruns, 1):
        d0, d1, ln = win[s+1], win[e+1], e - s + 1
        med_comp = seg_comp[k][j-1]
        med_log = float(np.log1p(med_comp))
        # 种子段复利:曲线比 curve[e+1]/curve[s]-1 == 段内日收益复利
        seed_comp = st['curves'][:, 1, e+1] / st['curves'][:, 1, s] - 1
        seed_log = np.log1p(seed_comp)
        seed_med_comp = float(np.median(seed_comp))
        seed_med_log = float(np.median(seed_log))
        assert abs(seed_med_log - np.log1p(seed_med_comp)) < 1e-12
        diff = med_log - seed_med_log
        flip = sgn(med_comp) != sgn(seed_med_comp)
        # 段内被选中事件构成
        t0, t1 = days.index(d0), days.index(d1)
        cnt = Counter()
        for r in st['runs']:
            for x in r['trades']:
                if x['en'] <= t1 and x['ex'] >= t0:
                    cnt[event_key(x, days)] += 1
        distinct = len(cnt); maxfreq = max(cnt.values()) if cnt else 0
        freq_sum = sum(cnt.values())
        std = float(seed_log.std(ddof=1))
        iqr = float(np.percentile(seed_log, 75) - np.percentile(seed_log, 25))
        p90p10 = float(np.percentile(seed_log, 90) - np.percentile(seed_log, 10))
        row = dict(seg=k, d0=d0, d1=d1, ln=ln, med_comp=med_comp, med_log=med_log,
                   seed_med_comp=seed_med_comp, seed_med_log=seed_med_log,
                   seed_mean_comp=float(seed_comp.mean()), diff=diff, flip=flip,
                   pos=int((seed_comp > 1e-12).sum()), neg=int((seed_comp < -1e-12).sum()),
                   zero=int((np.abs(seed_comp) <= 1e-12).sum()),
                   std=std, iqr=iqr, p90p10=p90p10,
                   seed_min=float(seed_comp.min()), seed_max=float(seed_comp.max()),
                   distinct=distinct, maxfreq=maxfreq, freq_sum=freq_sum)
        rows.append(row)
        print(f"[SEG{k:02d} {name}] {d0}..{d1} len={ln} medcurve_comp={med_comp:+.4f} medcurve_log={med_log:+.4f} "
              f"seed_med_comp={seed_med_comp:+.4f} seed_med_log={seed_med_log:+.4f} seed_mean_comp={row['seed_mean_comp']:+.4f} "
              f"diff_log={diff:+.4f} sign_med={sgn(med_comp)} sign_seedmed={sgn(seed_med_comp)} flip={'YES' if flip else 'no'} "
              f"pos_seeds={row['pos']}/30 neg_seeds={row['neg']}/30 zero_seeds={row['zero']}/30 "
              f"seed_log_std={std:.4f} seed_log_iqr={iqr:.4f} seed_log_p90p10={p90p10:.4f} "
              f"seed_comp_min={row['seed_min']:+.4f} seed_comp_max={row['seed_max']:+.4f} "
              f"distinct_taken={distinct} maxfreq={maxfreq}/30 freq_sum={freq_sum}")
    results[name] = rows
    diffs = np.array([r['diff'] for r in rows])
    flips = [r for r in rows if r['flip']]
    print(f"[DIST {name}] n_seg=12 diff_log_median={np.median(diffs):+.4f} diff_log_mean={diffs.mean():+.4f} "
          f"diff_log_std={diffs.std(ddof=1):.4f} diff_log_min={diffs.min():+.4f}(seg{int(np.argmin(diffs))+1:02d}) "
          f"diff_log_max={diffs.max():+.4f}(seg{int(np.argmax(diffs))+1:02d}) "
          f"pos_diff_segs={int((diffs>1e-12).sum())}/12 neg_diff_segs={int((diffs<-1e-12).sum())}/12 "
          f"zero_diff_segs={int((np.abs(diffs)<=1e-12).sum())}/12 "
          f"abs_diff_median={np.median(np.abs(diffs)):.4f} abs_diff_mean={np.abs(diffs).mean():.4f} "
          f"sum_diff_log={diffs.sum():+.4f} sum_medcurve_log={sum(r['med_log'] for r in rows):+.4f} "
          f"sum_seedmed_log={sum(r['seed_med_log'] for r in rows):+.4f} "
          f"flip_segs={[r['seg'] for r in flips]} n_flip={len(flips)}/12 "
          f"sum_diff_over_sum_medlog={(diffs.sum()/sum(r['med_log'] for r in rows) if abs(sum(r['med_log'] for r in rows))>1e-12 else float('nan')):+.4f} "
          f"flip_diff_sum={sum(r['diff'] for r in flips):+.4f} nonzero_diff_segs={[r['seg'] for r in rows if abs(r['diff'])>1e-12]}")
    for r in flips:
        print(f"[FLIP {name} seg{r['seg']:02d}] {r['d0']}..{r['d1']} len={r['ln']} medcurve_comp={r['med_comp']:+.4f} "
              f"seed_med_comp={r['seed_med_comp']:+.4f} diff_log={r['diff']:+.4f} pos_seeds={r['pos']}/30 neg_seeds={r['neg']}/30 "
              f"distinct_taken={r['distinct']} maxfreq={r['maxfreq']}/30 seed_log_std={r['std']:.4f} seed_log_iqr={r['iqr']:.4f}")
    # 关系:只描述
    ln = np.array([r['ln'] for r in rows], float)
    for lab, arr in [('seg_len', ln),
                     ('seed_log_std', np.array([r['std'] for r in rows])),
                     ('seed_log_iqr', np.array([r['iqr'] for r in rows])),
                     ('seed_log_p90p10', np.array([r['p90p10'] for r in rows])),
                     ('distinct_taken', np.array([r['distinct'] for r in rows], float)),
                     ('maxfreq', np.array([r['maxfreq'] for r in rows], float))]:
        if diffs.std(ddof=1) < 1e-9:
            print(f"[REL {name}] corr(diff_log,{lab})=nan corr(abs_diff_log,{lab})=nan n=12 (diff degenerate ~0, corr not interpretable)")
        else:
            print(f"[REL {name}] corr(diff_log,{lab})={corr(diffs,arr):+.4f} corr(abs_diff_log,{lab})={corr(np.abs(diffs),arr):+.4f} n=12")
    # 按段长/分散度分组描述(固定分组,非阈值扫描:段长<=2 vs >=3 沿5302短段口径;distinct=1 vs >1)
    for lab, sel in [('len<=2', [r for r in rows if r['ln'] <= 2]),
                     ('len>=3', [r for r in rows if r['ln'] >= 3]),
                     ('distinct=1', [r for r in rows if r['distinct'] == 1]),
                     ('distinct>1', [r for r in rows if r['distinct'] > 1])]:
        if sel:
            dd = np.array([r['diff'] for r in sel])
            print(f"[GROUP {name} {lab}] n_seg={len(sel)} segs={[r['seg'] for r in sel]} "
                  f"diff_median={np.median(dd):+.4f} diff_mean={dd.mean():+.4f} abs_diff_median={np.median(np.abs(dd)):.4f} "
                  f"abs_diff_max={np.abs(dd).max():.4f} flips={sum(r['flip'] for r in sel)}/{len(sel)}")
    # 放大项相对量级:diff 占中位曲线段log绝对值(仅描述,分母近零段慎读)
    for r in rows:
        ratio = r['diff'] / abs(r['med_log']) if abs(r['med_log']) > 1e-12 else float('nan')
        print(f"[RELATIVE {name} seg{r['seg']:02d}] diff_log={r['diff']:+.4f} medcurve_log={r['med_log']:+.4f} "
              f"diff_over_abs_medlog={ratio:+.4f}")

# 对账断言:段12 548(容差1e-3,任务指定)
r12 = results['548'][11]
ok1 = abs(r12['med_comp'] - 0.0393) < 1e-3
ok2 = abs(r12['seed_med_comp'] - (-0.0099)) < 1e-3
print(f"[RECON seg12 548] medcurve_comp={r12['med_comp']:+.4f} expect=+0.0393 tol=1e-3 {'PASS' if ok1 else 'FAIL'}; "
      f"seed_med_comp={r12['seed_med_comp']:+.4f} expect=-0.0099 tol=1e-3 {'PASS' if ok2 else 'FAIL'}; "
      f"diff_log={r12['diff']:+.4f} flip={'YES' if r12['flip'] else 'no'}")
assert ok1 and ok2, (r12['med_comp'], r12['seed_med_comp'])
# 5307锁定事实交叉:段10两线/段12的632单事件30/30 => diff应为0
for nm, segk in [('548', 10), ('632', 10), ('632', 12)]:
    r = results[nm][segk-1]
    print(f"[LOCK {nm} seg{segk:02d}] distinct_taken={r['distinct']} maxfreq={r['maxfreq']}/30 diff_log={r['diff']:+.6f}")
    assert r['distinct'] == 1 and r['maxfreq'] == 30 and abs(r['diff']) < 1e-9
print("formal_pass=0 (median-rank-switch amplification distribution audit only; no filter/rule/threshold, no pass claim)")
print("rolling_OOS=UNVERIFIED(not run; no true OOS, paper 0/30)")
print("random_control_diff_t=UNVERIFIED(no random-stock control in this audit; EQW proxy reported)")
