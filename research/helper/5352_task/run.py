#!/usr/bin/env python3
"""5352 随机对照组1000次:随机选股同持仓规则的终值分布与分位(复用5274口径并核对一致性).
三主线62/548/632终值在随机对照分布中的分位,只记录事实.
548/632: 沿用冻结脚本既有随机对照 control(5)+basket()(同信号日全合格池[开盘有限/非ST/
昨收>=3/未封涨停/离场可执行/整手>0]随机单票、非重叠顺延、f*(r-0.5%)),种子由原30个
(1000-1029)扩至1000个(1000-1999),前30中位与原json random_median对账;主线终值=原30种子
(0-29)basket中位,断言153/35事件与1.9259/1.5274.
62: 无既有随机对照,新构同口径:同入场日(非爆发日且主线候选非空日)、8槽、持10日、
T+1收盘买/离场顺延同5200引擎,候选池=elig[t-1]&traded[t]&~luS[t]&elig[t](仅去掉
r20/amt20/off60分位信号条件,宇宙/ST/价/历史口径不变),随机无放回填空槽,成本0.5%加性;
主线30种子(0-29)中位断言2.7307,随机1000种子(1000-1999).
分位=随机终值<主线终值占比,未校正多重检验(累计试次量级数千),高分位不报过线."""
import numpy as np

def pct_report(name, main_med, rand, main_trades_med, rand_trades):
    rand = np.asarray(rand, float)
    below = float(np.mean(rand < main_med)); ge = int(np.sum(rand >= main_med))
    lr = np.log(rand)
    z = (np.log(main_med) - lr.mean()) / lr.std(ddof=1)
    print(f"[{name}] main_terminal={main_med:.4f} rand_n={len(rand)} "
          f"rand_med={np.median(rand):.4f} rand_p10={np.percentile(rand,10):.4f} rand_p90={np.percentile(rand,90):.4f} "
          f"rand_mean={rand.mean():.4f} rand_sd={rand.std(ddof=1):.4f}")
    p_emp = (1+ge)/(len(rand)+1)
    print(f"[{name}] percentile_below={below*100:.2f}% exceed_count={ge}/{len(rand)} "
          f"p_empirical={p_emp:.4f} diff_med={main_med-np.median(rand):+.4f} "
          f"log_z_vs_rand={z:+.4f} trades_med main={main_trades_med:.0f} rand={np.median(rand_trades):.0f}")
    # Bonferroni: even at only 1000 trials (cumulative trials are order thousands,
    # HELPER numbering now 5352), adjusted p capped at 1; alpha_1000=0.05/1000.
    print(f"[{name}] bonferroni adj_p_trials1000={min(1.0, p_emp*1000):.4f} "
          f"adj_p_trials5352={min(1.0, p_emp*5352):.4f} alpha_trials1000={0.05/1000:.6f} "
          f"significant_after_correction={p_emp <= 0.05/1000}")
    return below

# ---------------- 62 ----------------
src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}
exec(src[:src.index('COSTS=[')], g)
days, mask, elig, traded, luS, dnS, P = g['days'], g['mask'], g['elig'], g['traded'], g['luS'], g['dnS'], g['P']
T = len(days)
s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
main_cands, rand_pool = {}, {}
burst = 0
for t in range(s, e):
    if int(mask[t-1].sum()) > 20:
        burst += 1; continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx):
        main_cands[t] = idx
        rand_pool[t] = np.where(elig[t-1] & traded[t] & ~luS[t] & elig[t])[0]
print(f"FUNNEL 62: window_days={e-s} burst_days={burst} entry_days={len(main_cands)} "
      f"main_pool_med={np.median([len(v) for v in main_cands.values()]):.0f} "
      f"rand_pool_med={np.median([len(v) for v in rand_pool.values()]):.0f} "
      f"rand_pool_min={min(len(v) for v in rand_pool.values())}")

def sim62(cands, seed, cost=0.005, cap_map=None):
    rng = np.random.default_rng(seed)
    cap = [1/8]*8; hold = [-1]*8; ent = [0]*8; exd = [0]*8; ntl = 0
    eq = np.empty(e-s+1)
    for t in range(s, e+1):
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                cap[j] *= (1 + P[t, i]/P[ent[j], i] - 1 - cost); hold[j] = -1; ntl += 1
        if t < e and t in cands:
            free = [j for j in range(8) if hold[j] < 0]
            if cap_map is not None:
                free = free[:min(len(free), cap_map[t])]
            if free:
                pool = cands[t]; held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in pool if i not in held] if len(pool) <= 64 else None
                if cl is not None:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                else:  # rejection sampling = uniform without replacement from large pool
                    pick = []; seen = set(held)
                    while len(pick) < len(free):
                        i = int(pool[rng.integers(len(pool))])
                        if i not in seen:
                            seen.add(i); pick.append(i)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10
        v = 0.0
        for j in range(8):
            i = hold[j]
            v += cap[j] * P[t, i]/P[ent[j], i] if i >= 0 else cap[j]
        eq[t-s] = v
    pk = np.maximum.accumulate(eq)
    return float(eq[-1]), float((eq/pk-1).min()), ntl

main62 = [sim62(main_cands, k) for k in range(30)]
med62 = float(np.median([x[0] for x in main62]))
print(f"62 main30 med={med62:.4f} p10={np.percentile([x[0] for x in main62],10):.4f} "
      f"p90={np.percentile([x[0] for x in main62],90):.4f} mdd_med={np.median([x[1] for x in main62]):.4f} "
      f"trades_med={np.median([x[2] for x in main62]):.0f}")
assert abs(med62 - 2.7307) < 5e-4, f'62 replica fail {med62}'
rand62 = [sim62(rand_pool, 1000+k) for k in range(1000)]
print(f"62 rand1000 mdd_med={np.median([x[1] for x in rand62]):.4f} "
      f"rand_first30_med={np.median([x[0] for x in rand62[:30]]):.4f}")
pct_report('62 burst-day legacy-fullpool', med62, [x[0] for x in rand62],
           float(np.median([x[2] for x in main62])), [x[2] for x in rand62])
# same-trade-count correction: cap entries/day at main candidate count that day
cap_map = {t: len(main_cands[t]) for t in main_cands}
rand62b = [sim62(rand_pool, 1000+k, cap_map=cap_map) for k in range(1000)]
print(f"62 rand1000-samecount mdd_med={np.median([x[1] for x in rand62b]):.4f}")
pct_report('62 burst-day samecount', med62, [x[0] for x in rand62b],
           float(np.median([x[2] for x in main62])), [x[2] for x in rand62b])

# ---------------- 548 / 632 ----------------
for name, path, expect_n, expect_med, expect_rand30 in [
        ('548 qturn-lowcold', '/home/hatch/workspace/18w-work/548_qturn_lowcold.py', 153, 1.9259, 1.0293),
        ('632 bidincseq-lowcold', '/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py', 35, 1.5274, 0.9294)]:
    src = open(path).read()
    gg = {}
    exec(src[:src.index('out=dict(funnel=funnel')], gg)
    by, sk = gg['build'](5)
    ev = [x for v in by.values() for x in v]
    assert len(ev) == expect_n, f'{name} events {len(ev)} != {expect_n}'
    ctrl = gg['control'](5)
    pool_sizes = [len(v) for v in ctrl.values()]
    print(f"FUNNEL {name}: buyable_events={len(ev)} signal_days={len(by)} ctrl_days={len(ctrl)} "
          f"ctrl_pool_med={np.median(pool_sizes):.0f} ctrl_pool_min={min(pool_sizes)} skips={sk}")
    main_runs = [gg['basket'](by, sd) for sd in range(30)]
    main_med = float(np.median([r['terminal'] for r in main_runs]))
    print(f"{name} main30 med={main_med:.4f} trades_med={np.median([len(r['trades']) for r in main_runs]):.0f}")
    assert abs(main_med - expect_med) < 5e-4, f'{name} replica fail {main_med}'
    rand_runs = [gg['basket'](ctrl, 1000+sd) for sd in range(1000)]
    rand_terms = [r['terminal'] for r in rand_runs]
    r30 = float(np.median(rand_terms[:30]))
    print(f"{name} rand_first30_med={r30:.4f} expect_orig_json={expect_rand30:.4f} diff={r30-expect_rand30:+.6f}")
    assert abs(r30 - expect_rand30) < 5e-4, f'{name} rand30 replica fail {r30}'
    pct_report(name + ' legacy-ctrl', main_med, rand_terms,
               float(np.median([len(r['trades']) for r in main_runs])),
               [len(r['trades']) for r in rand_runs])
    # same-day-set correction: restrict control to buyable signal days only
    ctrl2 = {t: ctrl[t] for t in by}
    rand2 = [gg['basket'](ctrl2, 1000+sd) for sd in range(1000)]
    print(f"FUNNEL {name} samecount: ctrl_days {len(ctrl)}->{len(ctrl2)}")
    pct_report(name + ' samecount', main_med, [r['terminal'] for r in rand2],
               float(np.median([len(r['trades']) for r in main_runs])),
               [len(r['trades']) for r in rand2])

print("REF along5272: 62 cost0.25/0.5/1% med=3.5975/2.7307/1.5725 seg=1.5217/1.7074 "
      "year=1.1985/1.1476/1.0513/1.1425/1.5663/0.8494 weekly_t_NW_L4=+1.6487")
print("REF along5272: 548 cost0.5/1% med=1.9259/1.6865 seg=1.3065/1.4433 weekly_t_NW_L4=+4.4944; "
      "632 cost0.5/1% med=1.5274/1.3511 seg=1.1941/1.2830 weekly_t_NW_L4=+1.8444")
print('CONSISTENCY vs5274: samecount percentiles expected 62=99.70% 548=95.70% 632=93.80% '
      '(asserted via main terminals 2.7307/1.9259/1.5274 and rand30 medians above)')
print('formal_pass=0 (random-control percentile audit only; after Bonferroni correction at '
      '1000-trial magnitude none is significant, cumulative trials order thousands; '
      'high percentile is not a pass claim, frozen definitions unchanged)')
