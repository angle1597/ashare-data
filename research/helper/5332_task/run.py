#!/usr/bin/env python3
"""5332 中位对变化5段种子切换构成审计(续5327):变化5段(05/06/09/11/12)中位对种子切换次数/时点与diff符号量级对照. 只审计.
(原5327:中位对不变机制12段分布审计(续5322):548双在场12段中位对段前至段末是否同种子/同事件与diff符号对照. 只审计.
(原5322:零段03种子std最大却diff=0的
持仓/中位秩结构,与非零5段及零段其余6段对照. 只审计.
(下含5317/5312全量复用代码与构成段,本项新增段在文件末尾[5322]标记处)
口径完全复用5312/5307/5302(见下原代码):diff_log=log1p(中位曲线段复利)-log1p(种子段复利中位)@0.5%.
本项新增:非零5段逐段种子段log分位数/极值/正负/均值-中位差、持仓事件逐笔(sym/入场/离场/频次/r/f/
与段重叠天数)、集中度(top份额/HHI/有效事件数=1/HHI)、每种子段内重叠笔数(0/1/2笔种子数)、
逐日中位秩种子(曲线水平第15/16名种子)集合的distinct与切换次数、逐日diff(中位曲线日log-种子日log中位;段内求和与diff_log之差单列,两者不恒等);零段7段(单事件6段+段03)同指标对照汇总(中位/均值).
只描述,不立过滤/规则,不扫阈值. formal_pass=0."""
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

# ---------- 5317新增:非零5段构成 vs 零段对照(548) ----------
print("[5317] nonzero-vs-zero composition audit (548 @0.5%)")
rows548 = results['548']
nonzero = [r for r in rows548 if abs(r['diff']) > 1e-12]
zero = [r for r in rows548 if abs(r['diff']) <= 1e-12]
assert [r['seg'] for r in nonzero] == [5, 6, 9, 11, 12], [r['seg'] for r in nonzero]
assert [r['seg'] for r in zero] == [1, 2, 3, 4, 7, 8, 10], [r['seg'] for r in zero]
st = store['548']; days = st['days']
detail = {}
for r in rows548:
    k = r['seg']; s, e = bruns[k-1]
    seed_comp = st['curves'][:, 1, e+1] / st['curves'][:, 1, s] - 1
    seed_log = np.log1p(seed_comp)
    qs = {q: float(np.percentile(seed_log, q)) for q in (10, 25, 50, 75, 90)}
    # 持仓事件逐笔
    t0, t1 = days.index(r['d0']), days.index(r['d1'])
    evmap = {}
    per_seed_n = []
    for si, run in enumerate(st['runs']):
        ov = [x for x in run['trades'] if x['en'] <= t1 and x['ex'] >= t0]
        per_seed_n.append(len(ov))
        for x in ov:
            key = event_key(x, days)
            if key not in evmap:
                evmap[key] = dict(sym=x['sym'], en=days[x['en']], ex=days[x['ex']],
                                  freq=0, r=float(x['r']), f=float(x['f']),
                                  overlap=int(min(x['ex'], t1) - max(x['en'], t0) + 1))
            evmap[key]['freq'] += 1
    evs = sorted(evmap.values(), key=lambda z: (-z['freq'], z['en'], z['sym']))
    freqs = np.array([z['freq'] for z in evs], float)
    shares = freqs / freqs.sum()
    hhi = float((shares**2).sum()); effn = 1.0/hhi if hhi > 0 else float('nan')
    # 逐日中位秩种子(水平第15/16名,0-based 14/15)与逐日diff分解
    med_sets = []
    daily_diffs = []
    for t in range(s+1, e+2):  # 曲线索引:段日收益对应 win[t], t=s+1..e+1
        order = np.argsort(st['curves'][:, 1, t], kind='stable')
        med_sets.append(tuple(sorted((int(order[14]), int(order[15])))))
        med_day_log = float(np.log(med['548'][1][t] / med['548'][1][t-1]))
        seed_day_log = np.log(st['curves'][:, 1, t] / st['curves'][:, 1, t-1])
        daily_diffs.append(med_day_log - float(np.median(seed_day_log)))
    distinct_med = sorted({x for pair in med_sets for x in pair})
    switches = sum(1 for a, b in zip(med_sets, med_sets[1:]) if a != b)
    d = dict(qs=qs, seed_log_min=float(seed_log.min()), seed_log_max=float(seed_log.max()),
             seed_log_range=float(seed_log.max()-seed_log.min()),
             seed_log_mean=float(seed_log.mean()),
             mean_minus_med_log=float(seed_log.mean()-np.median(seed_log)),
             evs=evs, top_share=float(shares.max()), hhi=hhi, effn=effn,
             seeds0=int(sum(1 for n in per_seed_n if n == 0)),
             seeds1=int(sum(1 for n in per_seed_n if n == 1)),
             seeds2=int(sum(1 for n in per_seed_n if n >= 2)),
             med_sets=med_sets, distinct_med=distinct_med, switches=switches,
             daily_diffs=daily_diffs)
    detail[k] = d
    # 注:逐日种子日log中位之和 != 种子段log中位,故daily_diff_sum与diff_log之差本身即构成量,不作恒等断言
    tag = 'NONZERO' if abs(r['diff']) > 1e-12 else 'ZERO'
    print(f"[{tag} seg{k:02d}] {r['d0']}..{r['d1']} len={r['ln']} diff_log={r['diff']:+.4f} flip={'YES' if r['flip'] else 'no'} "
          f"medcurve_comp={r['med_comp']:+.4f} seed_med_comp={r['seed_med_comp']:+.4f} seed_mean_comp={r['seed_mean_comp']:+.4f} "
          f"pos={r['pos']}/30 neg={r['neg']}/30 std={r['std']:.4f} iqr={r['iqr']:.4f} p90p10={r['p90p10']:.4f} "
          f"seedlog_p10={qs[10]:+.4f} p25={qs[25]:+.4f} p50={qs[50]:+.4f} p75={qs[75]:+.4f} p90={qs[90]:+.4f} "
          f"seedlog_min={d['seed_log_min']:+.4f} max={d['seed_log_max']:+.4f} range={d['seed_log_range']:.4f} "
          f"seedlog_mean={d['seed_log_mean']:+.4f} mean_minus_med={d['mean_minus_med_log']:+.4f} "
          f"distinct={r['distinct']} maxfreq={r['maxfreq']}/30 freq_sum={r['freq_sum']} top_share={d['top_share']:.4f} "
          f"hhi={hhi:.4f} effN={effn:.4f} seeds_overlap0/1/2plus={d['seeds0']}/{d['seeds1']}/{d['seeds2']} "
          f"median_rank_distinct_seeds={len(distinct_med)} switches={switches}/{max(r['ln']-1,0)} "
          f"daily_diff_sum={sum(daily_diffs):+.4f} daily_minus_segdiff={sum(daily_diffs)-r['diff']:+.4f}")
    print(f"[{tag} seg{k:02d} DAILY] med_rank_sets={med_sets} daily_diffs={['%+.4f'%x for x in daily_diffs]}")
    for z in evs:
        print(f"[{tag} seg{k:02d} EV] {z['sym']} en={z['en']} ex={z['ex']} freq={z['freq']}/30 "
              f"share={z['freq']/r['freq_sum']:.4f} r={z['r']:+.4f} f={z['f']:.4f} overlap_days={z['overlap']}")

def agg(lab, sel):
    def mm(key, src='r'):
        vals = np.array([(detail[r['seg']][key] if src == 'd' else r[key]) for r in sel], float)
        return float(np.median(vals)), float(vals.mean())
    parts = []
    for key, src in [('ln','r'), ('std','r'), ('iqr','r'), ('p90p10','r'),
                     ('distinct','r'), ('maxfreq','r'), ('pos','r')]:
        medv, meanv = mm(key, src); parts.append(f"{key}_med={medv:.4f} {key}_mean={meanv:.4f}")
    for key in ['seed_log_range', 'top_share', 'hhi', 'effn', 'switches']:
        medv, meanv = mm(key, 'd'); parts.append(f"{key}_med={medv:.4f} {key}_mean={meanv:.4f}")
    med_seeds = np.array([len(detail[r['seg']]['distinct_med']) for r in sel], float)
    parts.append(f"median_rank_distinct_med={np.median(med_seeds):.4f} median_rank_distinct_mean={med_seeds.mean():.4f}")
    dd = np.array([r['diff'] for r in sel])
    print(f"[CONTRAST {lab}] n_seg={len(sel)} segs={[r['seg'] for r in sel]} total_days={sum(r['ln'] for r in sel)} "
          f"diff_median={np.median(dd):+.4f} diff_mean={dd.mean():+.4f} absdiff_median={np.median(np.abs(dd)):.4f} "
          f"absdiff_mean={np.abs(dd).mean():.4f} flips={sum(r['flip'] for r in sel)}/{len(sel)} " + " ".join(parts))

agg('nonzero5', nonzero)
agg('zero7', zero)
agg('zero_single6', [r for r in zero if r['distinct'] == 1])
agg('zero_seg03only', [r for r in zero if r['seg'] == 3])
agg('nonzero_flip4', [r for r in nonzero if r['flip']])
agg('nonzero_noflip_seg06only', [r for r in nonzero if not r['flip']])
# 非零5段内部排序(只描述)
for lab, key, src in [('absdiff', None, None), ('len', 'ln', 'r'), ('std', 'std', 'r'),
                      ('distinct', 'distinct', 'r'), ('effN', 'effn', 'd'), ('switches', 'switches', 'd')]:
    if key is None:
        order = sorted(nonzero, key=lambda r: -abs(r['diff']))
        print(f"[RANK nonzero5 by {lab}] {[(r['seg'], round(r['diff'],4)) for r in order]}")
    else:
        order = sorted(nonzero, key=lambda r: -(detail[r['seg']][key] if src == 'd' else r[key]))
        print(f"[RANK nonzero5 by {lab}] {[(r['seg'], round(float(detail[r['seg']][key] if src=='d' else r[key]),4)) for r in order]}")
print("[5317 LOCK] nonzero=[5,6,9,11,12] zero=[1,2,3,4,7,8,10] daily_diff_reported=12/12(not identity vs seg diff)")


# ---------- 5322新增:零段03构成审计 ----------
print("[5322] zero-seg03 composition audit (548 @0.5%)")
# 对账:非零5段/diff合计/632全零(容差1e-3)
d548=np.array([r['diff'] for r in rows548]); d632=np.array([r['diff'] for r in results['632']])
assert [r['seg'] for r in nonzero]==[5,6,9,11,12]
assert abs(d548.sum()-0.0859)<1e-3, d548.sum()
assert np.all(np.abs(d632)<=1e-12)
print(f"[5322 RECON] nonzero={[r['seg'] for r in nonzero]} sum_diff548={d548.sum():+.4f} expect=+0.0859 tol=1e-3 PASS "
      f"632_all_zero={bool(np.all(np.abs(d632)<=1e-12))} sum_diff632={d632.sum():+.4f} PASS")
# 12段std/IQR/range排序
for lab,key,src in [('std','std','r'),('iqr','iqr','r'),('range','seed_log_range','d'),('mean_minus_med','mean_minus_med_log','d')]:
    vals=[(r['seg'], float(detail[r['seg']][key] if src=='d' else r[key])) for r in rows548]
    order=sorted(vals,key=lambda z:-z[1])
    print(f"[5322 RANK12 {lab}] {[(k,round(v,4)) for k,v in order]} seg03_rank={ [k for k,_ in order].index(3)+1 } "
          f"seg03={dict(vals)[3]:.4f} second_seg{order[1][0]:02d}={order[1][1]:.4f} ratio={dict(vals)[3]/order[1][1]:.4f}" if order[1][1]>0 else f"[5322 RANK12 {lab}] {order}")
r3=rows548[2]; s3,e3=bruns[2]
assert r3['seg']==3 and abs(r3['diff'])<=1e-12 and r3['std']==max(r['std'] for r in rows548)
seed_comp3=st['curves'][:,1,e3+1]/st['curves'][:,1,s3]-1
seed_log3=np.log1p(seed_comp3)
# 每种子段内事件(段03每种子恰1笔,断言)
seed_ev={}
for si,run in enumerate(st['runs']):
    ov=[x for x in run['trades'] if x['en']<=days.index(r3['d1']) and x['ex']>=days.index(r3['d0'])]
    assert len(ov)==1,(si,len(ov)); seed_ev[si]=ov[0]
groups={}
for si,x in seed_ev.items(): groups.setdefault(x['sym'],[]).append(si)
for sym,sis in sorted(groups.items(),key=lambda kv:-len(kv[1])):
    x=seed_ev[sis[0]]
    print(f"[5322 SEG03 GROUP {sym}] n_seeds={len(sis)}/30 share={len(sis)/30:.4f} seed_ids={sis} en={days[x['en']]} ex={days[x['ex']]} "
          f"r={x['r']:+.4f} f={x['f']:.4f} seg_comp_unique={[round(float(v),6) for v in sorted(set(np.round(seed_comp3[sis],10)))]} "
          f"seg_log={float(np.median(seed_log3[sis])):+.4f} pre_level_med={float(np.median(st['curves'][sis,1,s3])):.4f} "
          f"pre_level_min={float(st['curves'][sis,1,s3].min()):.4f} pre_level_max={float(st['curves'][sis,1,s3].max()):.4f}")
# 种子段log两点分布与中位秩(排序第15/16)
srt=np.sort(seed_log3); uniq,cnts=np.unique(np.round(seed_log3,10),return_counts=True)
print(f"[5322 SEG03 DIST] unique_seg_log={[(round(float(u),4),int(c)) for u,c in zip(uniq,cnts)]} "
      f"rank15_log={srt[14]:+.4f} rank16_log={srt[15]:+.4f} median_log={np.median(seed_log3):+.4f} "
      f"mean_log={seed_log3.mean():+.4f} mean_minus_med={seed_log3.mean()-np.median(seed_log3):+.4f} "
      f"std={seed_log3.std(ddof=1):.4f} pos={r3['pos']}/30 medcurve_comp={r3['med_comp']:+.4f} seed_med_comp={r3['seed_med_comp']:+.4f} diff={r3['diff']:+.6f}")
# 逐日(含段前日曲线索引s3)中位对身份/所属事件/水平秩构成/日收益
for t in range(s3,e3+2):
    order=np.argsort(st['curves'][:,1,t],kind='stable')
    pair=(int(order[14]),int(order[15]))
    rank_of={int(si):int(i+1) for i,si in enumerate(order)}
    grp_ranks={sym:sorted(rank_of[si] for si in sis) for sym,sis in groups.items()}
    line=f"[5322 SEG03 DAY {win[t]}] curve_idx_offset={t-s3} med_pair={pair} pair_events={[seed_ev[si]['sym'] for si in pair]} group_level_ranks={grp_ranks}"
    if t>s3:
        med_day=float(med['548'][1][t]/med['548'][1][t-1]-1)
        gd={sym:float(np.median(st['curves'][sis,1,t]/st['curves'][sis,1,t-1]-1)) for sym,sis in groups.items()}
        sd=np.log(st['curves'][:,1,t]/st['curves'][:,1,t-1])
        line+=f" medcurve_day_ret={med_day:+.4f} group_day_ret={ {k:round(v,4) for k,v in gd.items()} } seed_day_log_med={np.median(sd):+.4f} daily_diff={np.log1p(med_day)-np.median(sd):+.6f}"
    print(line)
# 对照:每段中位对事件构成(段内各日;序贯段事件按与段重叠笔,多笔取段内首笔标注)
for r in rows548:
    k=r['seg']; ss,ee=bruns[k-1]; t0,t1=days.index(r['d0']),days.index(r['d1'])
    ev_of={}
    for si,run in enumerate(st['runs']):
        ov=[x for x in run['trades'] if x['en']<=t1 and x['ex']>=t0]
        ev_of[si]=ov[0]['sym'] if ov else 'NONE'
    pair_evs=[]
    for t in range(ss+1,ee+2):
        order=np.argsort(st['curves'][:,1,t],kind='stable')
        pair_evs.append(tuple(sorted((ev_of[int(order[14])],ev_of[int(order[15])]))))
    same=sum(1 for a,b in pair_evs if a==b)
    print(f"[5322 PAIR seg{k:02d}] diff={r['diff']:+.4f} len={r['ln']} distinct={r['distinct']} maxfreq={r['maxfreq']}/30 std={r['std']:.4f} "
          f"pair_same_event_days={same}/{len(pair_evs)} pair_event_sets={sorted(set(pair_evs))} switches={detail[k]['switches']}/{max(r['ln']-1,0)}")
print("[5322 LOCK] seg03 std is max of 12, diff=0 asserted; mechanism fields above")


# ---------- 5327新增:中位对不变机制12段分布(段前至段末) ----------
print("[5327] median-pair invariance 12-seg distribution audit (548 @0.5%, pre-seg day to seg end)")
# 对账(与5322一致):非零段05/06/09/11/12、diff合计+0.0859、632全零、段03同事件不变(下断言)
assert [r['seg'] for r in nonzero]==[5,6,9,11,12]
assert abs(d548.sum()-0.0859)<1e-3 and np.all(np.abs(d632)<=1e-12)
print(f"[5327 RECON] nonzero={[r['seg'] for r in nonzero]} sum_diff548={d548.sum():+.4f} expect=+0.0859 tol=1e-3 PASS "
      f"632_all_zero={bool(np.all(np.abs(d632)<=1e-12))} PASS")
# 口径:时点=段前日曲线点 s + 段内各日曲线点 s+1..e+1,共 len+1 点;中位对=水平秩15/16名种子(0-based 14/15,stable排序,同5322)
# 同种子:排序后种子对集合逐点不变;同事件(段标签):每种子取与段重叠首笔sym(同5322,序贯段06/09慎读);
# 同事件(当日持仓):该曲线日实际覆盖笔 en<=global<=ex 的sym,无笔=NONE(段前日亦按当日计,不借段标签)
audit={}
for r in rows548:
    k=r['seg']; ss,ee=bruns[k-1]; t0,t1=days.index(r['d0']),days.index(r['d1'])
    ev_of={}
    for si,run in enumerate(st['runs']):
        ov=[x for x in run['trades'] if x['en']<=t1 and x['ex']>=t0]
        ev_of[si]=ov[0]['sym'] if ov else 'NONE'
    pts=[]  # (date, ordered_pair, sorted_pair, label_pair, hold_pair)
    for t in range(ss,ee+2):
        assert win[t]==days[st['s']+t],(k,t,win[t],days[st['s']+t])
        order=np.argsort(st['curves'][:,1,t],kind='stable')
        op=(int(order[14]),int(order[15])); sp=tuple(sorted(op))
        lab=tuple(sorted((ev_of[op[0]],ev_of[op[1]])))
        g=st['s']+t; hold=[]
        for si in op:
            cov=[x['sym'] for x in st['runs'][si]['trades'] if x['en']<=g<=x['ex']]
            assert len(cov)<=1,(k,win[t],si,cov)
            hold.append(cov[0] if cov else 'NONE')
        pts.append((win[t],op,sp,lab,tuple(sorted(hold))))
    npts=len(pts)
    seed_unch=len({p[2] for p in pts})==1
    ord_unch=len({p[1] for p in pts})==1
    sw=sum(1 for a,b in zip(pts,pts[1:]) if a[2]!=b[2])
    sw_within=sum(1 for a,b in zip(pts[1:],pts[2:]) if a[2]!=b[2])
    assert sw_within==detail[k]['switches'],(k,sw_within,detail[k]['switches'])
    lab_same=sum(1 for p in pts if p[3][0]==p[3][1])
    lab_unch=len({p[3] for p in pts})==1
    single_const=lab_unch and pts[0][3][0]==pts[0][3][1]
    cross_const=lab_unch and pts[0][3][0]!=pts[0][3][1]
    hold_same=sum(1 for p in pts if p[4][0]==p[4][1])
    hold_unch=len({p[4] for p in pts})==1
    hold_single_const=hold_unch and pts[0][4][0]==pts[0][4][1] and pts[0][4][0]!='NONE'
    dsign=sgn(r['diff'])
    if single_const: mech='A_single_event_const'
    elif cross_const: mech='B_cross_event_const'
    elif lab_same==npts: mech='C_same_event_each_pt_but_event_changes'
    elif lab_same==0: mech='D_cross_each_pt_but_pair_changes'
    else: mech='E_mixed_same_cross'
    audit[k]=dict(pts=pts,seed_unch=seed_unch,ord_unch=ord_unch,sw=sw,lab_same=lab_same,
                  lab_unch=lab_unch,single_const=single_const,cross_const=cross_const,
                  hold_same=hold_same,hold_unch=hold_unch,hold_single_const=hold_single_const,
                  dsign=dsign,mech=mech,
                  distinct_pair_seeds=len({x for p in pts for x in p[2]}),
                  distinct_lab=len({x for p in pts for x in p[3]}))
    print(f"[5327 SEG{k:02d}] {pts[0][0]}(pre)..{r['d0']}..{r['d1']} len={r['ln']} npts={npts} diff={r['diff']:+.4f} diff_sign={dsign} flip={'YES' if r['flip'] else 'no'} "
          f"distinct={r['distinct']} maxfreq={r['maxfreq']}/30 std={r['std']:.4f} mech={mech} "
          f"seed_pair_unchanged={seed_unch} ordered_unchanged={ord_unch} switches_incl_pre={sw}/{npts-1} switches_within={sw_within}/{max(r['ln']-1,0)} "
          f"distinct_pair_seeds={audit[k]['distinct_pair_seeds']} pair_sets={sorted({p[2] for p in pts})} "
          f"label_same_event_pts={lab_same}/{npts} label_pair_unchanged={lab_unch} single_event_const={single_const} cross_event_const={cross_const} "
          f"label_pair_sets={sorted({p[3] for p in pts})} distinct_label_events={audit[k]['distinct_lab']} "
          f"hold_same_event_pts={hold_same}/{npts} hold_pair_unchanged={hold_unch} hold_single_const={hold_single_const} hold_pair_sets={sorted({p[4] for p in pts})}")
    print(f"[5327 SEG{k:02d} PTS] " + " ".join(f"{p[0]}:{p[1]}/{p[3][0]}+{p[3][1]}/hold:{p[4][0]}+{p[4][1]}" for p in pts))
# 段03锁定:段前至段末中位对(19,20)不变、同事件sz002933、diff=0(与5322一致)
a3=audit[3]
assert a3['seed_unch'] and a3['single_const'] and a3['hold_single_const'] and abs(rows548[2]['diff'])<=1e-12
assert {p[2] for p in a3['pts']}=={(19,20)} and {p[3] for p in a3['pts']}=={('sz002933','sz002933')}
print("[5327 LOCK seg03] pair=(19,20) unchanged pre..end, single_event_const=sz002933, hold_single_const=True, diff=0 PASS (5322-consistent)")
# 交叉表:机制类 / 同种子 / 同事件恒定 vs diff符号
def crosstab(lab,keyfn):
    groups={}
    for r in rows548: groups.setdefault(keyfn(r,audit[r['seg']]),[]).append(r)
    for g in sorted(groups,key=str):
        sel=groups[g]; dd=np.array([r['diff'] for r in sel])
        print(f"[5327 XTAB {lab}={g}] n_seg={len(sel)} segs={[r['seg'] for r in sel]} diff_signs={[audit[r['seg']]['dsign'] for r in sel]} "
              f"diffs={['%+.4f'%r['diff'] for r in sel]} sum_diff={dd.sum():+.4f} zero={int((np.abs(dd)<=1e-12).sum())} pos={int((dd>1e-12).sum())} neg={int((dd<-1e-12).sum())} flips={sum(r['flip'] for r in sel)}/{len(sel)}")
crosstab('mech',lambda r,a:a['mech'])
crosstab('seed_pair_unchanged',lambda r,a:a['seed_unch'])
crosstab('single_event_const_label',lambda r,a:a['single_const'])
crosstab('label_pair_unchanged',lambda r,a:a['lab_unch'])
crosstab('hold_single_const',lambda r,a:a['hold_single_const'])
crosstab('diff_sign',lambda r,a:a['dsign'])
# 汇总计数
for lab,fn in [('seed_unch',lambda a:a['seed_unch']),('single_const',lambda a:a['single_const']),
               ('cross_const',lambda a:a['cross_const']),('lab_unch',lambda a:a['lab_unch']),
               ('hold_single_const',lambda a:a['hold_single_const'])]:
    sel=[k for k in audit if fn(audit[k])]
    nz=[k for k in sel if abs(rows548[k-1]['diff'])>1e-12]
    print(f"[5327 COUNT {lab}] segs={sel} n={len(sel)}/12 nonzero_among={nz} zero_among={[k for k in sel if k not in nz]}")
# 锁定交叉表(本项核心分布,防口径漂移)
assert [k for k in audit if audit[k]['seed_unch']]==[1,2,3,4,7,8,10]
assert [k for k in audit if not audit[k]['seed_unch']]==[5,6,9,11,12]
assert [k for k in audit if audit[k]['single_const']]==[1,2,3,4,7,8,9,10]
assert [k for k in audit if audit[k]['cross_const']]==[11]
assert [k for k in audit if audit[k]['mech'].startswith('E_')]==[5,6]
assert [k for k in audit if audit[k]['mech'].startswith('D_')]==[12]
assert not [k for k in audit if audit[k]['mech'].startswith('C_')]
assert [r['seg'] for r in rows548 if audit[r['seg']]['dsign']=='+']==[5,11,12]
assert [r['seg'] for r in rows548 if audit[r['seg']]['dsign']=='-']==[6,9]
print("[5327 LOCK xtab] seed_unchanged=[1,2,3,4,7,8,10]=zero-diff segs; changed=[5,6,9,11,12]=nonzero (pos 5/11/12, neg 6/9) PASS")
print("[5327 LOCK] within-seg switches match 5317/5322 detail for 12/12 (asserted); pre-seg point added only")

# ---------- 5332新增:变化5段种子切换构成(次数/时点 vs diff符号量级) ----------
print("[5332] changed-5 median-pair seed-switch composition audit (548 @0.5%, segs 05/06/09/11/12)")
# 口径:沿5327审计点 pts[0]=段前日, pts[1..len]=段内各日; 转移 i=0..len-1 为 pts[i]->pts[i+1],
# i=0 是段前->首日(边界), i>=1 段内; 切换=排序后种子对集合变化(有序对仅15/16名互换不算切换,单列);
# 转移 i 的当日 daily_diff=detail daily_diffs[i](中位曲线日log-种子日log中位,同5317;其和与段diff不恒等,段06差单列)
changed=[5,6,9,11,12]
assert [k for k in audit if not audit[k]['seed_unch']]==changed
assert abs(sum(rows548[k-1]['diff'] for k in changed)-0.0859)<1e-3
swinfo={}
for k in changed:
    r=rows548[k-1]; pts=audit[k]['pts']; ln=r['ln']; dd=detail[k]['daily_diffs']
    assert len(pts)==ln+1 and len(dd)==ln
    trans=[]
    for i in range(ln):
        a,b=pts[i],pts[i+1]
        is_sw=a[2]!=b[2]
        repl=len(set(b[2])-set(a[2])) if is_sw else 0
        trans.append(dict(i=i,date=b[0],boundary=(i==0),sw=is_sw,
                          ordered_only=(not is_sw and a[1]!=b[1]),
                          repl=repl,kept=sorted(set(a[2])&set(b[2])),
                          frm=a[2],to=b[2],daily=dd[i]))
    sws=[t for t in trans if t['sw']]; nos=[t for t in trans if not t['sw']]
    # 驻留段(连续同对的审计点数)与回访(非连续重现旧对)
    dwells=[]; cur=1
    for a,b in zip(pts,pts[1:]):
        if a[2]==b[2]: cur+=1
        else: dwells.append(cur); cur=1
    dwells.append(cur)
    seen=[]; revisits=0
    for p in pts:
        if seen and p[2]!=seen[-1] and p[2] in seen: revisits+=1
        seen.append(p[2])
    info=dict(trans=trans,sw_incl=len(sws),sw_within=sum(1 for t in sws if not t['boundary']),
              sw_boundary=int(bool(sws and sws[0]['boundary'])),
              rate_incl=len(sws)/ln,rate_within=(sum(1 for t in sws if not t['boundary'])/max(ln-1,1)),
              distinct_pairs=len({p[2] for p in pts}),
              distinct_seeds=audit[k]['distinct_pair_seeds'],
              repl1=sum(1 for t in sws if t['repl']==1),repl2=sum(1 for t in sws if t['repl']==2),
              ordered_only=sum(1 for t in trans if t['ordered_only']),
              first_sw=sws[0]['i'],last_sw=sws[-1]['i'],
              mean_sw_pos=float(np.mean([t['i'] for t in sws])),
              dwells=dwells,max_dwell=max(dwells),revisits=revisits,
              sw_daily_sum=float(sum(t['daily'] for t in sws)),
              nosw_daily_sum=float(sum(t['daily'] for t in nos)),
              sw_daily_absmean=float(np.mean([abs(t['daily']) for t in sws])),
              nosw_daily_absmean=(float(np.mean([abs(t['daily']) for t in nos])) if nos else float('nan')),
              daily_sum=float(sum(dd)))
    swinfo[k]=info
    print(f"[5332 SEG{k:02d}] {r['d0']}..{r['d1']} len={ln} diff={r['diff']:+.4f} sign={audit[k]['dsign']} absdiff={abs(r['diff']):.4f} flip={'YES' if r['flip'] else 'no'} "
          f"switches_incl_pre={info['sw_incl']}/{ln} rate={info['rate_incl']:.4f} switches_within={info['sw_within']}/{max(ln-1,0)} rate_within={info['rate_within']:.4f} "
          f"boundary_switch={info['sw_boundary']} distinct_pairs={info['distinct_pairs']} distinct_seeds={info['distinct_seeds']} "
          f"replace1={info['repl1']} replace2={info['repl2']} ordered_only_flips={info['ordered_only']} "
          f"first_switch_i={info['first_sw']} last_switch_i={info['last_sw']} mean_switch_pos={info['mean_sw_pos']:.4f} "
          f"first_frac={info['first_sw']/ln:.4f} last_frac={info['last_sw']/ln:.4f} dwells_pts={dwells} max_dwell={info['max_dwell']} revisits={revisits} "
          f"daily_diff_sum={info['daily_sum']:+.4f} daily_minus_segdiff={info['daily_sum']-r['diff']:+.4f} "
          f"switch_day_daily_sum={info['sw_daily_sum']:+.4f} noswitch_day_daily_sum={info['nosw_daily_sum']:+.4f} "
          f"switch_day_absmean={info['sw_daily_absmean']:.4f} noswitch_day_absmean={info['nosw_daily_absmean']:.4f}")
    print(f"[5332 SEG{k:02d} TRANS] " + " ".join(
        f"i{t['i']}{'B' if t['boundary'] else ''}@{t['date']}:{t['frm']}->{t['to']}"
        f"{'/SW%d'%t['repl'] if t['sw'] else ('/ORD' if t['ordered_only'] else '/-')}/daily{t['daily']:+.4f}"
        for t in trans))
# 锁定:切换次数(与5327逐段一致)与diff符号
assert [swinfo[k]['sw_incl'] for k in changed]==[2,5,4,1,2]
assert [swinfo[k]['sw_within'] for k in changed]==[1,4,4,0,1]
assert [audit[k]['dsign'] for k in changed]==['+','-','-','+','+']
print("[5332 LOCK] switches_incl=[2,5,4,1,2] switches_within=[1,4,4,0,1] signs=[+,-,-,+,+] sum_diff=+0.0859 PASS")
# 符号组对照(pos3 vs neg2,只描述)
for lab,sel in [('pos',[5,11,12]),('neg',[6,9]),('all5',changed)]:
    dd=np.array([rows548[k-1]['diff'] for k in sel])
    def med(key): return float(np.median([swinfo[k][key] for k in sel]))
    def mean(key): return float(np.mean([swinfo[k][key] for k in sel]))
    print(f"[5332 SIGN {lab}] segs={sel} n={len(sel)} diff_sum={dd.sum():+.4f} diff_median={np.median(dd):+.4f} absdiff_median={np.median(np.abs(dd)):.4f} absdiff_mean={np.abs(dd).mean():.4f} "
          f"len_med={float(np.median([rows548[k-1]['ln'] for k in sel])):.4f} sw_incl_med={med('sw_incl'):.4f} sw_incl_mean={mean('sw_incl'):.4f} "
          f"rate_med={med('rate_incl'):.4f} rate_mean={mean('rate_incl'):.4f} sw_within_med={med('sw_within'):.4f} "
          f"distinct_seeds_med={med('distinct_seeds'):.4f} distinct_pairs_med={med('distinct_pairs'):.4f} "
          f"first_sw_med={med('first_sw'):.4f} last_frac_med={float(np.median([swinfo[k]['last_sw']/rows548[k-1]['ln'] for k in sel])):.4f} "
          f"boundary_switch_segs={sum(swinfo[k]['sw_boundary'] for k in sel)}/{len(sel)} replace2_total={sum(swinfo[k]['repl2'] for k in sel)} replace1_total={sum(swinfo[k]['repl1'] for k in sel)} "
          f"revisits_total={sum(swinfo[k]['revisits'] for k in sel)} flips={sum(rows548[k-1]['flip'] for k in sel)}/{len(sel)}")
# 量级/次数排序与相关(n=5,只描述,不作显著性)
def ranks(vals):
    order=sorted(range(len(vals)),key=lambda i:vals[i]); rk=[0]*len(vals); i=0
    while i<len(order):
        j=i
        while j+1<len(order) and vals[order[j+1]]==vals[order[i]]: j+=1
        for m in range(i,j+1): rk[order[m]]=(i+j)/2+1
        i=j+1
    return rk
diffs5=np.array([rows548[k-1]['diff'] for k in changed])
for lab,vals in [('sw_incl',[swinfo[k]['sw_incl'] for k in changed]),
                 ('rate_incl',[swinfo[k]['rate_incl'] for k in changed]),
                 ('sw_within',[swinfo[k]['sw_within'] for k in changed]),
                 ('distinct_seeds',[swinfo[k]['distinct_seeds'] for k in changed]),
                 ('distinct_pairs',[swinfo[k]['distinct_pairs'] for k in changed]),
                 ('first_sw',[swinfo[k]['first_sw'] for k in changed]),
                 ('mean_sw_pos',[swinfo[k]['mean_sw_pos'] for k in changed]),
                 ('len',[rows548[k-1]['ln'] for k in changed])]:
    v=np.array(vals,float)
    print(f"[5332 CORR n=5] {lab}={vals} corr_vs_diff={corr(v,diffs5):+.4f} corr_vs_absdiff={corr(v,np.abs(diffs5)):+.4f} "
          f"spearman_vs_diff={corr(np.array(ranks(vals),float),np.array(ranks(list(diffs5)),float)):+.4f} "
          f"spearman_vs_absdiff={corr(np.array(ranks(vals),float),np.array(ranks(list(np.abs(diffs5))),float)):+.4f}")
for lab,key in [('absdiff',None),('diff',None),('sw_incl','sw_incl'),('rate_incl','rate_incl')]:
    if key is None:
        vals=[(k,rows548[k-1]['diff']) for k in changed]
        order=sorted(vals,key=lambda z:-abs(z[1]) if lab=='absdiff' else -z[1])
    else:
        order=sorted([(k,swinfo[k][key]) for k in changed],key=lambda z:-z[1])
    print(f"[5332 RANK by {lab}] {[(k,round(float(v),4)) for k,v in order]}")
# 切换日 vs 非切换日 daily_diff 汇总(5段合并转移,只描述;daily和与段diff差见逐段)
alltr=[t for k in changed for t in swinfo[k]['trans']]
for lab,sel in [('switch',[t for t in alltr if t['sw']]),('noswitch',[t for t in alltr if not t['sw']]),
                ('boundary_switch',[t for t in alltr if t['sw'] and t['boundary']]),
                ('within_switch',[t for t in alltr if t['sw'] and not t['boundary']])]:
    vals=np.array([t['daily'] for t in sel])
    print(f"[5332 DAILY {lab}] n_trans={len(sel)}/{len(alltr)} daily_sum={vals.sum():+.4f} daily_mean={vals.mean():+.4f} "
          f"daily_median={np.median(vals):+.4f} abs_mean={np.abs(vals).mean():.4f} pos={int((vals>1e-12).sum())} neg={int((vals<-1e-12).sum())} zero={int((np.abs(vals)<=1e-12).sum())}")
print(f"[5332 DAILY all5] daily_diff_sum={sum(swinfo[k]['daily_sum'] for k in changed):+.4f} seg_diff_sum={diffs5.sum():+.4f} "
      f"gap={sum(swinfo[k]['daily_sum'] for k in changed)-diffs5.sum():+.4f} (gap solely seg06: {swinfo[6]['daily_sum']-rows548[5]['diff']:+.4f})")

print("formal_pass=0 (5332 changed-5 seed-switch composition audit only; no filter/rule/threshold, no pass claim)")
print("rolling_OOS=UNVERIFIED(not run; no true OOS, paper 0/30)")
print("random_control_diff_t=UNVERIFIED(no random-stock control in this audit; EQW proxy reported)")
