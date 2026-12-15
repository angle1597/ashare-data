#!/usr/bin/env python3
"""4800: 涨停次日开盘买入可成交率与后续5日净收益 (追涨证伪口径复核).

规则(1条主规则, 无参数搜索):
  信号日 t: 主板, 时点 isST==0, close/prev_close>=1.098, t<=2026-12-08
            (isST 自 2026-12-09 全缺失, fail-closed 截止信号)
  入场: t 的下一交易行(t+1)开盘买入; 若 t+1 一字板
        (open/prev_close>=1.098 且 high==low) 或 volume<=0/缺失 -> 买不进
  离场: 入场后第5个交易行收盘卖(entry+5 close, T+1可执行);
        离场日一字跌停(close/prev_close<=0.902 且 high==low)顺延至下一行, 上限+10行
  成本: 0.25%/0.5%/1% 乘性扣除 net=(1+gross)*(1-c)-1
对照: 同入场日主板非ST等权(open->entry+5 close, 无成本)事件匹配 + 同期随机单票
组合层: 单票非重叠顺序交易(入场日>上一笔离场日才开新仓), 每入场日随机抽1只, 200种子
五线: 中位>1.44 / 两段均>1 / p10>1 / 随机增量>0.2 / 重抽p10>1; 再做代码末位奇偶分半
"""
import numpy as np
import pandas as pd

DATA = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
SIGNAL_CUTOFF = pd.Timestamp("2026-12-08")
COSTS = [0.0025, 0.005, 0.01]
rng_global = np.random.default_rng(4800)


def tstat(x):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) < 3 or x.std(ddof=1) == 0:
        return float("nan"), len(x)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))), len(x)


def fmt(x, nd=4):
    return "nan" if x is None or not np.isfinite(x) else f"{x:.{nd}f}"


def main():
    df = pd.read_csv(DATA, dtype={"code": str})
    df["code"] = df["code"].str.zfill(6)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["code", "date"]).reset_index(drop=True)
    print(f"data rows={len(df)} codes={df.code.nunique()} date {df.date.min().date()}..{df.date.max().date()}")
    isst_by_date = df.groupby("date")["isST"].apply(lambda s: s.notna().mean())
    last_isst = isst_by_date[isst_by_date > 0].index.max()
    print(f"isST last date with any non-null: {last_isst.date()}; "
          f"rows after signal cutoff {SIGNAL_CUTOFF.date()}: {(df.date > SIGNAL_CUTOFF).sum()}, "
          f"isST non-null among them: {df.loc[df.date > SIGNAL_CUTOFF, 'isST'].notna().sum()}")

    g = df.groupby("code", sort=False)
    df["pos_in_code"] = g.cumcount()
    df["code_len"] = g["date"].transform("size")
    # control-pool forward return: open today -> close 5 rows later (same code)
    df["close_p5"] = g["close"].shift(-5)
    df["ctrl_ret"] = df["close_p5"] / df["open"] - 1.0

    valid_px = (df["prev_close"] > 0) & (df["close"] > 0)
    limit_up = valid_px & (df["close"] / df["prev_close"] >= 1.098)
    in_window = df["date"] <= SIGNAL_CUTOFF
    n_lu_all = int((limit_up & in_window).sum())
    n_lu_st = int((limit_up & in_window & (df["isST"] == 1)).sum())
    n_lu_isst_nan = int((limit_up & in_window & df["isST"].isna()).sum())
    sig = df[limit_up & in_window & (df["isST"] == 0)].copy()
    print("\n== funnel ==")
    print(f"limit-up rows in window (all): {n_lu_all}")
    print(f"  excluded ST (isST==1): {n_lu_st}; excluded isST NaN: {n_lu_isst_nan}")
    print(f"signal limit-ups (non-ST): {len(sig)}")

    # arrays for per-code row access
    arr = {c: df[c].to_numpy() for c in
           ["date", "open", "high", "low", "close", "prev_close", "volume", "amount"]}
    code_arr = df["code"].to_numpy()
    # start index of each code block
    starts = {}
    for i, c in enumerate(code_arr):
        if c not in starts:
            starts[c] = i

    rows = []
    n_no_next = n_oneword = n_novol = n_no_exit = 0
    for idx, r in sig.iterrows():
        start = starts[r["code"]]
        p = int(r["pos_in_code"])
        clen = int(r["code_len"])
        if p + 1 >= clen:
            n_no_next += 1
            continue
        e = start + p + 1  # entry row
        e_open, e_prev = arr["open"][e], arr["prev_close"][e]
        one_word = (e_prev > 0 and e_open / e_prev >= 1.098
                    and arr["high"][e] == arr["low"][e])
        vol = arr["volume"][e]
        if one_word:
            n_oneword += 1
            rows.append(dict(code=r["code"], signal_date=r["date"],
                             entry_date=pd.Timestamp(arr["date"][e]),
                             status="one_word", sig_close=r["close"]))
            continue
        if not np.isfinite(vol) or vol <= 0 or not np.isfinite(e_open) or e_open <= 0:
            n_novol += 1
            rows.append(dict(code=r["code"], signal_date=r["date"],
                             entry_date=pd.Timestamp(arr["date"][e]),
                             status="no_volume", sig_close=r["close"]))
            continue
        # exit: entry+5 rows, defer sealed limit-down
        xp = p + 1 + 5
        defer = 0
        while xp < clen and defer <= 10:
            x = start + xp
            sealed_down = (arr["prev_close"][x] > 0
                           and arr["close"][x] / arr["prev_close"][x] <= 0.902
                           and arr["high"][x] == arr["low"][x])
            if sealed_down:
                xp += 1
                defer += 1
            else:
                break
        if xp >= clen:
            n_no_exit += 1
            rows.append(dict(code=r["code"], signal_date=r["date"],
                             entry_date=pd.Timestamp(arr["date"][e]),
                             status="no_exit", sig_close=r["close"]))
            continue
        x = start + xp
        # alt exit entry+4 (5th day counting entry) for ambiguity check
        alt_close = arr["close"][start + p + 5] if p + 5 < clen else np.nan
        # max close during hold (entry..exit) for +50% hit check
        hold_closes = arr["close"][e:x + 1]
        rows.append(dict(
            code=r["code"], signal_date=r["date"],
            entry_date=pd.Timestamp(arr["date"][e]),
            exit_date=pd.Timestamp(arr["date"][x]),
            status="tradable", sig_close=r["close"],
            entry_open=e_open, entry_gap=e_open / e_prev - 1.0 if e_prev > 0 else np.nan,
            exit_close=arr["close"][x], defer=defer,
            gross=arr["close"][x] / e_open - 1.0,
            gross_alt4=alt_close / e_open - 1.0 if np.isfinite(alt_close) else np.nan,
            max_hold_ret=np.nanmax(hold_closes) / e_open - 1.0,
        ))
    ev_all = pd.DataFrame(rows)
    ev = ev_all[ev_all.status == "tradable"].copy()
    n_with_next = len(sig) - n_no_next
    print(f"no next row: {n_no_next}")
    print(f"with next row: {n_with_next}")
    print(f"  one-word next day (unbuyable): {n_oneword} = {n_oneword/n_with_next:.4%} of with-next")
    print(f"  no volume/invalid open: {n_novol}")
    print(f"  tradable but no exit row: {n_no_exit}")
    print(f"final tradable events with exit: {len(ev)} = {len(ev)/n_with_next:.4%} of with-next, "
          f"{len(ev)/len(sig):.4%} of signals")
    print(f"exit deferrals (sealed limit-down): events>0: {(ev.defer>0).sum()}, total days {int(ev.defer.sum())}")
    print(f"entry dates {ev.entry_date.min().date()}..{ev.entry_date.max().date()}, "
          f"independent entry days {ev.entry_date.nunique()}, codes {ev.code.nunique()}")

    for c in COSTS:
        ev[f"net_{c}"] = (1 + ev["gross"]) * (1 - c) - 1
    ev["net_alt4_005"] = (1 + ev["gross_alt4"]) * (1 - 0.005) - 1

    # ---- control: same-entry-day equal weight (non-ST; NaN isST tail included, counted) ----
    ctrl_pool_df = df[((df["isST"] == 0) | df["isST"].isna())
                      & (df["open"] > 0) & df["ctrl_ret"].notna()].copy()
    ctrl_mean = ctrl_pool_df.groupby("date")["ctrl_ret"].mean()
    ev["ctrl"] = ev["entry_date"].map(ctrl_mean)
    print(f"control pool rows={len(ctrl_pool_df)} (isST NaN rows among them: "
          f"{int(ctrl_pool_df['isST'].isna().sum())}); events with control: {ev['ctrl'].notna().sum()}/{len(ev)}")
    ctrl_by_date = {d: s.to_numpy() for d, s in ctrl_pool_df.groupby("date")["ctrl_ret"]}
    ctrl_pool_df["parity"] = ctrl_pool_df["code"].str[-1].astype(int) % 2
    ctrl_by_date_par = {(d, p): s.to_numpy()
                        for (d, p), s in ctrl_pool_df.groupby(["date", "parity"])["ctrl_ret"]}

    def event_stats(sub, label):
        print(f"\n-- event stats: {label} n={len(sub)} --")
        if len(sub) == 0:
            return
        for c in COSTS:
            s = sub[f"net_{c}"]
            print(f"cost {c:.4f}: mean {fmt(s.mean())} median {fmt(s.median())} "
                  f"win {fmt((s>0).mean())} p10 {fmt(s.quantile(0.10))} p90 {fmt(s.quantile(0.90))}")
        print(f"gross mean {fmt(sub.gross.mean())} median {fmt(sub.gross.median())}; "
              f"alt exit entry+4 net0.5% mean {fmt(sub.net_alt4_005.mean())} median {fmt(sub.net_alt4_005.median())}")
        print(f"+50% hit by exit close: {(sub.gross>=0.5).sum()}/{len(sub)}={fmt((sub.gross>=0.5).mean())}; "
              f"max-hold-close +50% hit: {(sub.max_hold_ret>=0.5).sum()}/{len(sub)}={fmt((sub.max_hold_ret>=0.5).mean())}")
        d = sub["net_0.005"] - sub["ctrl"]
        print(f"control same-day EW mean {fmt(sub.ctrl.mean())} median {fmt(sub.ctrl.median())}; "
              f"excess net0.5%-ctrl mean {fmt(d.mean())} median {fmt(d.median())} win {fmt((d>0).mean())}")

    event_stats(ev, "all tradable")

    # one-word rate by year + tradable return by year / segment
    ev_all["entry_year"] = pd.to_datetime(ev_all["entry_date"]).dt.year
    print("\n-- one-word rate by entry year --")
    for y, sub in ev_all.groupby("entry_year"):
        ow = (sub.status == "one_word").sum()
        print(f"{y}: with-next {len(sub)} one-word {ow} rate {ow/len(sub):.4%} tradable-final {(sub.status=='tradable').sum()}")
    ev["entry_year"] = ev["entry_date"].dt.year
    print("\n-- event net0.5% by entry year --")
    for y, sub in ev.groupby("entry_year"):
        print(f"{y}: n={len(sub)} mean {fmt(sub['net_0.005'].mean())} median {fmt(sub['net_0.005'].median())} "
              f"win {fmt((sub['net_0.005']>0).mean())} ctrl_mean {fmt(sub.ctrl.mean())} "
              f"excess_mean {fmt((sub['net_0.005']-sub.ctrl).mean())}")
    seg_cut = pd.Timestamp("2025-01-01")
    print("\n-- two segments (data starts 2023-12, so 2023-24 / 2025-26) --")
    for lab, sub in [("seg1 entry<2025-01-01", ev[ev.entry_date < seg_cut]),
                     ("seg2 entry>=2025-01-01", ev[ev.entry_date >= seg_cut])]:
        print(f"{lab}: n={len(sub)} net0.5% mean {fmt(sub['net_0.005'].mean())} median {fmt(sub['net_0.005'].median())} "
              f"win {fmt((sub['net_0.005']>0).mean())} excess_mean {fmt((sub['net_0.005']-sub.ctrl).mean())}")

    # entry-gap buckets (descriptive only, not a searched rule)
    print(f"\nentry_gap NaN events: {int(ev.entry_gap.isna().sum())} (excluded from gap buckets below)")
    print("-- entry gap buckets (descriptive) --")
    bins = [(-9, 0), (0, 0.03), (0.03, 0.06), (0.06, 0.098), (0.098, 9)]
    for lo, hi in bins:
        sub = ev[(ev.entry_gap >= lo) & (ev.entry_gap < hi)]
        if len(sub):
            print(f"gap [{lo},{hi}): n={len(sub)} share {len(sub)/len(ev):.4%} net0.5% mean {fmt(sub['net_0.005'].mean())} "
                  f"median {fmt(sub['net_0.005'].median())} win {fmt((sub['net_0.005']>0).mean())}")
    # price>=3 sensitivity (standing discipline)
    event_stats(ev[ev.sig_close >= 3], "sensitivity sig_close>=3")
    print(f"sig_close<3 events: {(ev.sig_close<3).sum()}")

    # weekly t
    ev["week"] = ev["entry_date"].dt.strftime("%G-W%V")
    wk = ev.groupby("week").agg(net=("net_0.005", "mean"), ctrl=("ctrl", "mean"), n=("net_0.005", "size"))
    wk["diff"] = wk["net"] - wk["ctrl"]
    t_net, nw = tstat(wk["net"])
    t_diff, _ = tstat(wk["diff"])
    print(f"\nweekly: weeks={nw} weekly net0.5% mean {fmt(wk.net.mean())} t_vs0 {fmt(t_net,3)}; "
          f"weekly excess vs EW mean {fmt(wk['diff'].mean())} t {fmt(t_diff,3)}")

    # ---- portfolio layer: single-stock non-overlapping sequential, 200 seeds ----
    def portfolio(sub, ctrl_map, label, seeds=200):
        by_date = {d: s for d, s in sub.groupby("entry_date")}
        dates = sorted(by_date)
        term = {c: [] for c in COSTS}
        seg_term = {1: [], 2: []}
        rand_term, maxdds, ntrades = [], [], []
        median_seed_trades = None
        all_seed = []
        for seed in range(seeds):
            rng = np.random.default_rng(10000 + seed)
            last_exit = pd.Timestamp.min
            picks = []
            for d in dates:
                if d > last_exit:
                    cand = by_date[d]
                    pick = cand.iloc[rng.integers(len(cand))]
                    picks.append(pick)
                    last_exit = pick["exit_date"]
            picks = pd.DataFrame(picks)
            all_seed.append(picks)
            ntrades.append(len(picks))
            for c in COSTS:
                term[c].append(float(np.prod(1 + picks[f"net_{c}"])))
            for s_i, mask in [(1, picks.entry_date < seg_cut), (2, picks.entry_date >= seg_cut)]:
                seg_term[s_i].append(float(np.prod(1 + picks.loc[mask, "net_0.005"])) if mask.any() else np.nan)
            eq = np.cumprod(1 + picks["net_0.005"].to_numpy())
            peak = np.maximum.accumulate(eq)
            maxdds.append(float(np.min(eq / peak - 1)))
            # paired random same entry dates
            rrets = []
            for d in picks["entry_date"]:
                pool = ctrl_map.get(d)
                if pool is not None and len(pool):
                    rrets.append(pool[rng.integers(len(pool))])
            rand_term.append(float(np.prod((1 + np.array(rrets)) * (1 - 0.005))) if rrets else np.nan)
        term05 = np.array(term[0.005])
        med_seed = int(np.argsort(term05)[len(term05) // 2])
        median_seed_trades = all_seed[med_seed]
        # bootstrap resample of median-seed trades
        rngb = np.random.default_rng(777)
        tr = median_seed_trades["net_0.005"].to_numpy()
        boots = np.prod(1 + rngb.choice(tr, size=(2000, len(tr)), replace=True), axis=1)
        rand_med = float(np.nanmedian(rand_term))
        incr = float(np.median(term05) - rand_med)
        lines = {
            "median>1.44": bool(np.median(term05) > 1.44),
            "both_segments>1": bool(np.nanmedian(seg_term[1]) > 1 and np.nanmedian(seg_term[2]) > 1),
            "p10>1": bool(np.quantile(term05, 0.10) > 1),
            "random_increment>0.2": bool(incr > 0.2),
            "bootstrap_p10>1": bool(np.quantile(boots, 0.10) > 1),
        }
        print(f"\n-- portfolio single-stock non-overlap: {label} --")
        print(f"trades/seed median {np.median(ntrades):.0f} (min {min(ntrades)} max {max(ntrades)}), seeds {seeds}")
        for c in COSTS:
            a = np.array(term[c])
            print(f"cost {c:.4f}: terminal median {fmt(np.median(a))} p10 {fmt(np.quantile(a,0.10))} p90 {fmt(np.quantile(a,0.90))}")
        print(f"maxDD per seed median {fmt(np.median(maxdds))} p10 {fmt(np.quantile(maxdds,0.10))}")
        print(f"segment terminals net0.5% median: seg1 {fmt(np.nanmedian(seg_term[1]))} seg2 {fmt(np.nanmedian(seg_term[2]))}")
        print(f"random same-date terminal median {fmt(rand_med)}; increment {fmt(incr)}")
        print(f"bootstrap(2000, median-seed trades n={len(tr)}) terminal p10 {fmt(np.quantile(boots,0.10))} median {fmt(np.median(boots))}")
        print(f"five lines: {lines} -> {sum(lines.values())}/5")
        return lines

    lines_all = portfolio(ev, ctrl_by_date, "all")
    ev["parity"] = ev["code"].str[-1].astype(int) % 2
    lines_par = {}
    for par, lab in [(1, "odd last digit"), (0, "even last digit")]:
        sub = ev[ev.parity == par]
        cmap = {d: ctrl_by_date_par.get((d, par), np.array([])) for d in sub.entry_date.unique()}
        event_stats(sub, f"split-half {lab}")
        lines_par[par] = portfolio(sub, cmap, f"split-half {lab}")

    formal = int(all(lines_all.values()) and all(all(v.values()) for v in lines_par.values()))
    print(f"\nformal_pass={formal} (requires five lines all + both parity halves 5/5)")
    print("trials: 1 primary rule; gap buckets + price>=3 are descriptive sensitivities, not searched rules")


if __name__ == "__main__":
    main()
