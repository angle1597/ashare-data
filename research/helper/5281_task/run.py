#!/usr/bin/env python3
"""5281 牛熊分段:2018/2022下行段表现,主线三条(62爆发日版/548季报转正x低冷/632中标->增持x低冷).
事前定义(不调参):2022段=日历2022年;最深段=2021-01-04..2026-11-30内主板等权(mret,5200口径)
累积曲线峰值到谷底的最大回撤段(峰日,谷日],描述性事后分段、非可交易开关;三线以连续日盯市曲线
切片比值为主口径(548/632另列段内入场事件净均/选中连乘,62另列段首重启).
口径(不改冻结定义、不调参):
 62: 沿5200引擎(T信号T+1收盘买,8槽,持10日,候选>20爆发日不进槽,30种子0-29).
     逐年主口径=每年1月重启(与5272逐年数对账断言);辅口径=全程中位曲线按日历切分.
     年内最大回撤=重启口径30种子各自日盯市MDD的中位;连续切分MDD另列.
 548/632: 沿冻结脚本 build(5) 事件+basket(30种子,单票序贯非重叠,cap*=1+f*(r-cost)).
     逐年终值=该入场年被选中交易因子连乘(无交易种子记1.0空仓),30种子中位,成本三列同法.
     年内最大回撤=每种子全程日盯市曲线(持仓期按Cf/open盯市,成本在离场日扣)按日历年切分、
     年初归一、峰值年内重置的MDD,30种子中位(及最差种子);全程MDD同法不重置.
 2016-2020: 冻结面板 cache_full5_v2 起于2020-09-28、冻结窗2021-01-04..2026-11-30,
     且需120日历史/60日位置,故2016-2020不可算(不换数据、不改规则).
formal_pass=0(审计表,不报过线)."""
import datetime as dt
import numpy as np
from collections import defaultdict

COSTS = [0.0025, 0.005, 0.01]
YEARS = list(range(2021, 2027))
# --- 2018 personally verified ---
import os
W=os.path.expanduser("~/workspace/18w-work")
for f in ["data/cache_full5_v2.npz","bs_aligned_v2.npz","data/cache_full5_9y.npz"]:
    dd=np.load(f"{W}/{f}",allow_pickle=True)
    dys=[str(x)[:10] for x in dd["days"]]
    print(f"[DATA-CHECK] {f} T={len(dys)} {dys[0]}..{dys[-1]} days<=2018:{sum(d[:4]<='2018' for d in dys)} days<2021:{sum(d[:4]<'2021' for d in dys)} syms={len(dd['syms'])}")
print("2018: NOT_COMPUTABLE under frozen definitions: frozen panel cache_full5_v2 + PIT-isST bs_aligned_v2 both start 2020-09-28 (0 days in 2018), frozen window 2021-01-04..2026-11-30, rules need 120d hist/60d pos; cache_full5_9y starts 2018-01-02 but is NOT the frozen panel (548/632 SHA-gate v2), has no aligned PIT isST before 2020-09-28 and same current 3446 syms (survivorship) -> using it would switch data+ST口径, not done, no fabrication")

def mdd_of(curve):
    curve = np.asarray(curve, float)
    pk = np.maximum.accumulate(curve)
    return float((curve / pk - 1).min())

def weekly_t(series):
    x = np.asarray(series, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

# ================= 62 =================
src = open('/home/hatch/workspace/5200_task/run.py').read()
cut = src.index('# --- stratification')
g = {}
exec(src[:cut], g)
run, days, COSTS62 = g['run'], g['days'], g['COSTS']
o = g['o']
assert abs(float(np.median(o['fin'][:, 1])) - 2.7307) < 5e-4
print(f"[62 FULL] trades_med={np.median(o['ntr']):.0f} weeks={len(g['ex'])} weekly_excess_t={weekly_t(g['ex']):+.4f}")
for ci, c in enumerate(COSTS62):
    f = o['fin'][:, ci]
    print(f"  cost{c*100:.2f}% med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f} mdd_worst_seed={o['mdd'][:,ci].min():.4f}")

EXPECT62 = {2021:1.1985, 2022:1.1476, 2023:1.0513, 2024:1.1425, 2025:1.5663, 2026:0.8494}
# continuous median curve @0.5%
cur = np.median(o['curves'][:, :, 1], axis=0)
dd = days[o['s']:o['e']+1]
print(f"[62 CONT median-curve @0.5%] terminal={cur[-1]:.4f} full_mdd={mdd_of(cur):.4f} (vs seed-mdd median above)")
for y in YEARS:
    oo = run(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    meds = [float(np.median(oo['fin'][:, ci])) for ci in range(3)]
    assert abs(meds[1] - EXPECT62[y]) < 5e-4, f"62 year {y} replica fail {meds[1]} vs 5272 {EXPECT62[y]}"
    # continuous slice
    idx = [i for i, d in enumerate(dd) if int(d[:4]) == y]
    start_val = cur[idx[0]-1] if idx[0] > 0 else 1.0
    seg_curve = np.concatenate([[start_val], cur[idx]]) / start_val
    print(f"[62 YEAR {y}] restart_med@0.25/0.5/1%={meds[0]:.4f}/{meds[1]:.4f}/{meds[2]:.4f} "
          f"restart_mdd_med@0.5%={np.median(oo['mdd'][:,1]):.4f} restart_mdd_worst={oo['mdd'][:,1].min():.4f} "
          f"trades_med={np.median(oo['ntr']):.0f} burst={oo['burst']}/{oo['sigdays']} "
          f"cont_slice_ratio={seg_curve[-1]:.4f} cont_slice_mdd={mdd_of(seg_curve):.4f}")
# EQW (mainboard mret) yearly + 2022 + deepest drawdown segment 2021-26
mret, all_days = g['mret'], days
def eqw_slice(d0, d1):
    idx=[i for i,d in enumerate(all_days) if d0<=d<=d1]
    curve=np.concatenate([[1.0], np.cumprod(1+mret[idx])])
    return curve[-1], mdd_of(curve), len(idx)
for y in YEARS:
    t_,m_,n_=eqw_slice(f"{y}-01-01", min(f"{y}-12-31","2026-11-30"))
    print(f"[EQW YEAR {y}] terminal={t_:.4f} mdd={m_:.4f} days={n_} (mainboard EQW mret, no cost)")
# 62 2022 event-level net mean (restart, pooled 30 seeds, collect)
oo22=run(start="2022-01-01",end="2022-12-31",collect=True)
gross22=np.array([x[4] for x in oo22['trades']])
print(f"[62 YEAR 2022 EVENT] pooled_trades={len(gross22)} gross_mean={gross22.mean():+.4f} net_mean@0.25/0.5/1%={gross22.mean()-0.0025:+.4f}/{gross22.mean()-0.005:+.4f}/{gross22.mean()-0.01:+.4f} win@0.5%={(gross22>0.005).mean():.4f}")
assert abs(float(np.median(oo22['fin'][:,1]))-1.1476)<5e-4
# deepest EQW drawdown segment in frozen window
s_i,e_i=o['s'],o['e']
eq_curve=np.concatenate([[1.0], np.cumprod(1+mret[s_i:e_i+1])])
eq_dates=[all_days[s_i-1]]+all_days[s_i:e_i+1]
pk=np.maximum.accumulate(eq_curve); ddarr=eq_curve/pk-1
trough_i=int(np.argmin(ddarr)); peak_i=int(np.argmax(eq_curve[:trough_i+1]))
PEAK_D, TROUGH_D = eq_dates[peak_i], eq_dates[trough_i]
print(f"[EQW DEEPEST-DD 2021-26] peak={PEAK_D} trough={TROUGH_D} depth={ddarr[trough_i]:.4f} ratio={eq_curve[trough_i]/eq_curve[peak_i]:.4f} cal_days={(dt.date.fromisoformat(TROUGH_D)-dt.date.fromisoformat(PEAK_D)).days}")
# 62 continuous slice over deepest segment + restart
cur_full=np.concatenate([[1.0], cur]); cur_dates=[all_days[s_i-1]]+list(dd)
pi,ti=cur_dates.index(PEAK_D),cur_dates.index(TROUGH_D)
seg62=cur_full[pi:ti+1]/cur_full[pi]
oo_seg=run(start=PEAK_D,end=TROUGH_D)
print(f"[62 DEEPEST-SEG] cont_slice_ratio@0.5%={seg62[-1]:.4f} cont_slice_mdd={mdd_of(seg62):.4f} restart_med@0.25/0.5/1%="+"/".join(f"{np.median(oo_seg['fin'][:,ci]):.4f}" for ci in range(3))+f" restart_mdd_med@0.5%={np.median(oo_seg['mdd'][:,1]):.4f} trades_med={np.median(oo_seg['ntr']):.0f} burst={oo_seg['burst']}/{oo_seg['sigdays']}")
for tag, kw in [("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))]:
    oo = run(**kw)
    print(f"[62 SEG {tag}] med@0.25/0.5/1%=" + "/".join(f"{np.median(oo['fin'][:,ci]):.4f}" for ci in range(3)) +
          f" mdd_med@0.5%={np.median(oo['mdd'][:,1]):.4f} trades_med={np.median(oo['ntr']):.0f}")

# ================= 548 / 632 =================
for name, path, expect_n, expect_med, expect_seg in [
        ('548 qturn-lowcold', '/home/hatch/workspace/18w-work/548_qturn_lowcold.py', 153, 1.9259, (1.3065, 1.4433)),
        ('632 bidincseq-lowcold', '/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py', 35, 1.5274, (1.1941, 1.2830))]:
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

    def prod_med(trades_list, cost):
        vals = []
        for trs in trades_list:
            v = 1.0
            for x in trs:
                v *= 1 + x['f'] * (x['r'] - cost)
            vals.append(v)
        return float(np.median(vals)), float(np.percentile(vals, 10)), float(np.percentile(vals, 90))

    # daily mark-to-market curve per seed @0.5% over frozen window
    curves = []
    for r in runs:
        eq = np.ones(e_idx - s_idx + 1)
        cap = 1.0
        pos = s_idx  # next unfilled global day index
        for x in r['trades']:
            en, ex, i = x['en'], x['ex'], x['i']
            eq[pos-s_idx:en-s_idx] = cap
            for t in range(en, ex):
                eq[t-s_idx] = cap * (1 + x['f'] * (Cf[t, i] / O[en, i] - 1))
            cap *= 1 + x['f'] * (x['r'] - 0.005)
            eq[ex-s_idx] = cap
            pos = ex + 1
        eq[pos-s_idx:] = cap
        curves.append(eq)
    curves = np.array(curves)
    assert np.allclose(curves[:, -1], [r['terminal'] for r in runs], atol=1e-9)
    full_mdds = np.array([mdd_of(c) for c in curves])

    wk = defaultdict(list)
    for x in ev:
        wk[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x['r'] - 0.005)
    wseries = np.array([np.mean(wk[k]) for k in sorted(wk)])
    meds = [prod_med([r['trades'] for r in runs], c) for c in COSTS]
    assert abs(meds[1][0] - expect_med) < 5e-4, f'{name} terminal replica {meds[1][0]} vs {expect_med}'
    print(f"[{name} FULL] events={len(ev)} event_weeks={len(wseries)} weekly_t={weekly_t(wseries):+.4f} "
          f"taken_med={np.median([len(r['trades']) for r in runs]):.0f} skips={sk}")
    for c, (md, p10, p90) in zip(COSTS, meds):
        print(f"  cost{c*100:.2f}% med={md:.4f} p10={p10:.4f} p90={p90:.4f}")
    print(f"  full_mdd_daily_mark@0.5% med={np.median(full_mdds):.4f} worst_seed={full_mdds.min():.4f}")

    # control (random same-day pool, seeds 1000-1029 as frozen evaluate)
    ctrl_by = gg['control'](5)
    cruns = [basket(ctrl_by, 1000 + sd) for sd in range(30)]
    cmed = float(np.median([r['terminal'] for r in cruns]))
    print(f"  control_random_med@0.5%={cmed:.4f} increment={meds[1][0]-cmed:+.4f} diff_t=UNVERIFIED(not computed)")

    for tag, m in [("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024)]:
        md, _, _ = prod_med([[x for x in r['trades'] if m(x['yr'])] for r in runs], 0.005)
        print(f"[{name} SEG {tag}] med@0.5%={md:.4f} (expect {expect_seg[0] if tag=='2021-23' else expect_seg[1]})")

    win_days = ddays[s_idx:e_idx+1]
    for y in YEARS:
        ev_y = [x for x in ev if x['yr'] == y]
        taken_y = [[x for x in r['trades'] if x['yr'] == y] for r in runs]
        ymeds = [prod_med(taken_y, c)[0] for c in COSTS]
        idx = [i for i, d in enumerate(win_days) if int(d[:4]) == y]
        ymdds = []
        for c in curves:
            start_val = c[idx[0]-1] if idx[0] > 0 else 1.0
            seg_curve = np.concatenate([[start_val], c[idx]]) / start_val
            ymdds.append(mdd_of(seg_curve))
        ymdds = np.array(ymdds)
        ev_mean = float(np.mean([x['r'] - 0.005 for x in ev_y])) if ev_y else float('nan')
        print(f"[{name} YEAR {y}] events={len(ev_y)} taken_med={np.median([len(t) for t in taken_y]):.0f} "
              f"med@0.25/0.5/1%={ymeds[0]:.4f}/{ymeds[1]:.4f}/{ymeds[2]:.4f} "
              f"mdd_daily_med@0.5%={np.median(ymdds):.4f} mdd_worst_seed={ymdds.min():.4f} "
              f"event_net_mean@0.5%={ev_mean:+.4f}")
    # deepest EQW segment slice (continuous daily-mark curves, seed median)
    cdates=[ddays[s_idx-1]]+list(win_days)
    pi2,ti2=cdates.index(PEAK_D),cdates.index(TROUGH_D)
    ratios=[]; seg_mdds=[]
    for c in curves:
        cf=np.concatenate([[1.0],c]); sg=cf[pi2:ti2+1]/cf[pi2]
        ratios.append(sg[-1]); seg_mdds.append(mdd_of(sg))
    ev_seg=[x for x in ev if PEAK_D < x['date'] <= TROUGH_D]
    taken_seg=[[x for x in r['trades'] if PEAK_D < x['date'] <= TROUGH_D] for r in runs]
    seg_meds=[prod_med(taken_seg,c)[0] for c in COSTS]
    print(f"[{name} DEEPEST-SEG {PEAK_D}..{TROUGH_D}] cont_slice_ratio_med@0.5%={np.median(ratios):.4f} cont_slice_mdd_med={np.median(seg_mdds):.4f} events_in_seg={len(ev_seg)} taken_med={np.median([len(t) for t in taken_seg]):.0f} taken_prod_med@0.25/0.5/1%={seg_meds[0]:.4f}/{seg_meds[1]:.4f}/{seg_meds[2]:.4f} event_net_mean@0.5%={(float(np.mean([x['r']-0.005 for x in ev_seg])) if ev_seg else float('nan')):+.4f} earliest_event={min(x['date'] for x in ev)}")

print('formal_pass=0 (bear-segment audit only; no new trials, no definition change, no pass claim)')
print('rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper 0/30)')
