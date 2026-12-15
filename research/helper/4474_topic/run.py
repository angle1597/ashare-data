#!/usr/bin/env python3
"""4474 涨停封死买不进样本剔除前后差异量化 (formal_pass=0, 只审计不改规格).
面板: cache_full5_v2.npz (O/H/L/C/V, 1500x3446, 2020-09-28..2026-12-08)
      + bs_aligned_v2.npz (point-in-time isST, amt), 信号限 2021-01-01 起.
宇宙: 主板3446只v2 (manifest称含退市, 退市覆盖未核实), 信号日剔真实ST(isST PIT), C>=3.
队列(复刻4224/2651口径, 非原引擎逐笔复现):
 62_burst: elig(有成交/上市>=120日/C>=3/非ST/近61日无|ret|>25%/特征有限)中
   r20分位>0.6 & amt20分位<=0.2 & off60分位<=0.2, 当日候选>20整日不进; en=t+1开盘买, en+10收盘卖.
 W4_pool: t首板(收盘涨幅>=9.8%且t-1,t-2无涨停)&rp60<=0.5&非ST&C>=3; en=t+1开盘, t+2收盘卖.
 W4_band: W4_pool & gap[-4%,-3%] (封死按定义恒0, 对照).
 LU_all:  t收盘涨幅>=9.8%&非ST&C>=3 (2651 B队列的非ST版); en=t+1开盘, t+2收盘卖.
封死定义(入场日en): 主口径开盘封涨停 O[en]/C[t]-1>=9.5% (买不进代理, 保守上界:
 开盘封板盘中开板者实际可买); 严格一字=主口径&(H-L)[en]/C[t]<=0.1% (下界参考).
 竞价封单/排队成交/盘中开板可买价无数据, 未核实. prev_close=前收非官方preclose, 除权日未核实.
离场涨跌停限制: 出场日一字跌停(收盘跌幅<=-9.5%&(H-L)/前收<=0.1%)顺延至多5日, 仍封/无价则剔除计数.
三处理: naive=封死也按开盘价假装买入(剔除前); excl_renorm=剔除封死后篮子等权再归一(剔除后主口径);
 excl_cash=封死槽位现金0收益(权重保留). 成本往返0.25/0.5/1% (cash槽不扣).
终值: 非重叠篮子连乘(贪心间隔>=hold+1信号日, 绝对值可读, 子样本)为主;
 重叠篮子连乘含杠杆伪影只读相对变化. 周t: 信号周等权事件net均值的t(vs0);
 对照差值t: naive与excl_renorm周均值配对差t. 试验=1审计配置(4队列x3处理x3成本=36报表单元, 无搜索).
"""
import pathlib, datetime, warnings; warnings.filterwarnings("ignore")
import numpy as np
from collections import defaultdict

W = pathlib.Path.home() / "workspace/18w-work"
d = np.load(W / "data/cache_full5_v2.npz"); b = np.load(W / "bs_aligned_v2.npz")
O, H, L, C, V = d["O"], d["H"], d["L"], d["C"], d["V"]
days = [str(x) for x in d["days"]]; syms = [str(x) for x in d["syms"]]
assert days == [str(x) for x in b["days"]] and syms == [str(x) for x in b["syms"]]
ISST = b["isST"].astype(bool); AMT = b["amt"].astype(float)
T, N = C.shape
print(f"DATA panel={T}x{N} {days[0]}..{days[-1]} src=cache_full5_v2+bs_aligned_v2 signal_from=2021-01-01")
print("SEALED 主口径 O[en]/C[t]-1>=9.5%; 严格一字=主口径&(H-L)[en]/C[t]<=0.1%; 队列/封单未核实")
t0 = next(i for i, x in enumerate(days) if x >= "2021-01-01")

ret = np.full_like(C, np.nan); ret[1:] = C[1:] / C[:-1] - 1
gap = np.full_like(C, np.nan); gap[:-1] = O[1:] / C[:-1] - 1
rng_next = np.full_like(C, np.nan); rng_next[:-1] = (H[1:] - L[1:]) / C[:-1]
sealed_next = gap >= 0.095
oneword_next = sealed_next & (rng_next <= 0.001)
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)

def roll_mean(x, w):
    cs = np.nancumsum(np.where(np.isfinite(x), x, 0), 0)
    cnt = np.cumsum(np.isfinite(x), 0)
    out = np.full_like(x, np.nan, dtype=float)
    out[w-1:] = (cs[w-1:] - np.vstack([np.zeros((1, x.shape[1])), cs[:-w]])) / \
                np.maximum(cnt[w-1:] - np.vstack([np.zeros((1, x.shape[1])), cnt[:-w]]), 1)
    return out

def roll_extreme(x, w, fn):
    out = np.full_like(x, np.nan, dtype=float)
    for t in range(w-1, T):
        out[t] = fn(x[t-w+1:t+1], axis=0)
    return out

# ---- 62 ----
amt20 = roll_mean(AMT, 20)
r20 = np.full_like(C, np.nan); r20[20:] = C[20:] / C[:-20] - 1
off60 = C / roll_extreme(H, 60, np.nanmax) - 1
nhist = np.cumsum(traded, 0)
bad = np.zeros_like(C); bad[np.abs(ret) > 0.25] = 1
bad61 = np.zeros_like(C); bad61[60:] = np.cumsum(bad, 0)[60:] - np.vstack([np.zeros((1, N)), np.cumsum(bad, 0)[:-61]])
elig = traded & (nhist >= 120) & (C >= 3) & (~ISST) & (bad61 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full(x.shape, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5) / len(idx)
    return P
cand62 = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
cnt62 = cand62.sum(1)
cand62_burst = cand62 & (cnt62 <= 20)[:, None]
print(f"FUNNEL62 cand_total={int(cnt62[t0:].sum())} burst_days_gt20={int((cnt62[t0:]>20).sum())} burst_cand={int(cand62_burst[t0:].sum())}")

# ---- W4 / LU ----
limit = np.nan_to_num(ret >= 0.098)
lim = limit.copy(); lim[1:] &= ~limit[:-1]; lim[2:] &= ~limit[:-2]; lim[:2] = False
lo60 = roll_extreme(C, 60, np.nanmin); hi60 = roll_extreme(C, 60, np.nanmax)
rp60 = (C - lo60) / np.where(hi60 - lo60 == 0, np.nan, hi60 - lo60)
base = (~ISST) & (C >= 3) & traded
w4pool = lim & base & np.isfinite(rp60) & (rp60 <= 0.5)
w4band = w4pool & (gap >= -0.04) & (gap <= -0.03)
lu = limit & base
print(f"FUNNEL W4_pool={int(w4pool[t0:].sum())} W4_band={int(w4band[t0:].sum())} LU_all={int(lu[t0:].sum())}")

def collect(mask, hold):
    ev, n_noentry, n_noexit, n_exitdefer = [], 0, 0, 0
    for t in range(t0, T-1):
        for j in np.where(mask[t])[0]:
            en = t + 1
            if not (np.isfinite(O[en, j]) and O[en, j] > 0): n_noentry += 1; continue
            ex, deferred = en + hold, False
            while ex < T and ex <= en + hold + 5:
                if np.isfinite(C[ex, j]) and C[ex, j] > 0 and np.isfinite(C[ex-1, j]) and C[ex-1, j] > 0:
                    down_sealed = (C[ex, j]/C[ex-1, j]-1 <= -0.095) and ((H[ex, j]-L[ex, j])/C[ex-1, j] <= 0.001)
                    if not down_sealed: break
                    deferred = True; ex += 1; continue
                ex += 1
            if ex >= T or ex > en + hold + 5 or not (np.isfinite(C[ex, j]) and C[ex, j] > 0):
                n_noexit += 1; continue
            if deferred: n_exitdefer += 1
            ev.append((t, bool(sealed_next[t, j]), bool(oneword_next[t, j]), float(C[ex, j]/O[en, j]-1)))
    return ev, n_noentry, n_noexit, n_exitdefer

def nets(ev, treat, cost):
    if treat == "naive": return [(e[0], e[3]-cost) for e in ev]
    if treat == "excl_renorm": return [(e[0], e[3]-cost) for e in ev if not e[1]]
    return [(e[0], 0.0 if e[1] else e[3]-cost) for e in ev]  # excl_cash

def terminal(pairs, hold, nonoverlap=True, t_lo=None, t_hi=None):
    byd = defaultdict(list)
    for t, v in pairs:
        if t_lo is not None and not (t_lo <= t < t_hi): continue
        byd[t].append(v)
    prod, peak, mdd, last, used = 1.0, 1.0, 0.0, -10**9, 0
    for t in sorted(byd):
        if nonoverlap and t - last < hold + 1: continue
        prod *= 1 + float(np.mean(byd[t])); last = t; used += 1
        peak = max(peak, prod); mdd = min(mdd, prod/peak - 1)
    return prod, mdd, used

def weekly(pairs):
    byw = defaultdict(list)
    for t, v in pairs:
        y, w, _ = datetime.date.fromisoformat(days[t]).isocalendar()
        byw[(y, w)].append(v)
    return {k: float(np.mean(v)) for k, v in byw.items()}

def tstat(a):
    a = np.asarray(a, float)
    if len(a) < 3 or a.std(ddof=1) == 0: return float("nan"), len(a)
    return float(a.mean() / (a.std(ddof=1)/np.sqrt(len(a)))), len(a)

for name, mask, hold in [("62_burst", cand62_burst, 10), ("W4_pool", w4pool, 1),
                         ("W4_band", w4band, 1), ("LU_all", lu, 1)]:
    ev, n_noentry, n_noexit, n_def = collect(mask, hold)
    n, ns, no = len(ev), sum(e[1] for e in ev), sum(e[2] for e in ev)
    print(f"\nAUDIT {name} hold={hold} events={n} no_entry={n_noentry} no_exit={n_noexit} exit_deferred={n_def} "
          f"sealed={ns} sealed_share%={100*ns/n:.4f} oneword={no} oneword_share%={100*no/n:.4f} "
          f"signal {days[ev[0][0]]}..{days[ev[-1][0]]}")
    for lab, sel in [("sealed", [e for e in ev if e[1]]), ("nonsealed", [e for e in ev if not e[1]])]:
        if sel:
            a = np.array([e[3]-0.005 for e in sel])
            print(f"NET05 {name} {lab} n={len(sel)} mean%={100*a.mean():+.4f} median%={100*np.median(a):+.4f} win%={100*(a>0).mean():.2f}")
    for cost in (0.0025, 0.005, 0.01):
        row = {}
        for treat in ("naive", "excl_renorm", "excl_cash"):
            p = nets(ev, treat, cost)
            a = np.array([v for _, v in p])
            term_no, mdd, used = terminal(p, hold, True)
            term_ov, _, _ = terminal(p, hold, False)
            wk = weekly(p); tw, nw = tstat(list(wk.values()))
            row[treat] = (term_no, term_ov)
            print(f"COST {name} cost={cost*100:.2f}% {treat} n={len(p)} mean%={100*a.mean():+.4f} median%={100*np.median(a):+.4f} "
                  f"p10%={100*np.percentile(a,10):+.4f} p90%={100*np.percentile(a,90):+.4f} "
                  f"term_nonoverlap={term_no:.6f} basket_days={used} maxDD%={100*mdd:.2f} term_overlap={term_ov:.6f} week_t={tw:.3f} weeks={nw}")
        print(f"DIFF {name} cost={cost*100:.2f}% excl_renorm_vs_naive_nonoverlap%={100*(row['excl_renorm'][0]/row['naive'][0]-1):+.4f} "
              f"overlap%={100*(row['excl_renorm'][1]/row['naive'][1]-1):+.4f} excl_cash_vs_naive_nonoverlap%={100*(row['excl_cash'][0]/row['naive'][0]-1):+.4f}")
    # 配对周差 t (0.5%)
    wn = weekly(nets(ev, "naive", 0.005)); we = weekly(nets(ev, "excl_renorm", 0.005))
    keys = sorted(set(wn) & set(we))
    td, nd = tstat([wn[k]-we[k] for k in keys])
    print(f"PAIRED {name} naive_minus_excl_renorm weekly_diff_mean_pp={100*np.mean([wn[k]-we[k] for k in keys]):+.4f} t={td:.3f} weeks={nd}")
    # 两段 + 逐年 (0.5%)
    for lab, lo, hi in [("2021-23", t0, next(i for i, x in enumerate(days) if x >= "2024-01-01")),
                        ("2024-26", next(i for i, x in enumerate(days) if x >= "2024-01-01"), T)]:
        sub = [e for e in ev if lo <= e[0] < hi]
        if not sub: print(f"SEG {name} {lab} n=0"); continue
        tn, _, un = terminal(nets(sub, "naive", 0.005), hold, True)
        te, _, ue = terminal(nets(sub, "excl_renorm", 0.005), hold, True)
        print(f"SEG {name} {lab} n={len(sub)} sealed={sum(e[1] for e in sub)} sealed_share%={100*np.mean([e[1] for e in sub]):.4f} "
              f"mean_naive%={100*np.mean([e[3]-0.005 for e in sub]):+.4f} mean_excl%={100*np.mean([e[3]-0.005 for e in sub if not e[1]]):+.4f} "
              f"term_no_naive={tn:.6f}({un}d) term_no_excl={te:.6f}({ue}d) diff%={100*(te/tn-1):+.4f}")
    byy = defaultdict(list)
    for e in ev: byy[days[e[0]][:4]].append(e)
    for y in sorted(byy):
        sub = byy[y]
        print(f"YEAR {name} {y} n={len(sub)} sealed_share%={100*np.mean([e[1] for e in sub]):.2f} "
              f"mean_naive%={100*np.mean([e[3]-0.005 for e in sub]):+.4f} "
              f"mean_excl%={100*np.mean([e[3]-0.005 for e in sub if not e[1]]):+.4f}")

print("\nREF 4224(data-3y 2024-06起信号,开盘买口径): 62_burst sealed 12/2707=0.4433% W4_band 0/110; "
      "2651(2023-12..2026-12,含ST,严格一字): LU次日一字 3275/51943=6.30% -- 本项全段/非ST/主口径, 不可直接对标, 只读量级")
print("NOTE 重叠篮子终值含杠杆伪影只读相对变化; 非重叠为子样本信号日; 2026段为伪样本外(规则全样本已知), 非真OOS")
print("formal_pass=0")
