#!/usr/bin/env python3
"""4683 分红除权复权口径核对（本地子样本）。

核心问题: close 序列是未复权、prev_close 含除权调整(日收益 close/prev_close 含分红),
还是其他口径?
证据链:
 1) prev_close / 前一交易日(同码上一行)close 比值分布: 无除权时应恒=1(精确相等);
    现金分红/送转除权日 prev_close<前close (比值<1), 且集中在分红季(5-7月)。
 2) source 分段(local_v2_cache / sina_kline)下口径是否一致, 含 source 切换行。
 3) close/prev_close 极端值与主板涨跌停限幅(非ST 10% / ST 5%)一致性,
    对比 close/前close: 除权日后者应系统性更负、甚至穿透跌停限幅。
 4) 量化误用 close/前close 算日收益 vs close/prev_close 的等权终值差
    (日频等权再平衡复利 + 逐股累计后等权平均, 两种口径都报)。
不推送、不改其他文件。formal_pass=0(口径核对, 非策略过线判定)。
"""
import os
import numpy as np
import pandas as pd

PATH = os.environ.get(
    "ASHARE_DAILY",
    "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz",
)

def pct(x, nd=4):
    return f"{x*100:.{nd}f}%"

def main():
    df = pd.read_csv(PATH, dtype={"code": str})
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["code", "date"]).reset_index(drop=True)
    print(f"file={PATH}")
    print(f"rows={len(df)} codes={df['code'].nunique()} date={df['date'].min().date()}~{df['date'].max().date()}")
    print(f"columns={list(df.columns)}")
    print(f"isST counts: 0={int((df['isST']==0).sum())} 1={int((df['isST']==1).sum())} NaN={int(df['isST'].isna().sum())} (NaN fail-closed)")
    print(f"prev_close NaN={int(df['prev_close'].isna().sum())} close NaN={int(df['close'].isna().sum())}")
    print("\nsource segments:")
    print(df.groupby("source").agg(rows=("date", "size"), dmin=("date", "min"), dmax=("date", "max"),
                                    codes=("code", "nunique"),
                                    isST_nan=("isST", lambda s: int(s.isna().sum()))).to_string())

    g = df.groupby("code", sort=False)
    df["lag_close"] = g["close"].shift(1)
    df["lag_date"] = g["date"].shift(1)
    df["lag_source"] = g["source"].shift(1)
    df["gap_days"] = (df["date"] - df["lag_date"]).dt.days
    # 可比样本: 同码有上一行、prev_close 与 lag_close 均非空且>0
    d = df[df["lag_close"].notna() & df["prev_close"].notna()
           & (df["lag_close"] > 0) & (df["prev_close"] > 0)].copy()
    d["ratio"] = d["prev_close"] / d["lag_close"]          # prev_close/前close
    d["dev"] = d["ratio"] - 1.0
    d["ret_pc"] = d["close"] / d["prev_close"] - 1.0       # 含除权调整口径日收益
    d["ret_lag"] = d["close"] / d["lag_close"] - 1.0       # 误用口径日收益
    n = len(d)
    print(f"\ncomparable rows (has lag_close & prev_close>0) n={n} "
          f"({pct(n/len(df),2)} of all rows; excluded first-row-per-code & NaN)")

    # ---------- 1) ratio distribution ----------
    print("\n== 1) prev_close/lag_close ratio distribution ==")
    qs = [0, 0.0001, 0.001, 0.005, 0.01, 0.02, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99, 0.999, 0.9999, 1.0]
    print(d["ratio"].quantile(qs).to_string())
    print(f"mean={d['ratio'].mean():.6f} std={d['ratio'].std():.6f}")
    exact = int((d["prev_close"] == d["lag_close"]).sum())
    print(f"exact prev_close==lag_close: {exact} ({pct(exact/n,2)})")
    for thr in [0.0, 0.0005, 0.001, 0.005, 0.01, 0.02, 0.05, 0.10]:
        lt = int((d["dev"] < -thr).sum()) if thr > 0 else int((d["dev"] < 0).sum())
        gt = int((d["dev"] > thr).sum()) if thr > 0 else int((d["dev"] > 0).sum())
        print(f"|dev|>{thr*100:g}%: total={lt+gt} ({pct((lt+gt)/n,3)})  dev<-{thr*100:g}%={lt}  dev>+{thr*100:g}%={gt}")
    # bands
    bands = [(-np.inf, 0.5), (0.5, 0.8), (0.8, 0.9), (0.9, 0.95), (0.95, 0.99),
             (0.99, 0.999), (0.999, 1.0), (1.0, 1.0), (1.001, 1.01), (1.01, np.inf)]
    print("ratio bands [lo,hi) except exact-1 band:")
    for lo, hi in bands:
        if lo == hi == 1.0:
            c = exact
            print(f"  ratio==1 exactly: {c} ({pct(c/n,3)})")
        else:
            c = int(((d["ratio"] >= lo) & (d["ratio"] < hi)).sum())
            print(f"  [{lo},{hi}): {c} ({pct(c/n,3)})")
    neg = d[d["dev"] < -0.001]
    if len(neg):
        print(f"dev<-0.1% rows={len(neg)} distinct codes={neg['code'].nunique()} "
              f"implied adj 1-ratio: median={pct((1-neg['ratio']).median(),3)} "
              f"p90={pct((1-neg['ratio']).quantile(0.9),3)} mean={pct((1-neg['ratio']).mean(),3)}")
    else:
        print("dev<-0.1% rows=0 distinct codes=0 (no ex-div adjustment in prev_close at all)")
    cash_like = d[(d["ratio"] >= 0.90) & (d["dev"] < -0.001)]
    print(f"cash-dividend-like 0.90<=ratio<0.999: n={len(cash_like)}" +
          (f" 1-ratio median={pct((1-cash_like['ratio']).median(),3)} mean={pct((1-cash_like['ratio']).mean(),3)}" if len(cash_like) else ""))
    split_like = d[d["ratio"] < 0.90]
    print(f"split/bonus-like ratio<0.90: n={len(split_like)} codes={split_like['code'].nunique()}")
    pos = d[d["dev"] > 0.001]
    print(f"dev>+0.1% rows={len(pos)} codes={pos['code'].nunique()} "
          f"(reverse-split/配股/数据修正候选, 逐例未核实)")
    if len(pos):
        print(pos.nlargest(10, "ratio")[["date", "code", "lag_date", "lag_close", "prev_close",
                                         "ratio", "close", "isST", "source"]].to_string(index=False))
    print("smallest ratio rows (all ratio==1, i.e. no downward adjustment exists):")
    print(d.nsmallest(10, "ratio")[["date", "code", "lag_date", "lag_close", "prev_close",
                                     "ratio", "close", "isST", "source"]].to_string(index=False))
    # decimals / rounding check
    for col in ["close", "prev_close"]:
        cents = (d[col] * 100).round()
        off = int((np.abs(d[col] * 100 - cents) > 1e-6).sum())
        print(f"{col} not exact to cent: {off} rows")
    # gap_days: deviation vs suspension gap
    print("\ndev<-0.1% rate by calendar gap to lag row:")
    d["gap_bucket"] = pd.cut(d["gap_days"], [-1, 1, 3, 7, 30, 10000],
                             labels=["1d", "2-3d", "4-7d", "8-30d", ">30d"])
    for bkt, x in d.groupby("gap_bucket", observed=True):
        print(f"  gap {bkt}: n={len(x)} dev<-0.1%={int((x['dev']<-0.001).sum())} "
              f"exact={pct((x['prev_close']==x['lag_close']).mean(),3)}")

    # ---------- date concentration ----------
    print("\n== 2) date concentration of dev<-0.1% (ex-div proxy) ==")
    neg2 = neg.copy()
    if len(neg2) == 0:
        print("no dev<-0.1% rows: date concentration is empty by construction; "
              "ex-div proxy must be sought in close series itself (section 6)")
    neg2["ym"] = neg2["date"].dt.to_period("M").astype(str)
    bym = neg2.groupby("ym").size()
    tot_by_m = d.assign(ym=d["date"].dt.to_period("M").astype(str)).groupby("ym").size()
    tab = pd.DataFrame({"neg_rows": bym, "all_rows": tot_by_m})
    tab["rate"] = (tab["neg_rows"] / tab["all_rows"] * 100).round(3)
    tab["share_of_all_neg_%"] = (tab["neg_rows"] / max(len(neg2),1) * 100).round(2)
    if len(neg2):
        print(tab.to_string())
    else:
        print(f"monthly dev<-0.1% counts: all zero across {len(tab)} months "
              f"(all_rows per month {int(tab['all_rows'].min())}~{int(tab['all_rows'].max())})")
    may_jul = neg2[neg2["date"].dt.month.isin([5, 6, 7])]
    print(f"May-Jul share of dev<-0.1%: {len(may_jul)}/{len(neg2)}" + (f" = {pct(len(may_jul)/len(neg2),2)}" if len(neg2) else " (undefined, 0 events)"))
    jun_jul = neg2[neg2["date"].dt.month.isin([6, 7])]
    print(f"Jun-Jul share: {len(jun_jul)}/{len(neg2)}" + (f" = {pct(len(jun_jul)/len(neg2),2)}" if len(neg2) else " (undefined, 0 events)"))
    by_year = neg2.groupby(neg2["date"].dt.year).size()
    print(f"by year: {by_year.to_dict()}")
    byd = neg2.groupby("date").size().sort_values(ascending=False)
    print("top 15 dates by dev<-0.1% count:")
    print(byd.head(15).to_string())
    print(f"dates with >=1 dev<-0.1%: {byd.shape[0]} of {d['date'].nunique()} trading dates" +
          (f"; median per such date={byd.median():.0f}, max={byd.max()}" if len(byd) else ""))
    # per-code frequency per year (dividend usually 1/yr)
    per_code_year = neg2.groupby([neg2["date"].dt.year.rename("y"), "code"]).size()
    print(f"dev<-0.1% events per code-year: code-years={len(per_code_year)}" +
          (f" median={per_code_year.median():.0f} mean={per_code_year.mean():.2f} max={per_code_year.max()}" if len(per_code_year) else ""))
    # consecutive-day deviations for same code
    d_sorted = d.sort_values(["code", "date"])
    d_sorted["prev_dev_neg"] = d_sorted.groupby("code")["dev"].shift(1) < -0.001
    consec = int(((d_sorted["dev"] < -0.001) & (d_sorted["prev_dev_neg"] == True)).sum())
    print(f"dev<-0.1% immediately following another dev<-0.1% row same code: {consec} "
          f"({pct(consec/max(len(neg2),1),2)} of events; isolated-event expectation)")

    # ---------- 3) source segments ----------
    print("\n== 3) source-segment caliber consistency ==")
    for src, x in d.groupby("source"):
        print(f"{src}: n={len(x)} dates {x['date'].min().date()}~{x['date'].max().date()} "
              f"exact={pct((x['prev_close']==x['lag_close']).mean(),3)} "
              f"dev<-0.1%={int((x['dev']<-0.001).sum())} ({pct((x['dev']<-0.001).mean(),3)}) "
              f"dev>+0.1%={int((x['dev']>0.001).sum())} ratio_median={x['ratio'].median():.6f} "
              f"ratio_min={x['ratio'].min():.4f}")
    trans = d[d["source"] != d["lag_source"]]
    same = d[d["source"] == d["lag_source"]]
    print(f"source-switch rows (source!=lag_source): n={len(trans)} "
          f"exact={pct((trans['prev_close']==trans['lag_close']).mean(),3) if len(trans) else 'NA'} "
          f"dev<-0.1%={int((trans['dev']<-0.001).sum())} dev>+0.1%={int((trans['dev']>0.001).sum())}")
    if len(trans):
        print(trans.groupby(["lag_source", "source"]).agg(
            n=("ratio", "size"), exact_rate=("ratio", lambda s: pct((s == 1).mean(), 2)),
            dev_min=("dev", "min"), dev_max=("dev", "max")).to_string())
        print("switch-date dev distribution quantiles:")
        print(trans["dev"].quantile([0, 0.01, 0.5, 0.99, 1]).to_string())
    print(f"same-source rows: n={len(same)} exact={pct((same['prev_close']==same['lag_close']).mean(),3)}")
    # sina segment is only 5 trading days in Dec (non-dividend season): compare Dec local rows
    dec_local = d[(d["source"] == "local_v2_cache") & (d["date"].dt.month == 12)]
    print(f"Dec local_v2_cache (season-matched control): n={len(dec_local)} "
          f"dev<-0.1% rate={pct((dec_local['dev']<-0.001).mean(),3)} exact={pct((dec_local['prev_close']==dec_local['lag_close']).mean(),3)}")

    # ---------- 4) limit consistency ----------
    print("\n== 4) close/prev_close extremes vs price-limit width ==")
    for label, x in [("non-ST isST==0 (limit 10%)", d[d["isST"] == 0]),
                     ("ST isST==1 (limit 5%)", d[d["isST"] == 1]),
                     ("isST NaN (fail-closed, limit 未核实)", d[d["isST"].isna()])]:
        lim = 0.10 if "non-ST" in label else (0.05 if label.startswith("ST") else 0.10)
        print(f"\n{label}: n={len(x)}")
        for name, col in [("ret_pc=close/prev_close-1", "ret_pc"), ("ret_lag=close/lag_close-1", "ret_lag")]:
            s = x[col]
            print(f"  {name}: min={pct(s.min(),3)} p0.01%={pct(s.quantile(0.0001),3)} "
                  f"p99.99%={pct(s.quantile(0.9999),3)} max={pct(s.max(),3)} "
                  f">+{lim*100:g}%+0.5pp={int((s>lim+0.005).sum())} "
                  f"<-{lim*100:g}%-0.5pp={int((s<-(lim+0.005)).sum())} "
                  f">+{lim*100:g}%+0.2pp={int((s>lim+0.002).sum())} "
                  f"<-{lim*100:g}%-0.2pp={int((s<-(lim+0.002)).sum())} "
                  f"in[{lim*100-0.2:g}%,{lim*100+0.2:g}%]={int(((s>=lim-0.002)&(s<=lim+0.002)).sum())} "
                  f"in[-{lim*100+0.2:g}%,-{lim*100-0.2:g}%]={int(((s>=-(lim+0.002))&(s<=-(lim-0.002))).sum())}")
    # high/low vs prev_close limit bounds (rounding tolerance 1 cent + 0.1%)
    nonst = d[d["isST"] == 0].copy()
    up_bound = (nonst["prev_close"] * 1.10).round(2)
    dn_bound = (nonst["prev_close"] * 0.90).round(2)
    print(f"\nnon-ST high>round(prev_close*1.10,2)+0.011: {int((nonst['high']>up_bound+0.011).sum())} / {len(nonst)}")
    print(f"non-ST low <round(prev_close*0.90,2)-0.011: {int((nonst['low']<dn_bound-0.011).sum())} / {len(nonst)}")
    print(f"non-ST high>round(lag_close*1.10,2)+0.011: {int((nonst['high']>(nonst['lag_close']*1.10).round(2)+0.011).sum())}")
    print(f"non-ST low <round(lag_close*0.90,2)-0.011: {int((nonst['low']<(nonst['lag_close']*0.90).round(2)-0.011).sum())}")
    # on ex-div proxy days specifically
    ex = d[d["dev"] < -0.01]
    if len(ex) == 0:
        print("\nex-div proxy dev<-1%: n=0 (prev_close carries no ex-div adjustment; see section 6)")
    else:
        print(f"\nex-div proxy dev<-1%: n={len(ex)} ret_pc min={pct(ex['ret_pc'].min(),3)} "
              f"ret_lag min={pct(ex['ret_lag'].min(),3)} "
              f"ret_pc<-10.5%={int((ex['ret_pc']<-0.105).sum())} ret_lag<-10.5%={int((ex['ret_lag']<-0.105).sum())} "
              f"mean ret_pc={pct(ex['ret_pc'].mean(),3)} mean ret_lag={pct(ex['ret_lag'].mean(),3)} "
              f"mean diff={pct((ex['ret_pc']-ex['ret_lag']).mean(),3)}")
    # extreme ret_pc rows inspection (new listings / resumption after long suspension?)
    ext = d[(d["ret_pc"] > 0.105) | (d["ret_pc"] < -0.105)].copy()
    print(f"\n|ret_pc|>10.5% rows={len(ext)}: isST dist={ext['isST'].value_counts(dropna=False).to_dict()} "
          f"gap_days>30: {int((ext['gap_days']>30).sum())}, gap_days median={ext['gap_days'].median()}")
    if len(ext):
        print(ext.reindex(ext["ret_pc"].abs().sort_values(ascending=False).index)
              .head(15)[["date", "code", "lag_date", "gap_days", "lag_close", "prev_close",
                         "open", "close", "ret_pc", "ret_lag", "isST", "source"]].to_string(index=False))

    # ---------- 5) equal-weight terminal difference ----------
    print("\n== 5) misuse close/lag_close vs close/prev_close: equal-weight terminal ==")
    # (a) daily EW rebalanced: mean return each day across comparable stocks, compound
    daily = d.groupby("date").agg(n=("code", "size"), ew_pc=("ret_pc", "mean"),
                                   ew_lag=("ret_lag", "mean"))
    # require a sane cross-section each day
    daily_full = daily[daily["n"] >= 500]
    for label, dd in [("all comparable days", daily), ("days n>=500", daily_full)]:
        term_pc = float((1 + dd["ew_pc"]).prod())
        term_lag = float((1 + dd["ew_lag"]).prod())
        yrs = (dd.index.max() - dd.index.min()).days / 365.25
        print(f"daily-EW-rebalanced [{label}] days={len(dd)} {dd.index.min().date()}~{dd.index.max().date()} "
              f"term_pc={term_pc:.6f} term_lag={term_lag:.6f} "
              f"ratio pc/lag={term_pc/term_lag:.6f} diff_pp={(term_pc-term_lag)*100:.4f} "
              f"annualized drag of misuse={pct(1-(term_lag/term_pc)**(1/yrs),3)}/yr over {yrs:.2f}y")
    # (b) per-stock cumulative product over its comparable rows, then EW across stocks
    d2 = d.copy()
    d2["log_pc"] = np.log1p(d2["ret_pc"])
    d2["log_lag"] = np.log1p(d2["ret_lag"])
    per = d2.groupby("code").agg(days=("date", "size"), log_pc=("log_pc", "sum"),
                                  log_lag=("log_lag", "sum"))
    per["term_pc"] = np.exp(per["log_pc"]); per["term_lag"] = np.exp(per["log_lag"])
    per_full = per[per["days"] >= 500]
    for label, pp in [("all codes", per), ("codes days>=500", per_full)]:
        print(f"per-stock-cum then EW [{label}] codes={len(pp)} "
              f"EW term_pc={pp['term_pc'].mean():.6f} EW term_lag={pp['term_lag'].mean():.6f} "
              f"diff={(pp['term_pc'].mean()-pp['term_lag'].mean()):.6f} "
              f"ratio={pp['term_pc'].mean()/pp['term_lag'].mean():.6f} "
              f"median term_pc={pp['term_pc'].median():.6f} median term_lag={pp['term_lag'].median():.6f} "
              f"median ratio={(pp['term_pc']/pp['term_lag']).median():.6f} "
              f"p90 ratio={(pp['term_pc']/pp['term_lag']).quantile(0.9):.6f}")
    # (c) identity check: per-stock log diff = -sum log(ratio) over its rows
    d2["log_ratio"] = np.log(d2["ratio"])
    chk = d2.groupby("code")["log_ratio"].sum()
    ident_err = float((per["log_pc"] - per["log_lag"] + chk).abs().max())
    print(f"identity max|log_pc-log_lag+sum log(ratio)|={ident_err:.3e} "
          f"(diff is exactly the cumulated prev_close adjustment)")
    # non-ST only variant of (a)
    dns = d[d["isST"] == 0]
    daily_ns = dns.groupby("date").agg(n=("code", "size"), ew_pc=("ret_pc", "mean"),
                                        ew_lag=("ret_lag", "mean"))
    daily_ns = daily_ns[daily_ns["n"] >= 500]
    t_pc = float((1 + daily_ns["ew_pc"]).prod()); t_lag = float((1 + daily_ns["ew_lag"]).prod())
    print(f"daily-EW non-ST only days={len(daily_ns)} term_pc={t_pc:.6f} term_lag={t_lag:.6f} "
          f"ratio={t_pc/t_lag:.6f}")
    # by year daily-EW ratio
    for y, dd in daily_full.groupby(daily_full.index.year):
        a = float((1 + dd["ew_pc"]).prod()); b = float((1 + dd["ew_lag"]).prod())
        print(f"  year {y}: days={len(dd)} term_pc={a:.6f} term_lag={b:.6f} ratio={a/b:.6f}")

    # ---------- 6) is close itself adjusted? non-cent + VWAP evidence ----------
    print("\n== 6) close-series caliber: non-cent prices & VWAP=amount/volume ==")
    df["noncent"] = np.abs(df["close"] * 100 - (df["close"] * 100).round()) > 1e-6
    for col in ["open", "high", "low", "close", "prev_close"]:
        off = np.abs(df[col] * 100 - (df[col] * 100).round()) > 1e-6
        print(f"{col} non-cent rows={int(off.sum())} ({pct(off.mean(),2)})")
    print("non-cent close rate by year:")
    for y, x in df.groupby(df["date"].dt.year):
        print(f"  {y}: {int(x['noncent'].sum())}/{len(x)} = {pct(x['noncent'].mean(),2)}")
    for src, x in df.groupby("source"):
        print(f"  source {src}: non-cent {int(x['noncent'].sum())}/{len(x)} = {pct(x['noncent'].mean(),2)}; "
              f"amount NaN={int(x['amount'].isna().sum())} volume NaN={int(x['volume'].isna().sum())}")
    print(f"codes ever non-cent={int((df.groupby('code')['noncent'].any()).sum())} of {df['code'].nunique()}")
    df["vwap"] = df["amount"] / df["volume"]
    v = df[(df["volume"] > 0) & df["amount"].notna() & (df["close"] > 0)].copy()
    v["vc"] = v["vwap"] / v["close"]
    v["in_range"] = (v["vwap"] >= v["low"] * 0.999) & (v["vwap"] <= v["high"] * 1.001)
    v["scaled"] = v["vwap"] > v["high"] * 1.01   # OHLC scaled down vs traded VWAP
    print(f"VWAP-checkable rows={len(v)} (sina_kline amount all NaN -> VWAP unverifiable there)")
    print(f"VWAP in [low,high] rate: all={pct(v['in_range'].mean(),3)} "
          f"cent rows={pct(v[~v['noncent']]['in_range'].mean(),3)} "
          f"non-cent rows={pct(v[v['noncent']]['in_range'].mean(),4)}")
    sc = v[v["scaled"]]
    print(f"scaled rows (VWAP>high*1.01)={len(sc)} ({pct(len(sc)/len(v),2)} of VWAP rows) "
          f"codes={sc['code'].nunique()}; scaled & non-cent={int((sc['noncent']).sum())}, "
          f"scaled but cent-coincidence={int((~sc['noncent']).sum())}")
    print(f"scaled factor proxy VWAP/close: p5={sc['vc'].quantile(0.05):.4f} "
          f"p25={sc['vc'].quantile(0.25):.4f} median={sc['vc'].median():.4f} "
          f"p75={sc['vc'].quantile(0.75):.4f} p95={sc['vc'].quantile(0.95):.4f} max={sc['vc'].max():.4f}")
    print("scaled rate by year:")
    for y, x in v.groupby(v["date"].dt.year):
        print(f"  {y}: {int(x['scaled'].sum())}/{len(x)} = {pct(x['scaled'].mean(),2)}")
    last_sc = sc.groupby("code")["date"].max()
    apr_jul = last_sc[last_sc.dt.month.isin([4, 5, 6, 7])]
    print(f"last scaled date per code: Apr-Jul share={len(apr_jul)}/{len(last_sc)} "
          f"= {pct(len(apr_jul)/max(len(last_sc),1),1)} (bonus-issue ex-date season); "
          f"by year={last_sc.dt.year.value_counts().sort_index().to_dict()}")
    # factor stability within code across years (constant between bonus events)
    cy = sc.groupby(["code", sc["date"].dt.year.rename("y")])["vc"].median().unstack()
    for a, b in [(2024, 2025), (2025, 2026)]:
        if a in cy.columns and b in cy.columns:
            r = (cy[b] / cy[a]).dropna()
            print(f"per-code median VWAP/close ratio {b}/{a}: n={len(r)} median={r.median():.4f} "
                  f"p25={r.quantile(0.25):.4f} p75={r.quantile(0.75):.4f}")
    # transition scaled -> unscaled (ex-date): return should be normal if prev_close=adjusted lag
    df["scaled_row"] = (df["vwap"] > df["high"] * 1.01)
    df["lag_scaled"] = df.groupby("code")["scaled_row"].shift(1)
    df["ret"] = df["close"] / df["prev_close"] - 1.0
    tr = df[(df["lag_scaled"] == True) & (df["scaled_row"] == False) & df["vwap"].notna()]
    print(f"scaled->unscaled transitions={len(tr)} ret median={pct(tr['ret'].median(),3)} "
          f"p25={pct(tr['ret'].quantile(0.25),3)} p75={pct(tr['ret'].quantile(0.75),3)} "
          f"(normal-sized: prev_close already on scaled/ex-adjusted basis that day)")
    print(f"scaled rows close<3: {int((sc['close']<3).sum())}/{len(sc)}; "
          f"of which VWAP>=3 (actual price >=3 but scaled close<3): "
          f"{int(((sc['close']<3)&(sc['vwap']>=3)).sum())} -> price>=3 filter distortion")
    # cash-dividend footprint in unadjusted majority: June tail excess, non-ST cent rows
    dd = d[(d["isST"] == 0)].copy()
    dd["noncent"] = np.abs(dd["close"] * 100 - (dd["close"] * 100).round()) > 1e-6
    dd = dd[~dd["noncent"]]
    dd["gap"] = dd["open"] / dd["prev_close"] - 1.0
    print("non-ST cent (unadjusted) rows by month: ret tail & mean gap")
    for m, x in dd.groupby(dd["date"].dt.month):
        print(f"  month {m:02d}: n={len(x)} ret<-10.2%={int((x['ret_pc']<-0.102).sum())} "
              f"ret<-10.5%={int((x['ret_pc']<-0.105).sum())} ret>+10.5%={int((x['ret_pc']>0.105).sum())} "
              f"mean_ret={pct(x['ret_pc'].mean(),3)} mean_gap={pct(x['gap'].mean(),3)}")
    # worked example: a large cash payer stays cent + VWAP-consistent (no cash adjustment)
    for code in ["600519", "000034"]:
        x = df[df["code"] == code]
        if len(x):
            print(f"example {code}: rows={len(x)} non-cent={int(x['noncent'].sum())} "
                  f"first {x.iloc[0]['date'].date()} close={x.iloc[0]['close']} "
                  f"last {x.iloc[-1]['date'].date()} close={x.iloc[-1]['close']} "
                  f"scaled rows={int(x['scaled_row'].sum())}")
    first_rows = df.groupby("code").head(1)
    print(f"first row per code: n={len(first_rows)} prev_close NaN={int(first_rows['prev_close'].isna().sum())} "
          f"(rest carry pre-sample prev_close, lag unverifiable in-file)")

    print("\nformal_pass=0 (caliber audit, not a strategy pass; no split-half run)")

if __name__ == "__main__":
    main()
