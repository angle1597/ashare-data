#!/usr/bin/env python3
"""5297 双在场聚集机制(续5292):548/632双在场40日构成与公告日历聚集. 只审计不调权.
口径完全复用5292:548/632沿冻结脚本build(5)事件+basket(30种子,单票序贯非重叠,
持仓期Cf/open盯市,成本离场日扣),中位曲线有变动日=在场代理(active),日收益t对应
win[t]->win[t+1],在场日期=win[t+1];62/EQW代理沿5200引擎仅作对照.
对账断言:双在场40日/独立期望12.4/双在场相关+0.4712/同向0.7250/双跌13双涨16/
双在场均值548+0.006857,632+0.002858(@0.5%中位曲线).
本项新增:40双在场日逐年逐月/连续段(run)/距最近信号日与入场日(交易日)/持仓窗覆盖
(事件池层+30种子层,中位曲线本身无单一持仓窗故分层报)/公告日历(548 pubDate披露月+
statDate季报月 vs 632增持计划公告月;信号月vs双在场月)/日历条件独立期望(按年/按历月/
按年月格)/循环平移对照(保run结构毁日历对齐;约252日平移近似保季节)/同股重叠/
双在场日市场(EQW代理)构成与控市场偏相关.
548信号日定义:pubDate=披露日,en=披露后首交易日(sig矩阵/by键均在en);
632信号日=增持计划公告日且须为交易日,en=信号日同日.
formal_pass=0(只审计,不调权,不报过线)."""
import bisect
import datetime as dt
import numpy as np
from collections import Counter, defaultdict

COSTS = [0.0025, 0.005, 0.01]
NAMES = ['62', '548', '632']
YEARS = list(range(2021, 2027))

def mdd_of(curve):
    curve = np.asarray(curve, float)
    return float((curve / np.maximum.accumulate(curve) - 1).min())

def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 and x.std(ddof=1) > 0 else float('nan')

def corr(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3 or x.std(ddof=1) == 0 or y.std(ddof=1) == 0:
        return float('nan')
    return float(np.corrcoef(x, y)[0, 1])

def fmt_counter(c):
    return " ".join(f"{k}:{c[k]}" for k in sorted(c))

# ---------- 三线曲线:与5292逐字同口径 ----------
src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}
exec(src[:src.index('# --- stratification')], g)
o, days_all = g['o'], g['days']
win = days_all[o['s']:o['e'] + 1]
cur62 = np.transpose(o['curves'], (0, 2, 1))
mret = g['mret'][o['s']:o['e'] + 1]          # mret[k]对应win[k]当日收益(k>=1)
assert abs(float(np.median(o['fin'][:, 1])) - 2.7307) < 5e-4

lines = {'62': cur62}
invested, meta = {}, {}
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
    inv = np.zeros((30, e_idx - s_idx + 1), bool)
    # 种子层持仓窗:每种子每win日覆盖的trade(或None),供双在场日构成
    seed_cover = [[None] * (e_idx - s_idx + 1) for _ in range(30)]
    for si, r in enumerate(runs):
        for x in r['trades']:
            inv[si, x['en'] - s_idx:x['ex'] - s_idx + 1] = True
            for t in range(x['en'], x['ex'] + 1):
                seed_cover[si][t - s_idx] = x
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
    invested[name] = inv
    # ---- 公告日恢复:buyable事件(en,i)->披露/公告日 ----
    code_idx, full_days = gg['code_idx'], gg['days']
    ann = {}
    if name == '548':
        for code, sd in gg['keep']:                      # sd=pubDate
            bi = bisect.bisect_right(full_days, sd)      # en=披露后首交易日
            if bi < len(full_days) and code in code_idx:
                ann[(bi, code_idx[code])] = sd
        # statDate季报月:(code6,pub)->stat月
        stat_m = {}
        mm = gg['m']
        for c6, pub, stm in zip(mm['code6'], mm['pub'], mm['statDate'].dt.month):
            stat_m[(str(c6), str(pub))] = int(stm)
    else:
        for code, sd in gg['keep']:                      # sd=增持计划公告日=en
            if sd in gg['day_idx'] and code in code_idx:
                ann[(gg['day_idx'][sd], code_idx[code])] = sd
        stat_m = {}
    for x in ev:
        x['ann'] = ann.get((x['en'], x['i']))
        if name == '548' and x['ann']:
            x['stat_month'] = stat_m.get((x['sym'][-6:], x['ann']))
    n_ann = sum(1 for x in ev if x['ann'])
    meta[name] = dict(by=by, ev=ev, runs=runs, s=s_idx, funnel=gg['funnel'],
                      sig=gg['sig'], seed_cover=seed_cover, sk=sk)
    print(f"[{name}] events={len(ev)} taken_med={np.median([len(r['trades']) for r in runs]):.0f} "
          f"signal_days_buyable={len(by)} funnel={gg['funnel']} ann_recovered={n_ann}/{len(ev)} "
          f"invested_day_share_seed_med={np.median(inv.mean(axis=1)):.4f}")

nd = len(win)
med = {n: np.median(lines[n], axis=0) for n in NAMES}
print(f"window {win[0]}..{win[-1]} trading_days={nd} daily_rets={nd-1} (three lines date-aligned, asserted)")

def rets_of(curves3):
    return np.array([np.diff(c) / c[:-1] for c in curves3])

R05 = rets_of([med[n][1] for n in NAMES])
assert abs(float((np.abs(R05[1]) < 1e-12).mean()) - 0.9000) < 5e-4
assert abs(float((np.abs(R05[2]) < 1e-12).mean()) - 0.9133) < 5e-4
assert abs(mdd_of(med['548'][1]) + 0.0866) < 5e-4 and abs(mdd_of(med['632'][1]) + 0.1476) < 5e-4

# ---------- 成本三列:终值/MDD/双在场 ----------
for ci, c in enumerate(COSTS):
    R = rets_of([med[n][ci] for n in NAMES])
    a548, a632 = np.abs(R[1]) > 1e-12, np.abs(R[2]) > 1e-12
    both = a548 & a632
    for n in ['548', '632']:
        fin = lines[n][:, ci, -1]
        print(f"[COST {n} {c*100:.2f}%] term_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
              f"p90={np.percentile(fin,90):.4f} medcurve_term={med[n][ci,-1]:.4f} medcurve_mdd={mdd_of(med[n][ci]):.4f} "
              f"seed_mdd_med={np.median([mdd_of(lines[n][si,ci]) for si in range(30)]):.4f}")
    print(f"[COST both-active {c*100:.2f}%] n548={int(a548.sum())} n632={int(a632.sum())} n_both={int(both.sum())} "
          f"expected_indep={a548.mean()*a632.mean()*len(R[1]):.1f} corr_both={corr(R[1][both],R[2][both]):+.4f} "
          f"corr_uncond={corr(R[1],R[2]):+.4f}")

# ---------- 双在场日主口径@0.5% + 5292对账 ----------
R = R05
act548, act632 = np.abs(R[1]) > 1e-12, np.abs(R[2]) > 1e-12
both = act548 & act632
bt = np.where(both)[0]                       # 收益下标t,日期=win[t+1],win日下标=t+1
bdates = [win[t + 1] for t in bt]
exp_indep = act548.mean() * act632.mean() * len(R[1])
print(f"[RECON 5292 @0.5%] n548={int(act548.sum())} n632={int(act632.sum())} n_both={int(both.sum())} "
      f"expected_indep={exp_indep:.1f} corr_both={corr(R[1][both],R[2][both]):+.4f} corr_uncond={corr(R[1],R[2]):+.4f} "
      f"jaccard={both.sum()/(act548|act632).sum():.4f}")
assert int(both.sum()) == 40 and abs(exp_indep - 12.4) < 0.05
assert abs(corr(R[1][both], R[2][both]) - 0.4712) < 5e-4
same = float((np.sign(R[1][both]) == np.sign(R[2][both])).mean())
print(f"[SIGN both] same_sign_share={same:.4f} both_down={int(((R[1][both]<0)&(R[2][both]<0)).sum())} "
      f"both_up={int(((R[1][both]>0)&(R[2][both]>0)).sum())} "
      f"opp_548up632dn={int(((R[1][both]>0)&(R[2][both]<0)).sum())} opp_548dn632up={int(((R[1][both]<0)&(R[2][both]>0)).sum())} "
      f"mean_548={R[1][both].mean():+.6f} mean_632={R[2][both].mean():+.6f} "
      f"sd_548={R[1][both].std(ddof=1):.4f} sd_632={R[2][both].std(ddof=1):.4f} "
      f"med_548={np.median(R[1][both]):+.6f} med_632={np.median(R[2][both]):+.6f}")
assert abs(same - 0.7250) < 1e-9 and abs(R[1][both].mean() - 0.006857) < 5e-6 and abs(R[2][both].mean() - 0.002858) < 5e-6
# 对照组别:双/单/无
mkt = mret[1:]                               # 与收益t对齐
for lab, m in [('both', both), ('548only', act548 & ~act632), ('632only', act632 & ~act548),
               ('neither', ~act548 & ~act632), ('548active', act548), ('632active', act632)]:
    print(f"[GROUP {lab}] n={int(m.sum())} mean_548={R[1][m].mean():+.6f} mean_632={R[2][m].mean():+.6f} "
          f"mean_EQWproxy={mkt[m].mean():+.6f} sd_EQWproxy={mkt[m].std(ddof=1):.4f} "
          f"EQW_up_share={float((mkt[m]>0).mean()):.4f}")
# 控市场偏相关(双在场40日,两线各对EQW回归取残差)
def resid(y, x):
    X = np.column_stack([np.ones(len(x)), x])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return y - X @ beta, beta
r548_res, b548 = resid(R[1][both], mkt[both])
r632_res, b632 = resid(R[2][both], mkt[both])
print(f"[MKT both] corr_548_EQW={corr(R[1][both],mkt[both]):+.4f} beta_548={b548[1]:+.4f} "
      f"corr_632_EQW={corr(R[2][both],mkt[both]):+.4f} beta_632={b632[1]:+.4f} "
      f"corr_both_raw={corr(R[1][both],R[2][both]):+.4f} corr_both_resid_after_EQW={corr(r548_res,r632_res):+.4f} "
      f"same_sign_as_EQW_548={float((np.sign(R[1][both])==np.sign(mkt[both])).mean()):.4f} "
      f"same_sign_as_EQW_632={float((np.sign(R[2][both])==np.sign(mkt[both])).mean()):.4f}")

# ---------- 逐年/逐月/年月构成 + 日历条件独立期望 ----------
ret_dates = win[1:]
yr = np.array([int(d[:4]) for d in ret_dates]); mo = np.array([int(d[5:7]) for d in ret_dates])
for y in YEARS:
    m = yr == y
    bm = both & m
    print(f"[YEAR {y}] ndays={int(m.sum())} n548={int((act548&m).sum())} n632={int((act632&m).sum())} "
          f"n_both={int(bm.sum())} expected_indep_within_year={(act548&m).sum()*(act632&m).sum()/m.sum():.2f} "
          f"corr_both={corr(R[1][bm],R[2][bm]) if bm.sum()>2 else float('nan'):+.4f} "
          f"mean548_both={R[1][bm].mean() if bm.sum() else float('nan'):+.6f} mean632_both={R[2][bm].mean() if bm.sum() else float('nan'):+.6f} "
          f"same_sign={float((np.sign(R[1][bm])==np.sign(R[2][bm])).mean()) if bm.sum() else float('nan'):.4f} "
          f"548_slice={med['548'][1][np.where(m)[0][-1]+1]/med['548'][1][np.where(m)[0][0]]:.4f} "
          f"632_slice={med['632'][1][np.where(m)[0][-1]+1]/med['632'][1][np.where(m)[0][0]]:.4f}")
for tag, yrs in [('2021-23', (2021, 2023)), ('2024-26', (2024, 2026))]:
    m = (yr >= yrs[0]) & (yr <= yrs[1]); bm = both & m
    print(f"[SEG {tag}] ndays={int(m.sum())} n548={int((act548&m).sum())} n632={int((act632&m).sum())} "
          f"n_both={int(bm.sum())} expected_indep_within_seg={(act548&m).sum()*(act632&m).sum()/m.sum():.2f} "
          f"corr_both={corr(R[1][bm],R[2][bm]):+.4f} mean548_both={R[1][bm].mean():+.6f} mean632_both={R[2][bm].mean():+.6f}")
exp_month = exp_ym = exp_year = 0.0
for mmth in range(1, 13):
    m = mo == mmth; bm = both & m
    e_m = (act548 & m).sum() * (act632 & m).sum() / m.sum()
    exp_month += e_m
    print(f"[MONTH {mmth:02d}] ndays={int(m.sum())} n548={int((act548&m).sum())} n632={int((act632&m).sum())} "
          f"n_both={int(bm.sum())} share_both={bm.sum()/40:.4f} expected_indep_within_month={e_m:.2f} "
          f"mean548_both={R[1][bm].mean() if bm.sum() else float('nan'):+.6f} mean632_both={R[2][bm].mean() if bm.sum() else float('nan'):+.6f}")
for y in YEARS:
    m = yr == y
    exp_year += (act548 & m).sum() * (act632 & m).sum() / m.sum()
    for mmth in range(1, 13):
        c = m & (mo == mmth)
        if c.sum():
            exp_ym += (act548 & c).sum() * (act632 & c).sum() / c.sum()
print(f"[CAL-EXPECTED] overall_indep={exp_indep:.2f} given_year_marginals={exp_year:.2f} "
      f"given_calendar_month_marginals={exp_month:.2f} given_year_month_cells={exp_ym:.2f} observed=40 "
      f"ratio_obs/exp_year={40/exp_year:.4f} ratio_obs/exp_month={40/exp_month:.4f} ratio_obs/exp_ym={40/exp_ym:.4f}")
print(f"[CAL-EXCESS] excess_over_overall={40-exp_indep:.2f} explained_by_calendar_month={exp_month-exp_indep:.2f} "
      f"share={(exp_month-exp_indep)/(40-exp_indep):.4f} explained_by_year_month={exp_ym-exp_indep:.2f} "
      f"share={(exp_ym-exp_indep)/(40-exp_indep):.4f} residual_within_ym={40-exp_ym:.2f} "
      f"share_both_of_548active={40/int(act548.sum()):.4f} share_both_of_632active={40/int(act632.sum()):.4f}")
# 日历条件零分布:格内循环平移632在场(保格内边际计数与块碎片,毁格内对齐),5000次固定种子
rng = np.random.default_rng(0)
def cell_roll_null(cells, reps=5000):
    vals = np.empty(reps)
    for r in range(reps):
        rolled = np.zeros_like(act632)
        for idx in cells:
            rolled[idx] = np.roll(act632[idx], int(rng.integers(len(idx))))
        vals[r] = int((act548 & rolled).sum())
    return vals
ym_cells = [np.where((yr == y) & (mo == m))[0] for y in YEARS for m in range(1, 13)
            if ((yr == y) & (mo == m)).sum() > 0]
yr_cells = [np.where(yr == y)[0] for y in YEARS]
for lab, cells in [('within_year', yr_cells), ('within_year_month', ym_cells)]:
    v = cell_roll_null(cells)
    print(f"[NULL-ROLL {lab}] reps=5000 mean={v.mean():.2f} sd={v.std(ddof=1):.2f} p50={np.percentile(v,50):.1f} "
          f"p90={np.percentile(v,90):.1f} p95={np.percentile(v,95):.1f} p99={np.percentile(v,99):.1f} max={v.max():.0f} "
          f"share_ge40={float((v>=40).mean()):.4f} z_obs={(40-v.mean())/v.std(ddof=1):+.2f}")
# 年月格明细(仅双在场>0或两线均有在场的格)
for y in YEARS:
    for mmth in range(1, 13):
        c = (yr == y) & (mo == mmth)
        if c.sum() and (both & c).sum() > 0:
            print(f"[YM {y}-{mmth:02d}] ndays={int(c.sum())} n548={int((act548&c).sum())} n632={int((act632&c).sum())} "
                  f"n_both={int((both&c).sum())} expected_cell={(act548&c).sum()*(act632&c).sum()/c.sum():.2f} "
                  f"dates={','.join(d[8:10] for d in np.array(ret_dates)[both&c])}")

# ---------- 连续段(run) ----------
def runs_of(mask):
    out, start = [], None
    for t in range(len(mask)):
        if mask[t] and start is None:
            start = t
        if start is not None and (not mask[t] or t == len(mask) - 1):
            end = t if (mask[t] and t == len(mask) - 1) else t - 1
            out.append((start, end)); start = None
    return out
for lab, mask in [('548active', act548), ('632active', act632), ('both', both)]:
    rr = runs_of(mask)
    lens = Counter(e - s + 1 for s, e in rr)
    print(f"[RUNS {lab}] n_runs={len(rr)} total_days={int(mask.sum())} len_dist={fmt_counter(lens)} "
          f"max_len={max(e-s+1 for s,e in rr)} mean_len={mask.sum()/len(rr):.4f}")
bruns = runs_of(both)
for s, e in bruns:
    print(f"[BOTH-RUN] {win[s+1]}..{win[e+1]} len={e-s+1} "
          f"sum548={R[1][s:e+1].sum():+.4f} sum632={R[2][s:e+1].sum():+.4f} sumEQW={mkt[s:e+1].sum():+.4f}")
gaps = np.diff(bt)
print(f"[BOTH-GAPS trading_days_between] n_gaps={len(gaps)} median={np.median(gaps):.1f} mean={gaps.mean():.2f} "
      f"max={gaps.max()} gap1_share={float((gaps==1).mean()):.4f} gaps_le5={int((gaps<=5).sum())} gaps_gt60={int((gaps>60).sum())}")
# 双在场日在各自在场run中的位置(第几日/距run首)
for lab, mask in [('548', act548), ('632', act632)]:
    pos = []
    for s, e in runs_of(mask):
        for t in range(s, e + 1):
            if both[t]:
                pos.append(t - s)          # 0=该线在场run首日
    print(f"[BOTH-POS-IN-{lab}RUN] offset_from_run_start_dist={fmt_counter(Counter(pos))} "
          f"share_at_run_start={float((np.array(pos)==0).mean()):.4f}")

# ---------- 循环平移对照(保run/总数,毁对齐) ----------
overlaps = np.array([int((act548 & np.roll(act632, k)).sum()) for k in range(1, len(R[1]))])
top_shifts = sorted([(int(overlaps[k - 1]), k) for k in range(1, len(R[1]))], reverse=True)[:5]
print(f"[SHIFT top] (overlap,shift_td)={top_shifts}")
print(f"[SHIFT all] n_shifts={len(overlaps)} mean={overlaps.mean():.2f} sd={overlaps.std(ddof=1):.2f} "
      f"p50={np.percentile(overlaps,50):.1f} p90={np.percentile(overlaps,90):.1f} p95={np.percentile(overlaps,95):.1f} "
      f"p99={np.percentile(overlaps,99):.1f} max={overlaps.max()} share_ge40={float((overlaps>=40).mean()):.4f} "
      f"share_ge30={float((overlaps>=30).mean()):.4f}")
for lab, ks in [('shift_pm10_excl', [k for k in range(1, len(R[1])) if min(k, len(R[1]) - k) > 10]),
                ('season_approx_252x', [k for k in range(1, len(R[1]))
                                        if any(abs(k - 252 * j) <= 10 or abs(k - (len(R[1]) - 252 * j)) <= 10
                                               for j in range(1, 6))])]:
    v = np.array([int((act548 & np.roll(act632, k)).sum()) for k in ks])
    print(f"[SHIFT {lab}] n={len(v)} mean={v.mean():.2f} sd={v.std(ddof=1):.2f} p90={np.percentile(v,90):.1f} "
          f"max={v.max()} share_ge40={float((v>=40).mean()):.4f} values_ge25={sorted([int(x) for x in v if x>=25], reverse=True)}")

# ---------- 信号/入场/持仓窗关系 ----------
# 事件池层:buyable事件窗[en,ex](全日历下标),win日下标=en-s
for name in ['548', '632']:
    ev, s_idx = meta[name]['ev'], meta[name]['s']
    ens = sorted(set(x['en'] - s_idx for x in ev))
    # 距最近入场日(交易日,带符号:双在场win日 - 最近en;并列取绝对小者/较早)
    signed, cover_n, cover_off, ann_lag = [], [], [], []
    for t in bt:
        d = t + 1
        cand = sorted(ens, key=lambda en: (abs(d - en), en))
        signed.append(d - cand[0])
        cov = [x for x in ev if x['en'] - s_idx <= d <= x['ex'] - s_idx]
        cover_n.append(len(cov))
        cover_off += [d - (x['en'] - s_idx) for x in cov]
        anns = [x['ann'] for x in ev if x['ann']]
        if anns:
            bd = dt.date.fromisoformat(win[d])
            diffs = [(bd - dt.date.fromisoformat(a)).days for a in anns]
            ann_lag.append(min(diffs, key=lambda z: (abs(z), z)))
    signed, cover_n = np.array(signed), np.array(cover_n)
    print(f"[REL {name} eventpool] buyable_events={len(ev)} distinct_entry_days={len(ens)} "
          f"both_covered_by_any_event_window={int((cover_n>0).sum())}/40 cover_count_dist={fmt_counter(Counter(cover_n.tolist()))} "
          f"cover_offset_dist={fmt_counter(Counter(cover_off))}")
    print(f"[REL {name} nearest_entry] signed_dist_dist={fmt_counter(Counter(signed.tolist()))} "
          f"abs_median={np.median(np.abs(signed)):.1f} within_0_4_after_entry={int(((signed>=0)&(signed<=4)).sum())}/40 "
          f"before_nearest_entry={int((signed<0).sum())}/40")
    print(f"[REL {name} nearest_announcement_calendardays] signed_dist_median={np.median(ann_lag):.1f} "
          f"abs_median={np.median(np.abs(ann_lag)):.1f} dist={fmt_counter(Counter(ann_lag))}")
    # 种子层:双在场日种子在场份额/窗内位置/入场日份额
    inv, cover = invested[name], meta[name]['seed_cover']
    shares, offs, entry_share, syms_both = [], [], [], []
    for t in bt:
        d = t + 1
        shares.append(inv[:, d].mean())
        entry_share.append(np.mean([cover[si][d] is not None and cover[si][d]['en'] - s_idx == d for si in range(30)]))
        offs += [d - (cover[si][d]['en'] - s_idx) for si in range(30) if cover[si][d] is not None]
    shares = np.array(shares)
    print(f"[REL {name} seedlayer] invested_share_on_bothdays mean={shares.mean():.4f} median={np.median(shares):.4f} "
          f"min={shares.min():.4f} max={shares.max():.4f} entry_day_share_mean={np.mean(entry_share):.4f} "
          f"position_offset_dist_seeddats={fmt_counter(Counter(offs))} n_seeddays={len(offs)}")
    # 对照:该线单在场日种子在场份额
    solo = np.where(act548 & ~act632)[0] if name == '548' else np.where(act632 & ~act548)[0]
    print(f"[REL {name} seedlayer_solo] n_solo={len(solo)} invested_share_mean={np.mean([inv[:, t+1].mean() for t in solo]):.4f}")

# 入场日对齐:两线distinct入场日间距
ens = {n: sorted(set(x['en'] - meta[n]['s'] for x in meta[n]['ev'])) for n in ['548', '632']}
pair_lags = [a - b for a in ens['548'] for b in ens['632'] if abs(a - b) <= 10]
print(f"[ENTRY-PAIRS] distinct_entry_days 548={len(ens['548'])} 632={len(ens['632'])} "
      f"pairs_within_pm10td={len(pair_lags)} lag548minus632_dist={fmt_counter(Counter(pair_lags))} "
      f"same_entry_day_pairs={sum(1 for a in ens['548'] for b in ens['632'] if a==b)}")
# 事件窗重叠对(池层,多对多)
ov_pairs, ov_lags, ov_samesym, ov_days = 0, [], 0, 0
for a in meta['548']['ev']:
    for b in meta['632']['ev']:
        lo, hi = max(a['en'], b['en']), min(a['ex'], b['ex'])
        if lo <= hi:
            ov_pairs += 1; ov_lags.append(a['en'] - b['en']); ov_days += hi - lo + 1
            ov_samesym += int(a['sym'] == b['sym'])
print(f"[WINDOW-PAIRS pool] overlapping_event_pairs={ov_pairs} total_pair_overlap_days={ov_days} "
      f"same_sym_pairs={ov_samesym} entry_lag548minus632_dist={fmt_counter(Counter(ov_lags))}")
# 双在场日同股覆盖(池层)
same_sym_days, inter_counts = 0, []
for t in bt:
    d = t + 1
    s548 = set(x['sym'] for x in meta['548']['ev'] if x['en'] - meta['548']['s'] <= d <= x['ex'] - meta['548']['s'])
    s632 = set(x['sym'] for x in meta['632']['ev'] if x['en'] - meta['632']['s'] <= d <= x['ex'] - meta['632']['s'])
    inter_counts.append(len(s548 & s632)); same_sym_days += int(len(s548 & s632) > 0)
print(f"[SAME-SYM bothdays pool] days_with_common_covering_sym={same_sym_days}/40 inter_count_dist={fmt_counter(Counter(inter_counts))}")
# 种子层双在场日同股(30x30交叉,种子独立)
cross_same, cross_bothinv = [], []
for t in bt:
    d = t + 1
    c548 = [meta['548']['seed_cover'][si][d] for si in range(30)]
    c632 = [meta['632']['seed_cover'][si][d] for si in range(30)]
    pairs = [(a, b) for a in c548 for b in c632 if a is not None and b is not None]
    cross_bothinv.append(len(pairs) / 900)
    cross_same.append(np.mean([a['sym'] == b['sym'] for a, b in pairs]) if pairs else np.nan)
print(f"[SEEDCROSS bothdays] both_invested_share_mean={np.mean(cross_bothinv):.4f} median={np.median(cross_bothinv):.4f} "
      f"same_sym_share_given_bothinv_mean={np.nanmean(cross_same):.4f} max={np.nanmax(cross_same):.4f}")

# ---------- 公告日历:信号月 vs 双在场月 ----------
for name in ['548', '632']:
    ev, s_idx = meta[name]['ev'], meta[name]['s']
    sig = meta[name]['sig']
    sig_ev_month = Counter(int(win[t - s_idx][5:7]) for t in range(s_idx, s_idx + nd) for _ in range(int(sig[t].sum())))
    sig_day_month = Counter(int(win[t - s_idx][5:7]) for t in range(s_idx, s_idx + nd) if sig[t].any())
    buy_ev_en_month = Counter(int(x['date'][5:7]) for x in ev)
    buy_day_en_month = Counter(int(win[en][5:7]) for en in ens[name])
    ann_month = Counter(int(x['ann'][5:7]) for x in ev if x['ann'])
    taken_en_month = Counter()
    for r in meta[name]['runs']:
        for x in r['trades']:
            taken_en_month[int(x['date'][5:7])] += 1
    act_month = Counter(mo[np.where(act548 if name == '548' else act632)[0]].tolist())
    print(f"[CAL {name} lowcold_signal_events_enmonth] n={sum(sig_ev_month.values())} {fmt_counter(sig_ev_month)}")
    print(f"[CAL {name} lowcold_signal_days_enmonth] n={sum(sig_day_month.values())} {fmt_counter(sig_day_month)}")
    print(f"[CAL {name} buyable_events_enmonth] n={len(ev)} {fmt_counter(buy_ev_en_month)}")
    print(f"[CAL {name} buyable_entry_days_enmonth] n={len(ens[name])} {fmt_counter(buy_day_en_month)}")
    print(f"[CAL {name} buyable_events_announcementmonth] n={sum(ann_month.values())} {fmt_counter(ann_month)}")
    print(f"[CAL {name} taken_trades_enmonth_30seeds_total] n={sum(taken_en_month.values())} {fmt_counter(taken_en_month)}")
    print(f"[CAL {name} active_days_month] n={sum(act_month.values())} {fmt_counter(act_month)}")
    if name == '548':
        stat_month = Counter(x['stat_month'] for x in ev if x.get('stat_month'))
        ann_by_stat = defaultdict(Counter)
        for x in ev:
            if x.get('stat_month') and x['ann']:
                ann_by_stat[x['stat_month']][int(x['ann'][5:7])] += 1
        print(f"[CAL 548 buyable_events_statmonth] n={sum(stat_month.values())} {fmt_counter(stat_month)}")
        for k in sorted(ann_by_stat):
            print(f"[CAL 548 stat{k:02d}->pubmonth] {fmt_counter(ann_by_stat[k])}")
both_month = Counter(mo[bt].tolist())
print(f"[CAL both_active_days_month] n=40 {fmt_counter(both_month)}")
# 集中度:前3月份额
for lab, c in [('548ann', Counter(int(x['ann'][5:7]) for x in meta['548']['ev'] if x['ann'])),
               ('632ann', Counter(int(x['ann'][5:7]) for x in meta['632']['ev'] if x['ann'])),
               ('548active', Counter(mo[np.where(act548)[0]].tolist())),
               ('632active', Counter(mo[np.where(act632)[0]].tolist())),
               ('both', both_month)]:
    top3 = sum(v for _, v in c.most_common(3))
    print(f"[CAL-CONC {lab}] top3_months={c.most_common(3)} top3_share={top3/sum(c.values()):.4f} n={sum(c.values())}")

# 实际选中交易对(seed0;入场时点跨种子是否一致一并断言式打印)
for name in ['548', '632']:
    en_sets = [tuple(x['en'] for x in r['trades']) for r in meta[name]['runs']]
    print(f"[TAKEN-TIMING {name}] trades_seed0={len(en_sets[0])} distinct_entry_timing_across_30seeds={len(set(en_sets))}")
t548, t632 = meta['548']['runs'][0]['trades'], meta['632']['runs'][0]['trades']
tpairs = []
for a in t548:
    for b in t632:
        lo, hi = max(a['en'], b['en']), min(a['ex'], b['ex'])
        if lo <= hi:
            tpairs.append((a, b, hi - lo + 1))
print(f"[TAKEN-PAIRS seed0] overlapping_taken_pairs={len(tpairs)} sum_overlap_days={sum(p[2] for p in tpairs)} "
      f"overlap_len_dist={fmt_counter(Counter(p[2] for p in tpairs))} "
      f"entry_lag548minus632_dist={fmt_counter(Counter(p[0]['en']-p[1]['en'] for p in tpairs))} "
      f"same_sym={sum(1 for p in tpairs if p[0]['sym']==p[1]['sym'])}")
for a, b, ln in tpairs:
    print(f"[TAKEN-PAIR] 548 {a['date']}..ex_off{a['ex']-a['en']} {a['sym']} | 632 {b['date']}..ex_off{b['ex']-b['en']} {b['sym']} | overlap_days={ln}")

# ---------- 周口径(P2按周等权t + 对照差t) ----------
wk_ret = {n: defaultdict(float) for n in NAMES}; wk_mkt = defaultdict(float)
for t, d in enumerate(win[1:]):
    k = dt.date.fromisoformat(d).isocalendar()[:2]
    for j, n in enumerate(NAMES):
        wk_ret[n][k] += np.log1p(R[j][t])
    wk_mkt[k] += np.log1p(mkt[t])
keys = sorted(wk_mkt)
W = {n: np.array([wk_ret[n][k] for k in keys]) for n in NAMES}
wmkt = np.array([wk_mkt[k] for k in keys])
for n in NAMES:
    print(f"[WEEKLY {n} @0.5%] n_wk={len(keys)} mean_wk={W[n].mean():+.6f} t={tstat(W[n]):+.4f} "
          f"diff_vs_EQW_mean={W[n].mean()-wmkt.mean():+.6f} diff_t={tstat(W[n]-wmkt):+.4f} corr_wk_EQW={corr(W[n],wmkt):+.4f}")
print(f"[WEEKLY EQWproxy] n_wk={len(keys)} mean_wk={wmkt.mean():+.6f} t={tstat(wmkt):+.4f} sd_wk={wmkt.std(ddof=1):.4f} term={np.exp(wmkt.sum()):.4f}")

# 40日明细
for t in bt:
    print(f"[BOTH-DAY] {win[t+1]} r548={R[1][t]:+.4f} r632={R[2][t]:+.4f} rEQW={mkt[t]:+.4f}")

print("formal_pass=0 (both-active clustering/calendar audit only; no weight tuning, no pass claim)")
print("rolling_OOS=UNVERIFIED(not run; no true OOS, paper 0/30)")
print("random_control_diff_t=UNVERIFIED(no random-stock control in this audit; EQW proxy diff t reported)")
