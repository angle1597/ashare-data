#!/usr/bin/env python3
"""4007 主板等权基准复核K2: paper only.
窗口2021-01-04~2026-11-30, 每日等权再平衡, 粗复权收益
Rc=Cf[t]/Cf[t-1]-1 (Cf=收盘前向填充), |R|>0.25记0.
资格mask(基础口径)=主板前缀(600/601/603/605/000/001/002/003)
 & 当日有成交(traded: C有限且V>0) & PIT逐日isST<0.5 & Cf>=3.
三口径并列全报:
 (a) PIT等权: t日收益用mask[t-1] (资格在收益日前一日已知, 无前视),
     目标复现3039的1.3397;
 (b) 当日过滤: t日收益用mask[t] (价/ST/成交均取收益日当日, 含前视),
     目标≈1.5130/K2毛1.5202; 附valid版(C有限且|R|<=0.25替代traded)
     应复现K2的1.5202;
 (c) 扣0.5%成本: 对(a)(b)各算 月度换手版(单向换手累月, 月末乘
     (1-0.5%*月换手), 同K2方法) / 往返半费版(0.25%单向) /
     整窗一次0.995 / 年扣0.5%(0.995^年数), 看哪种落入1.41-1.44.
诊断: ALL(主板valid, 不滤ST/价)当日版, 对照旧宇宙1.4387.
换手_t=0.5*sum|漂移后权重-次日目标权重|, 窗口末日后不计, 建仓不收费.
只复核基准口径, 不挑策略, 不报过线, formal_pass=0.
复跑: python3 run.py > output.txt
"""
import sys, time, pathlib
sys.path.insert(0, str(pathlib.Path.home() / ".local/lib/python3.12/site-packages"))
import numpy as np
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

main = np.array([s[2:5] in ('600', '601', '603', '605', '000', '001', '002', '003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
mask = main & traded & (ISST < 0.5) & (Cf >= 3)          # 基础资格
mask_valid = main & valid & (ISST < 0.5) & (Cf >= 3)     # K2 FILT版
mask_all = main & valid                                  # ALL诊断

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
nd = e - s + 1; years = nd / 242
print(f"WINDOW {days[s]}..{days[e]} days={nd} years={years:.4f}")

# ---------- 漏斗 (窗口内逐日计数) ----------
stages = [('universe', np.ones((T, N), bool)),
          ('main_prefix', np.broadcast_to(main, (T, N))),
          ('+traded', main & traded),
          ('+nonST_PIT', main & traded & (ISST < 0.5)),
          ('+Cf>=3 (=mask)', mask)]
for name, m in stages:
    cnt = m[s:e + 1].sum(1)
    print(f"FUNNEL {name} per_day mean={cnt.mean():.1f} median={np.median(cnt):.0f} "
          f"min={cnt.min()} max={cnt.max()} stock_days={int(cnt.sum())}")

# ---------- 等权日收益: holdings[t]=t日收益所用集合 ----------
def eq_returns(hold):
    out = np.zeros(nd)
    for k, t in enumerate(range(s, e + 1)):
        m = hold[t]
        out[k] = Rc[t, m].mean() if m.sum() else 0.0
    return out

def shift1(m):
    out = np.zeros_like(m); out[1:] = m[:-1]; return out

def stats(r):
    eq = np.cumprod(1 + r)
    dd = float(np.min(eq / np.maximum.accumulate(eq) - 1))
    seg = {}
    for lab, a, b in [('2021-23', '2021-01-04', '2023-12-31'), ('2024-26', '2024-01-01', '2026-11-30')]:
        idx = [k for k, t in enumerate(range(s, e + 1)) if a <= days[t] <= b]
        seg[lab] = float(np.prod(1 + r[idx]))
    return float(eq[-1]), float(eq[-1] ** (1 / years) - 1), dd, seg

def turnover_monthly(hold):
    """单向换手按月累加; 返回 (总换手, 月均, 月换手dict)."""
    monthly = {}
    for t in range(s, e):  # 末日后无再平衡
        cur, nxt = hold[t], hold[t + 1]
        nc, nn = int(cur.sum()), int(nxt.sum())
        if nc == 0 or nn == 0:
            continue
        r_eq = Rc[t, cur].mean()
        w = np.zeros(N); w[cur] = (1.0 / nc) * (1 + Rc[t, cur]) / (1 + r_eq)
        tgt = np.zeros(N); tgt[nxt] = 1.0 / nn
        to = 0.5 * np.abs(w - tgt).sum()
        monthly[days[t][:7]] = monthly.get(days[t][:7], 0.0) + float(to)
    tot = sum(monthly.values())
    return tot, tot / len(monthly), monthly

def net_monthly(r, monthly, rate):
    eq, out = 1.0, []
    months = sorted(monthly)
    for k, t in enumerate(range(s, e + 1)):
        eq *= 1 + r[k]
        # 月末扣费: 下一交易日进入新月份或窗口结束时, 按本月累计换手扣
        if t == e or days[t + 1][:7] != days[t][:7]:
            eq *= 1 - rate * monthly.get(days[t][:7], 0.0)
        out.append(eq)
    out = np.array(out)
    return float(out[-1]), float(np.min(out / np.maximum.accumulate(out) - 1))

variants = [('a_PIT_lag1', shift1(mask), 1.3397),
            ('b_sameday_traded', mask, None),
            ('b2_sameday_valid_K2', mask_valid, 1.5202),
            ('diag_ALL_sameday_valid', mask_all, None),
            ('diag_ALL_PIT_lag1', shift1(mask_all), None)]
res = {}
for name, hold, target in variants:
    r = eq_returns(hold)
    term, ann, dd, seg = stats(r)
    cnt = hold[s:e + 1].sum(1)
    res[name] = (r, hold, term)
    tgt = f" target={target:.4f} diff={term - target:+.4f}" if target else ""
    print(f"GROSS {name} terminal={term:.4f} ann={ann:+.4%} maxDD={dd:.4f} "
          f"seg2021-23={seg['2021-23']:.4f} seg2024-26={seg['2024-26']:.4f} "
          f"n_per_day mean={cnt.mean():.1f} min={cnt.min()} max={cnt.max()}{tgt}")
assert abs(res['a_PIT_lag1'][2] - 1.3397) < 0.00005, "(a) replica 1.3397 failed"
assert abs(res['b2_sameday_valid_K2'][2] - 1.5202) < 0.00005, "(b2) replica K2 1.5202 failed"
print(f"RATIO b/a={res['b_sameday_traded'][2] / res['a_PIT_lag1'][2]:.4f} "
      f"b2/a={res['b2_sameday_valid_K2'][2] / res['a_PIT_lag1'][2]:.4f}")

# ---------- (c) 扣0.5%成本: 对(a)(b)(b2) ----------
for name in ('a_PIT_lag1', 'b_sameday_traded', 'b2_sameday_valid_K2'):
    r, hold, term = res[name]
    tot, mmean, monthly = turnover_monthly(hold)
    print(f"TURNOVER {name} total_oneway={tot:.4f} months={len(monthly)} "
          f"mean_monthly={mmean:.4f} max_monthly={max(monthly.values()):.4f} "
          f"ann_oneway={tot / years:.4f}")
    for lab, rate in [('monthly_0.5pct_oneway', 0.005), ('monthly_0.25pct_halfroundtrip', 0.0025)]:
        nt, ndd = net_monthly(r, monthly, rate)
        print(f"NET {name} {lab} terminal={nt:.4f} maxDD={ndd:.4f} drag={nt / term:.4f} "
              f"in_1.41_1.44={1.41 <= nt <= 1.44}")
    print(f"NET {name} once_x0.995 terminal={term * 0.995:.4f} in_1.41_1.44={1.41 <= term * 0.995 <= 1.44}")
    print(f"NET {name} annual_0.5pct terminal={term * 0.995 ** years:.4f} "
          f"in_1.41_1.44={1.41 <= term * 0.995 ** years <= 1.44}")

print("TRIALS calibers=3 (a PIT / b same-day / c cost x4 conversions) + 2 ALL diagnostics; descriptive benchmark audit, no threshold change")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time() - t0:.1f}")
