#!/usr/bin/env python3
"""5292 满仓等价波动分解(续5287):548/632满仓缩放后波动与相关. 只审计不调权.
口径完全复用5287三线日曲线:62沿5200引擎,548/632沿冻结脚本build(5)事件+basket(30种子,
单票序贯非重叠,持仓期Cf/open盯市,成本离场日扣).同窗2021-01-04..2026-11-30对齐断言,
单线终值中位与5287对账断言(62 2.7307/548 1.9259/632 1.5274@0.5%,零收益日0.9000/0.9133).

满仓等价三口径(均反事实标尺,非可执行/非调权):
 A 条件(在场)口径:只取中位曲线有变动日(active代理),sd_active即'每天都像在场日'的满仓日波动;
   方差分解 var_total = a*var_active + a(1-a)*mean_active^2 (零日项,近似,ddof差异忽略并打印残差),
   故 sd_total ~= sqrt(a)*sd_active,满仓等价倍数~=1/sqrt(a),不是1/a.
 B 线性杠杆缩放: r/a 与 r/sqrt(a) (a=变动日占比).前者把均值/波动同乘1/a(等价平均仓位拉满的杠杆),
   日收益可<-1或近爆仓,只示不可行上界;后者只把波动拉到条件口径量级、均值也被乘1/sqrt(a).
   线性缩放不改变相关系数(打印断言式对照),相关满仓等价只能靠条件化,不能靠缩放.
 C 时间压缩:删零收益日,终值/MDD不变(零日不改变净值),只压缩日历时间;MDD满仓等价无定义放大,
   观察MDD已是事件序列本身的回撤,低读数来自事件稀疏+单票序贯,不是日波动小.
相关:日无条件 / 双在场日条件 / 一在场一空仓 / 周无条件 / 双有变动周条件;共在场日数vs独立期望;
 548x632全部30x30种子交叉配对(种子独立,配对任意)分布;与62/EQW代理对照.
局限:中位曲线非单种子可投资净值;'有变动'为在场代理(入场日/收益恰零误判);在场日为5日持仓的
 连续块,日收益块内自相关,sqrt(252)年化与条件sd外推满仓均假设iid,只作量级标尺;双在场样本小;
 成本只在离场日扣,条件sd含离场日成本跳变.
formal_pass=0(不调权,不组合优化,不报过线)."""
import datetime as dt
import numpy as np
from collections import defaultdict

COSTS = [0.0025, 0.005, 0.01]
NAMES = ['62', '548', '632']
YEARS = list(range(2021, 2027))
SQ252 = np.sqrt(252)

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

def curve_from_pr(pr):
    return np.concatenate([[1.0], np.cumprod(1 + np.asarray(pr, float))])

# ---------- 三线曲线:与5287逐字同口径 ----------
src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}
exec(src[:src.index('# --- stratification')], g)
o, days = g['o'], g['days']
win = days[o['s']:o['e'] + 1]
cur62 = np.transpose(o['curves'], (0, 2, 1))
mret = g['mret'][o['s']:o['e'] + 1]
assert abs(float(np.median(o['fin'][:, 1])) - 2.7307) < 5e-4

lines = {'62': cur62}
invested = {}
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
    for si, r in enumerate(runs):
        for x in r['trades']:
            inv[si, x['en'] - s_idx:x['ex'] - s_idx + 1] = True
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
    print(f"[{name}] events={len(ev)} taken_med={np.median([len(r['trades']) for r in runs]):.0f} skips={sk} "
          f"invested_day_share_seed_med={np.median(inv.mean(axis=1)):.4f} "
          f"p10={np.percentile(inv.mean(axis=1),10):.4f} p90={np.percentile(inv.mean(axis=1),90):.4f}")

nd = len(win)
med = {n: np.median(lines[n], axis=0) for n in NAMES}
print(f"window {win[0]}..{win[-1]} trading_days={nd} daily_rets={nd-1} (three lines date-aligned, asserted)")

def rets_of(curves3):
    return np.array([np.diff(c) / c[:-1] for c in curves3])

# 对账5287@0.5%
R05 = rets_of([med[n][1] for n in NAMES])
assert abs(float((np.abs(R05[1]) < 1e-12).mean()) - 0.9000) < 5e-4
assert abs(float((np.abs(R05[2]) < 1e-12).mean()) - 0.9133) < 5e-4
assert abs(mdd_of(med['548'][1]) + 0.0866) < 5e-4 and abs(mdd_of(med['632'][1]) + 0.1476) < 5e-4
print("[RECON 5287 @0.5%] 548 medcurve term/mdd/zero=1.9259/-0.0866/0.9000 632=1.5274/-0.1476/0.9133 asserted")

# ---------- A/B/C 满仓等价:中位曲线,三成本 ----------
for ci, c in enumerate(COSTS):
    R = rets_of([med[n][ci] for n in NAMES])
    for j, n in enumerate(NAMES):
        r = R[j]; act = np.abs(r) > 1e-12; a = act.mean(); ra = r[act]
        sd, sda = r.std(ddof=1), ra.std(ddof=1)
        # 方差分解(总体口径精确恒等式): var = a*var_a + a(1-a)*mean_a^2
        var_pop = r.var(ddof=0); rhs = a * ra.var(ddof=0) + a * (1 - a) * ra.mean() ** 2
        down = np.sqrt((np.minimum(r, 0) ** 2).mean()); down_a = np.sqrt((np.minimum(ra, 0) ** 2).mean())
        # B 线性缩放
        lev = r / a; sq = r / np.sqrt(a)
        lev_curve_ok = bool((1 + lev > 0).all())
        lev_term = float(np.prod(1 + lev)) if lev_curve_ok else float('nan')
        lev_mdd = mdd_of(curve_from_pr(lev)) if lev_curve_ok else float('nan')
        sq_term = float(np.prod(1 + sq)); sq_mdd = mdd_of(curve_from_pr(sq))
        # C 时间压缩:删零日
        comp = curve_from_pr(ra)
        print(f"[FULL-EQ {n} cost{c*100:.2f}%] active_share={a:.4f} n_active={int(act.sum())}/{len(r)} "
              f"mean={r.mean():+.6f} mean_active={ra.mean():+.6f} sd={sd:.4f} sd_active={sda:.4f} "
              f"ratio_sd_active/sd={sda/sd:.4f} inv_sqrt_a={1/np.sqrt(a):.4f} inv_a={1/a:.4f} "
              f"ann_vol_obs={sd*SQ252:.4f} ann_vol_full_eq_cond={sda*SQ252:.4f} "
              f"downside_rms={down:.4f} downside_rms_active={down_a:.4f} "
              f"min_day={r.min():+.4f} max_day={r.max():+.4f} min_active={ra.min():+.4f} "
              f"p5_active={np.percentile(ra,5):+.4f} p95_active={np.percentile(ra,95):+.4f} "
              f"var_decomp_resid={var_pop-rhs:.2e} within_share={a*ra.var(ddof=0)/var_pop:.4f} "
              f"between_share={a*(1-a)*ra.mean()**2/var_pop:.4f}")
        print(f"[SCALE {n} cost{c*100:.2f}%] r/a: sd={lev.std(ddof=1):.4f} ann={lev.std(ddof=1)*SQ252:.4f} "
              f"min={lev.min():+.4f} term={lev_term:.4f} mdd={lev_mdd:.4f} (leverage, non-investable scale) | "
              f"r/sqrt(a): sd={sq.std(ddof=1):.4f} ann={sq.std(ddof=1)*SQ252:.4f} term={sq_term:.4f} mdd={sq_mdd:.4f} | "
              f"time-compressed(active only): term={comp[-1]:.4f} mdd={mdd_of(comp):.4f} "
              f"vs observed term={med[n][ci,-1]:.4f} mdd={mdd_of(med[n][ci]):.4f}")

# ---------- 相关:日/周,无条件vs条件 @0.5% 中位曲线 ----------
R = R05
act = [np.abs(R[j]) > 1e-12 for j in range(3)]
pairs = [(1, 2, '548-632'), (0, 1, '62-548'), (0, 2, '62-632')]
for i, j, lab in pairs:
    both = act[i] & act[j]; either = act[i] | act[j]
    a_i, a_j = act[i].mean(), act[j].mean()
    print(f"[CORR-DAILY {lab} @0.5%] uncond={corr(R[i],R[j]):+.4f} n={len(R[i])} "
          f"both_active={corr(R[i][both],R[j][both]):+.4f} n_both={int(both.sum())} "
          f"expected_both_if_indep={a_i*a_j*len(R[i]):.1f} either_active={corr(R[i][either],R[j][either]):+.4f} "
          f"n_either={int(either.sum())} jaccard={both.sum()/either.sum():.4f} "
          f"scaled_r_over_a_corr={corr(R[i]/a_i,R[j]/a_j):+.4f} (linear scaling leaves corr unchanged) "
          f"cov={np.cov(R[i],R[j])[0,1]:.8f} beta_{NAMES[j]}_on_{NAMES[i]}={np.cov(R[i],R[j])[0,1]/R[i].var(ddof=1):+.4f} "
          f"beta_both_active={np.cov(R[i][both],R[j][both])[0,1]/R[i][both].var(ddof=1) if both.sum()>2 else float('nan'):+.4f}")
    # 同向率(双在场)
    if both.sum() > 0:
        print(f"[SIGN {lab} both-active] same_sign_share={float((np.sign(R[i][both])==np.sign(R[j][both])).mean()):.4f} "
              f"both_down={int(((R[i][both]<0)&(R[j][both]<0)).sum())} both_up={int(((R[i][both]>0)&(R[j][both]>0)).sum())} "
              f"mean_{NAMES[i]}_both={R[i][both].mean():+.6f} mean_{NAMES[j]}_both={R[j][both].mean():+.6f} "
              f"sd_{NAMES[i]}_both={R[i][both].std(ddof=1):.4f} sd_{NAMES[j]}_both={R[j][both].std(ddof=1):.4f}")

# 周口径:周log收益,周有变动=该周任一日有变动
wk_ret = {n: defaultdict(float) for n in NAMES}; wk_act = {n: defaultdict(bool) for n in NAMES}
wk_mkt = defaultdict(float)
for t, d in enumerate(win[1:]):
    k = dt.date.fromisoformat(d).isocalendar()[:2]
    for j, n in enumerate(NAMES):
        wk_ret[n][k] += np.log1p(R[j][t]); wk_act[n][k] = wk_act[n][k] or bool(act[j][t])
    wk_mkt[k] += np.log1p(mret[t + 1])
keys = sorted(wk_mkt)
W = {n: np.array([wk_ret[n][k] for k in keys]) for n in NAMES}
WA = {n: np.array([wk_act[n][k] for k in keys]) for n in NAMES}
wmkt = np.array([wk_mkt[k] for k in keys])
for n in NAMES:
    w, wa = W[n], WA[n]
    print(f"[WEEKLY-VOL {n} @0.5%] n_wk={len(keys)} active_wk_share={wa.mean():.4f} n_active_wk={int(wa.sum())} "
          f"sd_wk={w.std(ddof=1):.4f} sd_wk_active={w[wa].std(ddof=1):.4f} ratio={w[wa].std(ddof=1)/w.std(ddof=1):.4f} "
          f"ann_from_wk_obs={w.std(ddof=1)*np.sqrt(52):.4f} ann_from_wk_active={w[wa].std(ddof=1)*np.sqrt(52):.4f} "
          f"mean_wk={w.mean():+.6f} t={tstat(w):+.4f} corr_wk_EQWproxy={corr(w,wmkt):+.4f} "
          f"corr_wk_active_EQWproxy={corr(w[wa],wmkt[wa]):+.4f}")
print(f"[WEEKLY-VOL EQWproxy] sd_wk={wmkt.std(ddof=1):.4f} ann={wmkt.std(ddof=1)*np.sqrt(52):.4f} "
      f"daily_sd={np.std(mret[1:],ddof=1):.4f} ann_daily={np.std(mret[1:],ddof=1)*SQ252:.4f} term={np.exp(wmkt.sum()):.4f}")
for i, j, lab in pairs:
    ni, nj = NAMES[i], NAMES[j]; both = WA[ni] & WA[nj]
    print(f"[CORR-WEEKLY {lab} @0.5%] uncond={corr(W[ni],W[nj]):+.4f} n={len(keys)} "
          f"both_active_wk={corr(W[ni][both],W[nj][both]):+.4f} n_both={int(both.sum())} "
          f"expected_both_if_indep={WA[ni].mean()*WA[nj].mean()*len(keys):.1f}")

# ---------- 种子层 @0.5%:单线分布 + 548x632交叉配对 ----------
seed_rets = {}
for n in NAMES:
    seed_rets[n] = [np.diff(lines[n][si, 1]) / lines[n][si, 1][:-1] for si in range(30)]
    a_s = np.array([(np.abs(r) > 1e-12).mean() for r in seed_rets[n]])
    sd_s = np.array([r.std(ddof=1) for r in seed_rets[n]])
    sda_s = np.array([r[np.abs(r) > 1e-12].std(ddof=1) for r in seed_rets[n]])
    mdd_s = np.array([mdd_of(lines[n][si, 1]) for si in range(30)])
    fin_s = lines[n][:, 1, -1]
    for lab, v in [('active_share', a_s), ('sd', sd_s), ('sd_active', sda_s),
                   ('ann_vol_full_eq', sda_s * SQ252), ('mdd', mdd_s), ('term', fin_s)]:
        print(f"[SEED {n} @0.5% {lab}] med={np.median(v):.4f} p10={np.percentile(v,10):.4f} "
              f"p90={np.percentile(v,90):.4f} min={v.min():.4f} max={v.max():.4f}")

cross_uncond, cross_both, cross_nboth = [], [], []
for r1 in seed_rets['548']:
    a1 = np.abs(r1) > 1e-12
    for r2 in seed_rets['632']:
        both = a1 & (np.abs(r2) > 1e-12)
        cross_uncond.append(corr(r1, r2)); cross_nboth.append(int(both.sum()))
        cross_both.append(corr(r1[both], r2[both]) if both.sum() >= 5 else np.nan)
for lab, v in [('corr_uncond', np.array(cross_uncond)), ('corr_both_active', np.array(cross_both, float)),
               ('n_both_active', np.array(cross_nboth, float))]:
    v = v[~np.isnan(v)]
    print(f"[SEEDCROSS 548x632 900pairs @0.5% {lab}] n={len(v)} med={np.median(v):+.4f} "
          f"p10={np.percentile(v,10):+.4f} p90={np.percentile(v,90):+.4f} min={v.min():+.4f} max={v.max():+.4f}")

# ---------- 逐年/两段 @0.5% 中位曲线:波动与相关 ----------
def seg_stats(idx_ret):
    """idx_ret: 日收益下标(收益t对应win[t]->win[t+1])"""
    out = []
    for j, n in enumerate(NAMES):
        r = R[j][idx_ret]; act_r = np.abs(r) > 1e-12
        sda = r[act_r].std(ddof=1) if act_r.sum() > 2 else float('nan')
        out.append(f"{n}:a={act_r.mean():.4f},sd={r.std(ddof=1):.4f},sd_act={sda:.4f},nact={int(act_r.sum())}")
    both = act[1][idx_ret] & act[2][idx_ret]
    out.append(f"corr548-632={corr(R[1][idx_ret],R[2][idx_ret]):+.4f} "
               f"corr_both={corr(R[1][idx_ret][both],R[2][idx_ret][both]) if both.sum()>2 else float('nan'):+.4f} n_both={int(both.sum())}")
    # 切分终值/MDD(连续曲线)
    for n in ['548', '632']:
        curve = med[n][1]; lo = idx_ret[0]; hi = idx_ret[-1] + 1
        seg = curve[lo:hi + 1] / curve[lo]
        out.append(f"{n}_slice={seg[-1]:.4f}/{mdd_of(seg):.4f}")
    return " ".join(out)

for y in YEARS:
    idx = [t for t in range(nd - 1) if int(win[t + 1][:4]) == y]
    print(f"[YEAR {y} @0.5%] {seg_stats(idx)}")
for tag, yrs in [('2021-23', (2021, 2023)), ('2024-26', (2024, 2026))]:
    idx = [t for t in range(nd - 1) if yrs[0] <= int(win[t + 1][:4]) <= yrs[1]]
    print(f"[SEG {tag} @0.5%] {seg_stats(idx)}")

# 回撤窗(单线)
for n in ['548', '632', '62']:
    curve = med[n][1]
    trough = int(np.argmin(curve / np.maximum.accumulate(curve) - 1))
    peak = int(np.argmax(curve[:trough + 1]))
    print(f"[DDWINDOW {n} @0.5%] peak={win[peak]} trough={win[trough]} mdd={curve[trough]/curve[peak]-1:.4f} "
          f"ndays={trough-peak} active_days_in_window={int((np.abs(np.diff(curve[peak:trough+1])/curve[peak:trough])>1e-12).sum())}")

# 自相关(在场块结构提示)
for j, n in enumerate(NAMES):
    r = R[j]
    print(f"[AUTOCORR {n} @0.5%] lag1_all={corr(r[:-1],r[1:]):+.4f} "
          f"lag1_active_pairs={corr(r[:-1][act[j][:-1]&act[j][1:]],r[1:][act[j][:-1]&act[j][1:]]):+.4f} "
          f"n_active_pairs={int((act[j][:-1]&act[j][1:]).sum())}")

print("CITED 5287 @0.5%: EW MDD improvement cash share avg=99.77%; active-renorm MDD=-0.2560 sd=0.0148; "
      "548/632 zero-ret share=0.9000/0.9133")
print("formal_pass=0 (full-investment-equivalent vol/corr audit only; no weight tuning, no optimization, no pass claim)")
print("rolling_OOS=UNVERIFIED(not run; no true OOS, paper 0/30)")
