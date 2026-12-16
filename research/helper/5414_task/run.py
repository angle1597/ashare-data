#!/usr/bin/env python3
"""5414 信号日次日开盘买入 vs 次日均价买入差异审计(62/548/632).
冻结入场价为基线断言(62:T+1收盘=2.7307;548:披露后首日开盘=1.9259;632:signal_date开盘=1.5274),
配对同票只换入场价: 入场日(en)开盘 O vs 入场日均价 VWAP代理, 离场日/离场价/过滤/成本/30种子全不变.
均价=成交额/成交量: 本地 amt(bs_aligned_v2,元) 与 V(cache_full5_v2,手=100股),
 VWAP_raw=amt/(V*100) 为未复权价; OCHL 为复权价, 故 VWAP_adj=VWAP_raw*(C/close_bs) 同尺度化
 (close_bs=未复权收盘; 校验 VWAP_adj 落入[L,H]占比, 见COVERAGE行).
无分钟数据: 均价是全天成交量加权均价, 盘中以该价成交的可成交性未核实(需VWAP算法单/盘中分布,
 本地无分钟/盘口字段); 开盘价封板排队可成交性同样未核实. 差含入场日盘中路径信息(均价用了全天信息),
 不是纯滑点, 也不是事前可锁定价. 只审计不改冻结, formal_pass=0, 新试验0.
依赖5200_task/run.py与18w-work冻结脚本548/632(截断exec,不改原文件)+本地缓存. 5349曾做开盘vs收盘可对照."""
import datetime as dt
import numpy as np
from collections import defaultdict

COSTS = [0.0025, 0.005, 0.01]
CAP = 10000.0
W = '/home/hatch/workspace/18w-work'

# ---- VWAP 字段覆盖与尺度校验(全面板) ----
_cache = np.load(f'{W}/data/cache_full5_v2.npz', allow_pickle=True)
_bs = np.load(f'{W}/bs_aligned_v2.npz', allow_pickle=True)
assert list(_bs['days']) == list(_cache['days']) and list(_bs['syms']) == list(_cache['syms'])
_O, _C, _H, _L, _V = [_cache[k].astype(float) for k in 'OCHLV']
AMT = _bs['amt'].astype(float); CBS = _bs['close_bs'].astype(float)
_traded = np.isfinite(_C) & (np.nan_to_num(_V) > 0)
_amt_ok = np.isfinite(AMT) & (AMT > 0) & np.isfinite(CBS) & (CBS > 0)
VWAP = np.where(_amt_ok & (np.nan_to_num(_V) > 0),
                (AMT / (np.where(_V > 0, _V, np.nan) * 100.0)) * (_C / np.where(CBS > 0, CBS, np.nan)),
                np.nan)
_inside = (VWAP >= _L * 0.999) & (VWAP <= _H * 1.001)
print(f"[COVERAGE] panel={_C.shape} traded_cells={int(_traded.sum())} "
      f"amt_ok_among_traded={int((_traded & _amt_ok).sum())} "
      f"amt_missing_traded={int((_traded & ~_amt_ok).sum())} "
      f"vwap_adj_inside_LH_share={_inside[_traded & _amt_ok].mean():.6f} "
      f"(V unit=lots x100 shares; VWAP_adj=amt/(V*100)*C/close_bs)")

def mdd_of(curve):
    curve = np.asarray(curve, float)
    return float((curve / np.maximum.accumulate(curve) - 1).min())

def weekly_t(series):
    x = np.asarray(series, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

def fmt3(vals):
    return "/".join(f"{np.median(v):.4f}" for v in vals)

def spread_line(tag, s):
    s = np.asarray(s, float); s = s[np.isfinite(s)]
    print(f"[{tag} SPREAD vwap/open-1] n={len(s)} mean={s.mean():+.6f} med={np.median(s):+.6f} "
          f"share_vwap_gt_open={(s>0).mean():.4f} p10={np.percentile(s,10):+.4f} "
          f"p25={np.percentile(s,25):+.4f} p75={np.percentile(s,75):+.4f} p90={np.percentile(s,90):+.4f} "
          f"mean_abs={np.abs(s).mean():.6f}")

def diff_line(tag, alt, base):
    d = alt - base
    print(f"[{tag} DIFF vwap-open @0.5%] med_diff={np.median(alt)-np.median(base):+.4f} "
          f"per_seed_diff_med={np.median(d):+.4f} per_seed_diff_p10={np.percentile(d,10):+.4f} "
          f"p90={np.percentile(d,90):+.4f} seeds_vwap_gt_open={int((d>0).sum())}/30 "
          f"ratio_med={np.median(alt)/np.median(base):.4f}")

# ================= 62 =================
src = open('/home/hatch/workspace/5200_task/run.py').read()
cut = src.index('o=run(curve=True')
g = {}
exec(src[:cut], g)
days, mret = g['days'], g['mret']
O, Cf, P = g['O'], g['Cf'], g['P']
mask, traded, elig, luS, dnS = g['mask'], g['traded'], g['elig'], g['luS'], g['dnS']
T = Cf.shape[0]
assert VWAP.shape == Cf.shape

def run62(entry='close', start="2021-01-04", end="2026-11-30", nsim=30):
    """5200引擎复刻(5349版);entry=close冻结/open/vwap,只换入场价,过滤恒冻结收盘封."""
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None] * T; burst = 0; sigdays = 0
    for t in range(s, e):
        sigdays += 1
        if int(mask[t - 1].sum()) > 20:
            burst += 1; continue
        idx = np.where(mask[t - 1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx):
            cands[t] = idx
    nc = len(COSTS)
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((8, nc), 1 / 8); hold = [-1] * 8; ent = [0] * 8; exd = [0] * 8
        adj = [1.0] * 8  # Cf[en]/entry_price, 把P口径收益换到该入场价
        eq = np.zeros((e - s + 1, nc)); ntl = 0
        for t in range(s, e + 1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = adj[j] * P[t, i] / P[ent[j], i] - 1
                    cap[j] *= (1 + r - np.array(COSTS)); hold[j] = -1; ntl += 1
                    trades.append((k, ent[j], t, i, r))
            if t < e and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + 10
                        ep = {'close': Cf[t, i], 'open': O[t, i], 'vwap': VWAP[t, i]}[entry]
                        assert np.isfinite(ep) and ep > 0, f"62 entry price missing {entry} {t} {i}"
                        adj[j] = Cf[t, i] / ep
            v = cap.copy()
            for j in range(8):
                i = hold[j]
                if i >= 0:
                    v[j] = cap[j] * adj[j] * P[t, i] / P[ent[j], i]
            eq[t - s] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0)
        mdd[k] = (eq / pk - 1).min(0); ntr[k] = ntl; curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, burst=burst, sigdays=sigdays,
                s=s, e=e, trades=trades, curves=np.array(curves))

o_fro = run62('close'); o_open = run62('open'); o_vwap = run62('vwap')
assert abs(float(np.median(o_fro['fin'][:, 1])) - 2.7307) < 5e-4, "62 replica fail"
key = lambda o: sorted((k, en, ex, i) for k, en, ex, i, r in o['trades'])
assert key(o_fro) == key(o_open) == key(o_vwap), "62 paired trades differ"
print(f"[62] burst={o_fro['burst']}/{o_fro['sigdays']} trades_med={np.median(o_fro['ntr']):.0f} "
      f"pooled={len(o_fro['trades'])} paired_same_trades=YES frozen_entry=T+1close")
for tag, o in [("FROZEN close-entry", o_fro), ("OPEN entry", o_open), ("VWAP entry", o_vwap)]:
    print(f"[62 {tag}] terminal_med@0.25/0.5/1%=" +
          "/".join(f"{np.median(o['fin'][:, ci]):.4f}" for ci in range(3)) +
          f" p10@0.5%={np.percentile(o['fin'][:,1],10):.4f} p90@0.5%={np.percentile(o['fin'][:,1],90):.4f} "
          f"mdd_med@0.5%={np.median(o['mdd'][:,1]):.4f} trades_med={np.median(o['ntr']):.0f}")
diff_line("62", o_vwap['fin'][:, 1], o_open['fin'][:, 1])
sp = np.array([VWAP[en, i] / O[en, i] - 1 for k, en, ex, i, r in o_fro['trades']])
spread_line("62 pooled-trades", sp)
uniq = sorted(set((en, i) for k, en, ex, i, r in o_fro['trades']))
spread_line("62 unique-en-i", np.array([VWAP[en, i] / O[en, i] - 1 for en, i in uniq]))
for tag, kw in [("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))]:
    a = run62('close', **kw); b = run62('open', **kw); c = run62('vwap', **kw)
    print(f"[62 SEG {tag} @0.5%] frozen={np.median(a['fin'][:,1]):.4f} "
          f"open={np.median(b['fin'][:,1]):.4f} vwap={np.median(c['fin'][:,1]):.4f}")
for y in range(2021, 2027):
    kw = dict(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    b = run62('open', **kw); c = run62('vwap', **kw)
    print(f"[62 YEAR {y} @0.5%] open={np.median(b['fin'][:,1]):.4f} vwap={np.median(c['fin'][:,1]):.4f}")
for tag, o in [("OPEN", o_open), ("VWAP", o_vwap)]:
    cur = np.median(o['curves'][:, :, 1], axis=0)
    dd = days[o['s']:o['e'] + 1]
    lr = np.diff(np.log(cur)); br = mret[o['s'] + 1:o['e'] + 1]
    wk = {}
    for i, x in enumerate(dd[1:]):
        kkey = dt.date.fromisoformat(x).isocalendar()[:2]
        wk.setdefault(kkey, [0.0, 0.0]); wk[kkey][0] += lr[i]; wk[kkey][1] += br[i]
    ex = np.array([wk[k][0] - wk[k][1] for k in sorted(wk)])
    print(f"[62 WEEKLY {tag}] weeks={len(ex)} excess_t_vs_EQW={weekly_t(ex):+.4f}")
idx = [i for i, d in enumerate(days) if "2021-01-04" <= d <= "2026-11-30"]
print(f"[EQW] mainboard_eqw_nocost_full={float(np.prod(1+mret[idx])):.4f}")

# ================= 548 / 632 =================
def basket_vals(trades_list, cost):
    return np.array([float(np.prod([1 + x['f'] * (x['r'] - cost) for x in trs])) if trs else 1.0
                     for trs in trades_list])

def curves_of(trades_list, gg, entry_price):
    Cf_, s_, e_ = gg['Cf'], gg['s'], gg['e']
    curves = []
    for trs in trades_list:
        eq = np.ones(e_ - s_ + 1); cap = 1.0; pos = s_
        for x in trs:
            en_, ex_, i = x['en'], x['ex'], x['i']
            ep = entry_price(x)
            eq[pos - s_:en_ - s_] = cap
            for t in range(en_, ex_):
                eq[t - s_] = cap * (1 + x['f'] * (Cf_[t, i] / ep - 1))
            cap *= 1 + x['f'] * (x['r'] - 0.005)
            eq[ex_ - s_] = cap; pos = ex_ + 1
        eq[pos - s_:] = cap
        curves.append(eq)
    return np.array(curves)

for name, path, expect_n, expect_med in [
        ('548', f'{W}/548_qturn_lowcold.py', 153, 1.9259),
        ('632', f'{W}/632_bidincseq_lowcold.py', 35, 1.5274)]:
    src = open(path).read()
    cut = src.index('out=dict(funnel=funnel')
    gg = {}
    exec(src[:cut], gg)
    by, sk = gg['build'](5)
    ev = [x for v in by.values() for x in v]
    assert len(ev) == expect_n, f'{name} events {len(ev)} != {expect_n}'
    basket, Cf_, O_ = gg['basket'], gg['Cf'], gg['O']
    runs = [basket(by, sd) for sd in range(30)]
    fro_trades = [r['trades'] for r in runs]   # frozen = open entry
    fro = [basket_vals(fro_trades, c) for c in COSTS]
    assert abs(float(np.median(fro[1])) - expect_med) < 5e-4, f'{name} replica fail'

    def vwap_trade(x):
        ep = VWAP[x['en'], x['i']]
        assert np.isfinite(ep) and ep > 0, f"{name} vwap missing {x['en']} {x['i']}"
        sh = int(CAP // (ep * 100)) * 100
        return dict(x, f=float(sh * ep / CAP),
                    r=float((1 + x['r']) * O_[x['en'], x['i']] / ep - 1))
    vwap_trades = [[vwap_trade(x) for x in trs] for trs in fro_trades]
    vwap = [basket_vals(vwap_trades, c) for c in COSTS]
    print(f"[{name}] frozen_events={len(ev)} skips={sk} taken_med={np.median([len(t) for t in fro_trades]):.0f} "
          f"frozen_entry=open paired_same_trades=YES")
    for tag, vals, trs, epf in [
            ("FROZEN/OPEN entry", fro, fro_trades, lambda x: O_[x['en'], x['i']]),
            ("VWAP entry", vwap, vwap_trades, lambda x: VWAP[x['en'], x['i']])]:
        cur = curves_of(trs, gg, epf)
        print(f"[{name} {tag}] terminal_med@0.25/0.5/1%={fmt3(vals)} "
              f"p10@0.5%={np.percentile(vals[1],10):.4f} p90@0.5%={np.percentile(vals[1],90):.4f} "
              f"mdd_daily_med@0.5%={np.median([mdd_of(c) for c in cur]):.4f}")
    diff_line(name, vwap[1], fro[1])
    spread_line(f"{name} events", np.array([VWAP[x['en'], x['i']] / O_[x['en'], x['i']] - 1 for x in ev]))
    spread_line(f"{name} selected-pooled",
                np.array([VWAP[x['en'], x['i']] / O_[x['en'], x['i']] - 1
                          for trs in fro_trades for x in trs]))
    for tag, evs in [("OPEN", ev), ("VWAP", [vwap_trade(x) for x in ev])]:
        wk2 = defaultdict(list)
        for x in evs:
            wk2[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x['r'] - 0.005)
        wseries = np.array([np.mean(wk2[k]) for k in sorted(wk2)])
        rs = np.array([x['r'] - 0.005 for x in evs])
        print(f"[{name} EVENT {tag}] n={len(evs)} net_mean@0.5%={rs.mean():+.6f} "
              f"net_med={np.median(rs):+.6f} event_weeks={len(wseries)} weekly_t={weekly_t(wseries):+.4f}")
    for tag, m in [("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024)]:
        vf = basket_vals([[x for x in trs if m(x['yr'])] for trs in fro_trades], 0.005)
        vv = basket_vals([[x for x in trs if m(x['yr'])] for trs in vwap_trades], 0.005)
        print(f"[{name} SEG {tag} @0.5%] open={np.median(vf):.4f} vwap={np.median(vv):.4f}")
    for y in range(2021, 2027):
        vf = basket_vals([[x for x in trs if x['yr'] == y] for trs in fro_trades], 0.005)
        vv = basket_vals([[x for x in trs if x['yr'] == y] for trs in vwap_trades], 0.005)
        print(f"[{name} YEAR {y} @0.5%] events={sum(1 for x in ev if x['yr']==y)} "
              f"open={np.median(vf):.4f} vwap={np.median(vv):.4f}")

print("formal_pass=0 (open-vs-vwap entry audit only; vwap tradability unverified without minute data; frozen unchanged, paper HOLD 0/30)")
print("DONE 5414")
