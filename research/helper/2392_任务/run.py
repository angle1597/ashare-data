#!/usr/bin/env python3
"""2392 纸面信号每日记录核对。只读本地日志转录的纸面信号 + 本地日线/面板，不联网、不下单。
命中定义（事前写明）：一笔纸面交易到期或按既定离场规则实际离场后，扣0.5%总成本净收益>0 记命中，<=0 记未命中；
未到期/未离场只记持有至今浮动，不计入命中率分母。未确认信号（W4开盘条件未核实）不计入。
成本口径：净收益因子=(卖出或标记价/买入价)*(1-cost)，cost三列0.25%/0.5%/1%。
"""
import hashlib, math
import numpy as np
import pandas as pd

CSV = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
PANEL = "/home/hatch/workspace/18w-work/data/cache_full5_v2.npz"
BS = "/home/hatch/workspace/18w-work/bs_aligned_v2.npz"

# 纸面信号转录自 daily-pick-log.md（只取信号字段，不含任何邮件/持仓信息）
FORCED = dict(signal_day="2026-12-11", code="002197", name="证通电子",
              band=(10.31, 12.44), capital=10000.0, exit_rule="最高点回撤3%卖/最长10个交易日")
SKIPPED = dict(signal_day="2026-12-14", code="002268", name="电科网安",
               prior10=1.0033, close_1211=24.58, reason="前10日涨幅>=80%护栏跳过,纸面空仓,不顺延")
W4_CANDIDATES = "600396 600127 601086 603991 001230 600719 000759 605011 603755 001219 002623 003039 600682 603696 600706 002162 600149 002432".split()

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]

def main():
    print("MANIFEST2392 csv_sha16=%s panel_sha16=%s bs_sha16=%s" % (sha(CSV), sha(PANEL), sha(BS)))
    z = np.load(PANEL, allow_pickle=True); b = np.load(BS, allow_pickle=True)
    print("PANEL2392 full5_v2 shape=%s days=%s..%s syms=%d | bs_aligned_v2 days=%s..%s"
          % (z["O"].shape, z["days"][0], z["days"][-1], len(z["syms"]), b["days"][0], b["days"][-1]))
    assert list(z["days"]) == list(b["days"]) and list(z["syms"]) == list(b["syms"])

    df = pd.read_csv(CSV, dtype={"code": str})
    print("CSV2392 rows=%d dates=%s..%s" % (len(df), df.date.min(), df.date.max()))
    latest = df.date.max()
    assert latest == "2026-12-11", latest
    print("FUNNEL2392 记录日2(12-11,12-14) -> 纸面交易1(强制票) -> 空仓跳过1 -> W4未确认候选18 -> 已到期/已离场0")

    # ---- 1) 强制票 002197：信号日=入场日2026-12-11，次日2026-12-14无数据 ----
    r = df[(df.code == FORCED["code"]) & (df.date >= "2026-12-08")].sort_values("date")
    for _, x in r.iterrows():
        print("ROW2392 %s %s O=%.2f H=%.2f L=%.2f C=%.2f prev=%.2f vol=%.0f src=%s"
              % (x.date, x.code, x.open, x.high, x.low, x.close, x.prev_close, x.volume, x.source))
    e = r[r.date == "2026-12-11"].iloc[0]
    one_word = (e.open == e.high == e.low == e.close)
    in_band = FORCED["band"][0] <= e.open <= FORCED["band"][1]
    print("FEAS2392 forced entry_day=2026-12-11 open=%.2f band=%.2f-%.2f in_band=%s one_word_limit=%s vol=%.0f tradable=%s"
          % (e.open, *FORCED["band"], in_band, one_word, e.volume, bool(in_band and not one_word and e.volume > 0)))
    print("FEAS2392 forced next_day=2026-12-14 sellable=未核实 reason=日线止于2026-12-11,无12-14 OHLC/停牌数据")
    shares = int(math.floor(FORCED["capital"] / e.open / 100.0)) * 100
    invested = shares * e.open; cash = FORCED["capital"] - invested
    gross = e.close / e.open - 1
    print("TRADE2392 shares=%d invested=%.2f cash=%.2f util=%.4f entry=%.2f mark_close=%.2f gross=%.6f"
          % (shares, invested, cash, invested / FORCED["capital"], e.open, e.close, gross))
    for cost in (0.0025, 0.005, 0.01):
        net = (e.close / e.open) * (1 - cost) - 1
        nav = (cash + shares * e.close * (1 - cost)) / FORCED["capital"]
        print("COST2392 cost=%.4f net_on_invested=%.6f account_nav_mark=%.6f" % (cost, net, nav))
    print("EXIT2392 status=未到期未离场(入场当日T+1不可卖;最长10日未到) intraday_high=%.2f close_vs_high=%.6f hit=NA(未到期不计分母)"
          % (e.high, e.close / e.high - 1))

    # 主板等权同期对照：2026-12-11 开盘->收盘等权均值（与强制票同窗）
    d = df[df.date == "2026-12-11"].copy()
    d = d[(d.open > 0) & (d.close > 0)]
    ew = (d.close / d.open - 1)
    print("EW2392 date=2026-12-11 n=%d open_to_close_mean=%.6f median=%.6f forced_gross_minus_ew=%.6f forced_net05_minus_ew=%.6f"
          % (len(d), ew.mean(), ew.median(), gross - ew.mean(), ((e.close / e.open) * 0.995 - 1) - ew.mean()))

    # ---- 2) 12-14 空仓跳过 002268 ----
    s = df[(df.code == SKIPPED["code"]) & (df.date == "2026-12-11")].iloc[0]
    print("SKIP2392 signal_day=2026-12-14 code=%s close_1211=%.2f prior10=%.4f action=跳过纸面空仓 nav_new_money=1.000000 next_day_feas=未核实(无12-14数据) hit=NA(未交易)"
          % (SKIPPED["code"], s.close, SKIPPED["prior10"]))
    print("OTHER2392 R3触发=无(12-11与12-14均只记录) 40日/10日清单=初步信号未执行 W4_1211=未核实(候选池无逐只名单) hit=NA")

    # ---- 3) W4 候选18只：核12-11涨停事实，12-14开盘条件无数据 ----
    w = df[(df.code.isin(W4_CANDIDATES)) & (df.date.isin(["2026-12-10", "2026-12-11"]))].copy()
    w["ret"] = w.close / w.prev_close - 1
    piv = w.pivot(index="code", columns="date", values="ret")
    c11 = df[(df.code.isin(W4_CANDIDATES)) & (df.date == "2026-12-11")].set_index("code")
    n_lu = 0
    for code in W4_CANDIDATES:
        r10, r11 = piv.loc[code, "2026-12-10"], piv.loc[code, "2026-12-11"]
        lu = r11 >= 0.095; n_lu += bool(lu)
        lo, hi = 0.96 * c11.loc[code, "close"], 0.97 * c11.loc[code, "close"]
        print("W4_2392 code=%s ret_1210=%.4f ret_1211=%.4f limit_up_1211=%s close_1211=%.2f open_band_1214=[%.2f,%.2f] open_1214=未核实 signal=未确认 hit=NA"
              % (code, r10, r11, lu, c11.loc[code, "close"], lo, hi))
    print("W4SUM2392 candidates=%d limit_up_1211=%d open_1214_verified=0 confirmed_signals=未核实 hit=NA" % (len(W4_CANDIDATES), n_lu))

    print("SUM2392 paper_trades=1 completed=0 hits=0 misses=0 hit_rate=NA(分母0;样本个位数无统计意义) "
          "nav_mark_1211_cost05=%.6f nav_1214=未核实 formal_pass=0"
          % ((cash + shares * e.close * 0.995) / FORCED["capital"]))

if __name__ == "__main__":
    main()
