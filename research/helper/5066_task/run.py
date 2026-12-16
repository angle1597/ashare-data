#!/usr/bin/env python3
"""5066 主板等权基准不同起点(2019/2021/2023)终值。

数据源(本地查得覆盖更早年份,故三起点均可算,无需HOLD):
  ~/workspace/18w-work/data/cache_full5_9y.npz  (2167x3446, 2018-01-02..2026-12-08)
  ~/workspace/18w-work/bs_aligned_9y.npz       (同时点 isST, days/syms 断言一致)
data-3y 日线始于2023-12-12且2026-12-09..15 isST有缺口,不拼接,终点取9y缓存末日2026-12-08。

口径:
- 宇宙:沪深主板前缀 600/601/603/605/000/001/002/003(3446只全过),含退市(不按现名删史)。
- 收益:R[t]=Cf[t]/Cf[t-1]-1,Cf为粗调收盘前向填充(停牌日C缺失不入池,
  复牌日收益为停牌期间累计);|R|>0.25记坏值剔除并计数。
- 主口径合格(时点可执行):C[t]有限 & Cf[t-1]有限 & |R|<=0.25 & 非ST(isST[t-1],前一收盘已知)。
  不加价格>=3过滤(任务未要求;与K2 FILT口径差异在报告中桥接)。
- 起点=该年首个交易日,净值1在起点前一收盘,含起点日收益;每日等权再平衡,终点2026-12-08。
- 成本:每日再平衡单向换手 turn_t=0.5*sum|w漂移-次日目标|,成本因子(1-费率*turn_t)
  于t日收盘扣;费率0.25%/0.5%/1%按单向成交额计;不含建仓/清仓费(若计建仓,终值再乘(1-费率))。
- 对照ALL:同口径但含ST。桥接校验:K2口径(同日ST过滤+价>=3,2021-01-04..2026-11-30)应复现1.5202。
formal_pass=0(基准测算,非策略过线判定)。
"""
import hashlib, json, os
import numpy as np
from datetime import datetime, date

HERE = os.path.dirname(os.path.abspath(__file__))
P1 = os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")
P2 = os.path.expanduser("~/workspace/18w-work/bs_aligned_9y.npz")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

print("SHA cache_full5_9y", sha(P1))
print("SHA bs_aligned_9y ", sha(P2))
d = np.load(P1); b = np.load(P2)
C = d["C"].astype(float); days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
ISST = b["isST"].astype(bool)
assert b["days"].tolist() == days and b["syms"].tolist() == syms
T, N = C.shape
print(f"shape=({T},{N}) days {days[0]}..{days[-1]}")
main = np.array([x[-6:][:3] in ("600","601","603","605","000","001","002","003") for x in syms])
print("mainboard prefix pass", int(main.sum()), "/", N)
last = np.array([np.max(np.where(np.isfinite(C[:, j]))[0]) if np.isfinite(C[:, j]).any() else -1 for j in range(N)])
print("never finite", int((last < 0).sum()), "last finite <2026-01-01 (含退市/长停)", int(sum(1 for j in range(N) if last[j] >= 0 and days[last[j]] < "2026-01-01")))

Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Rc = np.where(bad, 0.0, R)
prev_fin = np.zeros_like(C, bool); prev_fin[1:] = np.isfinite(Cf[:-1])
valid = np.isfinite(C) & prev_fin & ~bad
ISST_prev = np.zeros_like(ISST); ISST_prev[1:] = ISST[:-1]
sel_main = main[None, :] & valid & ~ISST_prev
sel_all  = main[None, :] & valid
yrs = np.array([int(x[:4]) for x in days])
didx = {x: i for i, x in enumerate(days)}
END = T - 1

def max_dd(eq):
    return float((eq / np.maximum.accumulate(eq) - 1).min())

def run(sel, s, e=END):
    selw = sel[s:e+1]
    daily = np.array([Rc[s+i, selw[i]].mean() if selw[i].any() else 0.0 for i in range(e-s+1)])
    eq = np.cumprod(1 + daily)
    # daily one-way turnover toward next-day target
    turn = np.zeros(len(daily))
    for i in range(len(daily) - 1):
        nt = selw[i].sum()
        if nt == 0: continue
        w = np.zeros(N); w[selw[i]] = (1.0/nt) * (1 + Rc[s+i, selw[i]]) / (1 + daily[i])
        tgt = np.zeros(N); tgt[selw[i+1]] = 1.0 / max(selw[i+1].sum(), 1)
        turn[i] = 0.5 * np.abs(w - tgt).sum()
    costs = {}
    for rate in (0.0025, 0.005, 0.01):
        eqc = eq * np.cumprod(1 - rate * turn)
        costs[rate] = dict(terminal=float(eqc[-1]), max_dd=max_dd(eqc))
    fri = [i for i in range(len(daily)) if datetime.strptime(days[s+i], "%Y-%m-%d").weekday() == 4]
    feq = eq[fri]; wk = feq[1:] / feq[:-1] - 1
    half = len(daily) // 2
    years = (date.fromisoformat(days[e]) - date.fromisoformat(days[s-1])).days / 365.25
    return dict(start=days[s], end=days[e], n_days=int(e-s+1), years=round(float(years), 4),
                stock_days=int(selw.sum()), elig_mean=float(selw.sum(1).mean()),
                elig_min=int(selw.sum(1).min()), elig_max=int(selw.sum(1).max()),
                bad_excluded=int((bad[s:e+1] & np.isfinite(C[s:e+1])).sum()),
                terminal_gross=float(eq[-1]), annualized=float(eq[-1] ** (1/years) - 1),
                max_dd=max_dd(eq), total_turnover=float(turn.sum()),
                mean_daily_turnover=float(turn[:-1].mean()),
                costs={str(k): v for k, v in costs.items()},
                seg_first_half=float(np.prod(1 + daily[:half])), seg_second_half=float(np.prod(1 + daily[half:])),
                by_year={str(y): float(np.prod(1 + daily[yrs[s:e+1] == y]))
                         for y in range(int(days[s][:4]), int(days[e][:4]) + 1)},
                weekly_mean_pct=float(wk.mean())*100, weekly_std_pct=float(wk.std(ddof=1))*100,
                weekly_t=float(wk.mean() / (wk.std(ddof=1)/np.sqrt(len(wk)))), n_weeks=int(len(wk)),
                _daily=daily)

results = {}
for y in (2019, 2021, 2023):
    s = next(i for i, x in enumerate(days) if x.startswith(str(y)))
    m = run(sel_main, s); a = run(sel_all, s)
    diff = m["_daily"] - a["_daily"]
    t_paired = float(diff.mean() / (diff.std(ddof=1)/np.sqrt(len(diff))))
    results[y] = dict(main={k: v for k, v in m.items() if not k.startswith("_")},
                      all_incl_st={k: v for k, v in a.items() if not k.startswith("_")},
                      paired_diff_mean_pct=float(diff.mean())*100, paired_t=t_paired)
    print(f"\n== {y}起点 {m['start']}..{m['end']} n={m['n_days']}日 {m['years']}年 股日={m['stock_days']} 日均合格={m['elig_mean']:.0f}({m['elig_min']}~{m['elig_max']}) 坏值剔除={m['bad_excluded']}")
    print(f"   毛终值={m['terminal_gross']:.4f} 年化={m['annualized']:+.2%} 最大回撤={m['max_dd']:.4f}")
    print(f"   总单向换手={m['total_turnover']:.4f} 日均换手={m['mean_daily_turnover']:.4f}")
    for r in ("0.0025", "0.005", "0.01"):
        print(f"   成本{r}: 终值={m['costs'][r]['terminal']:.4f} 最大回撤={m['costs'][r]['max_dd']:.4f}")
    print(f"   前半={m['seg_first_half']:.4f} 后半={m['seg_second_half']:.4f} 逐年=" +
          " ".join(f"{k}:{v:.4f}" for k, v in m['by_year'].items()))
    print(f"   周收益 均值={m['weekly_mean_pct']:.3f}% 标准差={m['weekly_std_pct']:.3f}% t={m['weekly_t']:.2f} n周={m['n_weeks']}")
    print(f"   对照ALL(含ST)毛终值={a['terminal_gross']:.4f} 最大回撤={a['max_dd']:.4f} 配对差均值={results[y]['paired_diff_mean_pct']:+.4f}%/日 t={t_paired:.2f}")

# bridge check vs K2 published 1.5202 (same-day ST + price>=3, 2021-01-04..2026-11-30, K2 valid def)
valid_k2 = np.isfinite(C) & ~bad
sel_k2 = main[None, :] & valid_k2 & ~ISST & (Cf >= 3)
s, e = didx["2021-01-04"], didx["2026-11-30"]
daily_k2 = np.array([Rc[t, sel_k2[t]].mean() for t in range(s, e+1)])
bridge = float(np.prod(1 + daily_k2))
print(f"\nBRIDGE K2口径复现 2021-01-04..2026-11-30 终值={bridge:.4f} (K2已报1.5202)")

out = dict(formal_pass=0, data=dict(cache=P1, bs=P2, sha_cache=sha(P1), sha_bs=sha(P2),
             days=f"{days[0]}..{days[-1]}"), bridge_k2=bridge,
           results={str(k): v for k, v in results.items()})
with open(os.path.join(HERE, "results.json"), "w") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("formal_pass=0  DONE")
