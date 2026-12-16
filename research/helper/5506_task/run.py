#!/usr/bin/env python3
"""5506 62的2021候选池偏小构成审计(续5501): 满复制率0.2500对其余三年0.0632的
逐月/候选数构成, 只审计不立过滤, formal_pass=0.
口径沿5501/5200: 62 T信号T+1收盘买, 8槽持10日, 候选>20爆发日不进槽, 30种子池化.
满复制=同一唯一(入场日,股票)已平仓事件被30/30种子持有; 其余三年=2022/2023/2026池化
(双剔残差口径, 2026仅至2026-11-30). 年/月按入场日t.
候选日=cands[t]非空(非爆发且>=1只入场合格候选); mask候选=mask[t-1].sum();
入场候选=len(cands[t])或0(爆发日记0). 空槽free=当日离场后、入场前每种子空槽数(0-8);
cl=入场候选剔除该种子已持仓后只数; 强制种子日=free>0且0<cl<=free(全取cl);
部分种子日=cl>free>0(随机抽free只); 全强制日=30种子当日全为强制种子日.
本项新增: (1)2021逐月与余三年同历月池化的候选日/候选数/唯一事件/满复制/空槽/强制构成;
(2)偏小三分解: 候选日少 vs 每日候选少(cand_sum对数恒等式) vs 空槽多(free-cl间隙拆分),
并单列2021年1-3月面板预热(nhist>=120)敏感性; (3)全强制日机制账与满/非满赔率分解.
经济量沿5501继承, 本脚本不重跑不打印(仅断言事件计数锚点复现0.2500/0.0632).
数据来源(本地, 沿5501): ~/workspace/5200_task/run.py 冻结面板与62定义
(exec其stratification之前部分, stdout抑制), ~/workspace/18w-work/turn_aligned_v2.npz
真换手同网格断言(沿5501, 本项构成量不直接用换手)."""
import contextlib
import datetime as dt
import io
import math
import warnings

warnings.filterwarnings('ignore')
from collections import Counter, defaultdict

import numpy as np

src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}
with contextlib.redirect_stdout(io.StringIO()):
    exec(src[:src.index('# --- stratification')], g)
o, days, syms = g['o'], g['days'], g['syms']
traded, mask, elig, nhist = g['traded'], g['mask'], g['elig'], g['nhist']
P, luS, dnS = g['P'], g['luS'], g['dnS']

tz = np.load('/home/hatch/workspace/18w-work/turn_aligned_v2.npz', allow_pickle=True)
assert list(tz['days']) == days and list(tz['syms']) == syms

s, e = o['s'], o['e']
cands = [None] * len(days)
burst = set()
for t in range(s, e):
    if int(mask[t - 1].sum()) > 20:
        burst.add(t)
        continue
    idx = np.where(mask[t - 1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx):
        cands[t] = idx

# 30种子模拟 + 逐种子日空槽/cl/强制记录(与5501同随机序: rng.choice调用序不变)
trades = []          # 已平仓池化笔 (k, slot, entry_t, exit_t, stock)
sd = []              # 种子日记录 dict(k,t,free,cl,cand,overlap,picks,forced)
terminal_open = 0
for k in range(30):
    rng = np.random.default_rng(k)
    cap = np.full(8, 1 / 8); hold = [-1] * 8; ent = [0] * 8; exd = [0] * 8
    for t in range(s, e + 1):
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                r = P[t, i] / P[ent[j], i] - 1
                cap[j] *= (1 + r - 0.005); hold[j] = -1
                trades.append((k, j, ent[j], t, i))
        if t < e:
            free = [j for j in range(8) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            if cands[t] is not None:
                cl = [i for i in cands[t] if i not in held]
                overlap = len(cands[t]) - len(cl)
            else:
                cl, overlap = [], 0
            forced = bool(free) and 0 < len(cl) <= len(free)
            pick = []
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10
            sd.append(dict(k=k, t=t, free=len(free), cl=len(cl),
                           cand=len(cands[t]) if cands[t] is not None else 0,
                           overlap=overlap, picks=len(pick), forced=forced))
    terminal_open += sum(1 for j in range(8) if hold[j] >= 0)

ev = defaultdict(list)
for n, x in enumerate(trades):
    ev[(x[2], x[4])].append(n)
EV = [dict(t=t, i=i, mult=len(ns), year=int(days[t][:4]), month=int(days[t][5:7]))
      for (t, i), ns in ev.items()]
sd_by_t = defaultdict(list)
for r in sd:
    sd_by_t[r['t']].append(r)

REST = [2022, 2023, 2026]


def agg(years, months=None):
    ts = [t for t in range(s, e) if int(days[t][:4]) in years
          and (months is None or int(days[t][5:7]) in months)]
    tset = set(ts)
    rec = [r for r in sd if r['t'] in tset]
    rec_c = [r for r in rec if r['cand'] > 0]
    evs = [x for x in EV if x['t'] in tset]
    full = sum(x['mult'] == 30 for x in evs); uniq = len(evs)
    cand_days = sum(1 for t in ts if cands[t] is not None)
    cand_sum = sum(len(cands[t]) if cands[t] is not None else 0 for t in ts)
    mask_sum = sum(int(mask[t - 1].sum()) for t in ts)
    allforced_days = [t for t in ts if cands[t] is not None
                      and all(r['forced'] for r in sd_by_t[t])]
    afset = set(allforced_days)
    wk = lambda xs: len({dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in xs})
    return dict(
        sig=len(ts), cand_days=cand_days, burst=sum(1 for t in ts if t in burst),
        mask_mean=mask_sum / len(ts) if ts else float('nan'), mask_sum=mask_sum,
        cand_sum=cand_sum,
        cand_per_sig=cand_sum / len(ts) if ts else float('nan'),
        cand_per_candday=cand_sum / cand_days if cand_days else float('nan'),
        uniq=uniq, full=full, non=uniq - full,
        rate=full / uniq if uniq else float('nan'),
        ev_days=len({x['t'] for x in evs}),
        full_days=len({x['t'] for x in evs if x['mult'] == 30}),
        ev_weeks=wk({x['t'] for x in evs}),
        free_all=float(np.mean([r['free'] for r in rec])) if rec else float('nan'),
        free_c=float(np.mean([r['free'] for r in rec_c])) if rec_c else float('nan'),
        cl_c=float(np.mean([r['cl'] for r in rec_c])) if rec_c else float('nan'),
        overlap_c=float(np.mean([r['overlap'] for r in rec_c])) if rec_c else float('nan'),
        forced_frac=float(np.mean([r['forced'] for r in rec_c])) if rec_c else float('nan'),
        partial_frac=float(np.mean([r['free'] > 0 and r['cl'] > r['free'] for r in rec_c])) if rec_c else float('nan'),
        nofree_frac=float(np.mean([r['free'] == 0 for r in rec_c])) if rec_c else float('nan'),
        cl0_frac=float(np.mean([r['free'] > 0 and r['cl'] == 0 for r in rec_c])) if rec_c else float('nan'),
        free_ge4_frac=float(np.mean([r['free'] >= 4 for r in rec_c])) if rec_c else float('nan'),
        leftover_c=float(np.mean([r['free'] - r['picks'] for r in rec_c])) if rec_c else float('nan'),
        picks=sum(r['picks'] for r in rec),
        forced_picks=sum(r['picks'] for r in rec if r['forced']),
        allforced_days=len(allforced_days),
        uniq_allforced=sum(1 for x in evs if x['t'] in afset),
        full_allforced=sum(1 for x in evs if x['t'] in afset and x['mult'] == 30),
    )


def fmt(tag, a):
    print(f"{tag} sig={a['sig']} cand_days={a['cand_days']}({a['cand_days']/a['sig']:.4f}) "
          f"burst={a['burst']} mask_mean={a['mask_mean']:.4f} cand_sum={a['cand_sum']} "
          f"cand_per_sig={a['cand_per_sig']:.4f} cand_per_candday={a['cand_per_candday']:.4f} | "
          f"uniq={a['uniq']} full={a['full']} non={a['non']} full_rate={a['rate']:.4f} "
          f"ev_days={a['ev_days']} full_days={a['full_days']} ev_weeks={a['ev_weeks']} | "
          f"free_all={a['free_all']:.4f} free_candday={a['free_c']:.4f} cl_candday={a['cl_c']:.4f} "
          f"overlap_candday={a['overlap_c']:.4f} gap_free_minus_cl={a['free_c']-a['cl_c']:+.4f} "
          f"forced_sd={a['forced_frac']:.4f} partial_sd={a['partial_frac']:.4f} "
          f"nofree_sd={a['nofree_frac']:.4f} cl0_sd={a['cl0_frac']:.4f} "
          f"free_ge4_sd={a['free_ge4_frac']:.4f} leftover_candday={a['leftover_c']:.4f} | "
          f"picks={a['picks']} forced_picks={a['forced_picks']} "
          f"({a['forced_picks']/a['picks']:.4f}) allforced_days={a['allforced_days']}"
          f"({a['allforced_days']/a['cand_days']:.4f}) "
          f"uniq_on_allforced={a['uniq_allforced']} full_on_allforced={a['full_allforced']}")


# --- 复现5501锚点: 0.2500 / 0.0632 ---
a21, arest = agg([2021]), agg(REST)
print(f"REPLICA pooled_closed={len(trades)} uniq_events={len(EV)} "
      f"full30={sum(x['mult'] == 30 for x in EV)} terminal_open={terminal_open}")
assert len(trades) == 27342 and len(EV) == 3123
assert sum(x['mult'] == 30 for x in EV) == 270 and terminal_open == 90
known = {2021: (67, 201), 2022: (41, 641), 2023: (37, 653),
         2024: (64, 252), 2025: (25, 710), 2026: (36, 396)}
for y, (f_, n_) in known.items():
    ay = agg([y])
    assert (ay['full'], ay['non']) == (f_, n_), (y, ay['full'], ay['non'])
assert (a21['full'], a21['uniq']) == (67, 268) and abs(a21['rate'] - 0.2500) < 1e-12
assert (arest['full'], arest['uniq']) == (114, 1804)
assert abs(arest['rate'] - 114 / 1804) < 1e-12 and round(arest['rate'], 4) == 0.0632
# 5501候选池锚点
assert (a21['sig'], a21['cand_days'], a21['burst']) == (243, 167, 0)
assert abs(a21['mask_mean'] - 2.9835) < 5e-5 and abs(a21['cand_per_sig'] - 2.9300) < 5e-5
for y, mm, em, ed in [(2022, 5.9835, 5.7562, 212), (2023, 4.9504, 4.8182, 223),
                      (2026, 4.1881, 3.8624, 174)]:
    ay = agg([y])
    assert abs(ay['mask_mean'] - mm) < 5e-5 and abs(ay['cand_per_sig'] - em) < 5e-5
    assert ay['cand_days'] == ed, y
print(f"TITLE-CHECK full_rate_2021=67/268={a21['rate']:.4f} (5501:0.2500) "
      f"full_rate_rest=114/1804={arest['rate']:.4f} (5501:0.0632) "
      f"ratio={a21['rate']/arest['rate']:.4f} diff={a21['rate']-arest['rate']:+.4f}")

fmt("YEAR 2021", a21)
for y in REST:
    fmt(f"YEAR {y}", agg([y]))
fmt("REST-POOLED 2022+2023+2026", arest)

# --- 逐月: 2021 vs 余三年同历月池化 ---
known_m21 = {1: (0, 0), 2: (0, 0), 3: (6, 0), 4: (9, 3), 5: (12, 4), 6: (1, 81),
             7: (3, 30), 8: (9, 10), 9: (11, 1), 10: (4, 22), 11: (5, 22), 12: (7, 28)}
for m in range(1, 13):
    am = agg([2021], {m})
    assert (am['full'], am['non']) == known_m21[m], m
    if am['cand_days']:
        fmt(f"MONTH 2021-{m:02d}", am)
    else:
        print(f"MONTH 2021-{m:02d} sig={am['sig']} cand_days=0 burst=0 mask_mean=0.0000 "
              f"cand_sum=0 uniq=0 full=0 non=0 full_rate=nan free_all={am['free_all']:.4f}")
for m in range(1, 13):
    fmt(f"MONTH-REST-CAL {m:02d} (2022+2023+2026 pooled)", agg(REST, {m}))
# 余三年逐年逐月满复制率(异质性备查, 紧凑行)
for y in REST:
    cells = []
    for m in range(1, 13):
        am = agg([y], {m})
        cells.append(f"{m:02d}:{am['full']}/{am['uniq']}="
                     f"{am['rate']:.3f},c{am['cand_per_candday']:.1f}"
                     if am['uniq'] else f"{m:02d}:0/0=nan")
    print(f"YEARMONTH {y} full/uniq=rate,cand_per_candday " + " ".join(cells))

# --- 预热: 2021年1-3月零/近零候选来源 ---
first_cand = next(t for t in range(s, e) if cands[t] is not None)
print(f"WARMUP first_cand_day={days[first_cand]} cand_n={len(cands[first_cand])} "
      f"panel_start={days[0]} elig_rule_nhist_ge120 pct_rule_elig_ge300")
for ym in ['2021-01', '2021-02', '2021-03', '2021-04']:
    ts = [t for t in range(s, e) if days[t][:7] == ym]
    print(f"WARMUP {ym} sig={len(ts)} elig_mean={np.mean([elig[t].sum() for t in ts]):.1f} "
          f"nhist_max_mean={np.mean([nhist[t].max() for t in ts]):.1f} "
          f"mask_prev_sum={sum(int(mask[t-1].sum()) for t in ts)} "
          f"cand_days={sum(1 for t in ts if cands[t] is not None)}")
for tag, months in [('2021-MarDec', set(range(3, 13))), ('2021-AprDec', set(range(4, 13))),
                    ('2021-JunDec', set(range(6, 13))),
                    ('2021-exclMarMaySep', {6, 7, 8, 10, 11, 12})]:
    fmt(f"SENS {tag}", agg([2021], months))

# --- 分解1: cand_sum(年均) = sig日 x 候选日占比 x 每候选日候选数 (对数恒等式) ---
sig_r = a21['sig'] / (arest['sig'] / 3)
cdf_r = (a21['cand_days'] / a21['sig']) / (arest['cand_days'] / arest['sig'])
per_r = a21['cand_per_candday'] / arest['cand_per_candday']
tot_r = a21['cand_sum'] / (arest['cand_sum'] / 3)
assert abs(sig_r * cdf_r * per_r - tot_r) < 1e-12
neg = abs(math.log(cdf_r)) + abs(math.log(per_r))
print(f"DECOMP-CANDSUM 2021_cand_sum={a21['cand_sum']} rest_yearavg={arest['cand_sum']/3:.4f} "
      f"ratio={tot_r:.4f} log={math.log(tot_r):+.4f} = sig_days_ratio={sig_r:.4f}"
      f"(log{math.log(sig_r):+.4f}) x candday_frac_ratio={cdf_r:.4f}"
      f"(log{math.log(cdf_r):+.4f}, share_of_negative={abs(math.log(cdf_r))/neg:.4f}) "
      f"x cand_per_candday_ratio={per_r:.4f}"
      f"(log{math.log(per_r):+.4f}, share_of_negative={abs(math.log(per_r))/neg:.4f}) CHECK_OK")
a21md = agg([2021], set(range(3, 13)))
print(f"DECOMP-CANDSUM-MARDEC candday_frac_2021MarDec={a21md['cand_days']/a21md['sig']:.4f} "
      f"vs_rest={arest['cand_days']/arest['sig']:.4f} "
      f"ratio={(a21md['cand_days']/a21md['sig'])/(arest['cand_days']/arest['sig']):.4f} "
      f"cand_per_sig_2021MarDec={a21md['cand_per_sig']:.4f} vs_rest={arest['cand_per_sig']:.4f} "
      f"cand_per_candday_2021MarDec={a21md['cand_per_candday']:.4f} "
      f"vs_rest={arest['cand_per_candday']:.4f}")

# --- 分解2: free-cl 间隙 = 空槽差 - cl差; cl = 每候选日候选数 - 已持重叠 ---
d_free = a21['free_c'] - arest['free_c']
d_cl = a21['cl_c'] - arest['cl_c']
d_gap = (a21['free_c'] - a21['cl_c']) - (arest['free_c'] - arest['cl_c'])
assert abs(d_free - d_cl - d_gap) < 1e-12
assert abs((a21['cand_per_candday'] - a21['overlap_c']) - a21['cl_c']) < 1e-9
assert abs((arest['cand_per_candday'] - arest['overlap_c']) - arest['cl_c']) < 1e-9
print(f"DECOMP-GAP gap2021={a21['free_c']-a21['cl_c']:+.4f} gap_rest={arest['free_c']-arest['cl_c']:+.4f} "
      f"d_gap={d_gap:+.4f} = d_free({d_free:+.4f}, share={d_free/d_gap:.4f}) "
      f"- d_cl({d_cl:+.4f}, share={-d_cl/d_gap:.4f}) | "
      f"d_cand_per_candday={a21['cand_per_candday']-arest['cand_per_candday']:+.4f} "
      f"d_overlap={a21['overlap_c']-arest['overlap_c']:+.4f} CHECK_OK")
for tag, a in [('2021', a21), ('REST', arest)]:
    ts = [t for t in range(s, e)
          if int(days[t][:4]) in ([2021] if tag == '2021' else REST) and cands[t] is not None]
    dist = Counter(len(cands[t]) for t in ts)
    print(f"CANDSIZE {tag} cand_days={len(ts)} le4_days={sum(v for k2, v in dist.items() if k2 <= 4)}"
          f"({sum(v for k2, v in dist.items() if k2 <= 4)/len(ts):.4f}) "
          f"le8_days={sum(v for k2, v in dist.items() if k2 <= 8)}"
          f"({sum(v for k2, v in dist.items() if k2 <= 8)/len(ts):.4f}) "
          f"gt8_days={sum(v for k2, v in dist.items() if k2 > 8)}"
          f"({sum(v for k2, v in dist.items() if k2 > 8)/len(ts):.4f}) "
          f"dist={sorted(dist.items())}")

# --- 分解3: 满/非满赔率 = (满/候选日)/(非满/候选日) ---
odds21, odds_r = a21['full'] / a21['non'], arest['full'] / arest['non']
fpd_r = (a21['full'] / a21['cand_days']) / (arest['full'] / arest['cand_days'])
npd_r = (a21['non'] / a21['cand_days']) / (arest['non'] / arest['cand_days'])
assert abs(fpd_r / npd_r - odds21 / odds_r) < 1e-12
lo = math.log(odds21 / odds_r)
print(f"DECOMP-ODDS odds2021={odds21:.4f} odds_rest={odds_r:.4f} ratio={odds21/odds_r:.4f} "
      f"log={lo:+.4f} = full_per_candday 2021={a21['full']/a21['cand_days']:.4f} "
      f"rest={arest['full']/arest['cand_days']:.4f} ratio={fpd_r:.4f}"
      f"(log{math.log(fpd_r):+.4f}, share={math.log(fpd_r)/lo:.4f}) "
      f"- nonfull_per_candday 2021={a21['non']/a21['cand_days']:.4f} "
      f"rest={arest['non']/arest['cand_days']:.4f} ratio={npd_r:.4f}"
      f"(log{math.log(npd_r):+.4f}, share={-math.log(npd_r)/lo:.4f}) CHECK_OK")
print(f"DECOMP-UNIQ uniq_per_candday 2021={a21['uniq']/a21['cand_days']:.4f} "
      f"rest={arest['uniq']/arest['cand_days']:.4f} "
      f"uniq_per_evday 2021={a21['uniq']/a21['ev_days']:.4f} "
      f"rest={arest['uniq']/arest['ev_days']:.4f} "
      f"picks_per_candday_seed 2021={a21['picks']/(30*a21['cand_days']):.4f} "
      f"rest={arest['picks']/(30*arest['cand_days']):.4f} "
      f"(picks含期末未平仓入场: rest差={arest['picks']-sum(x['mult'] for x in EV if x['year'] in REST)})")

# --- 机制账: 全强制日 ---
for tag, a in [('2021', a21), ('REST', arest)]:
    u_af, f_af = a['uniq_allforced'], a['full_allforced']
    u_no, f_no = a['uniq'] - u_af, a['full'] - f_af
    print(f"ALLFORCED {tag} allforced_days={a['allforced_days']}/{a['cand_days']}"
          f"={a['allforced_days']/a['cand_days']:.4f} uniq_on={u_af} full_on={f_af} "
          f"full_rate_on={f_af/u_af:.4f} full_share_on={f_af/a['full']:.4f} | "
          f"uniq_off={u_no} full_off={f_no} full_rate_off={f_no/u_no:.4f}")
assert (a21['allforced_days'], a21['uniq_allforced'], a21['full_allforced']) == (46, 74, 65)
assert (arest['allforced_days'], arest['uniq_allforced'], arest['full_allforced']) == (80, 123, 111)
for tag, years in [('2021', [2021]), ('REST', REST)]:
    for lab, cond in [('FULL', lambda x: x['mult'] == 30), ('NONFULL', lambda x: x['mult'] < 30)]:
        evs = [x for x in EV if x['year'] in years and cond(x)]
        candn = [len(cands[x['t']]) for x in evs]
        fseeds = [sum(r['forced'] for r in sd_by_t[x['t']]) for x in evs]
        print(f"EVENTCAND {tag} {lab} n={len(evs)} cand_mean={np.mean(candn):.4f} "
              f"cand_max={max(candn)} forced_seeds_mean={np.mean(fseeds):.4f} "
              f"all30forced_frac={np.mean([v == 30 for v in fseeds]):.4f}")

# --- 月度集中 ---
for tag, months in [('Mar-May', {3, 4, 5}), ('Mar-May+Sep', {3, 4, 5, 9}),
                    ('Jun', {6}), ('Sep', {9})]:
    am = agg([2021], months)
    print(f"CONC 2021-{tag} uniq={am['uniq']}({am['uniq']/a21['uniq']:.4f} of 2021) "
          f"full={am['full']}({am['full']/a21['full']:.4f}) rate={am['rate']:.4f} "
          f"cand_days={am['cand_days']} cand_per_candday={am['cand_per_candday']:.4f} "
          f"free_candday={am['free_c']:.4f} forced_sd={am['forced_frac']:.4f} "
          f"allforced_days={am['allforced_days']}")

print("TRIALS: 0 new parameter sets (descriptive monthly/candidate/slot composition audit, "
      "no selection/filter/threshold scan); cumulative historical trials unverified")
print("formal_pass=0 (2021 small candidate pool composition audit only, no filter, "
      "freeze unchanged, no pass report)")
