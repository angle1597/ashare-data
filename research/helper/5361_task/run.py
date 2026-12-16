#!/usr/bin/env python3
"""5361 财报不亏被剔事件构成审计(续5347):三线被剔亏损事件净均不差的年份/幅度构成.
只审计不立过滤:不扫阈值找过滤器,分桶为事前写死的描述性圆整桶,结果不采纳为规则.
口径同5347:入场日前最近一期已披露财报(pubDate<入场日,严格,PIT)netProfit<0=被剔亏损组,
>=0=保留组,缺失fail-closed(5347三线缺失剔均为0,本项复核).netProfit为报告期累计净利
(fin_bs,厂商口径未核实).
62:非爆发日入场候选格(6258格,非实际取笔;格间同股多日重复,明说),逐格收益=入场t收盘买、
    t+10起首个可卖日(有成交且非跌停封,或窗末)收盘卖,同5200引擎退出规则的逐格版.
548/632:冻结build(5)事件(153/35),收益=事件r(开盘买持5日,冻结口径).
幅度构成两维:(a)事件净收益(@0.5%)圆整桶 <=-10/-10~-5/-5~0/0~5/5~10/>10% + 头部贡献
    (top1/top3占净收益和份额、去top后净均);(b)亏损幅度=netProfit/totalShare(元/股,累计口径,
    totalShare缺失记未核实桶)圆整桶 >-0.1/-0.5~-0.1/-1~-0.5/<=-1 + statDate报告期月构成.
年份构成:入场年逐年 n/占比/被剔净均vs保留净均/胜率;两段2021-23/2024-26同.
formal_pass=0(不报过线、不改冻结、不立过滤,纸面HOLD 0/30不变)."""
import datetime as dt
from collections import defaultdict
import numpy as np
import pandas as pd

COSTS = [0.0025, 0.005, 0.01]

def stats(r):
    r = np.asarray(r, float)
    if len(r) == 0:
        return "n=0"
    net = r - 0.005
    return (f"n={len(r)} net_mean@0.5%={net.mean():+.4f} net_med={np.median(net):+.4f} "
            f"win={(net>0).mean():.4f} net_sum={net.sum():+.4f} "
            f"net_p10={np.percentile(net,10):+.4f} net_p90={np.percentile(net,90):+.4f} "
            f"net_min={net.min():+.4f} net_max={net.max():+.4f}")

def welch_t(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 2 or len(b) < 2:
        return float('nan')
    va, vb = a.var(ddof=1)/len(a), b.var(ddof=1)/len(b)
    return float((a.mean()-b.mean())/np.sqrt(va+vb)) if va+vb > 0 else float('nan')

# ---------- panel + fin_bs latest-disclosed matrices (同5347) ----------
src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}
exec(src[:src.index('o=run(curve=True')], g)
days, syms, mask, elig, traded, luS, dnS, P = (g[k] for k in
    ['days', 'syms', 'mask', 'elig', 'traded', 'luS', 'dnS', 'P'])
T, N = len(days), len(syms)
fin = pd.read_csv('/home/hatch/workspace/18w-work/data/fin_bs.csv.gz', dtype={'code': str})
fin['sym'] = fin['code'].str.replace('.', '', regex=False)
fin = fin.sort_values(['sym', 'pubDate', 'statDate'])
print(f"fin_bs rows={len(fin)} codes={fin['sym'].nunique()} pubDate {fin.pubDate.min()}..{fin.pubDate.max()} "
      f"netProfit_missing={int(fin.netProfit.isna().sum())} totalShare_missing={int(fin.totalShare.isna().sum())}")
# status:1 pass,0 loss,-1 missing; np_ps=netProfit/totalShare; stat_m=statDate month; lag=days since pubDate
status = np.full((T, N), -1, dtype=np.int8)
np_ps = np.full((T, N), np.nan)
stat_m = np.zeros((T, N), dtype=np.int8)
pub_lag = np.full((T, N), np.nan)
sym_idx = {s: i for i, s in enumerate(syms)}
days_arr = np.array(days)
day_ord = np.array([dt.date.fromisoformat(d).toordinal() for d in days])
for sym, grp in fin.groupby('sym', sort=False):
    i = sym_idx.get(sym)
    if i is None:
        continue
    pub = grp['pubDate'].to_numpy()
    npv = grp['netProfit'].to_numpy(float)
    tsh = grp['totalShare'].to_numpy(float)
    stm = np.array([int(x[5:7]) for x in grp['statDate']])
    pub_ord = np.array([dt.date.fromisoformat(x).toordinal() for x in pub])
    k = np.searchsorted(pub, days_arr, side='left') - 1
    ok = k >= 0
    kk = np.maximum(k, 0)
    vals = np.where(ok, npv[kk], np.nan)
    status[ok & np.isfinite(vals) & (vals >= 0), i] = 1
    status[ok & np.isfinite(vals) & (vals < 0), i] = 0
    with np.errstate(invalid='ignore', divide='ignore'):
        ps = npv[kk] / tsh[kk]
    np_ps[ok, i] = ps[ok]
    stat_m[ok, i] = stm[kk][ok]
    pub_lag[ok, i] = (day_ord - pub_ord[kk])[ok]
print(f"panel {days[0]}..{days[-1]} T={T} N={N}")

RET_BUCKETS = [("net<=-10%", -9, -0.10), ("-10%<net<=-5%", -0.10, -0.05),
               ("-5%<net<=0", -0.05, 0.0), ("0<net<=5%", 0.0, 0.05),
               ("5%<net<=10%", 0.05, 0.10), ("net>10%", 0.10, 9)]
LOSS_BUCKETS = [("np_ps>-0.1", -0.1, 0.0), ("-0.5<np_ps<=-0.1", -0.5, -0.1),
                ("-1<np_ps<=-0.5", -1.0, -0.5), ("np_ps<=-1", -9, -1.0)]

def audit(name, ev):
    """ev: list of dicts yr,r,st,i,en. Prints year/magnitude composition of loss vs pass."""
    loss = [x for x in ev if x['st'] == 0]
    kept = [x for x in ev if x['st'] == 1]
    miss = [x for x in ev if x['st'] == -1]
    print(f"[{name} FUNNEL] total={len(ev)} pass={len(kept)} loss_excl={len(loss)} "
          f"({len(loss)/len(ev):.4f}) missing={len(miss)} "
          f"loss_distinct_syms={len(set(x['i'] for x in loss))} loss_distinct_entrydays={len(set(x['en'] for x in loss))} "
          f"pass_distinct_syms={len(set(x['i'] for x in kept))}")
    for lab, grp in [("pass", kept), ("loss_excl", loss)]:
        r = np.array([x['r'] for x in grp])
        print(f"[{name} EV {lab}] {stats(r)} net_mean@0.25/0.5/1%=" +
              "/".join(f"{r.mean()-c:+.4f}" for c in COSTS))
    rl = np.array([x['r'] for x in loss]); rk = np.array([x['r'] for x in kept])
    print(f"[{name} DIFF loss-pass] net_mean_diff@0.5%={(rl.mean()-rk.mean()):+.4f} "
          f"welch_t_descriptive={welch_t(rl, rk):+.4f} (overlap/small-n, not inference)")
    # year composition
    for y in range(2021, 2027):
        ly = [x for x in loss if x['yr'] == y]; ky = [x for x in kept if x['yr'] == y]
        if not ly and not ky:
            continue
        lm = f"{np.mean([x['r'] for x in ly])-0.005:+.4f}" if ly else "NA"
        lmed = f"{np.median([x['r'] for x in ly])-0.005:+.4f}" if ly else "NA"
        lwin = f"{np.mean([x['r']>0.005 for x in ly]):.4f}" if ly else "NA"
        km = f"{np.mean([x['r'] for x in ky])-0.005:+.4f}" if ky else "NA"
        share = len(ly)/len(loss) if loss else 0
        lsum = sum(x['r']-0.005 for x in ly)
        print(f"[{name} YEAR {y}] loss_n={len(ly)} loss_share={share:.4f} loss_net_mean={lm} "
              f"loss_net_med={lmed} loss_win={lwin} loss_net_sum={lsum:+.4f} pass_n={len(ky)} pass_net_mean={km}")
    for seg, m in [("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024)]:
        ly = [x['r'] for x in loss if m(x['yr'])]; ky = [x['r'] for x in kept if m(x['yr'])]
        print(f"[{name} SEG {seg}] loss {stats(ly)} | pass_n={len(ky)} "
              f"pass_net_mean={np.mean(ky)-0.005:+.4f}" if ky else f"[{name} SEG {seg}] loss {stats(ly)}")
    # return-magnitude buckets (loss group) + contribution
    net = rl - 0.005
    for lab, lo, hi in RET_BUCKETS:
        sel = net[(net > lo) & (net <= hi)] if lo > -9 else net[net <= hi]
        print(f"[{name} RETBUCKET loss {lab}] n={len(sel)} share={len(sel)/len(net):.4f} "
              f"net_sum={sel.sum():+.4f} contrib_to_mean={sel.sum()/len(net):+.4f}")
    srt = np.sort(net)[::-1]
    for kk in (1, 3, 5):
        if len(net) > kk:
            print(f"[{name} TOP loss] top{kk}_sum={srt[:kk].sum():+.4f} "
                  f"top{kk}_share_of_net_sum={(srt[:kk].sum()/net.sum() if net.sum()!=0 else float('nan')):.4f} "
                  f"net_mean_ex_top{kk}={srt[kk:].mean():+.4f} top{kk}_values=" +
                  ",".join(f"{v:+.4f}" for v in srt[:kk]))
    pos = net[net > 0]; neg = net[net <= 0]
    print(f"[{name} SIGN loss] pos_n={len(pos)} pos_sum={pos.sum():+.4f} pos_mean={(pos.mean() if len(pos) else float('nan')):+.4f} "
          f"neg_n={len(neg)} neg_sum={neg.sum():+.4f} neg_mean={(neg.mean() if len(neg) else float('nan')):+.4f}")
    # loss-magnitude buckets (np per share) + report-period month + pub lag
    ps = np.array([np_ps[x['en'], x['i']] for x in loss])
    for lab, lo, hi in LOSS_BUCKETS:
        sel = [x['r'] for x, v in zip(loss, ps) if np.isfinite(v) and lo < v <= hi]
        print(f"[{name} LOSSBUCKET {lab}] n={len(sel)} share={len(sel)/len(loss):.4f} "
              f"net_mean@0.5%={(np.mean(sel)-0.005 if sel else float('nan')):+.4f}")
    n_ps_miss = int((~np.isfinite(ps)).sum())
    print(f"[{name} LOSSBUCKET np_ps_missing] n={n_ps_miss} (totalShare missing/zero, unverified scale)")
    if np.isfinite(ps).any():
        print(f"[{name} NP_PS loss] med={np.nanmedian(ps):+.4f} p10={np.nanpercentile(ps,10):+.4f} "
              f"p90={np.nanpercentile(ps,90):+.4f} min={np.nanmin(ps):+.4f}")
    for mth in (3, 6, 9, 12):
        sel = [x['r'] for x in loss if stat_m[x['en'], x['i']] == mth]
        print(f"[{name} STATMONTH {mth:02d}] loss_n={len(sel)} share={len(sel)/len(loss):.4f} "
              f"net_mean@0.5%={(np.mean(sel)-0.005 if sel else float('nan')):+.4f}")
    lag = np.array([pub_lag[x['en'], x['i']] for x in loss])
    lagk = np.array([pub_lag[x['en'], x['i']] for x in kept])
    print(f"[{name} PUBLAG days] loss_med={np.nanmedian(lag):.0f} loss_p90={np.nanpercentile(lag,90):.0f} "
          f"pass_med={np.nanmedian(lagk):.0f}")
    # weekly descriptive t of loss group (event-week mean)
    wk = defaultdict(list)
    for x in loss:
        wk[dt.date.fromisoformat(days[x['en']]).isocalendar()[:2]].append(x['r'] - 0.005)
    ws = np.array([np.mean(wk[k]) for k in sorted(wk)])
    wt = float(ws.mean()/(ws.std(ddof=1)/np.sqrt(len(ws)))) if len(ws) > 1 else float('nan')
    print(f"[{name} WEEKLY loss] event_weeks={len(ws)} weekly_mean_t_descriptive={wt:+.4f} (overlap/small-n)")
    return loss, kept

# ================= 62 candidate cells =================
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
ev62 = []; burst = 0
for t in range(s, e):
    if int(mask[t - 1].sum()) > 20:
        burst += 1; continue
    idx = np.where(mask[t - 1] & traded[t] & ~luS[t] & elig[t])[0]
    for i in idx:
        ex = t + 10
        while ex < e and not (traded[ex, i] and not dnS[ex, i]):
            ex += 1
        ex = min(ex, e)
        ev62.append(dict(yr=int(days[t][:4]), r=float(P[ex, i]/P[t, i] - 1),
                         st=int(status[t, i]), i=int(i), en=t, ex=ex))
print(f"[62 CELLS] burst_frozen={burst} cells={len(ev62)} exit_defer_gt10={sum(1 for x in ev62 if x['ex']>x['en']+10)}")
loss62, kept62 = audit("62", ev62)
assert len(ev62) == 6258 and len(kept62) == 4157 and len(loss62) == 2101, "62 funnel replica fail vs 5347"
print("REPLICA 62 funnel 6258/4157/2101 matches 5347")

# ================= 548 / 632 events =================
for name, path, expect in [('548', '/home/hatch/workspace/18w-work/548_qturn_lowcold.py', (153, 137, 16, 0.0272, 0.0299)),
                           ('632', '/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py', (35, 31, 4, 0.0649, 0.0377))]:
    srcx = open(path).read(); gg = {}
    exec(srcx[:srcx.index('out=dict(funnel=funnel')], gg)
    by, _sk = gg['build'](5)
    ev = [x for v in by.values() for x in v]
    assert gg['days'] == days and gg['syms'] == syms, f'{name} panel mismatch'
    for x in ev:
        x['st'] = int(status[x['en'], x['i']])
    loss, kept = audit(name, ev)
    assert (len(ev), len(kept), len(loss)) == expect[:3], f'{name} funnel replica fail'
    lm = np.mean([x['r'] for x in loss]) - 0.005
    km = np.mean([x['r'] for x in kept]) - 0.005
    assert abs(lm - expect[3]) < 5e-4 and abs(km - expect[4]) < 5e-4, f'{name} net mean replica fail'
    print(f"REPLICA {name} funnel {expect[:3]} loss/pass net_mean {lm:+.4f}/{km:+.4f} matches 5347")
    # list loss events (small n, auditable)
    for x in sorted(loss, key=lambda z: days[z['en']]):
        print(f"[{name} LOSS_EVENT] {days[x['en']]} sym={syms[x['i']]} r={x['r']:+.4f} "
              f"net@0.5%={x['r']-0.005:+.4f} np_ps={np_ps[x['en'],x['i']]:+.4f} stat_month={int(stat_m[x['en'],x['i']]):02d}")

print("FROZEN_ANCHOR_5347 (not rerun here) term_med@0.5% base/filt: 62 2.7307/2.6516 mdd -0.2797/-0.2198; "
      "548 1.9259/1.9068 mdd -0.0914/-0.0917; 632 1.5274/1.4531 mdd -0.1476/-0.1296")
print("formal_pass=0 (composition audit only; no pass claim, frozen unchanged, filter NOT adopted, paper HOLD 0/30)")
print("DONE 5361")
