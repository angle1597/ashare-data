#!/usr/bin/env python3
"""4839: 4835 three subpools yearly left/right tail composition + repeat-code concentration.
Record only. Reuses 4835 data loading / gate / subpool construction exactly.
Tail: net0.005 (T+1 open -> +10d close, 0.5% cost) <=-20% left, >=+50% right.
Concentration per (subpool,year,tail): unique codes, repeat-seat share (seats whose code
has >=2 tail seats in that cell), top1/top5 code seat share, HHI of code seat shares.
Also overall per subpool. No selection, no buy signal, no parameter scan.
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
    if len(r) == 0:
        return dict(n=0, mean=np.nan, med=np.nan, p10=np.nan, p90=np.nan, pos=np.nan, hit50=np.nan, le_m20=np.nan)
    q = r.quantile([.1, .5, .9])
    return dict(n=len(r), mean=r.mean(), med=q.iloc[1], p10=q.iloc[0], p90=q.iloc[2],
                pos=(r > 0).mean(), hit50=(r >= .5).mean(), le_m20=(r <= -.2).mean())

def weekly(df, col):
    w = df.groupby("week")[col].mean()
    t = w.mean() / (w.std(ddof=1) / np.sqrt(len(w))) if len(w) > 2 and w.std(ddof=1) > 0 else np.nan
    term = float(np.prod(1 + w.values)) if len(w) else np.nan
    cum = np.cumprod(1 + w.values); peak = np.maximum.accumulate(cum)
    mdd = float(np.min(cum / peak - 1)) if len(w) else np.nan
    return w, t, term, mdd

def fmt_pct(x, d=2):
    return "未核实" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x*100:.{d}f}%"

def tail_conc(sub):
    """sub: tail seats df with code col. Returns dict."""
    n = len(sub)
    if n == 0:
        return dict(n=0, codes=0, repeat_share=np.nan, top1=np.nan, top5=np.nan, hhi=np.nan,
                    max_per_code=0, singleton_share=np.nan)
    vc = sub.code.value_counts()
    shares = vc / n
    repeat_seats = int(vc[vc >= 2].sum())
    return dict(n=n, codes=int(vc.size), repeat_share=repeat_seats / n,
                top1=float(shares.iloc[0]), top5=float(shares.iloc[:5].sum()),
                hhi=float((shares ** 2).sum()), max_per_code=int(vc.iloc[0]),
                singleton_share=float((vc == 1).sum() / vc.size))

def main():
    print(f"data={DATA} sha256={sha(DATA)}")
    cols = ["date","code","open","high","low","close","amount","prev_close","isST","turnover"]
    df = pd.read_csv(DATA, usecols=cols, dtype={"code": str}, parse_dates=["date"])
    print(f"rows={len(df)} codes={df.code.nunique()} dates={df.date.min().date()}..{df.date.max().date()} ndays={df.date.nunique()}")
    print("missing:", df.isna().sum().to_dict())
    df = df.sort_values(["code","date"]).reset_index(drop=True)
    g = df.groupby("code", sort=False)
    df["high60"] = g["high"].transform(lambda s: s.rolling(60, min_periods=60).max())
    df["low60"] = g["low"].transform(lambda s: s.rolling(60, min_periods=60).min())
    df["pos60"] = (df.close - df.low60) / (df.high60 - df.low60)
    df["prior10"] = df.close / g["close"].shift(10) - 1
    df["turn_pct60"] = g["turnover"].transform(lambda s: s.rolling(60, min_periods=60).rank(pct=True))
    df["entry_date"] = g["date"].shift(-1); df["entry_open"] = g["open"].shift(-1)
    df["entry_high"] = g["high"].shift(-1); df["entry_low"] = g["low"].shift(-1)
    df["entry_close"] = g["close"].shift(-1); df["entry_prev"] = g["prev_close"].shift(-1)
    df["entry_isST"] = g["isST"].shift(-1); df["entry_amount"] = g["amount"].shift(-1)
    df["exit_date"] = g["date"].shift(-11); df["exit_close"] = g["close"].shift(-11)
    df["gross"] = df.exit_close / df.entry_open - 1
    df["sealed_lu_entry"] = ((df.entry_open == df.entry_high) & (df.entry_open == df.entry_low)
                             & (df.entry_open == df.entry_close) & (df.entry_close / df.entry_prev - 1 >= 0.095))
    df["open_limit_entry"] = (df.entry_open / df.entry_prev - 1 >= 0.095)

    steps = [
        ("all_rows", pd.Series(True, index=df.index)),
        ("feature_complete_pos60_prior10_turnpct60", df[["pos60","prior10","turn_pct60"]].notna().all(axis=1) & (df.high60 > df.low60)),
        ("isST0_failclosed", df.isST == 0),
        ("close>=3", df.close >= 3),
        ("amount_turnover_present_pos", (df.amount > 0) & (df.turnover.notna())),
    ]
    cum = pd.Series(True, index=df.index); funnel = []
    for name, mask in steps:
        cum &= mask.fillna(False); funnel.append((name, int(cum.sum()))); print(f"cum_funnel {name}: {int(cum.sum())}")
    base = df[cum].copy()
    print(f"base qualified pool rows={len(base)} dates={base.date.min().date()}..{base.date.max().date()}")
    base["turn_xs"] = base.groupby("date")["turnover"].rank(pct=True)
    lowcold = (base.pos60 <= 0.3) & (base.prior10 <= 0)
    print(f"gate stages within base={len(base)}: pos60<=0.3 {int((base.pos60<=0.3).sum())}, +prior10<=0 {int(lowcold.sum())}")
    gates = {"A_own60": lowcold & base.turn_pct60.between(0.6, 0.9),
             "B_xs_day": lowcold & base.turn_xs.between(0.6, 0.9)}
    raw = {k: base[m].copy() for k, m in gates.items()}

    def executable(d, label):
        n0 = len(d)
        no_exit = d.entry_open.isna() | d.exit_close.isna() | (d.entry_open <= 0)
        sealed = d.sealed_lu_entry.fillna(False)
        entry_missing = d.entry_isST.isna() | d.entry_amount.isna()
        keep = ~no_exit & ~sealed & ~entry_missing
        print(f"{label}: raw={n0} no_entry_or_exit={int(no_exit.sum())} sealed_limitup_entry={int((sealed & ~no_exit).sum())} "
              f"entry_isST_or_amount_missing_failclosed={int((entry_missing & ~no_exit & ~sealed).sum())} "
              f"open_at_limit_not_sealed_kept={int((d.open_limit_entry.fillna(False) & keep).sum())} executable={int(keep.sum())}")
        return d[keep].copy()

    pools = {k: executable(v, k) for k, v in raw.items()}
    key = lambda d: set(zip(d.date, d.code))
    eA, eB = key(pools["A_own60"]), key(pools["B_xs_day"])
    print(f"RECONCILE_4835 expect A97088 B139994 inter32027 Aonly65061 Bonly107967")
    print(f"overlap_exec A={len(eA)} B={len(eB)} inter={len(eA&eB)} A_only={len(eA-eB)} B_only={len(eB-eA)} jaccard={len(eA&eB)/len(eA|eB):.4f}")
    mk = lambda d, ks: d[[k in ks for k in zip(d.date, d.code)]].copy()
    pools["AB_inter"] = mk(pools["A_own60"], eA & eB)
    pools["A_only"] = mk(pools["A_own60"], eA - eB)
    pools["B_only"] = mk(pools["B_xs_day"], eB - eA)
    base_ex = executable(base, "base_control")
    for d in list(pools.values()) + [base_ex]:
        for c in COSTS:
            d[f"net{c}"] = (1 + d.gross) * (1 - c) - 1
        d["week"] = d.date.dt.strftime("%G-W%V")
        d["year"] = d.date.dt.year
    ctrl = base_ex.groupby("date")["net0.005"].mean().rename("ctrl_net005")
    for d in pools.values():
        d["ctrl_net005"] = d.date.map(ctrl); d["excess005"] = d["net0.005"] - d["ctrl_net005"]

    SUB = [("AB_inter","交集 A∩B"),("A_only","A独有"),("B_only","B独有")]
    res, wk, halves = {}, {}, {}
    mid = pools["A_own60"].date.min() + (pools["A_own60"].date.max() - pools["A_own60"].date.min()) / 2
    for k, _ in SUB:
        p = pools[k]
        res[k] = {c: stats(p[f"net{c}"]) for c in COSTS}
        res[k]["excess"] = stats(p["excess005"])
        for c in COSTS:
            s = res[k][c]
            print(f"{k} cost={c:.4f} n={s['n']} mean={s['mean']:.6f} med={s['med']:.6f} p10={s['p10']:.6f} p90={s['p90']:.6f} hit50={s['hit50']:.6f} le-20={s['le_m20']:.6f}")
        w, t, term, mdd = weekly(p, "net0.005"); _, te, _, _ = weekly(p, "excess005")
        wk[k] = dict(weeks=len(w), t=t, term=term, mdd=mdd, excess_t=te)
        print(f"weekly {k} weeks={len(w)} t={t:.4f} compounded_overlapping_approx={term:.4f} mdd={mdd:.4f} excess_t={te:.4f}")
        halves[k] = {}
        for label, sub in [("first_half", p[p.date <= mid]), ("second_half", p[p.date > mid])]:
            s = stats(sub["net0.005"]); _, th, _, _ = weekly(sub, "net0.005"); _, teh, _, _ = weekly(sub, "excess005")
            halves[k][label] = (s, th, teh)
            print(f"{k} {label} cut={mid.date()} n={s['n']} mean={s['mean']:.6f} med={s['med']:.6f} hit50={s['hit50']:.6f} le-20={s['le_m20']:.6f} weekly_t={th:.4f} excess_t={teh:.4f}")
    sb = stats(base_ex["net0.005"])
    print(f"base_control net0.005 n={sb['n']} mean={sb['mean']:.6f} med={sb['med']:.6f} hit50={sb['hit50']:.6f} le-20={sb['le_m20']:.6f}")

    # --- core 4839: yearly tails + concentration, also control yearly for reference ---
    tail_rows = []   # (pool,label,year,n,left dict,right dict,left share,right share)
    for k, lab in SUB + [("base_control","合格池对照")]:
        p = base_ex if k == "base_control" else pools[k]
        for y in sorted(p.year.unique()):
            sub = p[p.year == y]
            left = sub[sub["net0.005"] <= -0.20]; right = sub[sub["net0.005"] >= 0.50]
            lc, rc = tail_conc(left), tail_conc(right)
            tail_rows.append((k, lab, int(y), len(sub), lc, rc))
            print(f"TAIL {k} year={y} n={len(sub)} left_n={lc['n']} left_share={lc['n']/len(sub):.6f} left_codes={lc['codes']} "
                  f"left_repeat_share={lc['repeat_share']:.4f} left_top1={lc['top1']:.4f} left_top5={lc['top5']:.4f} left_hhi={lc['hhi']:.6f} left_max_per_code={lc['max_per_code']} "
                  f"right_n={rc['n']} right_share={rc['n']/len(sub):.6f} right_codes={rc['codes']} right_repeat_share={rc['repeat_share']:.4f} "
                  f"right_top1={rc['top1']:.4f} right_top5={rc['top5']:.4f} right_hhi={rc['hhi']:.6f} right_max_per_code={rc['max_per_code']}")
        # overall
        left = p[p["net0.005"] <= -0.20]; right = p[p["net0.005"] >= 0.50]
        lc, rc = tail_conc(left), tail_conc(right)
        tail_rows.append((k, lab, "ALL", len(p), lc, rc))
        print(f"TAIL {k} year=ALL n={len(p)} left_n={lc['n']} left_share={lc['n']/len(p):.6f} left_codes={lc['codes']} "
              f"left_repeat_share={lc['repeat_share']:.4f} left_top1={lc['top1']:.4f} left_top5={lc['top5']:.4f} left_hhi={lc['hhi']:.6f} left_max_per_code={lc['max_per_code']} "
              f"right_n={rc['n']} right_share={rc['n']/len(p):.6f} right_codes={rc['codes']} right_repeat_share={rc['repeat_share']:.4f} "
              f"right_top1={rc['top1']:.4f} right_top5={rc['top5']:.4f} right_hhi={rc['hhi']:.6f} right_max_per_code={rc['max_per_code']}")
        # pool-level repeat baseline (all seats) for comparison, yearly
        for y in sorted(p.year.unique()):
            sub = p[p.year == y]; pc = tail_conc(sub)
            print(f"POOLCONC {k} year={y} n={len(sub)} codes={pc['codes']} repeat_share={pc['repeat_share']:.4f} top1={pc['top1']:.4f} top5={pc['top5']:.4f}")

    def get(k, y):
        for r in tail_rows:
            if r[0] == k and r[2] == y: return r
    si, sa, sb2 = res["AB_inter"][0.005], res["A_only"][0.005], res["B_only"][0.005]
    # conclusion from ALL rows
    parts = []
    for k, lab in SUB:
        _, _, _, n, lc, rc = get(k, "ALL")
        parts.append(f"{lab}左尾{lc['n']}席({fmt_pct(lc['n']/n)})/右尾{rc['n']}席({fmt_pct(rc['n']/n)})")
    conclusion = ("4835三子池逐年尾部只记录:" + "、".join(parts) +
                  f"@0.5%后续10日;左尾席数远多于右尾、三池中位均为负(交集{fmt_pct(si['med'])}/A独有{fmt_pct(sa['med'])}/B独有{fmt_pct(sb2['med'])}),"
                  "尾部重复码集中度见表,追涨证伪、不作买信号不选优,formal_pass=0。")
    print("CONCLUSION:", conclusion)

    def cost_cell(k):
        return (f"中位 {fmt_pct(res[k][0.0025]['med'])} / {fmt_pct(res[k][0.005]['med'])} / {fmt_pct(res[k][0.01]['med'])}；"
                f"均值 {fmt_pct(res[k][0.0025]['mean'])} / {fmt_pct(res[k][0.005]['mean'])} / {fmt_pct(res[k][0.01]['mean'])}")
    def half_cell(k):
        h1, h2 = halves[k]["first_half"], halves[k]["second_half"]
        return (f"前半 n={h1[0]['n']} 中位{fmt_pct(h1[0]['med'])} 均值{fmt_pct(h1[0]['mean'])} 左尾{fmt_pct(h1[0]['le_m20'])} 右尾{fmt_pct(h1[0]['hit50'])} 按周t={h1[1]:.2f} 超额周t={h1[2]:.2f}；"
                f"后半 n={h2[0]['n']} 中位{fmt_pct(h2[0]['med'])} 均值{fmt_pct(h2[0]['mean'])} 左尾{fmt_pct(h2[0]['le_m20'])} 右尾{fmt_pct(h2[0]['hit50'])} 按周t={h2[1]:.2f} 超额周t={h2[2]:.2f}")
    funnel_rows = "\n".join(f"| {n} | {v} |" for n, v in funnel)

    def tail_table():
        rows = []
        for k, lab, y, n, lc, rc in tail_rows:
            rows.append(f"| {lab} | {y} | {n} | {lc['n']} | {fmt_pct(lc['n']/n)} | {lc['codes']} | {fmt_pct(lc['repeat_share'],1)} | {fmt_pct(lc['top1'],1)} | {fmt_pct(lc['top5'],1)} | {lc['max_per_code']} "
                        f"| {rc['n']} | {fmt_pct(rc['n']/n)} | {rc['codes']} | {fmt_pct(rc['repeat_share'],1)} | {fmt_pct(rc['top1'],1)} | {fmt_pct(rc['top5'],1)} | {rc['max_per_code']} |")
        return "\n".join(rows)

    report = f"""# 4839 4835三子池左尾与右尾构成逐年只记录（续4835）

**只记录、追涨证伪、不作买信号、不选优、不扫参。** 复用4835构造：门=pos60≤0.3
且 prior10≤0 且换手分位0.6–0.9，A=个股60日rank、B=当日合格池横截面分位，
三子池=交集/A独有/B独有（可执行）。本项只加：后续10日净收益（0.5%成本，与4835
一致）左尾≤-20% / 右尾≥+50% 的逐年占比，及尾部席的重复代码集中度
（重复席占比=尾部席中所属代码在该池该年尾部出现≥2次的席占比；top1/top5=席数
最多代码/前5代码席占比；HHI见 output.txt）。**formal_pass=0**：未做代码末位
奇偶分半五线判定，不报过线候选。试次=0 新门（冻结子池×固定尾部阈值描述）。
数字全部来自 `run.py`（`output.txt`）。

| P2固定表 | 值 |
|---|---|
| 样本数 | 交集 {si['n']} 笔；A独有 {sa['n']} 笔；B独有 {sb2['n']} 笔；合格池可执行 {len(base_ex)} 笔（对照） |
| 区间 | 数据 {df.date.min().date()}..{df.date.max().date()}；信号日 {pools['A_own60'].date.min().date()}..{pools['A_own60'].date.max().date()}；逐年按信号日年份（2024/2025/2026，2026为至11-30信号的截尾年） |
| 宇宙/ST/退市 | 主板文件全池含退市行；信号日点时 isST=0（缺失fail-closed）、close≥3、amount>0、turnover非缺；2026-12-09..15 isST/amount/turnover 整段缺失，该段信号与入场一律剔除不造数 |
| 入场离场 | 信号日收盘后可知；T+1次日开盘入场，封板涨停（入场日open=high=low=close且涨幅≥9.5%）剔除并计数；持有10交易日，入场日后第10个交易日收盘出（信号行+11） |
| 成本0.25/0.5/1% | 交集 {cost_cell('AB_inter')}；A独有 {cost_cell('A_only')}；B独有 {cost_cell('B_only')}（净收益=(1+毛收益)(1-成本)-1；尾部判定用0.5%口径） |
| 终值中位p10p90 | 单笔净倍数(0.5%) 交集 中位{1+si['med']:.4f}/p10 {1+si['p10']:.4f}/p90 {1+si['p90']:.4f}，A独有 中位{1+sa['med']:.4f}/p10 {1+sa['p10']:.4f}/p90 {1+sa['p90']:.4f}，B独有 中位{1+sb2['med']:.4f}/p10 {1+sb2['p10']:.4f}/p90 {1+sb2['p90']:.4f}；按周等权连乘终值 交集{wk['AB_inter']['term']:.4f}/A独有{wk['A_only']['term']:.4f}/B独有{wk['B_only']['term']:.4f}（重叠持有近似，非可执行组合终值） |
| 最大回撤 | 按周等权净值最大回撤 交集{fmt_pct(wk['AB_inter']['mdd'])}/A独有{fmt_pct(wk['A_only']['mdd'])}/B独有{fmt_pct(wk['B_only']['mdd'])}（重叠近似） |
| 两段 | 切点 {mid.date()}。交集：{half_cell('AB_inter')}。A独有：{half_cell('A_only')}。B独有：{half_cell('B_only')} |
| 逐年 | 见下尾部表（0.5%成本） |
| 按周t | 按周等权（ISO周，0.5%）交集 t={wk['AB_inter']['t']:.2f}（{wk['AB_inter']['weeks']}周）/ A独有 t={wk['A_only']['t']:.2f} / B独有 t={wk['B_only']['t']:.2f}（未消除10日重叠自相关，只作量级记录） |
| 对照组差值t | 同日合格池等权对照：交集超额均值{fmt_pct(res['AB_inter']['excess']['mean'])}、中位{fmt_pct(res['AB_inter']['excess']['med'])}、按周超额t={wk['AB_inter']['excess_t']:.2f}；A独有{fmt_pct(res['A_only']['excess']['mean'])}/{fmt_pct(res['A_only']['excess']['med'])}/t={wk['A_only']['excess_t']:.2f}；B独有{fmt_pct(res['B_only']['excess']['mean'])}/{fmt_pct(res['B_only']['excess']['med'])}/t={wk['B_only']['excess_t']:.2f}。对照池左尾{fmt_pct(sb['le_m20'])}、右尾{fmt_pct(sb['hit50'])}、中位{fmt_pct(sb['med'])} |
| 滚动样本外 | 未核实（N/A，只记录尾部构成、非策略验证） |
| 结论一句 | {conclusion} |

可复跑：`python3 ~/workspace/goals/goal-4/hidden_files/helper-0637-1216/4839_item/run.py > ~/workspace/goals/goal-4/hidden_files/helper-0637-1216/4839_item/output.txt 2>&1`（脚本同时重写本 report.md）

## 漏斗（累计，与4835共用合格池）

| 阶段 | 行数 |
|---|---|
{funnel_rows}
| A 原始信号 / 可执行 | {len(raw['A_own60'])} / {len(pools['A_own60'])} |
| B 原始信号 / 可执行 | {len(raw['B_xs_day'])} / {len(pools['B_xs_day'])} |
| 交集 / A独有 / B独有（可执行） | {si['n']} / {sa['n']} / {sb2['n']} |

剔除计数明细（无入场/离场、封板涨停入场、入场isST/amount缺失fail-closed）见 output.txt。

## 逐年尾部构成与重复码集中度（后续10日，0.5%成本；左尾≤-20%，右尾≥+50%）

| 子池 | 年 | n | 左尾席 | 左尾占比 | 左尾码数 | 左尾重复席占比 | 左尾top1 | 左尾top5 | 左尾单码最多席 | 右尾席 | 右尾占比 | 右尾码数 | 右尾重复席占比 | 右尾top1 | 右尾top5 | 右尾单码最多席 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
{tail_table()}

读法（只记录）：信号逐日重叠、同一股票可连续多日入池，尾部席不是独立事件，
重复席占比高首先反映重叠入池而非独立机会集中；全池席重复占比基线见 output.txt
POOLCONC 行。左/右尾占比逐年变化只刻画该冻结池在各年的尾部构成，不构成选池/
选年依据，不作买信号。HHI 与精确小数见 output.txt TAIL 行。

## 局限与未核实

- 本项只记录尾部构成：三子池/各年孰优未核实且不作判断；formal_pass=0，不报过线。
- 门阈值源自4821 in-sample赢家共性取整（经4830/4835），全历史非样本外验证。
- close复权口径未核实；停牌致入场/离场延迟未剔除；退市无离场价者剔除，终端收益
  未核实（幸存者偏差方向为高估尾部、左尾或被低估）。
- 封板判定为全日一字近似；集合竞价真实可成交量未核实；离场日封板跌停未递延，
  左尾可执行性未核实。
- 2026-12-09..15 isST/amount/turnover缺失原因未核实，fail-closed截尾，2026年为
  不完整年（信号至11-30），逐年比较须注意。
- turnover字段口径未核实，横截面比较默认同口径。
"""
    with open(os.path.join(OUTDIR, "report.md"), "w") as f: f.write(report)
    print("wrote report.md")

if __name__ == "__main__":
    main()
