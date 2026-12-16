#!/usr/bin/env python3
"""5413 持有期敏感性: 62/548/632 持有3/5/10/20交易日终值对比@0.5%成本, 只审计不选优不改冻结.
冻结基线断言: 62持10日2.7307 / 548持5日1.9259 / 632持5日1.5274 (@0.5%, 30种子中位).
入场不变: 62信号T、T+1收盘买、8槽、候选>20爆发日不进槽(5200引擎, exd=ent+H, H=10为冻结);
  548/632信号日开盘买、单槽串行篮子(18w-work build(H)/basket, ex_tgt=en+H-1, H=5为冻结).
离场顺延同冻结: 62目标日及之后首个有成交且非封跌停日收盘卖(窗末e强制平/盯市, 未平仓按市价不扣成本);
  548/632 defer至首个可卖日(有收盘且R>-9.5%, 上限+60日), exit_void事件剔除(漏斗打印).
槽位占用随持有期变: 62空槽才进新候选; 548/632下一入场须en>上一ex, 持越久挡掉越多后续信号.
回撤: 逐日盯市净值最大回撤的30种子中位(548/632曲线延至最后离场日, 可超2026-11-30).
试次: 3线x4持有=12格, 其中3格冻结复刻、9格新变体; 只审计不选优, 不做五线/奇偶分半, formal_pass=0."""
import numpy as np

HOLDS = [3, 5, 10, 20]
COST = 0.005

def summ(tag, fin, mdd, ntr):
    print(f"[{tag}] terminal@0.5% med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
          f"p90={np.percentile(fin,90):.4f} seeds_lt1={int((fin<1).sum())}/30 "
          f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} trades_med={np.median(ntr):.0f}")

# ===== 62 engine (5200 head: panel/mask/elig + frozen run prints) =====
src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}; exec(src[:src.index('# --- stratification')], g)
o, days, syms = g['o'], g['days'], g['syms']
traded, mask, elig, P, luS, dnS = g['traded'], g['mask'], g['elig'], g['P'], g['luS'], g['dnS']
s, e = o['s'], o['e']
cands = [None] * len(days); burst = 0
for t in range(s, e):
    if int(mask[t-1].sum()) > 20:
        burst += 1; continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cands[t] = idx
print(f"[62 FUNNEL] window {days[s]}..{days[e]} burst_days_skip={burst} cand_days={sum(c is not None for c in cands)}")

def run62(H):
    fin = np.zeros(30); mdd = np.zeros(30); ntr = np.zeros(30)
    defer = []; open_end = []
    for k in range(30):
        rng = np.random.default_rng(k); cap = np.full(8, 1/8)
        hold = [-1]*8; ent = [0]*8; exd = [0]*8; eq = np.zeros(e-s+1); ntl = 0
        for t in range(s, e+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i] - 1; cap[j] *= (1 + r - COST); hold[j] = -1; ntl += 1
                    defer.append(t - exd[j])
            if t < e and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t + H
            v = cap.copy()
            for j in range(8):
                if hold[j] >= 0: v[j] = cap[j] * P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum()
        open_end.append(sum(h >= 0 for h in hold))
        fin[k] = eq[-1]; mdd[k] = (eq/np.maximum.accumulate(eq) - 1).min(); ntr[k] = ntl
    defer = np.array(defer)
    print(f"[62 HOLD{H}{' FROZEN' if H==10 else ''}] defer_gt0_frac={(defer>0).mean():.4f} "
          f"defer_med={np.median(defer):.0f} defer_max={defer.max()} open_at_end_med={np.median(open_end):.0f}")
    summ(f"62 HOLD{H}", fin, mdd, ntr)
    return fin

for H in HOLDS:
    fin = run62(H)
    if H == 10:
        assert abs(np.median(fin) - 2.7307) < 5e-4, np.median(fin)
        print("[62 BASELINE ASSERT] hold10 med=2.7307 OK")

# ===== 548 / 632 =====
for name, path, expect_n, expect_med in [
        ('548', '/home/hatch/workspace/18w-work/548_qturn_lowcold.py', 153, 1.9259),
        ('632', '/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py', 35, 1.5274)]:
    src2 = open(path).read(); gg = {}
    exec(src2[:src2.index('out=dict(funnel=funnel')], gg)
    assert gg['days'] == days
    basket, Cf, O = gg['basket'], gg['Cf'], gg['O']
    s_idx, e_idx = gg['s'], gg['e']
    for H in HOLDS:
        by, sk = gg['build'](H)
        ev = [x for v in by.values() for x in v]
        runs = [basket(by, sd) for sd in range(30)]
        fin = np.array([r['terminal'] for r in runs])
        ntr = np.array([len(r['trades']) for r in runs], float)
        last_ex = max([x['ex'] for r in runs for x in r['trades']] + [e_idx])
        mdds = []
        for r in runs:
            eq = np.ones(last_ex - s_idx + 1); cap = 1.0; pos = s_idx
            for x in r['trades']:
                en, ex, i = x['en'], x['ex'], x['i']
                eq[pos-s_idx:en-s_idx] = cap
                for t in range(en, ex):
                    eq[t-s_idx] = cap * (1 + x['f'] * (Cf[t, i]/O[en, i] - 1))
                cap *= 1 + x['f'] * (x['r'] - COST); eq[ex-s_idx] = cap; pos = ex + 1
            eq[pos-s_idx:] = cap
            mdds.append(float((eq/np.maximum.accumulate(eq) - 1).min()))
        defer = np.array([x['ex'] - (x['en'] + H - 1) for x in ev])
        print(f"[{name} HOLD{H}{' FROZEN' if H==5 else ''}] buyable={len(ev)} days={len(by)} skips={sk} "
              f"defer_gt0={int((defer>0).sum())}/{len(ev)} defer_max={defer.max() if len(defer) else 0} "
              f"last_exit={days[last_ex]}")
        summ(f"{name} HOLD{H}", fin, np.array(mdds), ntr)
        if H == 5:
            assert len(ev) == expect_n and abs(np.median(fin) - expect_med) < 5e-4, (len(ev), np.median(fin))
            print(f"[{name} BASELINE ASSERT] hold5 n={expect_n} med={expect_med} OK")

print("TRIALS: this item 12 cells = 3 frozen replications + 9 new holding variants (3 lines x {3,5,10,20}); "
      "audit only, no selection; cumulative historical trials unverified")
print("formal_pass=0 (holding-period sensitivity audit only, freeze unchanged, no five-line/split-half, no pass claim)")
