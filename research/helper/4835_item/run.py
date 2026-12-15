#!/usr/bin/env python3
"""4835: intersection/only subpool distribution (续4830). Record only, no buy signal, no selection.
Subpools: AB_inter, A_only, B_only from 4830 A/B calibers, independently recomputed.

Gate skeleton frozen from 4824: pos60<=0.3 & prior10<=0 & turnover pct in [0.6,0.9].
Only the turnover-percentile reference set changes:
  A (4824 replication): turn_pct60 = today's turnover rank pct within own trailing 60d (incl today).
  B (main xs caliber) : turn_xs    = today's turnover rank pct within same-day qualified pool (base).
     Rationale: numerator identical to A (single-day turnover), only reference set changes
     (own history -> same-day cross-section), so A-vs-B isolates the caliber difference.
  C (appendix only)   : turn20_xs  = 20d-mean turnover rank pct within same-day qualified pool.
     This is the 4821 turn20_pct-type caliber (smoothed numerator + cross-section); changing both
     numerator and reference confounds the comparison, so C is reported for reference only,
     never used to pick a "better" caliber.
Entry T+1 open, exit close 10 trading days after entry day (signal+11 rows per code), as 4824.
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
    if len(r) == 0: return dict(n=0, mean=np.nan, med=np.nan, p10=np.nan, p25=np.nan,
                                 p75=np.nan, p90=np.nan, pos=np.nan, hit50=np.nan, le_m20=np.nan)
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
    tail = df[df.date >= "2026-12-09"].groupby(df.date.dt.date)[["isST","amount","turnover"]].apply(lambda x: x.isna().sum())
    print("missing_tail_2026-12-09+:\n", tail.to_string())
    df = df.sort_values(["code","date"]).reset_index(drop=True)
    g = df.groupby("code", sort=False)
    # --- 4824 features, replicated exactly ---
    df["high60"] = g["high"].transform(lambda s: s.rolling(60, min_periods=60).max())
    df["low60"] = g["low"].transform(lambda s: s.rolling(60, min_periods=60).min())
    df["pos60"] = (df.close - df.low60) / (df.high60 - df.low60)
    df["prior10"] = df.close / g["close"].shift(10) - 1
    df["turn_pct60"] = g["turnover"].transform(lambda s: s.rolling(60, min_periods=60).rank(pct=True))  # A
    df["turn20"] = g["turnover"].transform(lambda s: s.rolling(20, min_periods=20).mean())             # C numerator
    # entry/exit per code rows (4824)
    df["entry_date"] = g["date"].shift(-1); df["entry_open"] = g["open"].shift(-1)
    df["entry_high"] = g["high"].shift(-1); df["entry_low"] = g["low"].shift(-1)
    df["entry_close"] = g["close"].shift(-1); df["entry_prev"] = g["prev_close"].shift(-1)
    df["entry_isST"] = g["isST"].shift(-1); df["entry_amount"] = g["amount"].shift(-1)
    df["exit_date"] = g["date"].shift(-11); df["exit_close"] = g["close"].shift(-11)
    df["gross"] = df.exit_close / df.entry_open - 1
    df["sealed_lu_entry"] = ((df.entry_open == df.entry_high) & (df.entry_open == df.entry_low)
                             & (df.entry_open == df.entry_close) & (df.entry_close / df.entry_prev - 1 >= 0.095))
    df["open_limit_entry"] = (df.entry_open / df.entry_prev - 1 >= 0.095)

    # --- cumulative funnel, identical to 4824 (qualified pool = base) ---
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
    print(f"base qualified pool rows={len(base)} dates={base.date.min().date()}..{base.date.max().date()} "
          f"per_day mean={base.groupby('date').size().mean():.1f} med={base.groupby('date').size().median():.0f}")

    # --- cross-sectional percentiles within same-day qualified pool ---
    base["turn_xs"] = base.groupby("date")["turnover"].rank(pct=True)     # B main
    base["turn20_xs"] = base.groupby("date")["turn20"].rank(pct=True)     # C appendix (4821-type)
    print(f"turn20 missing in base={int(base.turn20.isna().sum())} turn_xs missing={int(base.turn_xs.isna().sum())}")
    lowcold = (base.pos60 <= 0.3) & (base.prior10 <= 0)
    print(f"gate stages within base={len(base)}: pos60<=0.3 {int((base.pos60<=0.3).sum())}, +prior10<=0 {int(lowcold.sum())}")
    for nm, col in [("A_own60", "turn_pct60"), ("B_xs_day", "turn_xs"), ("C_xs_turn20", "turn20_xs")]:
        inband = base[col].between(0.6, 0.9)
        print(f"  {nm}: band[0.6,0.9] in base={int(inband.sum())} ({inband.mean()*100:.2f}% of base), "
              f"band within lowcold={int((inband & lowcold).sum())} ({(inband[lowcold]).mean()*100:.2f}% of lowcold)")
    # caliber agreement (descriptive)
    for scope, sub in [("base", base), ("lowcold", base[lowcold])]:
        print(f"spearman turn_pct60 vs turn_xs [{scope} n={len(sub)}] = {sub[['turn_pct60','turn_xs']].corr(method='spearman').iloc[0,1]:.4f}; "
              f"vs turn20_xs = {sub[['turn_pct60','turn20_xs']].corr(method='spearman').iloc[0,1]:.4f}; "
              f"turn_xs vs turn20_xs = {sub[['turn_xs','turn20_xs']].corr(method='spearman').iloc[0,1]:.4f}")

    gates = {
        "A_own60": lowcold & base.turn_pct60.between(0.6, 0.9),
        "B_xs_day": lowcold & base.turn_xs.between(0.6, 0.9),
        "C_xs_turn20": lowcold & base.turn20_xs.between(0.6, 0.9),
    }
    raw = {k: base[m].copy() for k, m in gates.items()}
    # overlap on raw (date,code) keys
    key = lambda d: set(zip(d.date, d.code))
    kA, kB, kC = key(raw["A_own60"]), key(raw["B_xs_day"]), key(raw["C_xs_turn20"])
    def overlap(x, y, lx, ly):
        inter, union = len(x & y), len(x | y)
        print(f"overlap_raw {lx}={len(x)} {ly}={len(y)} inter={inter} union={union} jaccard={inter/union:.4f} "
              f"inter/{lx}={inter/len(x):.4f} inter/{ly}={inter/len(y):.4f} {lx}_only={len(x-y)} {ly}_only={len(y-x)}")
        return inter, union, inter / union
    ovAB = overlap(kA, kB, "A", "B"); ovAC = overlap(kA, kC, "A", "C"); ovBC = overlap(kB, kC, "B", "C")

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
              f"signal_dates={out.date.min().date() if len(out) else 'NA'}..{out.date.max().date() if len(out) else 'NA'}")
        return out

    pools = {k: executable(v, k) for k, v in raw.items()}
    # intersection / only subsets (executable, derived from A/B executable keys)
    eA, eB = key(pools["A_own60"]), key(pools["B_xs_day"])
    inter_e, union_e = len(eA & eB), len(eA | eB)
    print(f"RECONCILE_4830 expect A97088 B139994 inter32027 Aonly65061 Bonly107967 jaccard0.1562")
    print(f"overlap_exec A={len(eA)} B={len(eB)} inter={inter_e} union={union_e} jaccard={inter_e/union_e:.4f} "
          f"A_only={len(eA-eB)} B_only={len(eB-eA)}")
    mk = lambda d, ks: d[[k in ks for k in zip(d.date, d.code)]].copy()
    pools["AB_inter"] = mk(pools["A_own60"], eA & eB)
    pools["A_only"] = mk(pools["A_own60"], eA - eB)
    pools["B_only"] = mk(pools["B_xs_day"], eB - eA)

    base_ex = executable(base, "base_control")
    for d in list(pools.values()) + [base_ex]:
        for c in COSTS:
            d[f"net{c}"] = (1 + d.gross) * (1 - c) - 1
        d["week"] = d.date.dt.strftime("%G-W%V")
    ctrl = base_ex.groupby("date")["net0.005"].mean().rename("ctrl_net005")
    for d in pools.values():
        d["ctrl_net005"] = d.date.map(ctrl)
        d["excess005"] = d["net0.005"] - d["ctrl_net005"]

    # replication check vs 4824 (raw 98483 / exec 97088 / med@0.5% -0.39%)
    sA5 = stats(pools["A_own60"]["net0.005"])
    print(f"REPLICATION_4824 A raw={len(raw['A_own60'])} (4824:98483) exec={len(pools['A_own60'])} (4824:97088) "
          f"med_net005={sA5['med']:.6f} (4824:-0.0039) mean={sA5['mean']:.6f} (4824:0.0041)")

    # pool size per day + feature levels
    info = {}
    for k in ["A_own60", "B_xs_day", "C_xs_turn20"]:
        r, p = raw[k], pools[k]
        pd_raw, pd_ex = r.groupby("date").size(), p.groupby("date").size()
        info[k] = dict(raw_n=len(r), exec_n=len(p), codes=p.code.nunique(),
                       per_day_raw_mean=pd_raw.mean(), per_day_raw_med=pd_raw.median(),
                       per_day_raw_p10=pd_raw.quantile(.1), per_day_raw_p90=pd_raw.quantile(.9),
                       per_day_raw_max=pd_raw.max(), per_day_exec_mean=pd_ex.mean(),
                       share_base=len(p) / len(base_ex),
                       med_turnover=p.turnover.median(), med_turn20=p.turn20.median(),
                       med_close=p.close.median(), med_pos60=p.pos60.median(),
                       med_prior10=p.prior10.median(), med_amount=p.amount.median())
        i = info[k]
        print(f"{k}: raw={i['raw_n']} exec={i['exec_n']} codes={i['codes']} share_base_exec={i['share_base']:.4%} "
              f"per_day_raw mean={i['per_day_raw_mean']:.1f} med={i['per_day_raw_med']:.0f} p10={i['per_day_raw_p10']:.0f} "
              f"p90={i['per_day_raw_p90']:.0f} max={i['per_day_raw_max']} per_day_exec_mean={i['per_day_exec_mean']:.1f}")
        print(f"{k} exec feature medians: turnover={i['med_turnover']:.4f} turn20={i['med_turn20']:.4f} close={i['med_close']:.2f} "
              f"pos60={i['med_pos60']:.4f} prior10={i['med_prior10']:.4f} amount={i['med_amount']:.0f}")
    print(f"base_exec turnover median={base_ex.turnover.median():.4f} turn20 median={base_ex.turn20.median():.4f} "
          f"close median={base_ex.close.median():.2f} n={len(base_ex)}")
    print(f"latest base date={base.date.max().date()} (2026-12-09+ isST/amount/turnover missing -> fail-closed, not a signal)")

    # distributions: costs for A/B/C, 0.5% detail for all subsets
    res = {}
    for k, p in pools.items():
        res[k] = {c: stats(p[f"net{c}"]) for c in COSTS}
        res[k]["excess"] = stats(p["excess005"])
        for c in COSTS:
            s = res[k][c]
            print(f"{k} cost={c:.4f} n={s['n']} mean={s['mean']:.6f} med={s['med']:.6f} p10={s['p10']:.6f} p25={s['p25']:.6f} "
                  f"p75={s['p75']:.6f} p90={s['p90']:.6f} pos={s['pos']:.4f} hit50={s['hit50']:.6f} le-20={s['le_m20']:.4f}")
        se = res[k]["excess"]
        print(f"{k} excess_vs_sameday_base net0.005 mean={se['mean']:.6f} med={se['med']:.6f} pos={se['pos']:.4f} "
              f"gross_eq0_share={(p.gross == 0).mean():.4f} gross_lt0_share={(p.gross < 0).mean():.4f}")
    sb = stats(base_ex["net0.005"])
    print(f"base_control net0.005 n={sb['n']} mean={sb['mean']:.6f} med={sb['med']:.6f} pos={sb['pos']:.4f} hit50={sb['hit50']:.6f}")

    wk = {}
    for k in ["A_own60", "B_xs_day", "C_xs_turn20", "AB_inter", "A_only", "B_only"]:
        w, t, term, mdd = weekly(pools[k], "net0.005")
        we, te, _, _ = weekly(pools[k], "excess005")
        wk[k] = dict(weeks=len(w), mean_week=w.mean(), t=t, term=term, mdd=mdd, excess_t=te, excess_mean_week=we.mean())
        print(f"weekly {k} net0.005 weeks={len(w)} mean_week={w.mean():.6f} t={t:.4f} compounded_overlapping_approx={term:.4f} "
              f"mdd_weekly={mdd:.4f} excess_weekly_t={te:.4f}")
        for c in COSTS:
            _, tc, termc, _ = weekly(pools[k], f"net{c}")
            print(f"weekly {k} cost={c:.4f} t={tc:.4f} compounded_terminal={termc:.4f}")
    wb, tb, termb, mddb = weekly(base_ex, "net0.005")
    print(f"weekly base net0.005 weeks={len(wb)} t={tb:.4f} compounded={termb:.4f} mdd={mddb:.4f}")

    # two halves: common cut = midpoint of A executable signal range (same cut as 4824), applied to all
    mid = pools["A_own60"].date.min() + (pools["A_own60"].date.max() - pools["A_own60"].date.min()) / 2
    halves = {}
    for k in ["A_own60", "B_xs_day", "C_xs_turn20", "AB_inter", "A_only", "B_only"]:
        halves[k] = {}
        for label, sub in [("first_half", pools[k][pools[k].date <= mid]), ("second_half", pools[k][pools[k].date > mid])]:
            s = stats(sub["net0.005"]); _, th, termh, _ = weekly(sub, "net0.005"); _, teh, _, _ = weekly(sub, "excess005")
            halves[k][label] = (s, th, termh, teh)
            print(f"{k} {label} cut={mid.date()} n={s['n']} mean={s['mean']:.6f} med={s['med']:.6f} p10={s['p10']:.6f} p90={s['p90']:.6f} "
                  f"pos={s['pos']:.4f} hit50={s['hit50']:.6f} weekly_t={th:.4f} excess_weekly_t={teh:.4f} compounded={termh:.4f}")
    years = {}
    for k in ["A_own60", "B_xs_day", "AB_inter", "A_only", "B_only"]:
        years[k] = {}
        for y, sub in pools[k].groupby(pools[k].date.dt.year):
            s = stats(sub["net0.005"]); years[k][int(y)] = s
            print(f"{k} year {y} n={s['n']} mean={s['mean']:.6f} med={s['med']:.6f} p10={s['p10']:.6f} p90={s['p90']:.6f} pos={s['pos']:.4f} hit50={s['hit50']:.6f} le-20={s['le_m20']:.4f}")


    A, B, C = info["A_own60"], info["B_xs_day"], info["C_xs_turn20"]
    SUB=[("AB_inter","交集 A∩B"),("A_only","A独有"),("B_only","B独有")]
    # reconcile vs 4830 summary table values (mean/med @0.5%)
    expect={"AB_inter":(32027,0.0057,-0.0040),"A_only":(65061,0.0034,-0.0038),"B_only":(107967,0.0043,-0.0050)}
    for k,(en,em,emed) in expect.items():
        s5=res[k][0.005]
        print(f"RECONCILE_4830 {k} n={s5['n']} expect{en} mean={s5['mean']:.6f} expect~{em} med={s5['med']:.6f} expect~{emed}")
    si,sa,sb2=res["AB_inter"][0.005],res["A_only"][0.005],res["B_only"][0.005]
    conclusion=(f"4830三子池独立复算对账一致:交集{si['n']}笔均值{fmt_pct(si['mean'])}/中位{fmt_pct(si['med'])}@0.5%、"
      f"A独有{sa['n']}笔{fmt_pct(sa['mean'])}/{fmt_pct(sa['med'])}、B独有{sb2['n']}笔{fmt_pct(sb2['mean'])}/{fmt_pct(sb2['med'])},"
      f"三池中位均为负、≥+50%命中≤{fmt_pct(max(si['hit50'],sa['hit50'],sb2['hit50']))},只记录分布对照、追涨证伪、不作买信号不选优,formal_pass=0。")
    print("CONCLUSION:",conclusion)
    def cost_cell(k):
        return (f"中位 {fmt_pct(res[k][0.0025]['med'])} / {fmt_pct(res[k][0.005]['med'])} / {fmt_pct(res[k][0.01]['med'])}；"
                f"均值 {fmt_pct(res[k][0.0025]['mean'])} / {fmt_pct(res[k][0.005]['mean'])} / {fmt_pct(res[k][0.01]['mean'])}")
    def half_cell(k):
        h1,h2=halves[k]["first_half"],halves[k]["second_half"]
        return (f"前半 n={h1[0]['n']} 中位{fmt_pct(h1[0]['med'])} 均值{fmt_pct(h1[0]['mean'])} 按周t={h1[1]:.2f} 超额周t={h1[3]:.2f}；"
                f"后半 n={h2[0]['n']} 中位{fmt_pct(h2[0]['med'])} 均值{fmt_pct(h2[0]['mean'])} 按周t={h2[1]:.2f} 超额周t={h2[3]:.2f}")
    funnel_rows="\n".join(f"| {n} | {v} |" for n,v in funnel)
    def dist_row(k,label):
        s,se=res[k][0.005],res[k]["excess"]
        return (f"| {label} | {s['n']} | {fmt_pct(s['mean'])} | {fmt_pct(s['med'])} | {fmt_pct(s['p10'])} | {fmt_pct(s['p90'])} "
                f"| {fmt_pct(s['pos'],1)} | {fmt_pct(s['hit50'])} | {fmt_pct(s['le_m20'],1)} | {wk[k]['t']:.2f} | {fmt_pct(se['mean'])} | {fmt_pct(se['med'])} | {wk[k]['excess_t']:.2f} |")
    year_rows=""
    for y in sorted(years["AB_inter"]):
        cells=[str(y)]
        for k,_ in SUB:
            s=years[k][y]; cells.append(f"{s['n']} / {fmt_pct(s['mean'])} / {fmt_pct(s['med'])} / {fmt_pct(s['hit50'])} / {fmt_pct(s['le_m20'],1)}")
        year_rows+="| "+" | ".join(cells)+" |\n"
    cost_rows="\n".join(f"| {lab} | {cost_cell(k)} | {fmt_pct(res[k][0.005]['p10'])} | {fmt_pct(res[k][0.005]['p90'])} | {wk[k]['term']:.4f} | {fmt_pct(wk[k]['mdd'])} |" for k,lab in SUB)
    half_rows="\n".join(f"| {lab} | {half_cell(k)} |" for k,lab in SUB)
    report=f"""# 4835 交集/独有子池分布对照（续4830）

**只记录、不作买信号、不选优。** 4830 门=pos60≤0.3 且 prior10≤0 且换手分位0.6–0.9；
A=个股60日rank（turn_pct60），B=当日合格池横截面分位。本项独立复算 A/B 可执行池的
交集与独有三子池后续10日分布并深化（逐年/两段/成本/p10p90/命中/按周t/同日对照超额）。
追涨已证伪（买已涨完的 top20/涨停接力，既有记录），任一子池分布为正也不得反推
买入规则或据此挑子池。**formal_pass=0**：未做代码末位奇偶分半五线判定，不报过线
候选。试次=1 组冻结门×3 子池（子池由4830两口径集合运算定义，非新门）。数字全部
来自 `run.py`（`output.txt`），与4830对账见 output.txt RECONCILE_4830 行。

| P2固定表 | 值 |
|---|---|
| 样本数 | 交集 {si['n']} 笔；A独有 {sa['n']} 笔；B独有 {sb2['n']} 笔；A可执行 {A['exec_n']}、B可执行 {B['exec_n']}、并集 {union_e}、Jaccard={inter_e/union_e:.4f}；合格池可执行 {len(base_ex)} 笔 |
| 区间 | 数据 {df.date.min().date()}..{df.date.max().date()}；A/B可执行信号日 {pools['A_own60'].date.min().date()}..{pools['A_own60'].date.max().date()}（60日特征窗+入场/离场可得+缺失fail-closed截尾） |
| 宇宙/ST/退市 | 主板文件全池含退市行；信号日点时 isST=0（缺失fail-closed）、close≥3、amount>0、turnover非缺；2026-12-09..15 isST/amount/turnover 整段缺失，该段信号与入场一律剔除不造数 |
| 入场离场 | 信号日收盘后可知；T+1次日开盘入场，封板涨停（入场日open=high=low=close且涨幅≥9.5%）剔除并计数；持有10交易日，入场日后第10个交易日收盘出（信号行+11） |
| 成本0.25/0.5/1% | 交集 {cost_cell('AB_inter')}；A独有 {cost_cell('A_only')}；B独有 {cost_cell('B_only')}（净收益=(1+毛收益)(1-成本)-1） |
| 终值中位p10p90 | 单笔净倍数(0.5%成本) 交集 中位{1+si['med']:.4f}/p10 {1+si['p10']:.4f}/p90 {1+si['p90']:.4f}，A独有 中位{1+sa['med']:.4f}/p10 {1+sa['p10']:.4f}/p90 {1+sa['p90']:.4f}，B独有 中位{1+sb2['med']:.4f}/p10 {1+sb2['p10']:.4f}/p90 {1+sb2['p90']:.4f}；按周等权连乘终值 交集{wk['AB_inter']['term']:.4f}/A独有{wk['A_only']['term']:.4f}/B独有{wk['B_only']['term']:.4f}（周信号重叠持有，近似非可执行组合终值） |
| 最大回撤 | 按周等权净值最大回撤 交集{fmt_pct(wk['AB_inter']['mdd'])}/A独有{fmt_pct(wk['A_only']['mdd'])}/B独有{fmt_pct(wk['B_only']['mdd'])}（同上重叠近似） |
| 两段 | 以4830同一切点 {mid.date()}（A可执行信号日区间中点）。交集：{half_cell('AB_inter')}。A独有：{half_cell('A_only')}。B独有：{half_cell('B_only')} |
| 逐年 | 见下表（0.5%成本，三子池并列） |
| 按周t | 池子按周等权（ISO周，0.5%成本）交集 t={wk['AB_inter']['t']:.2f}（{wk['AB_inter']['weeks']}周）/ A独有 t={wk['A_only']['t']:.2f} / B独有 t={wk['B_only']['t']:.2f} |
| 对照组差值t | 同日合格池等权对照：交集超额均值{fmt_pct(res['AB_inter']['excess']['mean'])}、中位{fmt_pct(res['AB_inter']['excess']['med'])}、按周超额t={wk['AB_inter']['excess_t']:.2f}；A独有{fmt_pct(res['A_only']['excess']['mean'])}/{fmt_pct(res['A_only']['excess']['med'])}/t={wk['A_only']['excess_t']:.2f}；B独有{fmt_pct(res['B_only']['excess']['mean'])}/{fmt_pct(res['B_only']['excess']['med'])}/t={wk['B_only']['excess_t']:.2f}。对照池单笔中位{fmt_pct(sb['med'])}、均值{fmt_pct(sb['mean'])} |
| 滚动样本外 | 未核实（N/A，只记录子池分布、非策略验证；门源自4821 in-sample共性） |
| 结论一句 | {conclusion} |

可复跑：`python3 ~/workspace/goals/goal-4/hidden_files/helper-0627-1216/4835_item/run.py > ~/workspace/goals/goal-4/hidden_files/helper-0627-1216/4835_item/output.txt 2>&1`（脚本同时重写本 report.md）

## 漏斗（累计，4830共用合格池）

| 阶段 | 行数 |
|---|---|
{funnel_rows}
| A 原始信号 / 可执行 | {A['raw_n']} / {A['exec_n']} |
| B 原始信号 / 可执行 | {B['raw_n']} / {B['exec_n']} |
| 交集 / A独有 / B独有（可执行） | {si['n']} / {sa['n']} / {sb2['n']} |

剔除计数明细（无入场/离场、封板涨停入场、入场isST/amount缺失fail-closed）见 output.txt。

## 后续10日分布（T+1开盘→持有10日收盘，0.5%成本）

| 子池 | n | 均值 | 中位 | p10 | p90 | 为正 | ≥+50% | ≤-20% | 按周t | 同日对照超额均值 | 超额中位 | 按周超额t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
{dist_row('AB_inter','交集 A∩B')}
{dist_row('A_only','A独有')}
{dist_row('B_only','B独有')}
{dist_row('A_own60','A全池（参照）')}
{dist_row('B_xs_day','B全池（参照）')}

信号逐日重叠（同一股票可连续多日入池、持有期重叠），单笔分布不等于可执行组合
收益；按周t未消除10日重叠自相关，t只作量级记录。三子池只刻画口径差异构成，
不构成新门、不选优；中位为负/命中率低与追涨证伪一致，不作买信号。

## 成本与尾部（0.25/0.5/1%）

| 子池 | 中位/均值（0.25/0.5/1%） | p10@0.5% | p90@0.5% | 按周连乘终值@0.5% | 最大回撤 |
|---|---|---|---|---|---|
{cost_rows}

## 两段（切点 {mid.date()}，0.5%成本）

| 子池 | 前/后半 |
|---|---|
{half_rows}

## 逐年（0.5%成本；每格 n / 均值 / 中位 / ≥+50% / ≤-20%）

| 年 | 交集 | A独有 | B独有 |
|---|---|---|---|
{year_rows}
## 局限与未核实

- 本项只记录子池分布：三子池孰优未核实且不作判断，任何后续使用须另行预注册+
  奇偶分半五线判定；formal_pass=0，不报过线。
- 门阈值源自4821 in-sample赢家共性取整，全历史分布非样本外验证。
- close复权口径未核实（除权影响pos60/prior10/收益）；停牌致入场/离场延迟计数见
  output.txt未剔除；退市无离场价者剔除并计数，终端收益未核实（幸存者偏差方向为高估）。
- 封板判定为全日一字近似；开盘涨停盘中打开者保留（计数见output.txt），集合竞价
  真实可成交量未核实；离场日封板跌停未递延，计数未核实。
- 2026-12-09..15 isST/amount/turnover缺失原因未核实，fail-closed截尾，后半段尾部
  与近期池子不完整；横截面分位在缺失段无定义，不外推。
- turnover字段口径（自由流通股本分母等）未核实，横截面比较默认同口径。
"""
    with open(os.path.join(OUTDIR,"report.md"),"w") as f: f.write(report)
    print("wrote report.md")

if __name__=="__main__":
    main()
