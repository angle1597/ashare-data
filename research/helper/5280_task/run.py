#!/usr/bin/env python3
"""5280 市值分层审计:三主线62/548/632事件/成交按入场时市值三分位分层(小/中/大).
市值字段:本地无股本/市值字段(cache_full5_v2仅OCHLV,meta.csv仅代码/名称/IPO).
流通市值反推=bs_aligned_v2.amt(元)/(turn_aligned_v2.turn(%)/100),即成交额/换手率;
等价于收盘价x流通股本(turn=成交量/流通股本,Baostock日频,逐日PIT,非当前快照股本).
校验:反推流通股本=市值/收盘价逐股近恒定(见输出例),量级合理;turn仅4位小数%,
小换手时相对误差放大,标未核实(无独立股本源交叉核对).
时点:入场前一交易日(en-1)收盘市值(62信号日/548,632开盘买入前已知,无前视);
en-1缺失则向前最多5日取最近有限值并计数,再缺失记未分类剔出分层(漏斗打印).
分层主口径=市值日当日主板截面(主板&市值有限)百分位三分位(<=1/3小,<=2/3中,其余大);
对照口径=各主线自身事件/成交池内市值三分位(等样本量,仅池内相对大小).
每层:笔数(62为30种子池化成交+唯一(ent,股)数;548/632为可买事件数+篮子选中池化数)、
净均值@0.25/0.5/1%(毛收益-成本,加性)、净中位/胜率@0.5%、事件t(逐笔,62池化含种子重复
仅描述)与周t(入场ISO周内等权净均值序列t,仅有该层成交/事件的周)、终值贡献
=Σ入场前资金x净增量因子(62:槽资金x(r-0.5%);548/632:篮子资金xf*(r-0.5%)),
30种子均值及占(终值-1)均值份额,恒等式 1+Σ贡献+期末未平仓盯市残差=终值.
只审计不立过滤,不改冻结定义,不报过线,formal_pass=0.样本薄(632共35事件)层t不可靠."""
import datetime as dt
import numpy as np
from collections import defaultdict

W = '/home/hatch/workspace/18w-work'
d = np.load(f'{W}/data/cache_full5_v2.npz', allow_pickle=True)
bs = np.load(f'{W}/bs_aligned_v2.npz', allow_pickle=True)
tn = np.load(f'{W}/turn_aligned_v2.npz', allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert list(bs['days']) == days and list(tn['days']) == days
assert list(bs['syms']) == syms and list(tn['syms']) == syms
C = d['C'].astype(float); amt = bs['amt'].astype(float); turn = tn['turn'].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
with np.errstate(divide='ignore', invalid='ignore'):
    CAP = np.where(np.isfinite(amt) & (amt > 0) & np.isfinite(turn) & (turn > 0), amt / (turn / 100.0), np.nan)
s_w = days.index('2021-01-04'); e_w = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window {days[s_w]}..{days[e_w]}")
print(f"FUNNEL cap_panel: mainboard_syms={int(main.sum())}/{N} cap_finite_frac_window={np.isfinite(CAP[s_w:e_w+1]).mean():.4f} "
      f"cap_finite_frac_window_main={np.isfinite(CAP[s_w:e_w+1][:, main]).mean():.4f}")
# sanity: implied float shares stability + example caps
t_ex = days.index('2025-06-30')
for code in ['sh601398', 'sh600519', 'sh600000', 'sz000001']:
    i = syms.index(code); sh = CAP[:, i] / C[:, i]; sh = sh[np.isfinite(sh)]
    print(f"CAP_SANITY {code} 2025-06-30 floatcap_yi={CAP[t_ex, i]/1e8:.1f} implied_float_shares_yi_p10/p50/p90="
          f"{np.percentile(sh,10)/1e8:.2f}/{np.percentile(sh,50)/1e8:.2f}/{np.percentile(sh,90)/1e8:.2f} n={len(sh)}")

# cross-sectional percentile rank of cap within mainboard each day
RANK = np.full((T, N), np.nan)
for t in range(T):
    idx = np.where(main & np.isfinite(CAP[t]))[0]
    if len(idx) < 300:
        continue
    o = np.argsort(np.argsort(CAP[t, idx]))
    RANK[t, idx] = (o + 0.5) / len(idx)
print(f"FUNNEL rank_days_ok={int(np.isfinite(RANK[:, main]).any(1).sum())}/{T}")

def cap_at(en, i):
    """(cap_yuan, rank_pct, lag) at en-1, fallback back <=5d; (nan,nan,None) if none."""
    for lag in range(1, 6):
        t = en - lag
        if t >= 0 and np.isfinite(CAP[t, i]):
            return float(CAP[t, i]), float(RANK[t, i]), lag
    return np.nan, np.nan, None

def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 2 or x.std(ddof=1) == 0:
        return float('nan')
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

def stratify(name, recs, contrib_recs, terminals):
    """recs: event/trade dicts(en,i,r[,seed]); contrib_recs: dicts(en,i,delta) selected/closed
    pooled over 30 seeds; terminals: 30 seed terminals @0.5%."""
    lagc = defaultdict(int); kept = []
    for x in recs:
        cap, rk, lag = cap_at(x['en'], x['i'])
        lagc[lag] += 1
        if lag is None:
            continue
        kept.append(dict(x, cap=cap, rank=rk, lag=lag))
    ckept = []
    for x in contrib_recs:
        cap, rk, lag = cap_at(x['en'], x['i'])
        if lag is None:
            continue
        ckept.append(dict(x, cap=cap, rank=rk))
    print(f"FUNNEL {name}: records={len(recs)} cap_lag_counts={dict(sorted((str(k), v) for k, v in lagc.items()))} "
          f"classified={len(kept)} unclassified={len(recs)-len(kept)} contrib_records={len(contrib_recs)} contrib_classified={len(ckept)}")
    tot_gain_mean = float(np.mean(terminals) - 1.0)
    print(f"[{name}] terminal@0.5% med={np.median(terminals):.4f} p10={np.percentile(terminals,10):.4f} "
          f"p90={np.percentile(terminals,90):.4f} mean_gain={tot_gain_mean:+.4f}")
    for mode in ('xsec', 'pool'):
        if mode == 'xsec':
            grp = np.array([0 if x['rank'] <= 1/3 else 1 if x['rank'] <= 2/3 else 2 for x in kept])
            cgrp = np.array([0 if x['rank'] <= 1/3 else 1 if x['rank'] <= 2/3 else 2 for x in ckept])
            print(f" STRAT {name} mode=xsec_tercile(entry-1d mainboard cap rank)")
        else:
            caps = np.array([x['cap'] for x in kept])
            q1, q2 = np.percentile(caps, [100/3, 200/3])
            grp = np.where(caps <= q1, 0, np.where(caps <= q2, 1, 2))
            ccaps = np.array([x['cap'] for x in ckept])
            cgrp = np.where(ccaps <= q1, 0, np.where(ccaps <= q2, 1, 2))
            print(f" STRAT {name} mode=pool_tercile cuts_yi q1={q1/1e8:.2f} q2={q2/1e8:.2f}")
        gross = np.array([x['r'] for x in kept]); caps = np.array([x['cap'] for x in kept])
        for g, lab in enumerate(['small', 'mid', 'large']):
            sel = grp == g; gg = gross[sel]
            if sel.sum() == 0:
                print(f"  {lab} n=0"); continue
            wk = defaultdict(list)
            for x in [kept[j] for j in np.where(sel)[0]]:
                wk[dt.date.fromisoformat(days[x['en']]).isocalendar()[:2]].append(x['r'] - 0.005)
            wser = np.array([np.mean(wk[k]) for k in sorted(wk)])
            csel = cgrp == g
            contrib_mean = float(np.sum([ckept[j]['delta'] for j in np.where(csel)[0]]) / 30.0) if csel.any() else 0.0
            uniq = len({(kept[j]['en'], kept[j]['i']) for j in np.where(sel)[0]})
            print(f"  {lab} n={int(sel.sum())} uniq_en_i={uniq} share={sel.mean():.4f} cap_med_yi={np.median(caps[sel])/1e8:.2f} "
                  f"cap_p10_yi={np.percentile(caps[sel],10)/1e8:.2f} cap_p90_yi={np.percentile(caps[sel],90)/1e8:.2f} "
                  f"net_mean@0.25/0.5/1%={gg.mean()-0.0025:+.6f}/{gg.mean()-0.005:+.6f}/{gg.mean()-0.01:+.6f} "
                  f"net_med@0.5%={np.median(gg)-0.005:+.6f} win@0.5%={(gg>0.005).mean():.4f} "
                  f"event_t@0.5%={tstat(gg-0.005):+.4f} weekly_t@0.5%={tstat(wser):+.4f} n_weeks={len(wser)} "
                  f"contrib_selected_n_pooled30={int(csel.sum())} contrib_mean_per_seed={contrib_mean:+.4f} "
                  f"contrib_share_of_mean_gain={contrib_mean/tot_gain_mean:+.4f}" if tot_gain_mean != 0 else
                  f"  {lab} n={int(sel.sum())} contrib_share=NA")
        # large-small diff
        lo, hi = gross[grp == 0] - 0.005, gross[grp == 2] - 0.005
        if len(lo) and len(hi):
            print(f"  large-small net_mean_diff@0.5%={hi.mean()-lo.mean():+.6f} (n_small={len(lo)} n_large={len(hi)})")
    return kept

# ================= 62 =================
src = open('/home/hatch/workspace/5200_task/run.py').read()
cut = src.index('# --- stratification')
g62 = {}
exec(src[:cut], g62)
o = g62['o']
assert abs(float(np.median(o['fin'][:, 1])) - 2.7307) < 5e-4
print(f"[62 FULL] trades_med={np.median(o['ntr']):.0f} weeks={len(g62['ex'])} weekly_excess_t={tstat(g62['ex']):+.4f} "
      f"mdd_med@0.5%={np.median(o['mdd'][:,1]):.4f}")
for ci, c in enumerate(g62['COSTS']):
    f = o['fin'][:, ci]
    print(f"  cost{c*100:.2f}% med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f}")

# replicate 62 run @0.5% tracking slot-capital delta per closed trade (same rng order as 5200 run)
mask, traded, luS, dnS, elig, P = g62['mask'], g62['traded'], g62['luS'], g62['dnS'], g62['elig'], g62['P']
s, e = o['s'], o['e']
cands = [None] * T
for t in range(s, e):
    if int(mask[t-1].sum()) > 20:
        continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx):
        cands[t] = idx
trades62 = []; fin62 = []; resid62 = []
for k in range(30):
    rng = np.random.default_rng(k); cap = np.full(8, 1/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8
    for t in range(s, e+1):
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                r = P[t, i] / P[ent[j], i] - 1
                trades62.append(dict(seed=k, en=int(ent[j]), ex=int(t), i=int(i), r=float(r),
                                     delta=float(cap[j] * (r - 0.005))))
                cap[j] *= (1 + r - 0.005); hold[j] = -1
        if t < e and cands[t] is not None:
            free = [j for j in range(8) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10
    v = cap.copy()
    for j in range(8):
        if hold[j] >= 0:
            v[j] = cap[j] * P[e, hold[j]] / P[ent[j], hold[j]]
    fin62.append(float(v.sum()))
    resid62.append(float(v.sum() - 1.0 - sum(x['delta'] for x in trades62 if x['seed'] == k)))
assert np.allclose(fin62, o['fin'][:, 1], atol=1e-9), '62 contrib replica terminal mismatch'
print(f"[62 CONTRIB REPLICA] terminals match 5200 engine @0.5% all30; closed_trades_pooled={len(trades62)} "
      f"open_mark_residual_mean={np.mean(resid62):+.4f} med={np.median(resid62):+.4f}")
kept62 = stratify('62 burst-day', trades62, trades62, np.array(fin62))
# per-seed paired large-small (xsec) net mean diff t, anti pooled-duplication
diffs = []
for k in range(30):
    hi = [x['r'] for x in kept62 if x['seed'] == k and x['rank'] > 2/3]
    lo = [x['r'] for x in kept62 if x['seed'] == k and x['rank'] <= 1/3]
    if hi and lo:
        diffs.append(np.mean(hi) - np.mean(lo))
diffs = np.array(diffs)
print(f"[62 xsec large-small per-seed paired] mean={diffs.mean():+.6f} sd={diffs.std(ddof=1):.6f} t={tstat(diffs):+.4f} nseeds={len(diffs)}")

# ================= 548 / 632 =================
for name, path, expect_n, expect_med, expect_seg in [
        ('548 qturn-lowcold', f'{W}/548_qturn_lowcold.py', 153, 1.9259, (1.3065, 1.4433)),
        ('632 bidincseq-lowcold', f'{W}/632_bidincseq_lowcold.py', 35, 1.5274, (1.1941, 1.2830))]:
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
    terms = np.array([r['terminal'] for r in runs])
    assert abs(float(np.median(terms)) - expect_med) < 5e-4
    # selected trades with delta reconstruction
    sel_recs = []
    for sd, r in enumerate(runs):
        cap = 1.0
        for x in r['trades']:
            delta = cap * x['f'] * (x['r'] - 0.005)
            sel_recs.append(dict(seed=sd, en=x['en'], i=x['i'], r=x['r'], delta=float(delta)))
            cap += delta
        assert abs(cap - r['terminal']) < 1e-9
    wk = defaultdict(list)
    for x in ev:
        wk[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x['r'] - 0.005)
    wser = np.array([np.mean(wk[k]) for k in sorted(wk)])
    print(f"[{name} FULL] events={len(ev)} event_weeks={len(wser)} weekly_t={tstat(wser):+.4f} "
          f"taken_med={np.median([len(r['trades']) for r in runs]):.0f} skips={sk}")
    for c in (0.0025, 0.005, 0.01):
        vals = []
        for r in runs:
            v = 1.0
            for x in r['trades']:
                v *= 1 + x['f'] * (x['r'] - c)
            vals.append(v)
        print(f"  cost{c*100:.2f}% med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} p90={np.percentile(vals,90):.4f}")
    # daily-mark MDD (5273 method)
    curves = []
    for r in runs:
        eq = np.ones(e_idx - s_idx + 1); cap = 1.0; pos = s_idx
        for x in r['trades']:
            en, ex, i = x['en'], x['ex'], x['i']
            eq[pos-s_idx:en-s_idx] = cap
            for t in range(en, ex):
                eq[t-s_idx] = cap * (1 + x['f'] * (Cf[t, i] / O[en, i] - 1))
            cap *= 1 + x['f'] * (x['r'] - 0.005); eq[ex-s_idx] = cap; pos = ex + 1
        eq[pos-s_idx:] = cap; curves.append(eq)
    mdds = np.array([float((c / np.maximum.accumulate(c) - 1).min()) for c in curves])
    print(f"  full_mdd_daily_mark@0.5% med={np.median(mdds):.4f} worst_seed={mdds.min():.4f}")
    ctrl_by = gg['control'](5)
    cruns = [basket(ctrl_by, 1000 + sd) for sd in range(30)]
    cmed = float(np.median([r['terminal'] for r in cruns]))
    print(f"  control_random_med@0.5%={cmed:.4f} increment={np.median(terms)-cmed:+.4f} diff_t=UNVERIFIED(not computed)")
    for tag, m in [("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024)]:
        vals = []
        for r in runs:
            v = 1.0
            for x in r['trades']:
                if m(x['yr']):
                    v *= 1 + x['f'] * (x['r'] - 0.005)
            vals.append(v)
        print(f"[{name} SEG {tag}] med@0.5%={np.median(vals):.4f} (expect {expect_seg[0] if tag=='2021-23' else expect_seg[1]})")
    for y in range(2021, 2027):
        ev_y = [x for x in ev if x['yr'] == y]
        vals = []
        for r in runs:
            v = 1.0
            for x in r['trades']:
                if x['yr'] == y:
                    v *= 1 + x['f'] * (x['r'] - 0.005)
            vals.append(v)
        ev_mean = float(np.mean([x['r'] - 0.005 for x in ev_y])) if ev_y else float('nan')
        print(f"[{name} YEAR {y}] events={len(ev_y)} med@0.5%={np.median(vals):.4f} event_net_mean@0.5%={ev_mean:+.4f}")
    stratify(name, ev, sel_recs, terms)

print('formal_pass=0 (cap stratification audit only; no filter, no definition change, no pass claim)')
print('rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper 0/30)')
