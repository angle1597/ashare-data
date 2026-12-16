#!/usr/bin/env python3
"""5347 最近财报不亏过滤效果:加过滤前后终值与回撤对比(只记录事实).
过滤定义(事前写死,1个定义x3线=3组配置,未扫阈值/字段/时点):
 入场日前最近一期已披露财报(pubDate < 入场日,严格,PIT防未来函数,同5278口径)
 netProfit>=0 才保留;无已披露财报或netProfit缺失=fail-closed剔除(单独计数).
 netProfit为报告期累计净利(fin_bs原字段,厂商口径未核实,同5278保留);
 不用epsTTM(548信号本身epsTTM>0,用之则548过滤恒真、无信息).
62: 沿5200引擎(T信号T+1收盘买,8槽,持10日,30种子0-29);爆发日判定(信号日候选>20)
    保持冻结不随过滤重算,只过滤入场候选,隔离过滤本身效果(口径选择,明说).
548/632: 沿冻结脚本build(5)事件,过滤事件后同basket(30种子)重跑;对照组沿冻结
    control不加过滤(明说),增量对同一对照读.
formal_pass=0(只审计,不报过线,不改冻结,不立过滤;即便过滤后更高也不采纳)."""
import datetime as dt
from collections import defaultdict
import numpy as np
import pandas as pd

COSTS = [0.0025, 0.005, 0.01]

def mdd_of(curve):
    c = np.asarray(curve, float)
    return float((c / np.maximum.accumulate(c) - 1).min())

def wt(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 else float('nan')

# ---------- fin_bs -> status matrix on 62 panel (days x syms) ----------
src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}
exec(src[:src.index('o=run(curve=True')], g)
days, syms, mask, elig, traded, luS, dnS, P, mret = (g[k] for k in
    ['days', 'syms', 'mask', 'elig', 'traded', 'luS', 'dnS', 'P', 'mret'])
T, N = len(days), len(syms)
fin = pd.read_csv('/home/hatch/workspace/18w-work/data/fin_bs.csv.gz', dtype={'code': str})
fin['sym'] = fin['code'].str.replace('.', '', regex=False)
fin = fin.sort_values(['sym', 'pubDate', 'statDate'])
print(f"fin_bs rows={len(fin)} codes={fin['sym'].nunique()} pubDate {fin.pubDate.min()}..{fin.pubDate.max()} "
      f"netProfit_missing={int(fin.netProfit.isna().sum())}")
# status[t,i]: 1=latest disclosed netProfit>=0, 0=<0, -1=no report yet / netProfit NaN
status = np.full((T, N), -1, dtype=np.int8)
sym_idx = {s: i for i, s in enumerate(syms)}
days_arr = np.array(days)
n_fin_sym_in_panel = 0
for sym, grp in fin.groupby('sym', sort=False):
    i = sym_idx.get(sym)
    if i is None:
        continue
    n_fin_sym_in_panel += 1
    pub = grp['pubDate'].to_numpy()
    npv = grp['netProfit'].to_numpy(float)
    k = np.searchsorted(pub, days_arr, side='left') - 1  # latest pubDate < day
    ok = k >= 0
    vals = np.where(ok, npv[np.maximum(k, 0)], np.nan)
    status[ok & np.isfinite(vals) & (vals >= 0), i] = 1
    status[ok & np.isfinite(vals) & (vals < 0), i] = 0
print(f"fin syms in panel={n_fin_sym_in_panel}/{N} panel {days[0]}..{days[-1]} T={T} N={N}")

# ================= 62 =================
def run62(start="2021-01-04", end="2026-11-30", filt=False, curve=False):
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None] * T; burst = 0; sigdays = 0
    funnel = dict(cand_cells=0, pass_cells=0, loss_cells=0, miss_cells=0)
    for t in range(s, e):
        sigdays += 1
        if int(mask[t - 1].sum()) > 20:
            burst += 1; continue
        idx = np.where(mask[t - 1] & traded[t] & ~luS[t] & elig[t])[0]
        if filt:
            st = status[t, idx]
            funnel['cand_cells'] += len(idx)
            funnel['pass_cells'] += int((st == 1).sum())
            funnel['loss_cells'] += int((st == 0).sum())
            funnel['miss_cells'] += int((st == -1).sum())
            idx = idx[st == 1]
        if len(idx):
            cands[t] = idx
    nc = len(COSTS); finv = np.zeros((30, nc)); mdd = np.zeros((30, nc))
    ntr = np.zeros(30); curves = []
    for k in range(30):
        rng = np.random.default_rng(k); cap = np.full((8, nc), 1 / 8)
        hold = [-1] * 8; ent = [0] * 8; exd = [0] * 8
        eq = np.zeros((e - s + 1, nc)); ntl = 0
        for t in range(s, e + 1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i] / P[ent[j], i] - 1
                    cap[j] *= (1 + r - np.array(COSTS)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + 10
            v = cap.copy()
            for j in range(8):
                i = hold[j]
                if i >= 0:
                    v[j] = cap[j] * P[t, i] / P[ent[j], i]
            eq[t - s] = v.sum(0)
        finv[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0)
        mdd[k] = (eq / pk - 1).min(0); ntr[k] = ntl
        if curve:
            curves.append(eq)
    return dict(fin=finv, mdd=mdd, ntr=ntr, burst=burst, sigdays=sigdays, s=s, e=e,
                funnel=funnel, curves=np.array(curves) if curve else None)

def show62(tag, o):
    print(f"[62 {tag}] burst={o['burst']}/{o['sigdays']} trades_med={np.median(o['ntr']):.0f} "
          f"term_med@0.25/0.5/1%=" + "/".join(f"{np.median(o['fin'][:,ci]):.4f}" for ci in range(3)) +
          f" p10@0.5%={np.percentile(o['fin'][:,1],10):.4f} p90@0.5%={np.percentile(o['fin'][:,1],90):.4f} "
          f"mdd_med@0.5%={np.median(o['mdd'][:,1]):.4f} mdd_worst={o['mdd'][:,1].min():.4f} "
          f"mdd_med@0.25/1%={np.median(o['mdd'][:,0]):.4f}/{np.median(o['mdd'][:,2]):.4f} "
          f"seeds_lt1@0.5%={int((o['fin'][:,1]<1).sum())}/30")
    return o

base = show62("BASE no-filter", run62(curve=True))
assert abs(float(np.median(base['fin'][:, 1])) - 2.7307) < 5e-4, "62 replica fail"
print(f"REPLICA 62 base med@0.5%={np.median(base['fin'][:,1]):.4f} target=2.7307")
filt = show62("FILT netProfit>=0", run62(filt=True, curve=True))
fu = filt['funnel']
print(f"[62 FUNNEL entry-candidate cells non-burst days] cand={fu['cand_cells']} pass={fu['pass_cells']} "
      f"({fu['pass_cells']/fu['cand_cells']:.4f}) loss_excl={fu['loss_cells']} ({fu['loss_cells']/fu['cand_cells']:.4f}) "
      f"missing_excl={fu['miss_cells']} ({fu['miss_cells']/fu['cand_cells']:.4f}) burst_frozen={filt['burst']}/{filt['sigdays']}")
ratio = filt['fin'][:, 1] / base['fin'][:, 1]
dmdd = filt['mdd'][:, 1] - base['mdd'][:, 1]
print(f"[62 PAIRED seed filt/base@0.5%] ratio_med={np.median(ratio):.4f} ratio_p10={np.percentile(ratio,10):.4f} "
      f"ratio_p90={np.percentile(ratio,90):.4f} seeds_ratio_gt1={int((ratio>1).sum())}/30 "
      f"dmdd_med={np.median(dmdd):+.4f} seeds_mdd_shallower={int((dmdd>0).sum())}/30")
for tag, kw in [("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))]:
    show62(f"BASE SEG {tag}", run62(**kw))
    show62(f"FILT SEG {tag}", run62(filt=True, **kw))
for y in range(2021, 2027):
    kw = dict(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    b, f = run62(**kw), run62(filt=True, **kw)
    print(f"[62 YEAR {y}] base_med@0.5%={np.median(b['fin'][:,1]):.4f} filt_med@0.5%={np.median(f['fin'][:,1]):.4f} "
          f"base_mdd_med={np.median(b['mdd'][:,1]):.4f} filt_mdd_med={np.median(f['mdd'][:,1]):.4f} "
          f"trades_med base/filt={np.median(b['ntr']):.0f}/{np.median(f['ntr']):.0f}")
for tag, o in [("BASE", base), ("FILT", filt)]:
    cur = np.median(o['curves'][:, :, 1], axis=0)
    dd = days[o['s']:o['e'] + 1]
    lr = np.diff(np.log(cur)); br = mret[o['s'] + 1:o['e'] + 1]
    wk = {}
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
    ex = np.array([wk[k][0] - wk[k][1] for k in sorted(wk)])
    print(f"[62 WEEKLY {tag}] weeks={len(ex)} excess_t_vs_EQW={wt(ex):+.4f} cont_curve_mdd@0.5%={mdd_of(cur):.4f}")
idx = [i for i, d in enumerate(days) if "2021-01-04" <= d <= "2026-11-30"]
print(f"[62 CONTROL] mainboard_EQW_nocost_terminal={float(np.prod(1+mret[idx])):.4f} (same both, filter not applied)")

# ================= 548 / 632 =================
for name, path, expect_n, expect_med in [
        ('548', '/home/hatch/workspace/18w-work/548_qturn_lowcold.py', 153, 1.9259),
        ('632', '/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py', 35, 1.5274)]:
    src = open(path).read()
    gg = {}
    exec(src[:src.index('out=dict(funnel=funnel')], gg)
    by, _sk = gg['build'](5)
    ev = [x for v in by.values() for x in v]
    assert len(ev) == expect_n, f'{name} events {len(ev)} != {expect_n}'
    assert gg['days'] == days and gg['syms'] == syms, f'{name} panel mismatch'
    basket, Cf, O = gg['basket'], gg['Cf'], gg['O']
    s_idx, e_idx = gg['s'], gg['e']
    # status at entry day en (pubDate < entry date, same matrix)
    for x in ev:
        x['st'] = int(status[x['en'], x['i']])
    kept = [x for x in ev if x['st'] == 1]
    loss = [x for x in ev if x['st'] == 0]
    miss = [x for x in ev if x['st'] == -1]
    by_f = {t: [x for x in lst if x['st'] == 1] for t, lst in by.items()}
    by_f = {t: lst for t, lst in by_f.items() if lst}
    print(f"[{name} FUNNEL] events={len(ev)} pass={len(kept)} ({len(kept)/len(ev):.4f}) "
          f"loss_excl={len(loss)} ({len(loss)/len(ev):.4f}) missing_excl={len(miss)} "
          f"days base/filt={len(by)}/{len(by_f)}")
    for lab, grp in [("all", ev), ("pass", kept), ("loss_excl", loss), ("missing_excl", miss)]:
        if grp:
            r = np.array([x['r'] for x in grp])
            print(f"[{name} EV {lab}] n={len(grp)} gross_mean={r.mean():+.4f} net_mean@0.5%={r.mean()-0.005:+.4f} "
                  f"net_med@0.5%={np.median(r)-0.005:+.4f} win@0.5%={(r>0.005).mean():.4f}")
    def prod_vals(trades_list, cost):
        return np.array([float(np.prod([1 + x['f'] * (x['r'] - cost) for x in trs])) if trs else 1.0
                         for trs in trades_list])
    def curves_of(runs):
        curves = []
        for r in runs:
            eq = np.ones(e_idx - s_idx + 1); cap = 1.0; pos = s_idx
            for x in r['trades']:
                en_, ex_, i = x['en'], x['ex'], x['i']
                eq[pos - s_idx:en_ - s_idx] = cap
                for t in range(en_, ex_):
                    eq[t - s_idx] = cap * (1 + x['f'] * (Cf[t, i] / O[en_, i] - 1))
                cap *= 1 + x['f'] * (x['r'] - 0.005)
                eq[ex_ - s_idx] = cap; pos = ex_ + 1
            eq[pos - s_idx:] = cap
            curves.append(eq)
        return np.array(curves)
    results = {}
    for tag, byx in [("BASE", by), ("FILT", by_f)]:
        runs = [basket(byx, sd) for sd in range(30)]
        full = [prod_vals([r['trades'] for r in runs], c) for c in COSTS]
        cur = curves_of(runs)
        mdds = np.array([mdd_of(c) for c in cur])
        results[tag] = (runs, full, mdds)
        print(f"[{name} {tag}] taken_med={np.median([len(r['trades']) for r in runs]):.0f} "
              f"term_med@0.25/0.5/1%=" + "/".join(f"{np.median(v):.4f}" for v in full) +
              f" p10@0.5%={np.percentile(full[1],10):.4f} p90@0.5%={np.percentile(full[1],90):.4f} "
              f"mdd_daily_med@0.5%={np.median(mdds):.4f} mdd_worst={mdds.min():.4f} "
              f"seeds_lt1@0.5%={int((full[1]<1).sum())}/30")
        for seg, m in [("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024)]:
            v = prod_vals([[x for x in r['trades'] if m(x['yr'])] for r in runs], 0.005)
            print(f"[{name} {tag} SEG {seg}] med@0.5%={np.median(v):.4f}")
        yr_line = []
        for y in range(2021, 2027):
            v = prod_vals([[x for x in r['trades'] if x['yr'] == y] for r in runs], 0.005)
            yr_line.append(f"{y}:{np.median(v):.4f}")
        print(f"[{name} {tag} YEAR med@0.5%] " + " ".join(yr_line))
    assert abs(float(np.median(results['BASE'][1][1])) - expect_med) < 5e-4, f'{name} replica fail'
    print(f"REPLICA {name} base med@0.5%={np.median(results['BASE'][1][1]):.4f} target={expect_med}")
    ratio = results['FILT'][1][1] / results['BASE'][1][1]
    dmdd = results['FILT'][2] - results['BASE'][2]
    print(f"[{name} PAIRED seed filt/base@0.5%] ratio_med={np.median(ratio):.4f} "
          f"ratio_p10={np.percentile(ratio,10):.4f} ratio_p90={np.percentile(ratio,90):.4f} "
          f"seeds_ratio_gt1={int((ratio>1).sum())}/30 dmdd_med={np.median(dmdd):+.4f} "
          f"seeds_mdd_shallower={int((dmdd>0).sum())}/30")
    for tag, grp in [("BASE", ev), ("FILT", kept)]:
        wk2 = defaultdict(list)
        for x in grp:
            wk2[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x['r'] - 0.005)
        wseries = np.array([np.mean(wk2[k]) for k in sorted(wk2)])
        print(f"[{name} WEEKLY {tag}] event_weeks={len(wseries)} weekly_t={wt(wseries):+.4f}")
    ctrl_by = gg['control'](5)
    cruns = [basket(ctrl_by, 1000 + sd) for sd in range(30)]
    cmed = float(np.median([r['terminal'] for r in cruns]))
    print(f"[{name} CONTROL] random_med@0.5%={cmed:.4f} (frozen control, filter not applied) "
          f"increment_base={np.median(results['BASE'][1][1])-cmed:+.4f} "
          f"increment_filt={np.median(results['FILT'][1][1])-cmed:+.4f} diff_t=UNVERIFIED(not computed)")
    print(f"[{name} YEAR events base/pass] " + " ".join(
        f"{y}:{sum(1 for x in ev if x['yr']==y)}/{sum(1 for x in kept if x['yr']==y)}" for y in range(2021, 2027)))

print("formal_pass=0 (filter-effect audit only; no pass claim, frozen unchanged, filter NOT adopted, paper HOLD 0/30)")
print("DONE 5347")
