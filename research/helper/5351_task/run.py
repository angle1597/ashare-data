#!/usr/bin/env python3
"""5351 最大回撤与恢复期:62/548/632各主线回撤深度及恢复天数,只记录事实.
口径(复用5344/5273冻结,不改定义、不调参、新试验0):
 曲线: @0.5%成本,30种子日盯市曲线的逐日中位(篮子中位曲线);62沿5200引擎
       (T信号T+1收盘买,8槽,持10日,候选>20爆发日不进槽),548/632沿冻结脚本
       build(5)事件+basket(单票序贯非重叠,持仓期按收盘/入场开盘盯市,成本离场日扣,
       多空仓故回撤读数与62不可横比).
 回撤段: 峰值=曲线历史新高;一段=峰->其后谷->首次回到>=峰值日(恢复日);未回到
       记未恢复(截至2026-11-30,天数计至末日).天数=交易日(曲线日序差),另附日历日.
 逐种子: 每种子自身曲线最大回撤段的深度/恢复状态汇总.
formal_pass=0(只审计记录,不报过线、不改冻结,纸面HOLD 0/30)."""
import datetime as dt
import numpy as np
from collections import defaultdict

COSTS = [0.0025, 0.005, 0.01]

def mdd_of(curve):
    curve = np.asarray(curve, float)
    return float((curve / np.maximum.accumulate(curve) - 1).min())

def weekly_t(series):
    x = np.asarray(series, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

def episodes(curve):
    """peak->trough->recovery segments; recovery=first idx>=peak val after peak."""
    curve = np.asarray(curve, float)
    eps = []
    peak_i, peak_v = 0, curve[0]
    trough_i, trough_v = 0, curve[0]
    for i in range(1, len(curve)):
        if curve[i] >= peak_v:
            if trough_v < peak_v:
                eps.append(dict(peak=peak_i, peak_v=peak_v, trough=trough_i,
                                trough_v=trough_v, rec=i,
                                depth=trough_v / peak_v - 1))
            peak_i, peak_v = i, curve[i]
            trough_i, trough_v = i, curve[i]
        elif curve[i] < trough_v:
            trough_i, trough_v = i, curve[i]
    if trough_v < peak_v:
        eps.append(dict(peak=peak_i, peak_v=peak_v, trough=trough_i,
                        trough_v=trough_v, rec=None,
                        depth=trough_v / peak_v - 1))
    return eps

def cal(dates, a, b):
    return (dt.date.fromisoformat(dates[b]) - dt.date.fromisoformat(dates[a])).days

def fmt_ep(tag, dates, curve, ep):
    n = len(curve)
    end = ep['rec'] if ep['rec'] is not None else n - 1
    rec_s = dates[ep['rec']] if ep['rec'] is not None else "UNRECOVERED(asof %s)" % dates[-1]
    t2r = (ep['rec'] - ep['trough']) if ep['rec'] is not None else None
    print(f"  {tag} depth={ep['depth']:.4f} peak={dates[ep['peak']]}({ep['peak_v']:.4f}) "
          f"trough={dates[ep['trough']]}({ep['trough_v']:.4f}) recovery={rec_s} "
          f"peak2trough_td={ep['trough']-ep['peak']} trough2rec_td={t2r if t2r is not None else 'NA'} "
          f"underwater_td={end-ep['peak']} peak2end_cal={cal(dates, ep['peak'], end)}")

def dd_audit(name, dates, curves05):
    """curves05: (30, T) per-seed curves @0.5%."""
    med = np.median(curves05, axis=0)
    eps = episodes(med)
    assert eps, name
    worst = min(eps, key=lambda e: e['depth'])
    assert abs(worst['depth'] - mdd_of(med)) < 1e-12
    longest = max(eps, key=lambda e: (e['rec'] if e['rec'] is not None else len(med) - 1) - e['peak'])
    dd = med / np.maximum.accumulate(med) - 1
    peak_i = int(np.argmax(med))
    print(f"[{name} MEDCURVE @0.5%] days={len(med)} {dates[0]}..{dates[-1]} terminal={med[-1]:.4f} "
          f"maxdd={worst['depth']:.4f} episodes={len(eps)} "
          f"eps_depth<=-0.05:{sum(1 for e in eps if e['depth']<=-0.05)} "
          f"<=-0.10:{sum(1 for e in eps if e['depth']<=-0.10)} "
          f"<=-0.20:{sum(1 for e in eps if e['depth']<=-0.20)}")
    fmt_ep(f"[{name} MAXDD]", dates, med, worst)
    fmt_ep(f"[{name} LONGEST_UNDERWATER]", dates, med, longest)
    top5 = sorted(eps, key=lambda e: e['depth'])[:5]
    for r, ep in enumerate(top5, 1):
        fmt_ep(f"[{name} TOP{r}]", dates, med, ep)
    rec_eps = [e for e in eps if e['rec'] is not None]
    if rec_eps:
        uw = [e['rec'] - e['peak'] for e in rec_eps]
        t2r = [e['rec'] - e['trough'] for e in rec_eps]
        print(f"[{name} RECOVERED_EPS] n={len(rec_eps)}/{len(eps)} underwater_td med={np.median(uw):.1f} max={max(uw)} "
              f"trough2rec_td med={np.median(t2r):.1f} max={max(t2r)}")
    deep = [e for e in rec_eps if e['depth'] <= -0.05]
    if deep:
        uw = [e['rec'] - e['peak'] for e in deep]
        t2r = [e['rec'] - e['trough'] for e in deep]
        print(f"[{name} RECOVERED_DEEP<=-0.05] n={len(deep)} underwater_td med={np.median(uw):.1f} max={max(uw)} "
              f"trough2rec_td med={np.median(t2r):.1f} max={max(t2r)} depths=" +
              "/".join(f"{e['depth']:.4f}" for e in sorted(deep, key=lambda e: e['depth'])))
    else:
        print(f"[{name} RECOVERED_DEEP<=-0.05] n=0")
    print(f"[{name} CURRENT] last={dates[-1]} val={med[-1]:.4f} alltime_peak={dates[peak_i]}({med[peak_i]:.4f}) "
          f"current_dd={dd[-1]:.4f} td_since_peak={len(med)-1-peak_i} "
          f"underwater_days_share dd<0:{(dd<0).mean():.4f} dd<=-0.05:{(dd<=-0.05).mean():.4f} "
          f"dd<=-0.10:{(dd<=-0.10).mean():.4f} dd<=-0.20:{(dd<=-0.20).mean():.4f}")
    # per-seed max-dd episode
    depths, recov, t2rs, uws, cur_dds = [], 0, [], [], []
    for c in curves05:
        se = episodes(c)
        w = min(se, key=lambda e: e['depth'])
        depths.append(w['depth'])
        if w['rec'] is not None:
            recov += 1
            t2rs.append(w['rec'] - w['trough']); uws.append(w['rec'] - w['peak'])
        cur_dds.append(c[-1] / c.max() - 1)
    depths = np.array(depths)
    print(f"[{name} PERSEED_MAXDD @0.5%] med={np.median(depths):.4f} p10={np.percentile(depths,10):.4f} "
          f"p90={np.percentile(depths,90):.4f} worst={depths.min():.4f} best={depths.max():.4f} "
          f"maxdd_recovered_seeds={recov}/30 unrecovered={30-recov}/30 "
          f"current_dd_med={np.median(cur_dds):.4f} current_dd_worst={min(cur_dds):.4f}")
    if t2rs:
        print(f"[{name} PERSEED_RECOVERY recovered_only] n={len(t2rs)} trough2rec_td med={np.median(t2rs):.1f} "
              f"p90={np.percentile(t2rs,90):.1f} max={max(t2rs)} underwater_td med={np.median(uws):.1f} max={max(uws)}")
    else:
        print(f"[{name} PERSEED_RECOVERY] n=0 (no seed max-dd recovered)")
    return med, worst

# ================= 62 =================
src = open('/home/hatch/workspace/5200_task/run.py').read()
cut = src.index('o=run(curve=True')
g = {}
exec(src[:cut], g)
run, days, mret = g['run'], g['days'], g['mret']
o = run(curve=True, collect=True)
assert abs(float(np.median(o['fin'][:, 1])) - 2.7307) < 5e-4, "62 replica fail"
ddates = days[o['s']:o['e'] + 1]
print(f"[62 FULL] terminal_med@0.25/0.5/1%=" +
      "/".join(f"{np.median(o['fin'][:,ci]):.4f}" for ci in range(3)) +
      f" p10@0.5%={np.percentile(o['fin'][:,1],10):.4f} p90@0.5%={np.percentile(o['fin'][:,1],90):.4f} "
      f"trades_med={np.median(o['ntr']):.0f}")
for ci, c in enumerate(COSTS):
    med_c = np.median(o['curves'][:, :, ci], axis=0)
    ep = min(episodes(med_c), key=lambda e: e['depth'])
    print(f"[62 MEDCURVE cost{c*100:.2f}%] terminal={med_c[-1]:.4f} maxdd={ep['depth']:.4f} "
          f"peak={ddates[ep['peak']]} trough={ddates[ep['trough']]} "
          f"recovery={ddates[ep['rec']] if ep['rec'] is not None else 'UNRECOVERED'}")
med62, _ = dd_audit("62", ddates, o['curves'][:, :, 1])
lr = np.diff(np.log(med62)); br = mret[o['s'] + 1:o['e'] + 1]
wk = {}
for i, x in enumerate(ddates[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]
    wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
ex = np.array([wk[k][0] - wk[k][1] for k in sorted(wk)])
print(f"[62 WEEKLY] weeks={len(ex)} excess_t_vs_EQW={weekly_t(ex):+.4f}")
for tag, kw in [("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))]:
    oo = run(**kw)
    print(f"[62 SEG {tag}] med@0.5%={np.median(oo['fin'][:,1]):.4f} trades_med={np.median(oo['ntr']):.0f}")
for y in range(2021, 2027):
    oo = run(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    print(f"[62 YEAR {y} restart] med@0.5%={np.median(oo['fin'][:,1]):.4f} "
          f"mdd_med@0.5%={np.median(oo['mdd'][:,1]):.4f} trades_med={np.median(oo['ntr']):.0f}")

# ================= 548 / 632 =================
for name, path, expect_n, expect_med in [
        ('548', '/home/hatch/workspace/18w-work/548_qturn_lowcold.py', 153, 1.9259),
        ('632', '/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py', 35, 1.5274)]:
    src = open(path).read()
    cut = src.index('out=dict(funnel=funnel')
    gg = {}
    exec(src[:cut], gg)
    by, sk = gg['build'](5)
    ev = [x for v in by.values() for x in v]
    assert len(ev) == expect_n, f'{name} events {len(ev)} != {expect_n}'
    basket, Cf, O, ddays = gg['basket'], gg['Cf'], gg['O'], gg['days']
    s_idx, e_idx = gg['s'], gg['e']
    runs = [basket(by, sd) for sd in range(30)]
    wdates = ddays[s_idx:e_idx + 1]

    def curves_at(cost):
        curves = []
        for r in runs:
            eq = np.ones(e_idx - s_idx + 1); cap = 1.0; pos = s_idx
            for x in r['trades']:
                en_, ex_, i = x['en'], x['ex'], x['i']
                eq[pos - s_idx:en_ - s_idx] = cap
                for t in range(en_, ex_):
                    eq[t - s_idx] = cap * (1 + x['f'] * (Cf[t, i] / O[en_, i] - 1))
                cap *= 1 + x['f'] * (x['r'] - cost)
                eq[ex_ - s_idx] = cap; pos = ex_ + 1
            eq[pos - s_idx:] = cap
            curves.append(eq)
        return np.array(curves)

    def prod_vals(trades_list, cost):
        vals = []
        for trs in trades_list:
            v = 1.0
            for x in trs:
                v *= 1 + x['f'] * (x['r'] - cost)
            vals.append(v)
        return np.array(vals)

    curves05 = curves_at(0.005)
    assert np.allclose(curves05[:, -1], [r['terminal'] for r in runs], atol=1e-9)
    full = [prod_vals([r['trades'] for r in runs], c) for c in COSTS]
    assert abs(float(np.median(full[1])) - expect_med) < 5e-4, f'{name} replica fail'
    wk2 = defaultdict(list)
    for x in ev:
        wk2[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x['r'] - 0.005)
    wseries = np.array([np.mean(wk2[k]) for k in sorted(wk2)])
    print(f"[{name} FULL] events={len(ev)} event_weeks={len(wseries)} weekly_t={weekly_t(wseries):+.4f} "
          f"taken_med={np.median([len(r['trades']) for r in runs]):.0f} "
          f"terminal_med@0.25/0.5/1%=" + "/".join(f"{np.median(v):.4f}" for v in full) +
          f" p10@0.5%={np.percentile(full[1],10):.4f} p90@0.5%={np.percentile(full[1],90):.4f}")
    for c in COSTS:
        med_c = np.median(curves_at(c), axis=0)
        ep = min(episodes(med_c), key=lambda e: e['depth'])
        print(f"[{name} MEDCURVE cost{c*100:.2f}%] terminal={med_c[-1]:.4f} maxdd={ep['depth']:.4f} "
              f"peak={wdates[ep['peak']]} trough={wdates[ep['trough']]} "
              f"recovery={wdates[ep['rec']] if ep['rec'] is not None else 'UNRECOVERED'}")
    dd_audit(name, wdates, curves05)
    ctrl_by = gg['control'](5)
    cruns = [basket(ctrl_by, 1000 + sd) for sd in range(30)]
    cmed = float(np.median([r['terminal'] for r in cruns]))
    print(f"[{name} CONTROL] random_med@0.5%={cmed:.4f} increment={np.median(full[1])-cmed:+.4f} diff_t=UNVERIFIED(not computed)")
    for tag, m in [("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024)]:
        v = prod_vals([[x for x in r['trades'] if m(x['yr'])] for r in runs], 0.005)
        print(f"[{name} SEG {tag}] med@0.5%={np.median(v):.4f}")
    for y in range(2021, 2027):
        v = prod_vals([[x for x in r['trades'] if x['yr'] == y] for r in runs], 0.005)
        print(f"[{name} YEAR {y}] events={sum(1 for x in ev if x['yr']==y)} med@0.5%={np.median(v):.4f}")

print("rolling_OOS=UNVERIFIED(not run in this item; see 5344, no true OOS, paper HOLD 0/30)")
print("formal_pass=0 (drawdown/recovery audit only; facts only, no pass claim, frozen unchanged, paper HOLD 0/30)")
print("DONE 5351")
