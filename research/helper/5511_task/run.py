#!/usr/bin/env python3
"""5511 62的2021预热期满复制构成审计(续5506): 2021年3-5月与9月满复制集中段
逐月构成及6月反例, 只审计不立过滤, formal_pass=0.
口径沿5506/5501/5200: 62 T信号T+1收盘买, 8槽持10日, 候选>20爆发日不进槽,
30种子池化. 满复制=同一唯一(入场日,股票)已平仓事件被30/30种子持有;
年/月按入场日t. 候选日=cands[t]非空(非爆发且>=1只入场合格候选);
mask候选=mask[t-1].sum(); 入场候选=len(cands[t])或0(爆发日记0).
空槽free=当日离场后、入场前每种子空槽数(0-8);
cl=入场候选剔除该种子已持仓后只数; 强制种子日=free>0且0<cl<=free(全取cl);
部分种子日=cl>free>0(随机抽free只); 全强制日=30种子当日全为强制种子日.
本项新增: 集中段(3/4/5/9月)逐月与6月反例的深构成——候选规模分布、空槽/cl/
强制种子日构成、空槽在种子间同步度(逐日free标准差/有空槽种子数/强制种子数分布)、
全强制日上/外唯一事件与满复制、复制倍数分布、入场日聚集(事件日/满复制日/逐日明细)、
入场/离场流量与各月占2021全年份额; 集中段池化与剔除集中段/再剔6月的会计对照.
经济量沿5506继承, 本脚本不重跑不打印(仅断言事件计数锚点与5506一致).
数据来源(本地, 沿5506): ~/workspace/5200_task/run.py 冻结面板与62定义
(exec其stratification之前部分, stdout抑制), ~/workspace/18w-work/turn_aligned_v2.npz
真换手同网格断言(沿5506, 本项构成量不直接用换手)."""
import contextlib
import datetime as dt
import io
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

# 30种子模拟 + 逐种子日空槽/cl/强制记录(与5506同随机序: rng.choice调用序不变)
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
ev_by_t = defaultdict(list)
for x in EV:
    ev_by_t[x['t']].append(x)

REST = [2022, 2023, 2026]
SEG = [3, 4, 5, 9]          # 满复制集中段
FOCUS = [3, 4, 5, 6, 9]     # 集中段逐月 + 6月反例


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


# --- 复现5506锚点: 全池/逐年/2021逐月/集中段与6月 ---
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
assert (arest['full'], arest['uniq']) == (114, 1804) and round(arest['rate'], 4) == 0.0632
known_m21 = {1: (0, 0), 2: (0, 0), 3: (6, 0), 4: (9, 3), 5: (12, 4), 6: (1, 81),
             7: (3, 30), 8: (9, 10), 9: (11, 1), 10: (4, 22), 11: (5, 22), 12: (7, 28)}
for m in range(1, 13):
    am = agg([2021], {m})
    assert (am['full'], am['non']) == known_m21[m], m
# 5506集中段/6月/全强制锚点
aseg, ajun = agg([2021], set(SEG)), agg([2021], {6})
assert (aseg['uniq'], aseg['full'], aseg['cand_days']) == (46, 38, 50)
assert abs(aseg['rate'] - 38 / 46) < 1e-12 and round(aseg['rate'], 4) == 0.8261
assert (ajun['uniq'], ajun['full'], ajun['cand_days']) == (82, 1, 21)
assert abs(ajun['cand_per_candday'] - 180 / 21) < 1e-12
assert (a21['allforced_days'], a21['uniq_allforced'], a21['full_allforced']) == (46, 74, 65)
first_cand = next(t for t in range(s, e) if cands[t] is not None)
assert days[first_cand] == '2021-03-31' and len(cands[first_cand]) == 6
print(f"TITLE-CHECK seg_MarAprMaySep uniq={aseg['uniq']} full={aseg['full']} "
      f"rate={aseg['rate']:.4f} (5506:46/38/0.8261) jun uniq={ajun['uniq']} "
      f"full={ajun['full']} rate={ajun['rate']:.4f} cand_per_candday="
      f"{ajun['cand_per_candday']:.4f} (5506:82/1/0.0122/8.5714) "
      f"full_rate_2021={a21['rate']:.4f} rest={arest['rate']:.4f} CHECK_OK")

fmt("YEAR 2021", a21)
fmt("REST-POOLED 2022+2023+2026", arest)
for m in FOCUS:
    fmt(f"MONTH 2021-{m:02d}" + (" [Jun counterexample]" if m == 6 else " [seg]"),
        agg([2021], {m}))
fmt("SEG-POOLED 2021 Mar+Apr+May+Sep", aseg)
fmt("SEG35-POOLED 2021 Mar+Apr+May", agg([2021], {3, 4, 5}))
fmt("EXCL-SEG 2021 Jun+Jul+Aug+Oct+Nov+Dec", agg([2021], {6, 7, 8, 10, 11, 12}))
fmt("EXCL-SEG-JUN 2021 Jul+Aug+Oct+Nov+Dec", agg([2021], {7, 8, 10, 11, 12}))
fmt("SEG+JUN 2021 Mar+Apr+May+Jun+Sep", agg([2021], {3, 4, 5, 6, 9}))

# --- 各月占2021全年份额 ---
for m in FOCUS:
    am = agg([2021], {m})
    print(f"SHARE 2021-{m:02d} of_2021 uniq={am['uniq']/a21['uniq']:.4f} "
          f"full={am['full']/a21['full']:.4f} cand_days={am['cand_days']/a21['cand_days']:.4f} "
          f"cand_sum={am['cand_sum']/a21['cand_sum']:.4f} picks={am['picks']/a21['picks']:.4f} "
          f"forced_picks={am['forced_picks']/a21['forced_picks']:.4f} "
          f"allforced_days={am['allforced_days']/a21['allforced_days']:.4f}")
print(f"SHARE SEG of_2021 uniq={aseg['uniq']/a21['uniq']:.4f} "
      f"full={aseg['full']/a21['full']:.4f} cand_days={aseg['cand_days']/a21['cand_days']:.4f} "
      f"cand_sum={aseg['cand_sum']/a21['cand_sum']:.4f} picks={aseg['picks']/a21['picks']:.4f} "
      f"forced_picks={aseg['forced_picks']/a21['forced_picks']:.4f} "
      f"allforced_days={aseg['allforced_days']/a21['allforced_days']:.4f}")

# --- 深构成: 候选规模分布 / 空槽同步 / 强制种子数分布 / 复制倍数 / 流量 ---
def deep(tag, months):
    ts = [t for t in range(s, e) if int(days[t][:4]) == 2021
          and int(days[t][5:7]) in months]
    cts = [t for t in ts if cands[t] is not None]
    evs = [x for x in EV if x['year'] == 2021 and x['month'] in months]
    dist = Counter(len(cands[t]) for t in cts)
    # 逐候选日种子间同步: free标准差/有空槽种子数/强制种子数/cl极值
    free_std, nfree_seeds, forced_seeds = [], [], []
    for t in cts:
        rec = sd_by_t[t]
        free_std.append(float(np.std([r['free'] for r in rec])))
        nfree_seeds.append(sum(r['free'] > 0 for r in rec))
        forced_seeds.append(sum(r['forced'] for r in rec))
    fs = Counter(forced_seeds)
    rec_c = [r for t in cts for r in sd_by_t[t]]
    mults = [x['mult'] for x in evs]
    nonmults = [x['mult'] for x in evs if x['mult'] < 30]
    # 流量: 本月入场picks(种子笔) / 本月离场已平仓笔(按exit_t) / 期末占用
    exits = sum(1 for x in trades if x[3] in set(ts))
    af = [t for t in cts if all(r['forced'] for r in sd_by_t[t])]
    afset = set(af)
    u_on = sum(1 for x in evs if x['t'] in afset)
    f_on = sum(1 for x in evs if x['t'] in afset and x['mult'] == 30)
    print(f"DEEP {tag} cand_dist={sorted(dist.items())} "
          f"cand_le4_days={sum(v for k2, v in dist.items() if k2 <= 4)}/{len(cts)} "
          f"cand_gt8_days={sum(v for k2, v in dist.items() if k2 > 8)}/{len(cts)} | "
          f"free_std_across_seeds_mean={np.mean(free_std):.4f} "
          f"seeds_with_free_mean={np.mean(nfree_seeds):.4f}/30 "
          f"forced_seeds_mean={np.mean(forced_seeds):.4f}/30 "
          f"forced_seeds_days_30={fs.get(30, 0)} _1to29={sum(v for k2, v in fs.items() if 0 < k2 < 30)} "
          f"_0={fs.get(0, 0)} | cl_min={min(r['cl'] for r in rec_c)} "
          f"cl_max={max(r['cl'] for r in rec_c)} free_max={max(r['free'] for r in rec_c)} | "
          f"uniq={len(evs)} distinct_stocks={len({x['i'] for x in evs})} "
          f"full_distinct_stocks={len({x['i'] for x in evs if x['mult'] == 30})} "
          f"mult_mean={np.mean(mults):.4f} mult_median={np.median(mults):.1f} "
          f"nonfull_mult_mean={np.mean(nonmults) if nonmults else float('nan'):.4f} "
          f"mult_sum={sum(mults)} | allforced_on uniq={u_on} full={f_on} "
          f"off uniq={len(evs)-u_on} full={sum(x['mult']==30 for x in evs)-f_on} | "
          f"exits_in_month={exits} exits_per_seed={exits/30:.4f} "
          f"occ_slots_sigday_mean={8 - float(np.mean([r['free'] for t in ts for r in sd_by_t[t]])):.4f}")
    return evs

for m in FOCUS:
    deep(f"2021-{m:02d}", {m})
deep("SEG", set(SEG))
deep("EXCL-SEG-JUN", {7, 8, 10, 11, 12})

# --- 事件级: 满/非满入场日候选数与强制种子数(逐月) ---
for m in FOCUS:
    for lab, cond in [('FULL', lambda x: x['mult'] == 30),
                      ('NONFULL', lambda x: x['mult'] < 30)]:
        evs = [x for x in EV if x['year'] == 2021 and x['month'] == m and cond(x)]
        if not evs:
            print(f"EVENTCAND 2021-{m:02d} {lab} n=0")
            continue
        candn = [len(cands[x['t']]) for x in evs]
        fseeds = [sum(r['forced'] for r in sd_by_t[x['t']]) for x in evs]
        print(f"EVENTCAND 2021-{m:02d} {lab} n={len(evs)} cand_mean={np.mean(candn):.4f} "
              f"cand_max={max(candn)} forced_seeds_mean={np.mean(fseeds):.4f} "
              f"all30forced_frac={np.mean([v == 30 for v in fseeds]):.4f}")

# --- 逐候选日明细: 集中段逐月 + 6月(日期 候选数 free均值 强制种子数 唯一/满) ---
for m in FOCUS:
    ts = [t for t in range(s, e) if days[t][:7] == f'2021-{m:02d}']
    cells = []
    for t in ts:
        if cands[t] is None:
            cells.append(f"{days[t][5:]}:nocand")
            continue
        rec = sd_by_t[t]
        evs = ev_by_t.get(t, [])
        cells.append(f"{days[t][5:]}:c{len(cands[t])},"
                     f"f{np.mean([r['free'] for r in rec]):.2f},"
                     f"fs{sum(r['forced'] for r in rec)},"
                     f"u{len(evs)}/F{sum(x['mult']==30 for x in evs)}")
    print(f"DAILY 2021-{m:02d} " + " ".join(cells))

# --- 预热批次去向: 首个候选日入场笔的离场日分布; 4月满复制入场日 ---
batch = [x for x in trades if x[2] == first_cand]
print(f"WARMUP-BATCH entry={days[first_cand]} closed_picks={len(batch)} "
      f"exit_days={sorted(Counter(days[x[3]] for x in batch).items())} "
      f"panel_start={days[0]} elig_2021-03_mean="
      f"{np.mean([elig[t].sum() for t in range(s, e) if days[t][:7]=='2021-03']):.1f} "
      f"elig_2021-04_mean="
      f"{np.mean([elig[t].sum() for t in range(s, e) if days[t][:7]=='2021-04']):.1f}")
for m in FOCUS:
    fd = Counter(days[x['t']] for x in EV
                 if x['year'] == 2021 and x['month'] == m and x['mult'] == 30)
    print(f"FULLDAYS 2021-{m:02d} " + " ".join(f"{d}x{n}" for d, n in sorted(fd.items())))

# --- 会计对照恒等式: 集中段+6月+余月 = 全年 ---
a_ex = agg([2021], {7, 8, 10, 11, 12})
assert aseg['uniq'] + ajun['uniq'] + a_ex['uniq'] == a21['uniq']
assert aseg['full'] + ajun['full'] + a_ex['full'] == a21['full']
assert aseg['cand_days'] + ajun['cand_days'] + a_ex['cand_days'] == a21['cand_days']
print(f"ACCOUNTING seg({aseg['full']}/{aseg['uniq']}={aseg['rate']:.4f}) + "
      f"jun({ajun['full']}/{ajun['uniq']}={ajun['rate']:.4f}) + "
      f"rest_months({a_ex['full']}/{a_ex['uniq']}={a_ex['rate']:.4f}) = "
      f"2021({a21['full']}/{a21['uniq']}={a21['rate']:.4f}) CHECK_OK "
      f"excl_seg_rate={agg([2021], {6,7,8,10,11,12})['rate']:.4f} (5506:0.1306)")

print("TRIALS: 0 new parameter sets (descriptive concentrated-segment monthly "
      "composition audit, no selection/filter/threshold scan); "
      "cumulative historical trials unverified")
print("formal_pass=0 (2021 warmup concentrated-segment composition audit only, "
      "no filter, freeze unchanged, no pass report)")
