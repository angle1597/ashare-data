#!/usr/bin/env python3
"""5206 62池最差10笔与最好10笔拆解: 去掉最好10笔后终值,是否靠少数妖股.
冻结5194/3071口径: 主板/含退市/PIT isST/上市>=120/价>=3/近60日无|单日|>25%,
候选=20日涨幅分位>0.6+20日均额分位<=0.2+相对60日高回撤分位<=0.2; T信号/T+1收盘买/
8槽等权/持10日收盘卖/封跌停停牌顺延/信号日候选>20爆发日不进槽/无大盘门/30种子0-29.
逐笔复用5194引擎逐字选股与进出,仅新增逐笔记录(slot/入场/离场/gross/cap_before).
主口径: 每种子去掉自身最好k笔 = 该笔槽位改持现金(乘数1,不扣成本),后续选股/进出不变,
终值=各槽终值除以被去笔乘数之积(会计隔离妖股贡献;非重跑选股,重跑会因槽位提前释放
改变后续pick与RNG,混杂不可归因). 排名按gross(成本平移不改变名次),主成本0.5%.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz (62_cold_final同源).
"""
import os, datetime as dt
from collections import Counter, defaultdict
import numpy as np
W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
COSTS = [0.0025, 0.005, 0.01]; CI = 1  # 主成本0.5%下标
def mult(tr, cost=0.005):  # 有效乘数: 已平仓扣成本,期末未平仓MTM未扣(沿5194)
    return 1+tr['gross'] if tr['open'] else 1+tr['gross']-cost

def run(start="2021-01-04", end="2026-11-30", nsim=30, curves=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T; burst = 0; sigdays = 0
    for t in range(s, e):
        sigdays += 1
        if int(mask[t-1].sum()) > 20: burst += 1; continue
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); fin = np.zeros((nsim, nc)); slotfin = np.zeros((nsim, 8, nc))
    alltrades = []; slot_eqs = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, nc), 1/8)
        hold = [-1]*8; ent = [0]*8; exd = [0]*8; capb = [0.0]*8; trades = []
        seq = np.zeros((e-s+1, 8))
        for t in range(s, e+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1
                    trades.append(dict(seed=k, slot=j, sym=syms[i], idx=int(i), ent=ent[j], ex=t,
                                       gross=float(r), cap_before=float(capb[j]), open=False))
                    cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1
            if t < e and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+10; capb[j] = cap[j, CI]
            for j in range(8):
                i = hold[j]
                seq[t-s, j] = cap[j, CI]*P[t, i]/P[ent[j], i] if i >= 0 else cap[j, CI]
        # 期末未平仓: 沿5194 eq[-1]按MTM计入终值(未扣成本),逐笔以open=True入账以便对账
        slotfin[k] = cap
        for j in range(8):
            i = hold[j]
            if i >= 0:
                r = P[e, i]/P[ent[j], i]-1
                trades.append(dict(seed=k, slot=j, sym=syms[i], idx=int(i), ent=ent[j], ex=e,
                                   gross=float(r), cap_before=float(capb[j]), open=True))
                slotfin[k, j] = cap[j]*(1+r)
        fin[k] = slotfin[k].sum(0); alltrades.append(trades)
        if curves: slot_eqs.append(seq)
    return dict(fin=fin, slotfin=slotfin, trades=alltrades, burst=burst, sigdays=sigdays,
                s=s, e=e, slot_eqs=np.array(slot_eqs) if curves else None)

def terminal_without(o, removed_ids, cost_i=CI, replace_mult=None):
    """removed_ids: per-seed set of trade list indices. 现金乘数1,或replace_mult[seed]."""
    cost = COSTS[cost_i]; out = np.zeros(len(o['trades']))
    for k, trades in enumerate(o['trades']):
        div = np.ones(8)
        for ti in removed_ids[k]:
            tr = trades[ti]
            div[tr['slot']] *= mult(tr, cost)
        sf = o['slotfin'][k, :, cost_i]/div
        if replace_mult is not None:  # 被去笔改赚replace_mult: 按槽内被去笔数连乘
            cnt = Counter(trades[ti]['slot'] for ti in removed_ids[k])
            for j, c in cnt.items(): sf[j] *= replace_mult[k]**c
        out[k] = sf.sum()
    return out

def rank_ids(o, k_best=0, k_worst=0):
    out = []
    for trades in o['trades']:
        order = sorted(range(len(trades)), key=lambda i: mult(trades[i]), reverse=True)
        out.append(set(order[:k_best]) | set(order[len(order)-k_worst:] if k_worst else []))
    return out

def stats(tag, arr, base=None):
    extra = ""
    if base is not None:
        extra = f" ratio_to_base_med={np.median(arr/base):.4f} frac_seeds_lt1={np.mean(arr<1):.3f} frac_lt1.44={np.mean(arr<1.44):.3f}"
    print(f"{tag} med={np.median(arr):.4f} p10={np.percentile(arr,10):.4f} p90={np.percentile(arr,90):.4f}{extra}")
    return float(np.median(arr))

o = run(curves=True)
base = o['fin'][:, CI]
print(f"[FULL] burst_days={o['burst']}/{o['sigdays']} trades_med={np.median([len(t) for t in o['trades']]):.0f} open_at_end_med={np.median([sum(t['open'] for t in tr) for tr in o['trades']]):.0f} "
      f"trades_minmax={min(len(t) for t in o['trades'])}/{max(len(t) for t in o['trades'])}")
for ci, c in enumerate(COSTS):
    stats(f"BASE cost{c*100:.2f}%", o['fin'][:, ci])
    stats(f"REMOVE_BEST10 cost{c*100:.2f}%", terminal_without(o, rank_ids(o, k_best=10), ci), o['fin'][:, ci])
print(f"REPLICA base0.50% med={np.median(base):.4f} target5194=2.7307 diff={np.median(base)-2.7307:+.6f}")
assert abs(np.median(base)-2.7307) < 5e-4, "replica fail, stop"

# 逐笔分布(逐种子统计再取中位)与最好/最差10贡献
for tag, kb, kw in [("BEST", 10, 0), ("WORST", 0, 10)]:
    ids = rank_ids(o, k_best=kb, k_worst=kw)
    thr, pnl_share_net, pnl_share_pos, logsum = [], [], [], []
    for k, trades in enumerate(o['trades']):
        net = np.array([mult(t)-1 for t in trades])
        pnl = np.array([t['cap_before']*n for t, n in zip(trades, net)])
        sel = sorted(ids[k])
        thr.append(net[sel].min() if kb else net[sel].max())
        pnl_share_net.append(pnl[sel].sum()/(base[k]-1))
        pnl_share_pos.append(pnl[sel].sum()/pnl[pnl > 0].sum())
        logsum.append(np.log1p(net[sel]).sum())
    print(f"{tag}10 per-seed: threshold_net_med={np.median(thr):+.4f} pnl_share_of_netprofit_med={np.median(pnl_share_net):+.4f} "
          f"pnl_share_of_gross_positive_med={np.median(pnl_share_pos):+.4f} sum_log_mult_med={np.median(logsum):+.4f}")
win = [np.mean([mult(t) > 1 for t in tr]) for tr in o['trades']]
mednet = [np.median([mult(t)-1 for t in tr]) for tr in o['trades']]
meannet = [np.mean([mult(t)-1 for t in tr]) for tr in o['trades']]
print(f"PERTRADE winrate_med={np.median(win):.4f} net_med_of_seedmedians={np.median(mednet):+.4f} net_mean_med={np.median(meannet):+.4f}")

for kb in (1, 3, 5, 10, 20, 30):
    stats(f"REMOVE_BEST{kb} cost0.50%", terminal_without(o, rank_ids(o, k_best=kb)), base)
stats("REMOVE_WORST10 cost0.50%", terminal_without(o, rank_ids(o, k_worst=10)), base)
stats("REMOVE_BEST10+WORST10 cost0.50%", terminal_without(o, rank_ids(o, k_best=10, k_worst=10)), base)
rep = [1+float(np.median([mult(t)-1 for t in tr])) for tr in o['trades']]
stats("REPLACE_BEST10_WITH_SEED_MEDIAN_NET cost0.50%",
      terminal_without(o, rank_ids(o, k_best=10), replace_mult=rep), base)

# 去重逐笔明细(同入场日+代码+离场日跨种子合并)
pool = {}
for trades in o['trades']:
    for t in trades:
        key = (t['ent'], t['sym'], t['ex'])
        e0 = pool.setdefault(key, dict(ent=t['ent'], sym=t['sym'], ex=t['ex'], gross=t['gross'], open=t['open'], n=0, caps=[]))
        e0['n'] += 1; e0['caps'].append(t['cap_before'])
uniq = sorted(pool.values(), key=lambda x: mult(x), reverse=True)
print(f"DISTINCT_TRADES n={len(uniq)} pooled_instances={sum(len(t) for t in o['trades'])}")
for tag, rows in [("BEST10_DISTINCT", uniq[:10]), ("WORST10_DISTINCT", uniq[-10:][::-1])]:
    print(tag)
    for r in rows:
        print(f"  {r['sym']} entry={days[r['ent']]} exit={days[r['ex']]} hold_days={r['ex']-r['ent']} "
              f"gross={r['gross']:+.4f} net_eff@0.5%={mult(r)-1:+.4f} open={r['open']} seeds_hit={r['n']}/30 cap_before_med={np.median(r['caps']):.4f}")
    print(f"  {tag} entry_years={dict(sorted(Counter(days[r['ent']][:4] for r in rows).items()))} "
          f"distinct_syms={len(set(r['sym'] for r in rows))}")
# 每种子最好10入场年分布(300笔次)
yrs = Counter()
for k, trades in enumerate(o['trades']):
    for ti in rank_ids(o, k_best=10)[k]: yrs[days[trades[ti]['ent']][:4]] += 1
print(f"BEST10_PERSEED entry_year_counts(300)={dict(sorted(yrs.items()))}")
yrs_w = Counter()
for k, trades in enumerate(o['trades']):
    for ti in rank_ids(o, k_worst=10)[k]: yrs_w[days[trades[ti]['ent']][:4]] += 1
print(f"WORST10_PERSEED entry_year_counts(300)={dict(sorted(yrs_w.items()))}")

# 去最好10曲线/回撤/周t(槽位现金重构)
def curve_without(o, removed_ids):
    s, e = o['s'], o['e']; curves = []
    for k, trades in enumerate(o['trades']):
        seq = np.zeros((e-s+1, 8))
        for j in range(8):
            trs = sorted([t for t in trades if t['slot'] == j], key=lambda x: x['ent'])
            rem = {id(trades[ti]) for ti in removed_ids[k]}
            div = 1.0; cur = s; cap_adj = 1/8
            for tr in trs:
                if tr['ent'] > cur: seq[cur-s:tr['ent']-s, j] = cap_adj
                capb_adj = tr['cap_before']/div
                if id(tr) in rem:
                    seq[tr['ent']-s:tr['ex']-s+1, j] = capb_adj
                    div *= mult(tr); cap_adj = capb_adj
                else:
                    tt = np.arange(tr['ent'], tr['ex']+1)
                    seq[tr['ent']-s:tr['ex']-s+1, j] = capb_adj*P[tt, tr['idx']]/P[tr['ent'], tr['idx']]
                    cap_adj = capb_adj*mult(tr)
                seq[tr['ex']-s, j] = cap_adj  # 离场日收盘后为现金(已扣成本),非MTM
                cur = tr['ex']+1
            if cur <= e: seq[cur-s:, j] = cap_adj
        curves.append(seq.sum(1))
    return np.array(curves)

for tag, ids in [("BASE", [set()]*30), ("REMOVE_BEST10", rank_ids(o, k_best=10)),
                 ("REMOVE_WORST10", rank_ids(o, k_worst=10))]:
    cur = curve_without(o, ids)
    assert np.allclose(cur[:, -1], terminal_without(o, ids), atol=1e-9), tag
    mdd = np.array([ (c/np.maximum.accumulate(c)-1).min() for c in cur])
    med_cur = np.median(cur, axis=0); dd = days[o['s']:o['e']+1]
    lr = np.diff(np.log(med_cur)); br = mret[o['s']+1:o['e']+1]; wk = {}
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key, [0.0, 0.0])
        wk[key][0] += lr[i]; wk[key][1] += br[i]
    a = np.array([wk[q][0] for q in sorted(wk)]); b = np.array([wk[q][1] for q in sorted(wk)])
    ex = a-b; tstat = ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex)))
    print(f"CURVE {tag} terminal_med={np.median(cur[:,-1]):.4f} mdd_med={np.median(mdd):.4f} "
          f"weekly_vs_mainEQW n={len(ex)} excess_mean={ex.mean():+.6f} t={tstat:+.4f}")

for tag, kw in [("SEG 2021-23", dict(end="2023-12-29")), ("SEG 2024-26", dict(start="2024-01-02"))]:
    oo = run(**kw); bb = oo['fin'][:, CI]
    print(f"[{tag}] trades_med={np.median([len(t) for t in oo['trades']]):.0f}")
    stats(f"  BASE {tag}", bb)
    stats(f"  REMOVE_BEST10 {tag}", terminal_without(oo, rank_ids(oo, k_best=10)), bb)
    stats(f"  REMOVE_WORST10 {tag}", terminal_without(oo, rank_ids(oo, k_worst=10)), bb)
for y in range(2021, 2027):
    oo = run(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30")); bb = oo['fin'][:, CI]
    rb = terminal_without(oo, rank_ids(oo, k_best=10))
    print(f"[YEAR {y}] trades_med={np.median([len(t) for t in oo['trades']]):.0f} "
          f"base_med={np.median(bb):.4f} remove_best10_med={np.median(rb):.4f} ratio_med={np.median(rb/bb):.4f}")
print("formal_pass=0 (集中度审计;去最好10为事后会计隔离非可交易规则,未做五线+奇偶分半,不报过线)")
