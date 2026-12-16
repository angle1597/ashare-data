#!/usr/bin/env python3
"""5075 财报亏损过滤前后差异（62 seed0台账审计，formal_pass=0，只审计不立过滤）。

口径：
- 台账 ../5062_task/ledger_62_seed0.csv，已平仓913笔，net_r_05为0.5%成本净收益。
- 财报 ~/workspace/18w-work/data/fin_bs.csv.gz（548同源），字段code/pubDate/statDate/epsTTM/netProfit。
- PIT as-of：每笔取同code中 pubDate<=entry_date 的最近一条（披露日<=入场日，严防未来函数）；
  敏感性另算 pubDate<entry_date（严格早于入场日）。
- 主判亏损：epsTTM<0；对照判：netProfit<0（YTD累计口径，与epsTTM符号可不一致）。
- 过滤=从台账剔除亏损笔，槽位不回补、不重跑引擎；前后比净均/净中位/胜率/周t。
- 周t：入场ISO年周分组、周内net_r_05等权均值->周序列单样本t（重叠持仓非独立，仅描述，与5062/5071同口径）。
"""
import math
import os
import statistics as st

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "..", "5062_task", "ledger_62_seed0.csv")
FIN = os.path.expanduser("~/workspace/18w-work/data/fin_bs.csv.gz")


def weekly_t(df):
    if df.empty:
        return 0, float("nan"), float("nan")
    iso = df["entry_date"].dt.isocalendar()
    key = iso["year"].astype(int) * 100 + iso["week"].astype(int)
    wk = df.groupby(key)["net_r_05"].mean()
    n = len(wk)
    if n < 2:
        return n, float(wk.mean()) if n else float("nan"), float("nan")
    sd = wk.std(ddof=1)
    t = wk.mean() / (sd / math.sqrt(n)) if sd > 0 else float("nan")
    return n, float(wk.mean()), float(t)


def stats(df, label):
    n = len(df)
    if n == 0:
        print(f"{label}: n=0")
        return
    r = df["net_r_05"]
    wins = int((r > 0).sum()); losses = int((r < 0).sum()); zeros = int((r == 0).sum())
    wn, wmean, wt = weekly_t(df)
    print(f"{label}: n={n} 命中={wins} 亏损笔={losses} 零={zeros} 胜率={wins/n:.4f} "
          f"净均={r.mean():+.6f} 净中位={r.median():+.6f} 净和={r.sum():+.4f} "
          f"周数={wn} 周均={wmean:+.6f} 周t={wt:+.4f}")


def asof(led, fin, strict):
    """每笔匹配 pubDate<=entry（strict则<entry）最近一条财报。"""
    fin = fin.sort_values(["code_key", "pubDate", "statDate"]).reset_index(drop=True)
    by_code = {c: g for c, g in fin.groupby("code_key")}
    rows = []
    for _, t in led.iterrows():
        g = by_code.get(t["code"])
        rec = {"seq": t["seq"]}
        if g is None:
            rec.update(matched=False)
        else:
            cand = g[g["pubDate"] < t["entry_date"]] if strict else g[g["pubDate"] <= t["entry_date"]]
            if cand.empty:
                rec.update(matched=False)
            else:
                last = cand.iloc[-1]
                assert last["pubDate"] <= t["entry_date"], "未来函数：pubDate>entry_date"
                rec.update(matched=True, pubDate=last["pubDate"], statDate=last["statDate"],
                           epsTTM=last["epsTTM"], netProfit=last["netProfit"],
                           stale_days=(t["entry_date"] - last["pubDate"]).days,
                           stat_lag_days=(t["entry_date"] - last["statDate"]).days,
                           same_day_pub=bool(last["pubDate"] == t["entry_date"]))
        rows.append(rec)
    return led.merge(pd.DataFrame(rows), on="seq", how="left")


def main():
    led_all = pd.read_csv(LEDGER, parse_dates=["entry_date", "exit_date"])
    fin = pd.read_csv(FIN, parse_dates=["pubDate", "statDate"])
    fin["code_key"] = fin["code"].str.replace(".", "", regex=False)  # sh.600000 -> sh600000

    print("=== 漏斗 ===")
    print(f"台账行数={len(led_all)} 状态={led_all['status'].value_counts().to_dict()}")
    led = led_all[led_all["status"] == "closed"].copy()
    print(f"已平仓={len(led)} 入场{led['entry_date'].min().date()}~{led['entry_date'].max().date()} "
          f"唯一代码={led['code'].nunique()}")
    print(f"fin_bs行数={len(fin)} 代码数={fin['code'].nunique()} pubDate {fin['pubDate'].min().date()}~{fin['pubDate'].max().date()} "
          f"epsTTM缺失={int(fin['epsTTM'].isna().sum())} netProfit缺失={int(fin['netProfit'].isna().sum())} "
          f"code+statDate重复={int(fin.duplicated(['code','statDate']).sum())}")

    m = asof(led, fin, strict=False)
    print(f"PIT匹配(pubDate<=entry): 匹配={int(m['matched'].sum())}/{len(m)} 未匹配={int((~m['matched']).sum())} "
          f"同日披露={int(m['same_day_pub'].fillna(False).sum())}")
    mm = m[m["matched"]].copy()
    print(f"匹配笔epsTTM缺失={int(mm['epsTTM'].isna().sum())} netProfit缺失={int(mm['netProfit'].isna().sum())}")
    print(f"披露距入场天数: 中位={mm['stale_days'].median():.0f} p90={mm['stale_days'].quantile(0.9):.0f} max={mm['stale_days'].max():.0f} "
          f">180天={int((mm['stale_days']>180).sum())} >365天={int((mm['stale_days']>365).sum())}")
    print(f"报告期距入场天数: 中位={mm['stat_lag_days'].median():.0f} p90={mm['stat_lag_days'].quantile(0.9):.0f} max={mm['stat_lag_days'].max():.0f}")
    print(f"最近报告期月份分布={mm['statDate'].dt.month.value_counts().sort_index().to_dict()}")

    known = mm[mm["epsTTM"].notna()].copy()
    known["loss_eps"] = known["epsTTM"] < 0
    both = known[known["netProfit"].notna()].copy()
    both["loss_np"] = both["netProfit"] < 0
    print(f"epsTTM可判={len(known)} 其中亏损(epsTTM<0)={int(known['loss_eps'].sum())} "
          f"占比={known['loss_eps'].mean():.4f} epsTTM=0笔={int((known['epsTTM']==0).sum())}")
    print(f"双口径可判={len(both)} netProfit<0={int(both['loss_np'].sum())} "
          f"两判一致={int((both['loss_eps']==both['loss_np']).sum())} 不一致={int((both['loss_eps']!=both['loss_np']).sum())} "
          f"(eps亏/np盈={int((both['loss_eps']&~both['loss_np']).sum())} eps盈/np亏={int((~both['loss_eps']&both['loss_np']).sum())})")

    print("\n=== 主判 epsTTM<0：过滤前后（剔亏损笔，槽位不回补） ===")
    stats(known, "过滤前(全可判)")
    stats(known[~known["loss_eps"]], "过滤后(留epsTTM>=0)")
    stats(known[known["loss_eps"]], "被剔(亏损组)")
    pre_mean, post_mean = known["net_r_05"].mean(), known[~known["loss_eps"]]["net_r_05"].mean()
    pre_wr = (known["net_r_05"] > 0).mean(); post_wr = (known[~known["loss_eps"]]["net_r_05"] > 0).mean()
    print(f"差值(后-前): 净均{post_mean-pre_mean:+.6f} 胜率{post_wr-pre_wr:+.4f}")

    print("\n=== 对照判 netProfit<0 ===")
    stats(both, "过滤前(双可判)")
    stats(both[~both["loss_np"]], "过滤后(留netProfit>=0)")
    stats(both[both["loss_np"]], "被剔(np亏损组)")

    print("\n=== 两段（主判，入场年） ===")
    for lo, hi in [(2021, 2023), (2024, 2026)]:
        seg = known[known["entry_date"].dt.year.between(lo, hi)]
        stats(seg, f"{lo}-{hi} 过滤前")
        stats(seg[~seg["loss_eps"]], f"{lo}-{hi} 过滤后")
        stats(seg[seg["loss_eps"]], f"{lo}-{hi} 被剔")

    print("\n=== 逐年（主判） ===")
    for y in sorted(known["entry_date"].dt.year.unique()):
        seg = known[known["entry_date"].dt.year == y]
        stats(seg, f"{y} 前")
        stats(seg[~seg["loss_eps"]], f"{y} 后")
        print(f"{y} 亏损占比={seg['loss_eps'].mean():.4f} ({int(seg['loss_eps'].sum())}/{len(seg)})")

    print("\n=== 敏感性：严格 pubDate<entry_date ===")
    m2 = asof(led, fin, strict=True)
    k2 = m2[m2["matched"] & m2["epsTTM"].notna()].copy()
    k2["loss_eps"] = k2["epsTTM"] < 0
    print(f"严格口径可判={len(k2)} 亏损={int(k2['loss_eps'].sum())}")
    stats(k2, "严格 过滤前")
    stats(k2[~k2["loss_eps"]], "严格 过滤后")
    stats(k2[k2["loss_eps"]], "严格 被剔")
    # 判定翻转笔数
    j = known.set_index("seq")["loss_eps"].rename("le").to_frame().join(
        k2.set_index("seq")["loss_eps"].rename("strict"), how="inner")
    print(f"两口径共同可判={len(j)} 亏损判定翻转={int((j['le']!=j['strict']).sum())}")

    print("\nformal_pass=0（只审计，不立过滤；台账剔除≠引擎回补重跑）")


if __name__ == "__main__":
    main()
