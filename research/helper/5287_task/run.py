#!/usr/bin/env python3
"""5287 组合现金稀释分解(续5284):等权组合回撤改善中现金稀释与真分散份额. 只审计.
三线日曲线口径完全复用5284: 62沿5200引擎(T信号T+1收盘买,8槽,持10日,候选>20爆发日不进槽,30种子);
548/632沿冻结脚本build(5)事件+basket(30种子,单票序贯非重叠,持仓期Cf/open盯市,成本离场日扣).
同窗2021-01-04..2026-11-30对齐断言; 单线终值中位与5284/5273对账断言.
分解(中位曲线主口径, 日再平衡):
 实际EW      pr=(r62+r548+r632)/3
 纯现金对照  pr=r62/3              (548/632两袖换现金: 只有稀释, 无分散/无其收益)
 在场重归一  pr=等权于当日有变动的线 (62常在场; 548/632空仓日权重转给在场线, 满仓无杠杆:
                                      去掉现金稀释, 保留在场日相对等权与真实时点相关)
 62单线      pr=r62
两条路径分解MDD/波动改善(路径依赖, 取平均=Shapley式):
 路径1 现金先行: 62 -> 纯现金 -> 实际EW   (现金份额=前段, 548/632增量=后段)
 路径2 分散先行: 62 -> 在场重归一 -> 实际EW (满仓分散份额=前段, 现金份额=后段)
辅: 种子配对分布(@0.5%, 种子号配对任意); 548/632日收益独立置换500次(保零收益日占比与边际分布,
 破时点相关/聚集)对照; 回撤峰谷窗内贡献; 逐年/两段; 周t.
局限: 中位曲线非可投资净值; '有变动'为在场代理(持仓日收益恰为零/入场日等极少数误判);
 MDD为路径极值非可加量, 分解份额随路径变, 只报两路径与平均; 在场重归一改变62权重时序
 (空仓日62满仓)并非可执行规则, 仅反事实审计; 置换破坏自相关/聚集/季节性.
formal_pass=0(不调权, 不立新组合规则, 不报过线)."""
import datetime as dt
import numpy as np
from collections import defaultdict

COSTS = [0.0025, 0.005, 0.01]
NAMES = ['62', '548', '632']
YEARS = list(range(2021, 2027))

def mdd_of(curve):
    curve = np.asarray(curve, float)
    return float((curve / np.maximum.accumulate(curve) - 1).min())

def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

def curve_from_pr(pr):
    return np.concatenate([[1.0], np.cumprod(1 + np.asarray(pr, float))])

# ---------- 三线曲线: 与5284逐字同口径 ----------
src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}
exec(src[:src.index('# --- stratification')], g)
o, days = g['o'], g['days']
win = days[o['s']:o['e'] + 1]
cur62 = np.transpose(o['curves'], (0, 2, 1))          # seed,cost,day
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
    print(f"[{name}] events={len(ev)} taken_med={np.median([len(r['trades']) for r in runs]):.0f} skips={sk}")

nd = len(win)
med = {n: np.median(lines[n], axis=0) for n in NAMES}   # cost,day
print(f"window {win[0]}..{win[-1]} trading_days={nd} daily_rets={nd-1} (three lines date-aligned, asserted)")

def rets_of(curves3):
    return np.array([np.diff(c) / c[:-1] for c in curves3])   # 3 x (nd-1)

def variants(R):
    """R: 3x(nd-1) 日收益 -> dict name->组合日收益"""
    active = (np.abs(R) > 1e-12).astype(float)
    denom = active.sum(axis=0)
    w_act = np.where(denom > 0, active / np.maximum(denom, 1), 0.0)
    return {
        'EW_actual': R.mean(axis=0),
        'cash_only_62over3': R[0] / 3,
        'active_renorm': (w_act * R).sum(axis=0),
        '62_alone': R[0],
        '548_alone': R[1],
        '632_alone': R[2],
        '62+548+1/3cash': (R[0] + R[1]) / 3,
        '62+632+1/3cash': (R[0] + R[2]) / 3,
        '548+632+1/3cash': (R[1] + R[2]) / 3,
    }

def stats(pr):
    c = curve_from_pr(pr)
    return c[-1], mdd_of(c), float(np.std(pr, ddof=1))

# ---------- 主分解: 中位曲线, 三成本 ----------
for ci, c in enumerate(COSTS):
    R = rets_of([med[n][ci] for n in NAMES])
    V = variants(R)
    S = {k: stats(v) for k, v in V.items()}
    for k in V:
        print(f"[VAR {k}] cost{c*100:.2f}% term={S[k][0]:.4f} mdd={S[k][1]:.4f} daily_sd={S[k][2]:.4f}")
    # 对账5284
    if ci == 1:
        assert abs(S['EW_actual'][0] - 2.1043) < 5e-4 and abs(S['EW_actual'][1] + 0.0977) < 5e-4
        assert abs(S['62_alone'][1] + 0.2610) < 5e-4
    for metric, idx in [('MDDabs', 1), ('daily_sd', 2)]:
        base = abs(S['62_alone'][idx]); ew = abs(S['EW_actual'][idx])
        cash = abs(S['cash_only_62over3'][idx]); act = abs(S['active_renorm'][idx])
        total = base - ew
        p1_cash, p1_inc = base - cash, cash - ew        # 现金先行: 现金 / 548+632增量
        p2_div, p2_cash = base - act, act - ew          # 分散先行: 满仓分散 / 现金
        avg_cash = (p1_cash + p2_cash) / 2
        avg_rest = total - avg_cash
        print(f"[DECOMP {metric} cost{c*100:.2f}%] base62={base:.4f} EW={ew:.4f} total_improve={total:.4f} "
              f"path1_cash_first: cash={p1_cash:.4f}({p1_cash/total:.4f}) incr548632={p1_inc:.4f}({p1_inc/total:.4f}) | "
              f"path2_div_first: fullinvest_div={p2_div:.4f}({p2_div/total:.4f}) cash={p2_cash:.4f}({p2_cash/total:.4f}) | "
              f"avg_cash={avg_cash:.4f}({avg_cash/total:.4f}) avg_rest={avg_rest:.4f}({avg_rest/total:.4f})")
    # 方差口径: 实际 vs 零相关假想 vs 纯现金
    var = np.var(R, axis=1, ddof=1)
    cov = np.cov(R)
    var_ew = float(np.var(V['EW_actual'], ddof=1))
    var_uncorr = float(var.sum() / 9)
    print(f"[VARDECOMP cost{c*100:.2f}%] var_EW={var_ew:.8f} var_if_uncorrelated={var_uncorr:.8f} "
          f"corr_penalty_ratio={var_ew/var_uncorr:.4f} var_62={var[0]:.8f} var_cashonly={var[0]/9:.8f} "
          f"cov62-548={cov[0,1]:.8f} cov62-632={cov[0,2]:.8f} cov548-632={cov[1,2]:.8f}")
    # 在场结构
    act = np.abs(R) > 1e-12
    print(f"[ACTIVE cost{c*100:.2f}%] move_day_share 62={act[0].mean():.4f} 548={act[1].mean():.4f} 632={act[2].mean():.4f} "
          f"n_active_dist 1:{float((act.sum(axis=0)==1).mean()):.4f} 2:{float((act.sum(axis=0)==2).mean()):.4f} "
          f"3:{float((act.sum(axis=0)==3).mean()):.4f} 0:{float((act.sum(axis=0)==0).mean()):.4f} "
          f"avg_weight_active_renorm 62={np.where(act.sum(axis=0)>0, act[0]/np.maximum(act.sum(axis=0),1),0).mean():.4f}")

# ---------- 种子配对分布 @0.5% ----------
rows = []
for si in range(30):
    R = rets_of([lines[n][si, 1] for n in NAMES])
    V = variants(R)
    S = {k: stats(v) for k, v in V.items()}
    base, ew = abs(S['62_alone'][1]), abs(S['EW_actual'][1])
    cash, act = abs(S['cash_only_62over3'][1]), abs(S['active_renorm'][1])
    total = base - ew
    avg_cash = ((base - cash) + (act - ew)) / 2
    rows.append([S['EW_actual'][0], S['EW_actual'][1], S['cash_only_62over3'][0], S['cash_only_62over3'][1],
                 S['active_renorm'][0], S['active_renorm'][1], S['62_alone'][1],
                 total, avg_cash, avg_cash / total if total > 0 else np.nan,
                 (base - cash) / total if total > 0 else np.nan,
                 (act - ew) / total if total > 0 else np.nan,
                 base - act])
rows = np.array(rows)
labels = ['EW_term', 'EW_mdd', 'cash_term', 'cash_mdd', 'active_term', 'active_mdd', '62_mdd',
          'mdd_total_improve', 'avg_cash_pp', 'avg_cash_share', 'path1_cash_share',
          'path2_cash_share', 'fullinvest_div_pp']
for j, lab in enumerate(labels):
    v = rows[:, j]
    print(f"[SEEDPAIRED @0.5% {lab}] med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} "
          f"min={v.min():.4f} max={v.max():.4f}")

# ---------- 置换对照 @0.5% 中位曲线: 548/632日收益独立置换500次 ----------
R = rets_of([med[n][1] for n in NAMES])
rng = np.random.default_rng(5287)
perm_term, perm_mdd, perm_sd = [], [], []
for _ in range(500):
    Rp = np.vstack([R[0], rng.permutation(R[1]), rng.permutation(R[2])])
    t, m, sd = stats(Rp.mean(axis=0))
    perm_term.append(t); perm_mdd.append(m); perm_sd.append(sd)
act_t, act_m, act_sd = stats(R.mean(axis=0))
for lab, v, a in [('term', perm_term, act_t), ('mdd', perm_mdd, act_m), ('daily_sd', perm_sd, act_sd)]:
    v = np.array(v)
    print(f"[PERMUTE548632 500x @0.5% {lab}] med={np.median(v):.4f} p10={np.percentile(v,10):.4f} "
          f"p90={np.percentile(v,90):.4f} actual={a:.4f} actual_pctile={float((v < a).mean()):.4f}")

# ---------- 回撤峰谷窗贡献 @0.5% 中位曲线 ----------
V = variants(R)
for tag in ['EW_actual', '62_alone', 'cash_only_62over3', 'active_renorm']:
    c = curve_from_pr(V[tag])
    trough = int(np.argmin(c / np.maximum.accumulate(c) - 1))
    peak = int(np.argmax(c[:trough + 1]))
    # 窗内日收益下标 peak..trough-1 (收益i对应win[i]->win[i+1])
    seg = R[:, peak:trough]
    contrib = (seg / 3).sum(axis=1)
    act = np.abs(seg) > 1e-12
    print(f"[DDWINDOW {tag} @0.5%] peak={win[peak]} trough={win[trough]} mdd={c[trough]/c[peak]-1:.4f} "
          f"ndays={trough-peak} arith_contrib_over3 62={contrib[0]:+.4f} 548={contrib[1]:+.4f} 632={contrib[2]:+.4f} "
          f"move_share 62={act[0].mean():.4f} 548={act[1].mean():.4f} 632={act[2].mean():.4f}")

# ---------- 逐年/两段 @0.5% 中位曲线 ----------
curves = {k: curve_from_pr(V[k]) for k in ['EW_actual', 'cash_only_62over3', 'active_renorm', '62_alone']}
def slice_stats(curve, sel_idx):
    sv = curve[sel_idx[0] - 1] if sel_idx[0] > 0 else 1.0
    seg = np.concatenate([[sv], curve[sel_idx]]) / sv
    return seg[-1], mdd_of(seg)
for y in YEARS:
    idx = [i for i, d in enumerate(win) if int(d[:4]) == y]
    ss = " ".join(f"{k}={slice_stats(curves[k],idx)[0]:.4f}/{slice_stats(curves[k],idx)[1]:.4f}" for k in curves)
    print(f"[YEAR {y} @0.5% cont-slice ratio/mdd] {ss}")
for tag, yrs in [('2021-23', (2021, 2023)), ('2024-26', (2024, 2026))]:
    idx = [i for i, d in enumerate(win) if yrs[0] <= int(d[:4]) <= yrs[1]]
    ss = " ".join(f"{k}={slice_stats(curves[k],idx)[0]:.4f}/{slice_stats(curves[k],idx)[1]:.4f}" for k in curves)
    print(f"[SEG {tag} @0.5% cont-slice ratio/mdd] {ss}")

# ---------- 周t @0.5% ----------
wk = {k: defaultdict(float) for k in curves}; wkm = defaultdict(float)
for i, d in enumerate(win[1:]):
    k = dt.date.fromisoformat(d).isocalendar()[:2]
    for name in curves:
        wk[name][k] += np.log1p(V[name][i])
    wkm[k] += np.log1p(mret[i + 1])
keys = sorted(wkm)
wmkt = np.array([wkm[k] for k in keys])
for name in curves:
    w = np.array([wk[name][k] for k in keys])
    print(f"[WEEKLY t @0.5% n={len(keys)}wk] {name} mean={w.mean():+.6f} t={tstat(w):+.4f} "
          f"excess_vs_EQWproxy t={tstat(w-wmkt):+.4f}")
print(f"[EQW proxy] weekly-log term={np.exp(wmkt.sum()):.4f}")

# 单线种子终值/MDD(沿5284, P2表用)
for n in NAMES:
    for ci, c in enumerate(COSTS):
        fin = lines[n][:, ci, -1]
        mdds = np.array([mdd_of(lines[n][si, ci]) for si in range(30)])
        print(f"[SINGLE {n}] cost{c*100:.2f}% term_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
              f"p90={np.percentile(fin,90):.4f} mdd_seed_med={np.median(mdds):.4f} mdd_worst={mdds.min():.4f} "
              f"medcurve_term={med[n][ci,-1]:.4f} medcurve_mdd={mdd_of(med[n][ci]):.4f}")
for n in NAMES:
    r = np.diff(med[n][1]) / med[n][1][:-1]
    print(f"[CASH {n} @0.5%] medcurve_zero_ret_day_share={float((np.abs(r)<1e-12).mean()):.4f}")

print("CITED 5284 @0.5%: EW daily term=2.1043 mdd=-0.0977; 62 medcurve mdd=-0.2610; "
      "548/632 zero-ret share=0.9000/0.9133; conditional corr 0.23-0.47")
print("formal_pass=0 (cash-dilution decomposition audit only; no weight tuning, no new rule, no pass claim)")
print("rolling_OOS=UNVERIFIED(not run; no true OOS, paper 0/30)")
