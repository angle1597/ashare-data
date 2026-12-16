#!/usr/bin/env python3
"""5547 随机抽样对照组:同数量随机主板票1000次,各池终值在分布中的分位.
与5416/5352同口径(同笔数版主报):同宇宙同入场日同槽位/单票同持有同成本0.5%,
随机池仅去掉信号条件;唯一差别=独立随机种子段 554700-555699(5416为20000-20999,5352为1000-1999),
主线种子0-29不变并断言终值2.7307/1.9259/1.5274.
62:同入场日(非爆发日且候选非空)、8槽、持10日、T+1收盘买,每日入场封顶当日
主候选数,池=elig[t-1]&traded[t]&~luS[t]&elig[t].
548/632:沿冻结脚本 control(5)+basket(),对照日收窄至可买信号日,持5日非重叠单票.
分位=随机终值<主线终值占比;累计试次按5547,Bonferroni校正;只审计,formal_pass=0.
注62同笔数=每日入场封顶当日主候选数(同入场机会),非总成交笔数恒等:主池小常填不满8槽,随机池大填满,故随机总笔数中位>主线,此为5416既有口径原样复用,不改."""
import numpy as np

OLD = {'62': 100.00, '548': 96.60, '632': 94.60}  # 5416 samecount percentiles
OLD_EXCEED_5352_5416 = {'62': 3+0, '548': 43+34, '632': 62+54}  # exceed counts, 2000 draws

def pct_report(key, name, main_med, rand, main_trades_med, rand_trades):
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
    # MC error of a percentile from 1000 draws; diff vs 5416 in units of combined SE
    se_new = np.sqrt(below*(1-below)/len(rand))*100
    p_old = OLD[key]/100; se_old = np.sqrt(p_old*(1-p_old)/1000)*100
    d = below*100 - OLD[key]
    print(f"[{name}] vs5416 old_pct={OLD[key]:.2f}% diff_pp={d:+.2f} mc_se_new_pp={se_new:.2f} "
          f"mc_se_old_pp={se_old:.2f} diff_over_combined_se={(d/np.hypot(se_new,se_old) if np.hypot(se_new,se_old)>0 else float('nan')):+.2f}")
    pooled_exceed = OLD_EXCEED_5352_5416[key] + ge
    print(f"[{name}] pooled_5352+5416+5547 exceed={pooled_exceed}/3000 "
          f"pooled_percentile_below={(1-pooled_exceed/3000)*100:.2f}%")
    print(f"[{name}] bonferroni adj_p_trials5547={min(1.0, p_emp*5547):.4f} "
          f"alpha_trials5547={0.05/5547:.6f} significant_after_correction={p_emp <= 0.05/5547}")
    return below

# ---------------- 62 ----------------
src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}
exec(src[:src.index('COSTS=[')], g)
days, mask, elig, traded, luS, dnS, P = g['days'], g['mask'], g['elig'], g['traded'], g['luS'], g['dnS'], g['P']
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
                else:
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
cap_map = {t: len(main_cands[t]) for t in main_cands}
rand62 = [sim62(rand_pool, 554700+k, cap_map=cap_map) for k in range(1000)]
print(f"62 rand1000-seeds554700-555699 mdd_med={np.median([x[1] for x in rand62]):.4f}")
pct_report('62', '62 burst-day samecount', med62, [x[0] for x in rand62],
           float(np.median([x[2] for x in main62])), [x[2] for x in rand62])

# ---------------- 548 / 632 ----------------
for key, name, path, expect_n, expect_med in [
        ('548', '548 qturn-lowcold', '/home/hatch/workspace/18w-work/548_qturn_lowcold.py', 153, 1.9259),
        ('632', '632 bidincseq-lowcold', '/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py', 35, 1.5274)]:
    src = open(path).read()
    gg = {}
    exec(src[:src.index('out=dict(funnel=funnel')], gg)
    by, sk = gg['build'](5)
    ev = [x for v in by.values() for x in v]
    assert len(ev) == expect_n, f'{name} events {len(ev)} != {expect_n}'
    ctrl = gg['control'](5)
    ctrl2 = {t: ctrl[t] for t in by}
    pool_sizes = [len(v) for v in ctrl2.values()]
    print(f"FUNNEL {name}: buyable_events={len(ev)} signal_days={len(by)} ctrl_days_samecount={len(ctrl2)} "
          f"ctrl_pool_med={np.median(pool_sizes):.0f} ctrl_pool_min={min(pool_sizes)} skips={sk}")
    main_runs = [gg['basket'](by, sd) for sd in range(30)]
    main_med = float(np.median([r['terminal'] for r in main_runs]))
    print(f"{name} main30 med={main_med:.4f} trades_med={np.median([len(r['trades']) for r in main_runs]):.0f}")
    assert abs(main_med - expect_med) < 5e-4, f'{name} replica fail {main_med}'
    rand_runs = [gg['basket'](ctrl2, 554700+sd) for sd in range(1000)]
    pct_report(key, name + ' samecount', main_med, [r['terminal'] for r in rand_runs],
               float(np.median([len(r['trades']) for r in main_runs])),
               [len(r['trades']) for r in rand_runs])

print("REF along5272(not rerun): 62 cost0.25/0.5/1% med=3.5975/2.7307/1.5725 seg=1.5217/1.7074 "
      "year=1.1985/1.1476/1.0513/1.1425/1.5663/0.8494 weekly_t_NW_L4=+1.6487")
print("REF along5272(not rerun): 548 cost0.5/1% med=1.9259/1.6865 seg=1.3065/1.4433 weekly_t_NW_L4=+4.4944; "
      "632 cost0.5/1% med=1.5274/1.3511 seg=1.1941/1.2830 weekly_t_NW_L4=+1.8444")
print('formal_pass=0 (independent-seed random-control percentile audit only; cumulative trials by 5547, '
      'Bonferroni adj p=1.0000 all lines if printed above; high percentile is not a pass claim)')
