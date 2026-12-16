#!/usr/bin/env python3
"""5349 T+1开盘成交 vs 收盘成交对照:两种成交假设下终值差,只记录事实.
冻结口径(不改冻结、不调参、新试验0,formal_pass=0):
 62 : T信号,T+1(en)收盘买,8槽,持10日(en+10收盘卖,封跌停/停牌顺延),候选>20爆发日不进槽,
      入场剔收盘封涨停luS,30种子0-29(5200引擎逐字复刻,复现门2.7307).
 548: 季报epsTTM负转正披露后首交易日(en)开盘买,持5日(en+4收盘卖),入场剔开盘封板,单票序贯.
 632: 中标后31-365日增持计划signal_date(en)开盘买,持5日,其余同548.
对照两层(离场日/离场价/成本/种子全不变,差只来自入场价与入场封板过滤):
 A配对同票: 冻结选中的同一批交易,只把入场价换成en另一端(62收盘->开盘;548/632开盘->收盘),
   548/632整手f按新入场价重算;62 r_alt=(1+r_frozen)*Cf[en]/O[en]-1(保留冻结P口径离场).
 B全量换过滤: 入场封板过滤随成交时点换(62剔开盘封O>=1.095*Cf[en-1]代替luS;
   548/632剔收盘封R>=9.5%且收盘贴最高代替开盘封),候选池/选中随之重跑.
注: 差含入场日日内涨跌(开盘买多持有入场日白天一段),不是纯滑点;信号日T收盘价未用作
 成交价(同日收盘不可执行,只作诊断的口径本项不用);en开盘与en收盘均为T+1/披露后首日,
 可执行性仍受封板排队限制,真实成交未核实(本地只有OCHLV,无盘口/封单).
依赖5200_task/run.py与18w-work冻结脚本548/632(截断exec,不改原文件)+本地缓存."""
import datetime as dt
import numpy as np
from collections import defaultdict

COSTS = [0.0025, 0.005, 0.01]
CAP = 10000.0

def mdd_of(curve):
    curve = np.asarray(curve, float)
    return float((curve / np.maximum.accumulate(curve) - 1).min())

def weekly_t(series):
    x = np.asarray(series, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

def fmt3(vals):
    return "/".join(f"{np.median(v):.4f}" for v in vals)

# ================= 62 =================
src = open('/home/hatch/workspace/5200_task/run.py').read()
cut = src.index('o=run(curve=True')
g = {}
exec(src[:cut], g)
days, mret = g['days'], g['mret']
O, Cf, P = g['O'], g['Cf'], g['P']
mask, traded, elig, luS, dnS = g['mask'], g['traded'], g['elig'], g['luS'], g['dnS']
T = Cf.shape[0]
open_sealed = traded & np.isfinite(O) & (O >= 1.095 * np.vstack([Cf[:1], Cf[:-1]]))

def run62(entry='close', filt='close', start="2021-01-04", end="2026-11-30", nsim=30):
    """5200引擎复刻;entry=入场价端,filt=入场封板过滤端,其余逐字."""
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    sealed = luS if filt == 'close' else open_sealed
    cands = [None] * T; burst = 0; sigdays = 0
    for t in range(s, e):
        sigdays += 1
        if int(mask[t - 1].sum()) > 20:
            burst += 1; continue
        idx = np.where(mask[t - 1] & traded[t] & ~sealed[t] & elig[t])[0]
        if len(idx):
            cands[t] = idx
    nc = len(COSTS)
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((8, nc), 1 / 8); hold = [-1] * 8; ent = [0] * 8; exd = [0] * 8
        adj = [1.0] * 8  # entry=open时 Cf[en]/O[en],把P口径收益换到开盘入场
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
                        adj[j] = Cf[t, i] / O[t, i] if entry == 'open' else 1.0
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

o_fro = run62('close', 'close')
assert abs(float(np.median(o_fro['fin'][:, 1])) - 2.7307) < 5e-4, "62 replica fail"
o_pair = run62('open', 'close')   # A配对:同候选同过滤,只换入场价
o_full = run62('open', 'open')    # B全量:开盘买+开盘封过滤
# 配对校验:同一批交易(en/ex/i逐笔相同)
key = lambda o: sorted((k, en, ex, i) for k, en, ex, i, r in o['trades'])
assert key(o_fro) == key(o_pair), "62 paired trades differ"
print(f"[62] burst={o_fro['burst']}/{o_fro['sigdays']} trades_med={np.median(o_fro['ntr']):.0f} "
      f"pooled={len(o_fro['trades'])} paired_same_trades=YES")
for tag, o in [("FROZEN close-entry", o_fro), ("A-PAIRED open-entry same-trades", o_pair),
               ("B-FULL open-entry open-sealed-filter", o_full)]:
    print(f"[62 {tag}] terminal_med@0.25/0.5/1%=" +
          "/".join(f"{np.median(o['fin'][:, ci]):.4f}" for ci in range(3)) +
          f" p10@0.5%={np.percentile(o['fin'][:,1],10):.4f} p90@0.5%={np.percentile(o['fin'][:,1],90):.4f} "
          f"mdd_med@0.5%={np.median(o['mdd'][:,1]):.4f} trades_med={np.median(o['ntr']):.0f}")
for tag, o in [("A-PAIRED", o_pair), ("B-FULL", o_full)]:
    d = o['fin'][:, 1] - o_fro['fin'][:, 1]
    print(f"[62 DIFF {tag}-FROZEN @0.5%] med_diff={np.median(o['fin'][:,1])-np.median(o_fro['fin'][:,1]):+.4f} "
          f"per_seed_diff_med={np.median(d):+.4f} per_seed_diff_p10={np.percentile(d,10):+.4f} "
          f"p90={np.percentile(d,90):+.4f} seeds_alt_gt_frozen={int((d>0).sum())}/30 "
          f"ratio_med={np.median(o['fin'][:,1])/np.median(o_fro['fin'][:,1]):.4f}")
intra = np.array([Cf[en, i] / O[en, i] - 1 for k, en, ex, i, r in o_fro['trades']])
print(f"[62 ENTRY-DAY intraday Cf/O-1 pooled] n={len(intra)} mean={intra.mean():+.6f} "
      f"med={np.median(intra):+.6f} share_up={(intra>0).mean():.4f} "
      f"p10={np.percentile(intra,10):+.4f} p90={np.percentile(intra,90):+.4f}")
# 分段/逐年(重启口径同5200/5344)
for tag, kw in [("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))]:
    a = run62('close', 'close', **kw); b = run62('open', 'close', **kw); c = run62('open', 'open', **kw)
    print(f"[62 SEG {tag} @0.5%] frozen={np.median(a['fin'][:,1]):.4f} "
          f"A_paired={np.median(b['fin'][:,1]):.4f} B_full={np.median(c['fin'][:,1]):.4f}")
for y in range(2021, 2027):
    kw = dict(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    a = run62('close', 'close', **kw); b = run62('open', 'close', **kw)
    print(f"[62 YEAR {y} @0.5%] frozen={np.median(a['fin'][:,1]):.4f} A_paired={np.median(b['fin'][:,1]):.4f}")
# 周t(中位曲线vs等权,5200法)两假设
for tag, o in [("FROZEN", o_fro), ("A-PAIRED", o_pair)]:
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
cache = np.load('/home/hatch/workspace/18w-work/data/cache_full5_v2.npz', allow_pickle=False)
H = cache['H'].astype(float)

def basket_vals(trades_list, cost):
    return np.array([float(np.prod([1 + x['f'] * (x['r'] - cost) for x in trs])) if trs else 1.0
                     for trs in trades_list])

def curves_of(trades_list, gg, entry_price):
    """日盯市曲线@0.5%(5344法);entry_price(x)->入场价."""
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
        ('548', '/home/hatch/workspace/18w-work/548_qturn_lowcold.py', 153, 1.9259),
        ('632', '/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py', 35, 1.5274)]:
    src = open(path).read()
    cut = src.index('out=dict(funnel=funnel')
    gg = {}
    exec(src[:cut], gg)
    by, sk = gg['build'](5)
    ev = [x for v in by.values() for x in v]
    assert len(ev) == expect_n, f'{name} events {len(ev)} != {expect_n}'
    basket, Cf_, O_, C_, R_ = gg['basket'], gg['Cf'], gg['O'], gg['C'], gg['R']
    isST, sig, sig_days, syms = gg['isST'], gg['sig'], gg['sig_days'], gg['syms']
    defer, yrs, ddays, T_, N_ = gg['defer'], gg['yrs'], gg['days'], gg['T'], gg['N']
    runs = [basket(by, sd) for sd in range(30)]
    fro_trades = [r['trades'] for r in runs]
    fro = [basket_vals(fro_trades, c) for c in COSTS]
    assert abs(float(np.median(fro[1])) - expect_med) < 5e-4, f'{name} replica fail'

    # A配对:同选中交易,入场价开盘->收盘,f整手重算,r=(1+r)*O/Cf-1
    def alt_trade(x):
        ep = Cf_[x['en'], x['i']]
        sh = int(CAP // (ep * 100)) * 100
        return dict(x, f=float(sh * ep / CAP),
                    r=float((1 + x['r']) * O_[x['en'], x['i']] / ep - 1))
    pair_trades = [[alt_trade(x) for x in trs] for trs in fro_trades]
    pair = [basket_vals(pair_trades, c) for c in COSTS]

    # B全量:build复刻,入场价=收盘,封板过滤=收盘封(R>=9.5%且收盘贴最高),其余逐字
    by_b = {}; sk_b = dict(no_close=0, st_en=0, sealed_close=0, lot0=0, exit_void=0, lowprice=0)
    for t in sig_days:
        en = t; ex_tgt = en + 4
        if ex_tgt >= T_:
            continue
        sel = np.where(sig[t])[0]
        ex_all, ok = defer(np.full(N_, ex_tgt, dtype=np.int32)); lst = []
        for i in sel:
            ep = Cf_[en, i]
            if not np.isfinite(C_[en, i]) or ep <= 0:
                sk_b['no_close'] += 1; continue
            if isST[en, i]:
                sk_b['st_en'] += 1; continue
            if Cf_[t - 1, i] < 3:
                sk_b['lowprice'] += 1; continue
            if R_[en, i] >= 0.095 and Cf_[en, i] >= H[en, i] * 0.999:
                sk_b['sealed_close'] += 1; continue
            sh = int(CAP // (ep * 100)) * 100
            if sh <= 0:
                sk_b['lot0'] += 1; continue
            if not ok[i]:
                sk_b['exit_void'] += 1; continue
            lst.append(dict(en=int(en), ex=int(ex_all[i]), i=int(i), sym=syms[i],
                            f=float(sh * ep / CAP), r=float(C_[ex_all[i], i] / ep - 1),
                            yr=int(yrs[t]), date=ddays[t]))
        if lst:
            by_b[t] = lst
    ev_b = [x for v in by_b.values() for x in v]
    runs_b = [basket(by_b, sd) for sd in range(30)]
    full_trades = [r['trades'] for r in runs_b]
    full = [basket_vals(full_trades, c) for c in COSTS]
    print(f"[{name}] frozen_events={len(ev)} skips={sk} B_close_events={len(ev_b)} skips_B={sk_b} "
          f"taken_med_frozen={np.median([len(t) for t in fro_trades]):.0f} "
          f"taken_med_B={np.median([len(t) for t in full_trades]):.0f}")
    for tag, vals, trs, epf in [
            ("FROZEN open-entry", fro, fro_trades, lambda x: O_[x['en'], x['i']]),
            ("A-PAIRED close-entry same-trades", pair, pair_trades, lambda x: Cf_[x['en'], x['i']]),
            ("B-FULL close-entry close-sealed-filter", full, full_trades, lambda x: Cf_[x['en'], x['i']])]:
        cur = curves_of(trs, gg, epf)
        print(f"[{name} {tag}] terminal_med@0.25/0.5/1%={fmt3(vals)} "
              f"p10@0.5%={np.percentile(vals[1],10):.4f} p90@0.5%={np.percentile(vals[1],90):.4f} "
              f"mdd_daily_med@0.5%={np.median([mdd_of(c) for c in cur]):.4f}")
    for tag, vals in [("A-PAIRED", pair), ("B-FULL", full)]:
        d = vals[1] - fro[1]
        print(f"[{name} DIFF {tag}-FROZEN @0.5%] med_diff={np.median(vals[1])-np.median(fro[1]):+.4f} "
              f"per_seed_diff_med={np.median(d):+.4f} per_seed_diff_p10={np.percentile(d,10):+.4f} "
              f"p90={np.percentile(d,90):+.4f} seeds_alt_gt_frozen={int((d>0).sum())}/30 "
              f"ratio_med={np.median(vals[1])/np.median(fro[1]):.4f}")
    intra = np.array([Cf_[x['en'], x['i']] / O_[x['en'], x['i']] - 1 for x in ev])
    print(f"[{name} ENTRY-DAY intraday Cf/O-1 events] n={len(intra)} mean={intra.mean():+.6f} "
          f"med={np.median(intra):+.6f} share_up={(intra>0).mean():.4f} "
          f"p10={np.percentile(intra,10):+.4f} p90={np.percentile(intra,90):+.4f}")
    # 事件层净均+周t两假设(配对事件)
    for tag, evs in [("FROZEN", ev), ("A-PAIRED", [alt_trade(x) for x in ev])]:
        wk2 = defaultdict(list)
        for x in evs:
            wk2[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x['r'] - 0.005)
        wseries = np.array([np.mean(wk2[k]) for k in sorted(wk2)])
        rs = np.array([x['r'] - 0.005 for x in evs])
        print(f"[{name} EVENT {tag}] n={len(evs)} net_mean@0.5%={rs.mean():+.6f} "
              f"net_med={np.median(rs):+.6f} event_weeks={len(wseries)} weekly_t={weekly_t(wseries):+.4f}")
    for tag, m in [("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024)]:
        vf = basket_vals([[x for x in trs if m(x['yr'])] for trs in fro_trades], 0.005)
        vp = basket_vals([[x for x in trs if m(x['yr'])] for trs in pair_trades], 0.005)
        vb = basket_vals([[x for x in trs if m(x['yr'])] for trs in full_trades], 0.005)
        print(f"[{name} SEG {tag} @0.5%] frozen={np.median(vf):.4f} A_paired={np.median(vp):.4f} B_full={np.median(vb):.4f}")
    for y in range(2021, 2027):
        vf = basket_vals([[x for x in trs if x['yr'] == y] for trs in fro_trades], 0.005)
        vp = basket_vals([[x for x in trs if x['yr'] == y] for trs in pair_trades], 0.005)
        print(f"[{name} YEAR {y} @0.5%] events={sum(1 for x in ev if x['yr']==y)} "
              f"frozen={np.median(vf):.4f} A_paired={np.median(vp):.4f}")

print("formal_pass=0 (open-vs-close entry audit only; facts recorded, no pass claim, frozen unchanged, paper HOLD 0/30)")
print("DONE 5349")
