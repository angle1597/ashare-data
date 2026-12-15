#!/usr/bin/env python3
"""4226 公告类事件(回购/增持)事后N日超额收益:按年分段+扣成本+对照随机日+周t.

机制(先行): 回购=管理层估值信号+实施期真实买盘; 增持=股东/高管自有资金买入信号.
两者理论上可先于估值修复, 但公告多已被预期、实施可慢可停, 是慢变量;
事后5/10/20/60日超额若有也应小而分散, 不预设成立, 本项只测.
与既有项区别: 48号=两类全stage、signal_date开盘买持5日、8槽篮子五线(回购0/5增持1/5);
4121=回购计划2101篇解析子集(keep+双字段)、公告后首日收盘入场持20/60分金额/溢价格.
本项=两类全stage事件层多持有期(5/10/20/60)逐年超额 + 同股同年随机日对照, 不跑组合五线.

写死规格(事前, 不扫阈值/不挑stage/不挑持有期):
- 公告: 本地classified年度CSV(45598行, 与48号parquet同表; parquet引擎缺失故用CSV),
  category in {buyback, increase}, 全stage, 同code+signal_date去重取首篇.
  signal_date=PIT(盘前<09:15当日, 盘中/盘后/非交易日下一交易日, 沿用48号定义).
- 入场: signal_date开盘; 过滤 前收>=3 / 入场日PIT非ST / 开盘相对前收 in (-9.5%,+9.5%) / 开盘<=100(1万整手)
  (封涨跌停开盘不可买/不追, 沿用48号). 面板主板3446只.
- 离场: 入场后第N个交易日收盘(N=5/10/20/60); 该日缺失/封跌停(R<=-9.5%)顺延至
  首个可卖日, 顺延>60日或超出面板末日=未完成剔除并计数.
- 净收益 net = C[ex]/O[en]-1-0.005 (0.5%往返成本主列; 另报0.25%/1%超额均值).
- 超额 excess = net - 同窗elig等权毛收益均值: elig=入场日主板/交易中/上市>=120日/
  前收>=3/PIT非ST, 同(en,ex)窗 C[ex]/O[en]-1 截面均值(基准不扣成本, 偏保守).
- 随机日对照: 每事件同股、同入场年份内随机抽20个伪入场日(同过滤+同N完整离场,
  且与真实入场日相距>60交易日防窗口重叠污染), 伪net均值作对照;
  diff = net - 伪net均值. rng种子4226固定. 伪池为空事件diff记缺失并计数.
- 按年: 入场年份2021..2026分段(2026为不完整年, 长持有期未完成剔除多).
- 周t: 入场ISO年-周分组, 周内等权均值的跨周t(mean/(sd/sqrt(weeks))).
- 试验计数=8 (2类x4持有期主配置); 逐年为描述分段, 不另选优.
- formal_pass: 事件层研究不跑组合五线; 既有48号五线回购0/5增持1/5、4121全样本
  H20 1/5 H60 0/5均未过, 本项不报过线候选, formal_pass=0.
数据: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz (只读);
公告 ~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified/ann_classified_20??.csv
复跑: cd ~/workspace/helper-work/4226_topic && python3 run.py > output.txt
"""
import glob
from pathlib import Path
import numpy as np
import pandas as pd

W = Path.home() / "workspace"
ANN = W / "goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified"
HORIZONS = (5, 10, 20, 60)
COST = 0.005
K_PSEUDO = 20

d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]
assert days == [str(x)[:10] for x in bs["days"]] and syms == [str(s) for s in bs["syms"]]
O, C, V = (d[k].astype(float).copy() for k in "OCV")
ISST = bs["isST"].astype(float)
T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
day_idx = {x: i for i, x in enumerate(days)}
code_idx = {}
for i, s in enumerate(syms):
    code_idx.setdefault(s[-6:], i)
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials=8 (2cat x 4 horizons; year splits descriptive, no scan)")

main = np.array([s[2:5] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C)
R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0
nhist = np.cumsum(traded, 0)

# entry validity (48号过滤)
prev = np.vstack([np.full((1, N), np.nan), C[:-1]])
gap = O / prev - 1
entry_ok = (np.isfinite(prev) & (prev >= 3) & (ISST < 0.5) & np.isfinite(O) & (O > 0)
            & (gap > -0.095) & (gap < 0.095) & (O <= 100) & main[None, :])  # O<=100: 1万整手>=100股(48号lot0)
# elig for EW benchmark (4121口径: 上市>=120日)
elig = main[None, :] & traded & (nhist >= 120) & (prev >= 3) & (ISST < 0.5)

# next sellable day >= t (finite close, not sealed limit-down), reverse scan
sellable = np.isfinite(C) & (R > -0.095)
NV = np.full((T, N), -1, dtype=int)
nxt = np.full(N, -1, dtype=int)
for t in range(T - 1, -1, -1):
    nxt = np.where(sellable[t], t, nxt)
    NV[t] = nxt

# net return matrix per horizon: M[h][en,i], ex matrix EX[h][en,i]
M, EX = {}, {}
for h in HORIZONS:
    ex = np.full((T, N), -1, dtype=int)
    src = np.arange(T) + h
    valid_src = src < T
    ex[valid_src] = NV[src[valid_src]]
    ok = entry_ok & (ex >= 0) & ((ex - src[:, None]) <= 60)
    m = np.full((T, N), np.nan)
    ii, jj = np.where(ok)
    m[ii, jj] = C[ex[ii, jj], jj] / O[ii, jj] - 1 - COST
    M[h], EX[h] = m, np.where(ok, ex, -1)

# EW benchmark cache per (en, ex)
_ew = {}
def ew_bench(en, ex):
    if (en, ex) not in _ew:
        m = elig[en] & np.isfinite(O[en]) & (O[en] > 0) & np.isfinite(C[ex])
        _ew[(en, ex)] = float(np.mean(C[ex][m] / O[en][m] - 1)) if m.sum() > 0 else np.nan
    return _ew[(en, ex)]

files = sorted(glob.glob(str(ANN / "ann_classified_20??.csv")))
cls = pd.concat([pd.read_csv(f, dtype=str) for f in files], ignore_index=True)
print(f"ANN files={len(files)} rows={len(cls)} cats={cls.category.value_counts().to_dict()}")

rng = np.random.default_rng(4226)
# pseudo pools: per horizon, per (stock, year) valid entry days
pools = {}
for h in HORIZONS:
    okm = np.isfinite(M[h])
    pools[h] = {}
    for y in range(2021, 2027):
        rows = np.where(yrs == y)[0]
        sub = okm[rows]
        pools[h][y] = (rows, [rows[sub[:, j]] for j in range(N)])

def weekly_t(dates_idx, vals):
    wk = {}
    for t, v in zip(dates_idx, vals):
        if not np.isfinite(v):
            continue
        iso = pd.Timestamp(days[t]).isocalendar()
        wk.setdefault((iso[0], iso[1]), []).append(v)
    means = np.array([np.mean(v) for v in wk.values()])
    if len(means) < 3 or means.std(ddof=1) == 0:
        return len(means), float("nan"), float("nan")
    return len(means), float(means.mean()), float(means.mean() / (means.std(ddof=1) / np.sqrt(len(means))))

for cat in ("buyback", "increase"):
    sub = cls[cls.category == cat].copy()
    raw = len(sub)
    sub["code6"] = sub.code.astype(str).str.zfill(6)
    sub = sub.dropna(subset=["signal_date"]).drop_duplicates(["code6", "signal_date"], keep="first")
    stage_ct = sub.stage.value_counts().to_dict()
    events, skips = [], {}
    for _, row in sub.iterrows():
        sd = str(row.signal_date)[:10]
        if sd not in day_idx:
            skips["signal_not_in_calendar"] = skips.get("signal_not_in_calendar", 0) + 1
            continue
        if row.code6 not in code_idx:
            skips["code_not_in_universe"] = skips.get("code_not_in_universe", 0) + 1
            continue
        en, i = day_idx[sd], code_idx[row.code6]
        if not entry_ok[en, i]:
            skips["entry_filter"] = skips.get("entry_filter", 0) + 1
            continue
        events.append((en, i))
    print(f"FUNNEL {cat} raw={raw} dedup={len(sub)} stage_dedup={stage_ct} "
          f"entry_ok={len(events)} skips={skips} entry_range={days[min(e[0] for e in events)]}..{days[max(e[0] for e in events)]}")
    for h in HORIZONS:
        recs, incomplete, no_pool = [], 0, 0
        for en, i in events:
            net = M[h][en, i]
            if not np.isfinite(net):
                incomplete += 1
                continue
            ex = int(EX[h][en, i])
            exc = net - ew_bench(en, ex)
            pool = pools[h][int(yrs[en])][1][i]
            pool = pool[np.abs(pool - en) > 60]
            if len(pool) == 0:
                pseudo = np.nan
                no_pool += 1
            else:
                draws = rng.choice(pool, size=K_PSEUDO, replace=True)
                pseudo = float(np.mean(M[h][draws, i]))
            recs.append((en, int(yrs[en]), net, exc, pseudo, net - pseudo))
        a = np.array([(r[2], r[3], r[4], r[5]) for r in recs], dtype=float)
        ens = [r[0] for r in recs]
        wk_n, wk_m, wk_t = weekly_t(ens, a[:, 1])
        _, _, wk_t_diff = weekly_t(ens, a[:, 3])
        hit50 = float(np.mean(a[:, 0] >= 0.5)) if h == 10 else float("nan")
        print(f"ALL {cat} N{h} n={len(recs)} incomplete={incomplete} no_pseudo_pool={no_pool} weeks={wk_n} "
              f"net_mean={a[:,0].mean():.4f} net_med={np.median(a[:,0]):.4f} exc_missing={int(np.isnan(a[:,1]).sum())} "
              f"excess_mean={np.nanmean(a[:,1]):.4f} excess_med={np.nanmedian(a[:,1]):.4f} win_excess={np.nanmean(a[:,1]>0):.4f} "
              f"excess025_mean={np.nanmean(a[:,1])+0.0025:.4f} excess100_mean={np.nanmean(a[:,1])-0.005:.4f} "
              f"weekly_excess_mean={wk_m:.4f} weekly_t={wk_t:.4f} "
              f"pseudo_mean={np.nanmean(a[:,2]):.4f} diff_mean={np.nanmean(a[:,3]):.4f} diff_med={np.nanmedian(a[:,3]):.4f} "
              f"win_diff={np.nanmean(a[:,3]>0):.4f} weekly_t_diff={wk_t_diff:.4f}"
              + (f" hit10_50pct_net={hit50:.4f}" if h == 10 else ""))
        for y in range(2021, 2027):
            sel = [r for r in recs if r[1] == y]
            if not sel:
                print(f"YEAR {cat} N{h} {y} n=0")
                continue
            b = np.array([(r[2], r[3], r[5]) for r in sel], dtype=float)
            wn, _, wt = weekly_t([r[0] for r in sel], b[:, 1])
            _, _, wtd = weekly_t([r[0] for r in sel], b[:, 2])
            print(f"YEAR {cat} N{h} {y} n={len(sel)} weeks={wn} net_mean={b[:,0].mean():.4f} "
                  f"exc_missing={int(np.isnan(b[:,1]).sum())} excess_mean={np.nanmean(b[:,1]):.4f} excess_med={np.nanmedian(b[:,1]):.4f} weekly_t={wt:.4f} "
                  f"diff_mean={np.nanmean(b[:,2]):.4f} weekly_t_diff={wtd:.4f}")

print("NOTE elig上市>=120日使2021年初(面板2020-09-28起预热)部分事件基准缺失, exc_missing计数, 超额统计剔除缺失")
print("NOTE 基准elig等权不扣成本(偏保守); 随机日对照同股同年相距>60日, 扣同0.5%成本; 2026不完整年")
print("NOTE 增持/回购全stage合并, stage构成见FUNNEL; 未按stage/金额/溢价分格(4121已测回购子集分格)")
print("NOTE 事件层研究未跑组合五线与奇偶分半; 48号五线回购0/5增持1/5, 4121 H20 1/5 H60 0/5")
print("formal_pass=0")
