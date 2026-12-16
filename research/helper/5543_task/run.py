#!/usr/bin/env python3
"""5543 62池退出规则邻域表: 持仓5/10(冻结)/20日敏感性细化, 只审计不选优不改冻结.
复用5413/5200引擎: 信号T、T+1收盘买、8槽、候选>20爆发日不进槽、离场=入场+H日收盘,
顺延至首个有成交且非封跌停日(窗末强制/盯市, 未平仓按市价不扣成本), 30种子0-29.
三档成本0.25%/0.5%/1%同路径同选股(cap矩阵); 主表@0.5%.
周t两口径: (a)中位净值曲线周log收益减主板等权代理周log收益的t(同5200, 单序列);
(b)逐笔净收益@0.5%按入场ISO周等权(周内均值)再跨周t, 逐种子算后取30种子中位(不池化虚增).
两段: 重启口径(同5200 SEG: 2021-23/2024-26各自空仓重启)中位/p10/p90 + 连续净值子乘积中位(两段连乘=全期).
槽位占用: 日终占用槽数(入场后)均值/满仓日占比/候选日因满仓被挡占比, 逐种子后取中位.
试次: 本项3格=1格冻结复刻(10日)+2格邻域(5/20日, 5413已跑过, 本项细化指标); 不做五线/奇偶分半, formal_pass=0."""
import datetime as dt
import numpy as np

HOLDS = [5, 10, 20]
COSTS = [0.0025, 0.005, 0.01]

# ===== 62 engine head (5200: panel/mask/elig + frozen prints/assert) =====
src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}; exec(src[:src.index('# --- stratification')], g)
o, days, syms = g['o'], g['days'], g['syms']
traded, mask, elig, P, luS, dnS, mret = g['traded'], g['mask'], g['elig'], g['P'], g['luS'], g['dnS'], g['mret']
S_FULL, E_FULL = o['s'], o['e']

def window(start, end):
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    return s, e

def run62(H, start="2021-01-04", end="2026-11-30", collect=False):
    s, e = window(start, end)
    cands = [None] * len(days); burst = 0
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20:
            burst += 1; continue
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS)
    fin = np.zeros((30, nc)); mdd = np.zeros((30, nc)); ntr = np.zeros(30)
    curves = []; occ_mean = np.zeros(30); full_frac = np.zeros(30)
    blocked_frac = np.zeros(30); entries = np.zeros(30); open_end = np.zeros(30)
    hold_actual = np.zeros(30); defer_all = []; trades_by_seed = []
    cand_days = sum(c is not None for c in cands[s:e])
    for k in range(30):
        rng = np.random.default_rng(k); cap = np.full((8, nc), 1/8)
        hold = [-1]*8; ent = [0]*8; exd = [0]*8
        eq = np.zeros((e-s+1, nc)); ntl = 0; nent = 0; occ = []; blocked = 0; cand_seen = 0
        tr = []
        for t in range(s, e+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i] - 1
                    cap[j] *= (1 + r - np.array(COSTS)); hold[j] = -1; ntl += 1
                    defer_all.append(t - exd[j]); tr.append((ent[j], t, r))
            if t < e and cands[t] is not None:
                cand_seen += 1
                free = [j for j in range(8) if hold[j] < 0]
                if not free:
                    blocked += 1
                else:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + H; nent += 1
            occ.append(sum(h >= 0 for h in hold))
            v = cap.copy()
            for j in range(8):
                if hold[j] >= 0: v[j] = cap[j] * P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum(0)
        fin[k] = eq[-1]; mdd[k] = (eq/np.maximum.accumulate(eq, 0) - 1).min(0)
        ntr[k] = ntl; entries[k] = nent; open_end[k] = sum(h >= 0 for h in hold)
        occ = np.array(occ, float); occ_mean[k] = occ.mean(); full_frac[k] = (occ == 8).mean()
        blocked_frac[k] = blocked / cand_seen if cand_seen else np.nan
        hold_actual[k] = np.mean([x[1]-x[0] for x in tr]) if tr else np.nan
        curves.append(eq); trades_by_seed.append(tr)
    return dict(s=s, e=e, burst=burst, cand_days=cand_days, fin=fin, mdd=mdd, ntr=ntr,
                curves=np.array(curves), occ_mean=occ_mean, full_frac=full_frac,
                blocked_frac=blocked_frac, entries=entries, open_end=open_end,
                hold_actual=hold_actual, defer=np.array(defer_all), trades=trades_by_seed)

def tstat(a):
    a = np.asarray(a, float)
    return a.mean()/(a.std(ddof=1)/np.sqrt(len(a))) if len(a) > 1 and a.std(ddof=1) > 0 else np.nan

def weekly_t(res):
    # (a) median-curve weekly log excess vs mainboard EQW proxy (5200口径)
    s, e = res['s'], res['e']
    cur = np.median(res['curves'][:, :, 1], axis=0); dd = days[s:e+1]
    lr = np.diff(np.log(cur)); br = mret[s+1:e+1]; wk = {}
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]  # 同5200: 基准周内日收益直加
    a = np.array([wk[k][0] for k in sorted(wk)]); b = np.array([wk[k][1] for k in sorted(wk)])
    ex = a - b
    # (b) per-seed trade net@0.5% by entry ISO week, weekly-equal-weight t, median over seeds
    ts = []; nws = []
    for tr in res['trades']:
        w = {}
        for en, exd_, r in tr:
            key = dt.date.fromisoformat(days[en]).isocalendar()[:2]
            w.setdefault(key, []).append(r - 0.005)
        wm = np.array([np.mean(v) for v in w.values()])
        ts.append(tstat(wm)); nws.append(len(wm))
    return len(ex), ex.mean(), tstat(ex), tstat(a), float(np.median(ts)), float(np.median(nws))

print(f"[5543 FUNNEL] window {days[S_FULL]}..{days[E_FULL]} (62 only, holds={HOLDS}, costs={COSTS}, seeds=0-29)")
expect = {5: 1.9313, 10: 2.7307, 20: 1.7978}  # 5413
for H in HOLDS:
    res = run62(H)
    f = res['fin'][:, 1]; md = res['mdd'][:, 1]
    nw, exm, tex, tcurve, ttrade, nwt = weekly_t(res)
    # continuous sub-products: split at last trading day <=2023-12-31
    s, e = res['s'], res['e']
    split = max(i for i in range(s, e+1) if days[i] <= "2023-12-31") - s
    seg1_cont = res['curves'][:, split, 1]; seg2_cont = res['curves'][:, -1, 1]/seg1_cont
    print(f"[62 HOLD{H}{' FROZEN' if H==10 else ''}] burst_skip={res['burst']} cand_days={res['cand_days']} "
          f"defer_gt0_frac={(res['defer']>0).mean():.4f} defer_max={res['defer'].max()} open_at_end_med={np.median(res['open_end']):.0f}")
    for ci, c in enumerate(COSTS):
        fc = res['fin'][:, ci]
        print(f"  cost{c*100:.2f}% med={np.median(fc):.4f} p10={np.percentile(fc,10):.4f} p90={np.percentile(fc,90):.4f} "
              f"mdd_med={np.median(res['mdd'][:,ci]):.4f}")
    print(f"  @0.5% seeds_lt1={int((f<1).sum())}/30 mdd_worst={md.min():.4f} mdd_p10={np.percentile(md,10):.4f} mdd_p90={np.percentile(md,90):.4f}")
    print(f"  trades_med={np.median(res['ntr']):.0f} trades_min={res['ntr'].min():.0f} trades_max={res['ntr'].max():.0f} "
          f"entries_med={np.median(res['entries']):.0f} actual_hold_mean_med={np.median(res['hold_actual']):.4f}")
    print(f"  slot_occ_mean_med={np.median(res['occ_mean']):.4f}/8 ({np.median(res['occ_mean'])/8*100:.2f}%) "
          f"full_day_frac_med={np.median(res['full_frac']):.4f} cand_day_blocked_full_frac_med={np.median(res['blocked_frac']):.4f}")
    print(f"  weekly_curve n={nw} excess_mean={exm:.6f} t_excess={tex:.4f} t_curve_log={tcurve:.4f} "
          f"weekly_trade_t_med={ttrade:.4f} weekly_trade_nweeks_med={nwt:.0f}")
    print(f"  seg_continuous 2021-23 med={np.median(seg1_cont):.4f} p10={np.percentile(seg1_cont,10):.4f} p90={np.percentile(seg1_cont,90):.4f} "
          f"2024-26 med={np.median(seg2_cont):.4f} p10={np.percentile(seg2_cont,10):.4f} p90={np.percentile(seg2_cont,90):.4f} split_day={days[s+split]}")
    for tag, kw in [("SEG_RESTART 2021-23", dict(end="2023-12-29")), ("SEG_RESTART 2024-26", dict(start="2024-01-02"))]:
        r2 = run62(H, **kw); f2 = r2['fin'][:, 1]
        print(f"  {tag} burst={r2['burst']} cand_days={r2['cand_days']} trades_med={np.median(r2['ntr']):.0f} "
              f"med={np.median(f2):.4f} p10={np.percentile(f2,10):.4f} p90={np.percentile(f2,90):.4f} mdd_med={np.median(r2['mdd'][:,1]):.4f}")
        if H == 10:
            exp = 1.5217 if "2021" in tag else 1.7074
            assert abs(np.median(f2) - exp) < 5e-4, (tag, np.median(f2))
    yrs = []
    for y in range(2021, 2027):
        ry = run62(H, start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
        yrs.append(f"{y}={np.median(ry['fin'][:,1]):.4f}(tr{np.median(ry['ntr']):.0f})")
    print(f"  yearly_restart@0.5% med: " + " ".join(yrs))
    assert abs(np.median(f) - expect[H]) < 5e-4, (H, np.median(f))
    print(f"  [ASSERT] hold{H} med={expect[H]} (5413) OK")

print("TRIALS: this item 3 cells = 1 frozen replication (10d) + 2 neighbourhood (5/20d, already run in 5413, metrics refined here); audit only, no selection, freeze unchanged; cumulative historical trials unverified")
print("formal_pass=0 (62 holding-period neighbourhood audit only, no five-line/split-half, no pass claim)")
