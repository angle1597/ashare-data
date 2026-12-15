#!/usr/bin/env python3
"""4233 年报/季报业绩预告事件策略: 预增公告后5/10日收益, 扣成本, 两段, 对照.

机制(先行): 业绩预增=净利润同比大幅增长/扭亏的硬信息披露, 若市场反应不足,
公告后数日应有漂移; 但预告多在1月/7月集中披露且常已被股价预期, 亦可能高开低走.
本项只测, 不预设成立. 为何可能十日大涨: 超预期幅度大的预增可能触发估值重估+
资金追逐, 但本项无预增幅度字段, 只测事件层平均, 不挑幅度(无字段, 未核实).
与既有项区别: 4226=回购/增持事件层5/10/20/60日; 本项=earn_up(业绩预增/扭亏)
事件层5/10日, 口径逐项沿4226(入场/过滤/离场/成本/对照/周t), 新增两段与
年报vs季报(含中报)描述分段. 本地helper-work既有report未测earn_up(已grep核).

写死规格(事前, 不扫阈值/不挑子集):
- 公告: 本地classified年度CSV(45598行, 与4226同表), category=earn_up(预增/扭亏),
  全stage, 同code+signal_date去重取首篇. signal_date=PIT(盘前<09:15当日,
  盘中/盘后/非交易日下一交易日, 沿用4226/48号定义).
- 报告期类型(描述分段, 标题关键词): annual=标题含"年度"或"年业绩预"(年报预告);
  interim=半年度/上半年/中期/一季度/第一季度/第二季度/三季度/第三季度/
  前三季度/前3季度(季报+中报预告); 其余unknown单列计数, 不并入任一格.
- 入场: signal_date开盘; 过滤 前收>=3 / 入场日PIT非ST / 开盘相对前收 in (-9.5%,+9.5%)
  / 开盘<=100(1万整手) (封涨跌停开盘不可买/不追, 沿4226). 面板主板3446只.
- 离场: 入场后第N个交易日收盘(N=5/10); 该日缺失/封跌停(R<=-9.5%)顺延至
  首个可卖日, 顺延>60日或超出面板末日=未完成剔除并计数.
- 净收益 net = C[ex]/O[en]-1-0.005 (0.5%往返成本主列; 另报0.25%/1%超额均值).
- 对照1 超额 excess = net - 同窗elig等权毛收益均值: elig=入场日主板/交易中/
  上市>=120日/前收>=3/PIT非ST, 同(en,ex)窗 C[ex]/O[en]-1 截面均值(基准不扣成本).
- 对照2 随机日: 每事件同股、同入场年份内随机抽20个伪入场日(同过滤+同N完整离场,
  且与真实入场日相距>60交易日), diff = net - 伪net均值. rng种子4233固定.
- 两段: 入场年份2021-2023 / 2024-2026(2026为不完整年); 逐年亦报(描述).
- 周t: 入场ISO年-周分组, 周内等权均值的跨周t.
- 试验计数=2 (1类x2持有期主配置); 两段/逐年/年报vs季报为描述分段, 不另选优.
- formal_pass: 事件层研究不跑组合五线与奇偶分半, 不报过线候选, formal_pass=0
  (除非五线+分半全过, 本项未跑故恒0).
数据: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz (只读);
公告 ~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified/
复跑: cd ~/workspace/helper-work/4233_topic && python3 run.py > output.txt
"""
import glob
import re
from pathlib import Path
import numpy as np
import pandas as pd

W = Path.home() / "workspace"
ANN = W / "goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified"
HORIZONS = (5, 10)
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials=2 (1cat x 2 horizons; segments descriptive, no scan)")

main = np.array([s[2:5] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C)
R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0
nhist = np.cumsum(traded, 0)

prev = np.vstack([np.full((1, N), np.nan), C[:-1]])
gap = O / prev - 1
entry_ok = (np.isfinite(prev) & (prev >= 3) & (ISST < 0.5) & np.isfinite(O) & (O > 0)
            & (gap > -0.095) & (gap < 0.095) & (O <= 100) & main[None, :])
elig = main[None, :] & traded & (nhist >= 120) & (prev >= 3) & (ISST < 0.5)

sellable = np.isfinite(C) & (R > -0.095)
NV = np.full((T, N), -1, dtype=int)
nxt = np.full(N, -1, dtype=int)
for t in range(T - 1, -1, -1):
    nxt = np.where(sellable[t], t, nxt)
    NV[t] = nxt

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

_ew = {}
def ew_bench(en, ex):
    if (en, ex) not in _ew:
        m = elig[en] & np.isfinite(O[en]) & (O[en] > 0) & np.isfinite(C[ex])
        _ew[(en, ex)] = float(np.mean(C[ex][m] / O[en][m] - 1)) if m.sum() > 0 else np.nan
    return _ew[(en, ex)]

files = sorted(glob.glob(str(ANN / "ann_classified_20??.csv")))
cls = pd.concat([pd.read_csv(f, dtype=str) for f in files], ignore_index=True)
print(f"ANN files={len(files)} rows={len(cls)} cats={cls.category.value_counts().to_dict()}")

def period_type(title):
    t = str(title)
    if re.search(r"半年度|上半年|中期|一季度|第一季度|第二季度|三季度|第三季度|前三季度|前3季度|第三度", t):
        return "interim"
    if "年度" in t or re.search(r"\d{4}年业绩预", t) or "全年" in t:
        return "annual"
    return "unknown"

rng = np.random.default_rng(4233)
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

def summarize(tag, recs):
    # recs: (en, year, period, net, excess, pseudo, diff)
    if not recs:
        print(f"{tag} n=0")
        return
    a = np.array([(r[3], r[4], r[5], r[6]) for r in recs], dtype=float)
    ens = [r[0] for r in recs]
    wk_n, wk_m, wk_t = weekly_t(ens, a[:, 1])
    _, _, wk_t_diff = weekly_t(ens, a[:, 3])
    print(f"{tag} n={len(recs)} weeks={wk_n} net_mean={a[:,0].mean():.4f} net_med={np.median(a[:,0]):.4f} "
          f"win_net={np.mean(a[:,0]>0):.4f} hit50_net={np.mean(a[:,0]>=0.5):.4f} "
          f"exc_missing={int(np.isnan(a[:,1]).sum())} excess_mean={np.nanmean(a[:,1]):.4f} "
          f"excess_med={np.nanmedian(a[:,1]):.4f} win_excess={np.nanmean(a[:,1]>0):.4f} "
          f"excess025_mean={np.nanmean(a[:,1])+0.0025:.4f} excess100_mean={np.nanmean(a[:,1])-0.005:.4f} "
          f"weekly_excess_mean={wk_m:.4f} weekly_t={wk_t:.4f} "
          f"pseudo_mean={np.nanmean(a[:,2]):.4f} diff_mean={np.nanmean(a[:,3]):.4f} "
          f"diff_med={np.nanmedian(a[:,3]):.4f} win_diff={np.nanmean(a[:,3]>0):.4f} weekly_t_diff={wk_t_diff:.4f}")

sub = cls[cls.category == "earn_up"].copy()
raw = len(sub)
sub["code6"] = sub.code.astype(str).str.zfill(6)
sub["period"] = sub.title.map(period_type)
sub = sub.dropna(subset=["signal_date"]).drop_duplicates(["code6", "signal_date"], keep="first")
print(f"FUNNEL earn_up raw={raw} dedup={len(sub)} stage_dedup={sub.stage.value_counts().to_dict()} "
      f"period_dedup={sub.period.value_counts().to_dict()} "
      f"type_has_forecast={int(sub.type_name.str.contains('业绩预告', na=False).sum())}/{len(sub)} "
      f"bucket_dedup={sub.bucket.value_counts().to_dict()}")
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
    events.append((en, i, row.period))
from collections import Counter
print(f"FUNNEL entry_ok={len(events)} skips={skips} period_entry_ok={dict(Counter(e[2] for e in events))} "
      f"entry_range={days[min(e[0] for e in events)]}..{days[max(e[0] for e in events)]} "
      f"entry_years={dict(sorted(Counter(int(yrs[e[0]]) for e in events).items()))}")

for h in HORIZONS:
    recs, incomplete, no_pool = [], 0, 0
    for en, i, per in events:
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
        recs.append((en, int(yrs[en]), per, net, exc, pseudo, net - pseudo))
    print(f"COMPLETE N{h} n={len(recs)} incomplete={incomplete} no_pseudo_pool={no_pool}")
    summarize(f"ALL earn_up N{h}", recs)
    summarize(f"SEG earn_up N{h} 2021-2023", [r for r in recs if r[1] <= 2023])
    summarize(f"SEG earn_up N{h} 2024-2026", [r for r in recs if r[1] >= 2024])
    summarize(f"PERIOD earn_up N{h} annual", [r for r in recs if r[2] == "annual"])
    summarize(f"PERIOD earn_up N{h} interim", [r for r in recs if r[2] == "interim"])
    summarize(f"PERIOD earn_up N{h} unknown", [r for r in recs if r[2] == "unknown"])
    for y in range(2021, 2027):
        summarize(f"YEAR earn_up N{h} {y}", [r for r in recs if r[1] == y])

print("NOTE elig上市>=120日使2021年初部分事件基准缺失, exc_missing计数, 超额统计剔除缺失")
print("NOTE 基准elig等权不扣成本(偏保守); 随机日对照同股同年相距>60日, 扣同0.5%成本; 2026不完整年")
print("NOTE earn_up为关键词分类(预增/扭亏), 无预增幅度/预期差字段, 未按幅度分格; 误分率未核实")
print("NOTE 事件层研究未跑组合五线与奇偶分半, 不报过线候选")
print("formal_pass=0")
