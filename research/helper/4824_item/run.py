#!/usr/bin/env python3
"""4824: pos60<=0.3 & prior10<=0 & own-60d turnover pct in [0.6,0.9].
Frozen single gate, no scan. Descriptive pool distribution only, not a buy signal.
Entry T+1 open, exit close 10 trading days after entry day (signal+11 rows per code).
"""
import hashlib, os
import numpy as np, pandas as pd

DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
OUTDIR = os.path.dirname(os.path.abspath(__file__))
COSTS = [0.0025, 0.005, 0.01]

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def stats(r):
    r = pd.Series(r).dropna()
    if len(r) == 0: return dict(n=0)
    q = r.quantile([.1, .25, .5, .75, .9])
    return dict(n=len(r), mean=r.mean(), med=q.iloc[2], p10=q.iloc[0], p25=q.iloc[1],
                p75=q.iloc[3], p90=q.iloc[4], pos=(r > 0).mean(),
                hit50=(r >= .5).mean(), le_m20=(r <= -.2).mean())

def weekly(df, col):
    w = df.groupby("week")[col].mean()
    t = w.mean() / (w.std(ddof=1) / np.sqrt(len(w))) if len(w) > 2 and w.std(ddof=1) > 0 else np.nan
    term = float(np.prod(1 + w.values)) if len(w) else np.nan
    cum = np.cumprod(1 + w.values); peak = np.maximum.accumulate(cum)
    mdd = float(np.min(cum / peak - 1)) if len(w) else np.nan
    return w, t, term, mdd

def fmt_pct(x, d=2):
    return "未核实" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x*100:.{d}f}%"
def fmt(x, d=4):
    return "未核实" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{d}f}"

def main():
    print(f"data={DATA} sha256={sha(DATA)}")
    cols = ["date","code","open","high","low","close","amount","prev_close","isST","turnover"]
    df = pd.read_csv(DATA, usecols=cols, dtype={"code": str}, parse_dates=["date"])
    print(f"rows={len(df)} codes={df.code.nunique()} dates={df.date.min().date()}..{df.date.max().date()} ndays={df.date.nunique()}")
    print("missing:", df.isna().sum().to_dict())
    tail_missing = df[df.date >= "2026-12-09"].groupby(df.date.dt.date)[["isST","amount","turnover"]].apply(lambda x: x.isna().sum())
    print("missing_tail_2026-12-09+:\n", tail_missing.to_string())
    df = df.sort_values(["code","date"]).reset_index(drop=True)
    g = df.groupby("code", sort=False)
    # features, signal-day close known, incl signal day in 60d window
    df["high60"] = g["high"].transform(lambda s: s.rolling(60, min_periods=60).max())
    df["low60"] = g["low"].transform(lambda s: s.rolling(60, min_periods=60).min())
    df["pos60"] = (df.close - df.low60) / (df.high60 - df.low60)
    df["prior10"] = df.close / g["close"].shift(10) - 1
    # own-history turnover percentile within trailing 60d incl today (rank pct)
    df["turn_pct60"] = g["turnover"].transform(lambda s: s.rolling(60, min_periods=60).rank(pct=True))
    # entry/exit per code rows
    df["entry_date"] = g["date"].shift(-1); df["entry_open"] = g["open"].shift(-1)
    df["entry_high"] = g["high"].shift(-1); df["entry_low"] = g["low"].shift(-1)
    df["entry_close"] = g["close"].shift(-1); df["entry_prev"] = g["prev_close"].shift(-1)
    df["entry_isST"] = g["isST"].shift(-1); df["entry_amount"] = g["amount"].shift(-1)
    df["exit_date"] = g["date"].shift(-11); df["exit_close"] = g["close"].shift(-11)
    df["gross"] = df.exit_close / df.entry_open - 1
    df["sealed_lu_entry"] = ((df.entry_open == df.entry_high) & (df.entry_open == df.entry_low)
                             & (df.entry_open == df.entry_close) & (df.entry_close / df.entry_prev - 1 >= 0.095))
    df["open_limit_entry"] = (df.entry_open / df.entry_prev - 1 >= 0.095)

    funnel = []
    def stage(name, mask):
        funnel.append((name, int(mask.sum()))); print(f"funnel {name}: {int(mask.sum())}"); return mask
    m = pd.Series(True, index=df.index)
    m = stage("all_rows", m)
    m &= stage("feature_complete_pos60_prior10_turnpct", df[["pos60","prior10","turn_pct60"]].notna().all(axis=1) & (df.high60 > df.low60))
    # note stage() prints mask alone; recompute cumulative below properly
    # cumulative funnel (authoritative)
    steps = [
        ("all_rows", pd.Series(True, index=df.index)),
        ("feature_complete", df[["pos60","prior10","turn_pct60"]].notna().all(axis=1) & (df.high60 > df.low60)),
        ("isST0_failclosed", df.isST == 0),
        ("close>=3", df.close >= 3),
        ("amount_turnover_present_pos", (df.amount > 0) & (df.turnover.notna())),
    ]
    cum = pd.Series(True, index=df.index); funnel = []
    for name, mask in steps:
        cum &= mask.fillna(False); funnel.append((name, int(cum.sum()))); print(f"cum_funnel {name}: {int(cum.sum())}")
    base = df[cum].copy()
    gate_mask = (base.pos60 <= 0.3) & (base.prior10 <= 0) & (base.turn_pct60 >= 0.6) & (base.turn_pct60 <= 0.9)
    print(f"gate stages within base={len(base)}: pos60<=0.3 {int((base.pos60<=0.3).sum())}, "
          f"+prior10<=0 {int(((base.pos60<=0.3)&(base.prior10<=0)).sum())}, +turnpct[0.6,0.9] {int(gate_mask.sum())}")
    pool_raw = base[gate_mask].copy()

    def executable(d, label):
        n0 = len(d)
        no_exit = d.entry_open.isna() | d.exit_close.isna() | (d.entry_open <= 0)
        sealed = d.sealed_lu_entry.fillna(False)
        entry_missing = d.entry_isST.isna() | d.entry_amount.isna()  # fail-closed
        keep = ~no_exit & ~sealed & ~entry_missing
        print(f"{label}: raw={n0} no_entry_or_exit={int(no_exit.sum())} sealed_limitup_entry={int((sealed & ~no_exit).sum())} "
              f"entry_isST_or_amount_missing_failclosed={int((entry_missing & ~no_exit & ~sealed).sum())} "
              f"open_at_limit_not_sealed_kept={int((d.open_limit_entry.fillna(False) & keep).sum())} executable={int(keep.sum())}")
        out = d[keep].copy()
        out["entry_gap_days"] = (out.entry_date - out.date).dt.days
        out["exit_gap_days"] = (out.exit_date - out.entry_date).dt.days
        print(f"{label}: entry_gap>7d={int((out.entry_gap_days>7).sum())} exit_gap>21d={int((out.exit_gap_days>21).sum())} "
              f"signal_dates={out.date.min()}..{out.date.max()}")
        return out
    pool = executable(pool_raw, "pool")
    base_ex = executable(base, "base_control")
    for c in COSTS:
        pool[f"net{c}"] = (1 + pool.gross) * (1 - c) - 1
        base_ex[f"net{c}"] = (1 + base_ex.gross) * (1 - c) - 1
    # same-day control: base executable mean net0.5% on signal date
    ctrl = base_ex.groupby("date")["net0.005"].mean().rename("ctrl_net005")
    pool = pool.join(ctrl, on="date")
    pool["excess005"] = pool["net0.005"] - pool["ctrl_net005"]
    pool["week"] = pool.date.dt.strftime("%G-W%V")
    base_ex["week"] = base_ex.date.dt.strftime("%G-W%V")

    # pool size per signal day (raw gate, before executability) and executable
    per_day_raw = pool_raw.groupby("date").size()
    per_day = pool.groupby("date").size()
    all_days = pd.Index(sorted(base.date.unique()))
    per_day_full = per_day.reindex(all_days, fill_value=0)
    print(f"pool_raw signals={len(pool_raw)} unique_codes={pool_raw.code.nunique()} days_with_pool={len(per_day_raw)} "
          f"per_day mean={per_day_raw.mean():.2f} med={per_day_raw.median():.1f} p10={per_day_raw.quantile(.1):.1f} p90={per_day_raw.quantile(.9):.1f} max={per_day_raw.max()}")
    print(f"pool_exec signals={len(pool)} unique_codes={pool.code.nunique()} days={pool.date.nunique()} "
          f"per_day_exec mean={per_day.mean():.2f} med={per_day.median():.1f} max={per_day.max()}; "
          f"share_of_base_exec={len(pool)/len(base_ex):.4%}")
    print(f"latest base date={base.date.max().date()} gate_raw_on_latest_base_date={int((pool_raw.date==base.date.max()).sum())} "
          f"(2026-12-09+ isST/amount/turnover missing -> fail-closed 0, not a signal)")
    print("gate feature medians:", pool[["pos60","prior10","turn_pct60","close"]].median().to_dict())

    results = {}
    for c in COSTS:
        s = stats(pool[f"net{c}"]); results[c] = s
        print(f"cost={c:.4f} n={s['n']} mean={s['mean']:.6f} med={s['med']:.6f} p10={s['p10']:.6f} p25={s['p25']:.6f} "
              f"p75={s['p75']:.6f} p90={s['p90']:.6f} pos={s['pos']:.4f} hit50={s['hit50']:.6f} le-20={s['le_m20']:.4f}")
    sb = stats(base_ex["net0.005"]); print(f"base_control net0.005 n={sb['n']} mean={sb['mean']:.6f} med={sb['med']:.6f} pos={sb['pos']:.4f} hit50={sb['hit50']:.6f}")
    se = stats(pool["excess005"]); print(f"excess_vs_sameday_base net0.005 mean={se['mean']:.6f} med={se['med']:.6f} pos={se['pos']:.4f}")

    w, t, term, mdd = weekly(pool, "net0.005")
    we, te, terme, mdde = weekly(pool, "excess005")
    wb, tb, termb, mddb = weekly(base_ex, "net0.005")
    print(f"weekly pool net0.005 weeks={len(w)} mean_week={w.mean():.6f} med_week={w.median():.6f} t={t:.4f} "
          f"compounded_terminal_overlapping_approx={term:.4f} mdd_weekly={mdd:.4f}")
    print(f"weekly excess weeks={len(we)} mean_week={we.mean():.6f} t={te:.4f}")
    print(f"weekly base net0.005 weeks={len(wb)} mean_week={wb.mean():.6f} t={tb:.4f} compounded={termb:.4f} mdd={mddb:.4f}")
    for c in COSTS:
        _, tc, termc, _ = weekly(pool, f"net{c}")
        print(f"weekly cost={c:.4f} t={tc:.4f} compounded_terminal={termc:.4f}")

    # two halves by signal-date midpoint of executable pool range
    mid = pool.date.min() + (pool.date.max() - pool.date.min()) / 2
    halves = {}
    for label, sub in [("first_half", pool[pool.date <= mid]), ("second_half", pool[pool.date > mid])]:
        s = stats(sub["net0.005"]); _, th, termh, _ = weekly(sub, "net0.005")
        _, teh, _, _ = weekly(sub, "excess005")
        halves[label] = (sub, s, th, termh, teh)
        print(f"{label} <=/>{mid.date()} n={s['n']} mean={s['mean']:.6f} med={s['med']:.6f} p10={s['p10']:.6f} p90={s['p90']:.6f} "
              f"pos={s['pos']:.4f} hit50={s['hit50']:.6f} weekly_t={th:.4f} excess_weekly_t={teh:.4f} compounded={termh:.4f} "
              f"dates={sub.date.min().date()}..{sub.date.max().date()}")
    years = {}
    for y, sub in pool.groupby(pool.date.dt.year):
        s = stats(sub["net0.005"]); years[int(y)] = s
        print(f"year {y} n={s['n']} mean={s['mean']:.6f} med={s['med']:.6f} pos={s['pos']:.4f} hit50={s['hit50']:.6f}")

    s5 = results[0.005]
    conclusion = (f"冻结门池子可执行{len(pool)}笔(日均{per_day.mean():.1f}只, 占合格池{len(pool)/len(base_ex)*100:.2f}%), "
                  f"T+1开盘入场持有10日0.5%成本后中位{fmt_pct(s5['med'])}、均值{fmt_pct(s5['mean'])}、"
                  f"+50%命中{fmt_pct(s5['hit50'])}、同日对照超额均值{fmt_pct(se['mean'])}但中位{fmt_pct(se['med'])}"
                  f"(按周t={te:.2f})、后半中位{fmt_pct(halves['second_half'][1]['med'])}; "
                  f"只记录分布, 追涨证伪、不作买信号, formal_pass=0。")
    print("CONCLUSION:", conclusion)

    year_rows = "\n".join(f"| {y} | {s['n']} | {fmt_pct(s['mean'])} | {fmt_pct(s['med'])} | {fmt_pct(s['pos'],1)} | {fmt_pct(s['hit50'])} |"
                           for y, s in years.items())
    funnel_rows = "\n".join(f"| {n} | {v} |" for n, v in funnel)
    h1, h2 = halves["first_half"], halves["second_half"]
    report = f"""# 4824 top20赢家低位未先涨事前门历史分布（续4821）

**只记录、不作买信号、不扫参。** 4821 近4周赢家事前中位 pos60=0.172 / prior10=-4.28% /
换手分位0.742 是按结果分组的事后共性；本项把门冻结为 pos60≤0.3 且 prior10≤0 且
换手分位0.6–0.9 后看全历史池子规模与后续10日分布。注意口径差异：4821 的换手分位是
20日均换手的横截面分位，本项按任务定义为**个股当日换手在自身过去60日内的分位**
（字段 turnover 存在，非 amount 代理）。追涨已证伪（买已涨完的 top20/涨停接力，
既有记录），本门即使分布为正也不得反推为买入规则。**formal_pass=0**：门源自
in-sample 赢家共性、未做代码末位奇偶分半五线判定，不报过线候选，未推仓库。
试次=1 组冻结门。数字全部来自 `run.py`（`output.txt`）。

## 机制（先于结果）

假想机制：低位（pos60≤0.3）+ 未先涨（prior10≤0）排除已透支筹码，换手升至自身
60日 0.6–0.9 分位提示有增量资金进场但未到极端拥挤（>0.9 更像出货/左尾，
4821 左尾换手分位中位0.934）。反方：低位未涨也可能是基本面持续恶化、无催化
的价值陷阱；换手抬升无方向信息，卖压同样放大换手。无明确买家/催化/强制流，
机制弱——这正是只记录分布、不作买信号的原因。

| P2固定表 | 值 |
|---|---|
| 样本数 | 冻结门原始信号 {len(pool_raw)} 笔 / 可执行 {len(pool)} 笔（唯一代码 {pool.code.nunique()} 只）；合格池可执行 {len(base_ex)} 笔，门占 {len(pool)/len(base_ex)*100:.2f}% |
| 区间 | 数据 {df.date.min().date()}..{df.date.max().date()}；可执行信号日 {pool.date.min().date()}..{pool.date.max().date()}（60日特征窗 + 入场/离场可得 + 缺失 fail-closed 截尾） |
| 宇宙/ST/退市 | 主板文件全池含退市行；信号日点时 isST=0（缺失 fail-closed）、close≥3、amount>0、turnover 非缺；2026-12-09..15 isST/amount/turnover 整段缺失（每日约3191行），该段信号与入场一律剔除不造数 |
| 入场离场 | 信号日收盘后可知（pos60=close在含当日60日高低区间位置，prior10=close/10日前close-1，换手分位=当日turnover在含当日60日rank分位）；T+1 次日开盘入场，封板涨停（入场日 open=high=low=close 且涨幅≥9.5%）剔除并计数；持有10交易日，入场日后第10个交易日收盘出（信号行+11） |
| 成本0.25/0.5/1% | 单笔中位 {fmt_pct(results[0.0025]['med'])} / {fmt_pct(s5['med'])} / {fmt_pct(results[0.01]['med'])}；均值 {fmt_pct(results[0.0025]['mean'])} / {fmt_pct(s5['mean'])} / {fmt_pct(results[0.01]['mean'])}（净收益=(1+毛收益)(1-成本)-1） |
| 终值中位p10p90 | 单笔净倍数(0.5%成本) 中位 {1+s5['med']:.4f} / p10 {1+s5['p10']:.4f} / p90 {1+s5['p90']:.4f}；按周等权连乘终值 {term:.4f}（周信号重叠持有，近似非可执行组合终值） |
| 最大回撤 | 按周等权净值最大回撤 {fmt_pct(mdd)}（同上重叠近似） |
| 两段 | 前半 n={h1[1]['n']} 中位{fmt_pct(h1[1]['med'])} 均值{fmt_pct(h1[1]['mean'])} 按周t={h1[2]:.2f}；后半 n={h2[1]['n']} 中位{fmt_pct(h2[1]['med'])} 均值{fmt_pct(h2[1]['mean'])} 按周t={h2[2]:.2f}（以信号日区间中点 {mid.date()} 切分） |
| 逐年 | 见下表（0.5%成本） |
| 按周t | 池子按周等权（ISO周，0.5%成本）t={t:.2f}，{len(w)} 周，周均 {fmt_pct(w.mean())} |
| 对照组差值t | 同日合格池等权对照：单笔超额均值 {fmt_pct(se['mean'])}、中位 {fmt_pct(se['med'])}；按周超额 t={te:.2f}。对照池单笔中位 {fmt_pct(sb['med'])}、均值 {fmt_pct(sb['mean'])} |
| 滚动样本外 | 未核实（N/A，只记录分布、非策略验证；门源自4821 in-sample 共性） |
| 结论一句 | {conclusion} |

可复跑：`python3 ~/workspace/goals/goal-4/hidden_files/helper-20261216-0607/4824_item/run.py > ~/workspace/goals/goal-4/hidden_files/helper-20261216-0607/4824_item/output.txt 2>&1`（脚本同时重写本 report.md）

## 漏斗（累计）

| 阶段 | 行数 |
|---|---|
{funnel_rows}
| 冻结门原始信号 | {len(pool_raw)} |
| 可执行（剔无入场/离场、封板涨停入场、入场 isST/amount 缺失） | {len(pool)} |

剔除计数明细见 output.txt（pool/base_control 两行）。

## 池子规模

- 原始门信号 {len(pool_raw)} 笔、{pool_raw.code.nunique()} 只代码、{len(per_day_raw)} 个信号日；
  每日池子均值 {per_day_raw.mean():.1f} 只、中位 {per_day_raw.median():.0f}、p10 {per_day_raw.quantile(.1):.0f}、
  p90 {per_day_raw.quantile(.9):.0f}、最大 {per_day_raw.max()}——是宽池不是精选名单，
  单票化需另行选择规则，本项不提供。
- 可执行 {len(pool)} 笔，日均 {per_day.mean():.1f} 只。合格池最后日期 {base.date.max().date()}，
  2026-12-09 起字段整段缺失 fail-closed，近期池子规模未核实、不外推。

## 后续10日分布（T+1开盘→持有10日收盘，0.5%成本）

| 指标 | 值 |
|---|---|
| n | {s5['n']} |
| 均值 / 中位 | {fmt_pct(s5['mean'])} / {fmt_pct(s5['med'])} |
| p10 / p25 / p75 / p90 | {fmt_pct(s5['p10'])} / {fmt_pct(s5['p25'])} / {fmt_pct(s5['p75'])} / {fmt_pct(s5['p90'])} |
| 为正占比 | {fmt_pct(s5['pos'],1)} |
| ≥+50% 命中 | {fmt_pct(s5['hit50'])} |
| ≤-20% 占比 | {fmt_pct(s5['le_m20'],1)} |
| 同日对照超额均值/中位 | {fmt_pct(se['mean'])} / {fmt_pct(se['med'])} |

信号逐日重叠（同一股票可连续多日入池、持有期重叠），单笔分布不等于可执行
组合收益；按周 t 亦未消除10日重叠带来的自相关，t 值只作量级记录。

## 逐年（0.5%成本）

| 年 | n | 均值 | 中位 | 为正 | ≥+50% |
|---|---|---|---|---|---|
{year_rows}

## 局限与未核实

- 门阈值源自 4821 最近4周赢家中位数附近的取整（in-sample 启发），全历史分布
  不是样本外验证；未做奇偶分半五线判定，formal_pass=0，不报过线。
- close 复权口径未核实（除权影响 pos60/prior10/收益）；停牌致入场/离场延迟
  （入场间隔>7天、离场间隔>21天计数见 output.txt）未剔除；退市致无离场价者
  剔除并计数，终端收益未核实（幸存者偏差方向为高估）。
- 封板判定为全日一字近似；开盘涨停但盘中打开者保留（计数见 output.txt），
  集合竞价真实可成交量未核实。离场日封板跌停未递延，计数未核实。
- 2026-12-09..15 isST/amount/turnover 缺失原因未核实，fail-closed 截尾，
  后半段尾部与近期池子不完整。
"""
    with open(os.path.join(OUTDIR, "report.md"), "w") as f: f.write(report)
    print("wrote report.md")

if __name__ == "__main__":
    main()
