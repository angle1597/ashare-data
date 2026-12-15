#!/usr/bin/env python3
"""4801 跌停板次日反抽: 跌停后第2日开盘买入(能成交才算)持5日净收益, 只记录.
机制先行: 跌停日恐慌盘/强制卖出(融资/止损/赎回)把价格压到跌停, 次日若卖压衰竭,
抄底/做市买方进场可反抽; 反面: 跌停多为重大利空/退市风险的信息定价, 次日继续
跌停的逆向选择同样强. 本项只测净效应与左尾, 不预设方向.
口径冻结:
- 信号日 T: isST==0(点时), close/prev_close<=0.902 (主板10%跌停近似, 剔ST后).
  isST缺失日 fail-closed 整日无信号; 无价格下限过滤(保留退市风险票, 与纪律池不同, 明示).
- 入场: T的下一全局交易日开盘买; 入场行缺失(停牌/消失)计数剔除; 入场日 isST 缺失
  fail-closed 剔除计数; 一字跌停(open/prev_close<=0.902 且 high==low)买不进剔除计数.
- 离场: T+5 交易日收盘卖(入场日至离场日含5个交易日, T+1可卖约束自动满足);
  离场日一字跌停卖不掉则逐日递延至首个非一字跌停行收盘(上限T+15), 递延计数;
  窗口内无行/始终一字跌停计数剔除(不编造-100%).
- 成本: 毛收益-0.25/0.5/1%(往返总成本口径, 与既往helper一致).
- 对照: 同信号日 isST==0 且非跌停的全部股票, 同入场/离场日, 入场一字涨停剔除,
  离场行缺失/一字跌停剔除计数, 等权日均; 差值=事件日均-对照日均.
- 按周t: 日均净@0.5%按ISO周取均值后的 naive t(重叠/同码重复未修正).
- 两段: A 信号日<2026-01-01, B >=2026-01-01.
formal_pass默认0; 本项为单笔5日事件研究, 非组合终值.
"""
import hashlib
import numpy as np
import pandas as pd

PATH = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"

h = hashlib.sha256()
with open(PATH, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h.update(chunk)
print(f"[manifest] file={PATH} sha256={h.hexdigest()} trial=1(单口径,无扫参)")

df = pd.read_csv(PATH, dtype={"code": str})
df["date"] = pd.to_datetime(df["date"])
df = df.sort_values(["code", "date"]).reset_index(drop=True)
print(f"[funnel] rows={len(df)} codes={df.code.nunique()} dates={df.date.nunique()} "
      f"range={df.date.min().date()}..{df.date.max().date()} dup_code_date={df.duplicated(['code','date']).sum()}")
print(f"[funnel] isST_missing_rows={df.isST.isna().sum()} isST1_rows={(df.isST==1).sum()} "
      f"isST0_rows={(df.isST==0).sum()}")
miss_dates = sorted(df.loc[df.isST.isna(), "date"].dt.date.unique())
print(f"[funnel] isST_missing_dates={[str(d) for d in miss_dates]}")

cal = np.array(sorted(df.date.unique()))
cal_idx = {d: i for i, d in enumerate(cal)}
df["didx"] = df["date"].map(cal_idx)
# (code, didx) -> row position
key = pd.MultiIndex.from_frame(df[["code", "didx"]])
pos_of = pd.Series(np.arange(len(df)), index=key)

def lookup(codes, didxs):
    """Return positional index array (-1 if missing) for (code,didx) pairs."""
    idx = pd.MultiIndex.from_arrays([codes, didxs])
    return pos_of.reindex(idx).fillna(-1).astype(int).to_numpy()

df["ret_close"] = df["close"] / df["prev_close"] - 1
df["is_limit_down"] = (df["close"] / df["prev_close"] <= 0.902) & (df["prev_close"] > 0)
df["one_word_down"] = (df["open"] / df["prev_close"] <= 0.902) & (df["high"] == df["low"]) & (df["prev_close"] > 0)
df["one_word_up"] = (df["open"] / df["prev_close"] >= 1.098) & (df["high"] == df["low"]) & (df["prev_close"] > 0)

sig = df[(df.isST == 0) & df.is_limit_down].copy()
print(f"[funnel] limit_down_signals_isST0={len(sig)} codes={sig.code.nunique()} "
      f"signal_dates={sig.date.nunique()} range={sig.date.min().date()}..{sig.date.max().date()}")
print(f"[funnel] limit_down_isST1_excluded={((df.isST==1)&df.is_limit_down).sum()} "
      f"limit_down_isSTmissing_excluded={(df.isST.isna()&df.is_limit_down).sum()}")

# ---- entry T+1 ----
sig["entry_didx"] = sig["didx"] + 1
sig["exit_didx"] = sig["didx"] + 5
in_cal = sig["entry_didx"] < len(cal)
print(f"[funnel] entry_beyond_calendar={int((~in_cal).sum())}")
sig = sig[in_cal].copy()
ep = lookup(sig.code.to_numpy(), sig.entry_didx.to_numpy())
sig["entry_pos"] = ep
print(f"[funnel] entry_row_missing_suspension_or_gone={int((ep<0).sum())} "
      f"({(ep<0).mean()*100:.4f}% of signals in calendar)")
sig = sig[ep >= 0].copy(); ep = sig.entry_pos.to_numpy()
sig["entry_date"] = df["date"].to_numpy()[ep]
sig["entry_open"] = df["open"].to_numpy()[ep]
sig["entry_prev_close"] = df["prev_close"].to_numpy()[ep]
sig["entry_isST"] = df["isST"].to_numpy()[ep]
sig["entry_one_word_down"] = df["one_word_down"].to_numpy()[ep]
sig["entry_gap"] = sig["entry_open"] / sig["entry_prev_close"] - 1
n0 = len(sig)
sig = sig[sig.entry_isST.notna()].copy()
print(f"[funnel] entry_isST_missing_failclosed_excluded={n0-len(sig)}")
n0 = len(sig)
sig = sig[~sig.entry_one_word_down].copy()
print(f"[funnel] entry_one_word_limit_down_unfillable_excluded={n0-len(sig)} "
      f"({(n0-len(sig))/max(n0,1)*100:.4f}% of entry rows present)")
print(f"[entry_gap] n={len(sig)} mean={sig.entry_gap.mean()*100:.4f}% median={sig.entry_gap.median()*100:.4f}% "
      f"p10={sig.entry_gap.quantile(.1)*100:.4f}% p90={sig.entry_gap.quantile(.9)*100:.4f}% "
      f"gap<=-9%:{(sig.entry_gap<=-0.09).mean()*100:.4f}% gap>=9%:{(sig.entry_gap>=0.09).mean()*100:.4f}%")

# ---- exit T+5 with deferral past one-word limit-down ----
codes = sig.code.to_numpy(); exit_didx = sig.exit_didx.to_numpy()
exit_close = np.full(len(sig), np.nan); exit_pos = np.full(len(sig), -1)
deferred = np.zeros(len(sig), dtype=int); exit_missing = np.zeros(len(sig), dtype=bool)
for k in range(0, 11):  # T+5 .. T+15
    todo = np.isnan(exit_close) & (exit_didx + k < len(cal))
    if not todo.any():
        break
    p = lookup(codes[todo], exit_didx[todo] + k)
    idxs = np.where(todo)[0]
    ok = p >= 0
    if ok.any():
        owd = df["one_word_down"].to_numpy()[p[ok]]
        sellable = ~owd
        sel = idxs[ok][sellable]
        exit_close[sel] = df["close"].to_numpy()[p[ok][sellable]]
        exit_pos[sel] = p[ok][sellable]
        deferred[sel] = k
    # row missing at T+5+k: keep trying later days (suspension), counted below
sig["exit_close"] = exit_close; sig["exit_pos"] = exit_pos; sig["defer_days"] = deferred
n0 = len(sig)
sig = sig[sig.exit_close.notna()].copy()
print(f"[funnel] exit_no_sellable_row_by_T15_excluded={n0-len(sig)} "
      f"({(n0-len(sig))/max(n0,1)*100:.4f}% of fillable entries)")
print(f"[funnel] exit_deferred_past_one_word_down={(sig.defer_days>0).sum()} "
      f"max_defer={sig.defer_days.max()} tradable_events={len(sig)} codes={sig.code.nunique()} "
      f"entry_dates={sig.entry_date.nunique()} entry_range={sig.entry_date.min().date()}..{sig.entry_date.max().date()}")

sig["gross"] = sig["exit_close"] / sig["entry_open"] - 1
for c in (0.0025, 0.005, 0.01):
    sig[f"net_{c}"] = sig["gross"] - c

# ---- holding-period subsequent limit-down / disappearance ----
# rows entry_didx..exit_didx(=signal+5) inclusive; count limit-down closes & missing dates
sub_ld = np.zeros(len(sig), dtype=int); miss_days = np.zeros(len(sig), dtype=int)
entry_day_ld = np.zeros(len(sig), dtype=bool)
scodes = sig.code.to_numpy(); sdidx = sig.didx.to_numpy()
for k in range(1, 6):
    p = lookup(scodes, sdidx + k)
    miss_days += (p < 0)
    ok = p >= 0
    ld = np.zeros(len(sig), dtype=bool)
    ld[ok] = df["is_limit_down"].to_numpy()[p[ok]]
    sub_ld += ld
    if k == 1:
        entry_day_ld = ld
sig["sub_ld_days"] = sub_ld; sig["miss_days_hold"] = miss_days
print(f"[risk] entry_day_close_limit_down_again={entry_day_ld.sum()} ({entry_day_ld.mean()*100:.4f}%)")
print(f"[risk] any_limit_down_in_hold_entry_to_T5={(sub_ld>0).sum()} ({(sub_ld>0).mean()*100:.4f}%) "
      f">=2_limit_down_days={(sub_ld>=2).sum()} ({(sub_ld>=2).mean()*100:.4f}%) "
      f"mean_ld_days={sub_ld.mean():.4f}")
print(f"[risk] missing_row_days_in_hold: any={(miss_days>0).sum()} ({(miss_days>0).mean()*100:.4f}%) "
      f"mean_missing_days={miss_days.mean():.4f} max={miss_days.max()}")
# disappearance: code has no rows at all after entry date within data
last_didx = df.groupby("code")["didx"].max()
sig["code_last_didx"] = sig.code.map(last_didx)
gone = sig.code_last_didx <= sig.entry_didx
print(f"[risk] no_rows_after_entry_in_data_possible_delist_or_long_suspension_unverified="
      f"{int(gone.sum())} ({gone.mean()*100:.4f}% of tradable; note right-censoring near data end)")
gone_early = gone & (sig.entry_didx < len(cal) - 60)
print(f"[risk] same_but_entry_at_least_60_trading_days_before_data_end={int(gone_early.sum())} "
      f"denominator={int((sig.entry_didx < len(cal)-60).sum())} "
      f"rate={gone_early.sum()/max((sig.entry_didx < len(cal)-60).sum(),1)*100:.4f}%")
print(f"[risk] signal_close_lt3_share={(sig.close<3).mean()*100:.4f}% n={int((sig.close<3).sum())} "
      f"(no price filter applied)")

def stats(s, label):
    s = s.dropna()
    if len(s) == 0:
        print(f"[{label}] n=0"); return
    print(f"[{label}] n={len(s)} mean={s.mean()*100:.4f}% median={s.median()*100:.4f}% "
          f"p10={s.quantile(.1)*100:.4f}% p90={s.quantile(.9)*100:.4f}% p5={s.quantile(.05)*100:.4f}% "
          f"min={s.min()*100:.4f}% max={s.max()*100:.4f}% win={(s>0).mean()*100:.4f}% "
          f"le_-20%={(s<=-0.20).mean()*100:.4f}%({int((s<=-0.20).sum())}) "
          f"le_-30%={(s<=-0.30).mean()*100:.4f}%({int((s<=-0.30).sum())}) "
          f"ge_+20%={(s>=0.20).mean()*100:.4f}%({int((s>=0.20).sum())}) "
          f"ge_+50%={(s>=0.50).mean()*100:.4f}%({int((s>=0.50).sum())})")

for c in (0.0025, 0.005, 0.01):
    stats(sig[f"net_{c}"], f"event_net_cost{c*100:g}%")
stats(sig["gross"], "event_gross")

def weekly_t(daily, label):
    """daily: Series indexed by date. Weekly mean of daily means, naive t."""
    daily = daily.dropna()
    if len(daily) == 0:
        print(f"[{label}] no daily obs"); return
    wk = daily.groupby([daily.index.isocalendar().year.values,
                        daily.index.isocalendar().week.values]).mean()
    t = wk.mean() / (wk.std(ddof=1) / np.sqrt(len(wk))) if len(wk) > 1 and wk.std(ddof=1) > 0 else np.nan
    print(f"[{label}] days={len(daily)} weeks={len(wk)} daily_mean={daily.mean()*100:.4f}% "
          f"weekly_mean={wk.mean()*100:.4f}% weekly_t_naive={t:.4f} weeks_positive={int((wk>0).sum())}/{len(wk)}")

daily_ev = sig.groupby("entry_date")["net_0.005"].mean()
weekly_t(daily_ev, "event_weekly_net0.5")

# segments + years
sig["seg"] = np.where(sig.date < "2026-01-01", "A_pre2026", "B_2026")
for seg, g in sig.groupby("seg"):
    stats(g["net_0.005"], f"event_{seg}_net0.5")
    weekly_t(g.groupby("entry_date")["net_0.005"].mean(), f"event_{seg}_weekly")
    print(f"[risk_{seg}] any_ld_in_hold={(g.sub_ld_days>0).mean()*100:.4f}% "
          f"entry_day_ld_share_unverified_see_overall")
for y, g in sig.groupby(sig.date.dt.year):
    stats(g["net_0.005"], f"event_year{y}_net0.5")

# odd/even descriptive (not a pass claim)
sig["last_digit"] = sig.code.str[-1].astype(int)
for par, g in sig.groupby(sig.last_digit % 2):
    stats(g["net_0.005"], f"event_code_last_digit_{'odd' if par else 'even'}_net0.5")

# ---- control: same signal dates, isST0 non-limit-down, same entry/exit ----
ctrl_dates = set(sig.date.unique())
ctrl = df[(df.isST == 0) & (~df.is_limit_down) & df.date.isin(ctrl_dates)].copy()
print(f"[control] candidate_rows={len(ctrl)} dates={ctrl.date.nunique()}")
ep = lookup(ctrl.code.to_numpy(), (ctrl.didx + 1).to_numpy())
xp = lookup(ctrl.code.to_numpy(), (ctrl.didx + 5).to_numpy())
ctrl["entry_pos"] = ep; ctrl["exit_pos"] = xp
print(f"[control] entry_row_missing={int((ep<0).sum())} exit_row_missing={int((xp<0).sum())}")
ctrl = ctrl[(ep >= 0) & (xp >= 0)].copy()
ctrl["entry_open"] = df["open"].to_numpy()[ctrl.entry_pos.to_numpy()]
ctrl["entry_date"] = df["date"].to_numpy()[ctrl.entry_pos.to_numpy()]
ctrl["entry_isST"] = df["isST"].to_numpy()[ctrl.entry_pos.to_numpy()]
ctrl["entry_owu"] = df["one_word_up"].to_numpy()[ctrl.entry_pos.to_numpy()]
ctrl["exit_close"] = df["close"].to_numpy()[ctrl.exit_pos.to_numpy()]
ctrl["exit_owd"] = df["one_word_down"].to_numpy()[ctrl.exit_pos.to_numpy()]
n0 = len(ctrl); ctrl = ctrl[ctrl.entry_isST.notna()].copy()
print(f"[control] entry_isST_missing_excluded={n0-len(ctrl)}")
n0 = len(ctrl); ctrl = ctrl[~ctrl.entry_owu].copy()
print(f"[control] entry_one_word_limit_up_excluded={n0-len(ctrl)}")
n0 = len(ctrl); ctrl = ctrl[~ctrl.exit_owd].copy()
print(f"[control] exit_one_word_limit_down_excluded_no_deferral={n0-len(ctrl)} tradable={len(ctrl)}")
ctrl["net_0.005"] = ctrl["exit_close"] / ctrl["entry_open"] - 1 - 0.005
stats(ctrl["net_0.005"], "control_net0.5")
daily_ctrl = ctrl.groupby("entry_date")["net_0.005"].mean()
weekly_t(daily_ctrl, "control_weekly_net0.5")
both = pd.concat([daily_ev.rename("ev"), daily_ctrl.rename("ct")], axis=1, join="inner")
both["diff"] = both.ev - both.ct
print(f"[diff] common_entry_days={len(both)} event_daily_mean={both.ev.mean()*100:.4f}% "
      f"control_daily_mean={both.ct.mean()*100:.4f}% diff_daily_mean={both['diff'].mean()*100:.4f}pp")
weekly_t(both["diff"], "diff_weekly")
for seg, lo, hi in [("A_pre2026", None, "2026-01-01"), ("B_2026", "2026-01-01", None)]:
    b = both[(both.index < hi) if hi else (both.index >= lo)]
    print(f"[diff_{seg}] days={len(b)} diff_daily_mean={b['diff'].mean()*100:.4f}pp "
          f"event={b.ev.mean()*100:.4f}% control={b.ct.mean()*100:.4f}%")
    weekly_t(b["diff"], f"diff_{seg}_weekly")

# cluster concentration: event-weighted vs day-weighted discrepancy
per_day = sig.groupby("entry_date").agg(n=("net_0.005", "size"), m=("net_0.005", "mean"))
print(f"[cluster] events_per_entry_day mean={per_day.n.mean():.4f} median={per_day.n.median():.4f} "
      f"p90={per_day.n.quantile(.9):.4f} max={per_day.n.max()} days_with_1_event={int((per_day.n==1).sum())}")
for k in (5, 10, 20):
    top = per_day.nlargest(k, "n")
    print(f"[cluster] top{k}_entry_days_by_event_count share_events={top.n.sum()/len(sig)*100:.4f}% "
          f"their_event_mean={np.average(top.m, weights=top.n)*100:.4f}% dates={[str(d.date()) for d in top.index]}")
print(f"[cluster] corr(events_per_day, daily_mean_net)={per_day.n.corr(per_day.m):.4f} "
      f"median_daily_mean={per_day.m.median()*100:.4f}% days_daily_mean_positive={(per_day.m>0).mean()*100:.4f}%")
big = per_day[per_day.n >= 50]; small = per_day[per_day.n < 50]
print(f"[cluster] entry_days_n>=50: days={len(big)} events={int(big.n.sum())} "
      f"event_weighted_mean={np.average(big.m, weights=big.n)*100:.4f}% day_mean={big.m.mean()*100:.4f}%")
print(f"[cluster] entry_days_n<50: days={len(small)} events={int(small.n.sum())} "
      f"event_weighted_mean={np.average(small.m, weights=small.n)*100:.4f}% day_mean={small.m.mean()*100:.4f}%")

print("[conclusion_inputs] formal_pass=0 (single-trade 5d event study, not a 2x basket candidate; "
      "no five-line pass claimed, split-half descriptive only above)")
