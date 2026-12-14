#!/usr/bin/env python3
"""2398 纸面跟踪周结算模板（可每周复跑）+ 首周 2026-12-11~2026-12-14 实跑。

口径复用 2392（helper2392/report.md+run.py）：
- 信号来源：daily-pick-log 纸面信号转录（只取信号字段，不含邮件/持仓/令牌）；每周复跑时
  只改下方 SIGNALS / WEEK_START / WEEK_END 三处，其余逻辑不动。
- 价格源：data-3y 主板日线 csv.gz（本地，不联网、不下单）。数据缺口一律写「未核实」，不编。
- 可成交：入场日开盘在价带内、非一字涨停(O=H=L=C)、量>0 -> 按开盘价可成交；
  无入场日/次日 OHLC -> 未核实。
- 成本：净因子=(标记或卖出价/买入价)*(1-cost)，三档 0.25%/0.5%/1%；账户净值含现金。
- 命中（事前定义，同2392）：到期或按既定离场规则实际离场后扣0.5%净收益>0 记命中、
  <=0 记未命中；未到期只记浮动不入分母；未确认信号（W4开盘条件未核实）不计。
- 对照：主板等权同窗（入场日开盘->收盘等权均值，未再筛ST，同2392）。
- 输出：stdout 结算行（output.txt）+ settlement_<week>.csv 结算表（信号/可成交/净值/等权差/命中）。
"""
import argparse, csv, hashlib, math, os
import pandas as pd

# ===== 每周复跑只改这里（信号转录自 daily-pick-log 纸面信号）=====
WEEK_START, WEEK_END = "2026-12-11", "2026-12-14"   # 首周：已有记录区间
SIGNALS = [
    # type=trade: 纸面交易（强制票）；band=买入价带；exit_rule=既定离场；exit_day=None=未离场
    dict(type="trade", signal_day="2026-12-11", entry_day="2026-12-11", code="002197",
         name="证通电子", band=(10.31, 12.44), capital=10000.0,
         exit_rule="最高点回撤3%卖/最长10个交易日", exit_day=None, note="强制票,历史追涨证据为负"),
    # type=skip: 护栏空仓，未交易
    dict(type="skip", signal_day="2026-12-14", code="002268", name="电科网安",
         prior10=1.0033, note="前10日涨幅>=80%护栏跳过,纸面空仓,不顺延"),
    # type=w4: W4候选，须 entry_day 开盘/前收 in [0.96,0.97] 才成信号，次日收盘卖
    *[dict(type="w4", signal_day="2026-12-14", entry_day="2026-12-14", prev_day="2026-12-11",
           prev2_day="2026-12-10", code=c, name="", note="W4候选,60日相对位置<=0.5为盘前筛选未重算")
      for c in "600396 600127 601086 603991 001230 600719 000759 605011 603755 001219 "
               "002623 003039 600682 603696 600706 002162 600149 002432".split()],
]
# ================================================================

DEFAULT_CSV = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
COSTS = (0.0025, 0.005, 0.01)
UNVERIFIED = "未核实"

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]

def row_of(df, code, date):
    r = df[(df.code == code) & (df.date == date)]
    return None if r.empty else r.iloc[0]

def main():
    ap = argparse.ArgumentParser(description="纸面跟踪周结算模板")
    ap.add_argument("--week-start", default=WEEK_START)
    ap.add_argument("--week-end", default=WEEK_END)
    ap.add_argument("--csv", default=DEFAULT_CSV, help="主板日线 csv.gz 路径")
    ap.add_argument("--out", default=None, help="结算表 csv 输出路径（默认本目录 settlement_<start>_<end>.csv）")
    a = ap.parse_args()
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "settlement_%s_%s.csv" % (a.week_start, a.week_end))

    df = pd.read_csv(a.csv, dtype={"code": str})
    latest = df.date.max()
    print("MANIFEST2398 csv_sha16=%s rows=%d dates=%s..%s week=%s..%s trials=1(只结算已记录信号,零调参零扫描)"
          % (sha(a.csv), len(df), df.date.min(), latest, a.week_start, a.week_end))
    n_trade = sum(s["type"] == "trade" for s in SIGNALS)
    n_skip = sum(s["type"] == "skip" for s in SIGNALS)
    n_w4 = sum(s["type"] == "w4" for s in SIGNALS)
    print("FUNNEL2398 信号%d(交易%d+空仓跳过%d+W4候选%d) 数据止%s 周末%s%s"
          % (len(SIGNALS), n_trade, n_skip, n_w4, latest, a.week_end,
             "" if latest >= a.week_end else " 之后价格=" + UNVERIFIED))

    rows, completed, hits = [], 0, 0
    for s in SIGNALS:
        r = dict(type=s["type"], signal_day=s["signal_day"], code=s["code"], name=s["name"],
                 action="", tradable=UNVERIFIED, entry_price=UNVERIFIED, shares="",
                 mark_date="", mark_price=UNVERIFIED, gross="", net_025="", net_05="",
                 net_1="", nav_05="", ew_same_window="", ew_diff_net05="",
                 hit="NA", status="", note=s.get("note", ""))
        if s["type"] == "trade":
            e = row_of(df, s["code"], s["entry_day"])
            if e is None:
                r.update(action="纸面买入(待核)", status="入场日无OHLC," + UNVERIFIED)
            else:
                one_word = bool(e.open == e.high == e.low == e.close)
                in_band = s["band"][0] <= e.open <= s["band"][1]
                tradable = bool(in_band and not one_word and e.volume > 0)
                # 标记价：周内最后一个可用收盘（<=week_end）；若数据止于周末前，周末净值未核实
                m = df[(df.code == s["code"]) & (df.date >= s["entry_day"]) & (df.date <= a.week_end)]
                mark = m.sort_values("date").iloc[-1] if not m.empty else e
                shares = int(math.floor(s["capital"] / e.open / 100.0)) * 100
                cash = s["capital"] - shares * e.open
                gross = mark.close / e.open - 1
                nets = [(mark.close / e.open) * (1 - c) - 1 for c in COSTS]
                navs = [(cash + shares * mark.close * (1 - c)) / s["capital"] for c in COSTS]
                # 对照：入场日主板等权开盘->收盘（同2392，未再筛ST）
                d = df[(df.date == s["entry_day"]) & (df.open > 0) & (df.close > 0)]
                ew = (d.close / d.open - 1)
                done = s.get("exit_day") is not None
                if done:
                    completed += 1
                    hit = nets[1] > 0
                    hits += bool(hit)
                    r["hit"] = "命中" if hit else "未命中"
                r.update(action="纸面买入", tradable=str(tradable), entry_price="%.2f" % e.open,
                         shares=shares, mark_date=mark.date, mark_price="%.2f" % mark.close,
                         gross="%.6f" % gross, net_025="%.6f" % nets[0], net_05="%.6f" % nets[1],
                         net_1="%.6f" % nets[2], nav_05="%.6f" % navs[1],
                         ew_same_window="%.6f" % ew.mean(),
                         ew_diff_net05="%.6f" % (nets[1] - ew.mean()),
                         status=("已离场" if done else "未到期未离场(T+1/最长10日未到,离场规则:%s)" % s["exit_rule"])
                                + (";周末净值=" + UNVERIFIED + "(数据止%s)" % latest if latest < a.week_end else ""))
                print("TRADE2398 %s %s entry=%s open=%.2f band=%.2f-%.2f in_band=%s one_word=%s vol=%.0f tradable=%s "
                      "shares=%d invested=%.2f cash=%.2f mark=%s close=%.2f gross=%.6f"
                      % (s["signal_day"], s["code"], s["entry_day"], e.open, *s["band"], in_band,
                         one_word, e.volume, tradable, shares, shares * e.open, cash,
                         mark.date, mark.close, gross))
                for c, net, nav in zip(COSTS, nets, navs):
                    print("COST2398 code=%s cost=%.4f net_on_invested=%.6f account_nav_mark=%.6f"
                          % (s["code"], c, net, nav))
                print("EW2398 date=%s n=%d open_to_close_mean=%.6f median=%.6f gross_minus_ew=%.6f net05_minus_ew=%.6f"
                      % (s["entry_day"], len(d), ew.mean(), ew.median(), gross - ew.mean(), nets[1] - ew.mean()))
                print("EXIT2398 code=%s status=%s hit=%s next_sellable=%s"
                      % (s["code"], r["status"], r["hit"],
                         UNVERIFIED if latest < a.week_end else "按日线核"))
        elif s["type"] == "skip":
            prev = df[(df.code == s["code"]) & (df.date <= s["signal_day"])].sort_values("date")
            last = prev.iloc[-1] if not prev.empty else None
            r.update(action="护栏跳过纸面空仓", tradable="NA(未交易)", nav_05="1.000000",
                     mark_date=last.date if last is not None else "",
                     mark_price="%.2f" % last.close if last is not None else UNVERIFIED,
                     status="未交易不计命中;跳过是否避损=" + UNVERIFIED + "(无信号日后价格或不做反事实)")
            print("SKIP2398 signal_day=%s code=%s last_close=%s@%s prior10=%.4f action=跳过纸面空仓 "
                  "nav_new_money=1.000000 counterfactual=%s hit=NA"
                  % (s["signal_day"], s["code"], r["mark_price"], r["mark_date"], s["prior10"], UNVERIFIED))
        else:  # w4
            p1, p2 = row_of(df, s["code"], s["prev_day"]), row_of(df, s["code"], s["prev2_day"])
            ent = row_of(df, s["code"], s["entry_day"])
            if p1 is None or p2 is None:
                r.update(action="W4候选", status="前日涨停事实" + UNVERIFIED)
            else:
                ret1, ret2 = p1.close / p1.prev_close - 1, p2.close / p2.prev_close - 1
                lo, hi = 0.96 * p1.close, 0.97 * p1.close
                if ent is None:
                    r.update(action="W4候选未确认", mark_date=s["prev_day"],
                             mark_price="%.2f" % p1.close,
                             status="涨停日涨幅%.4f;开盘判定带[%.2f,%.2f];%s开盘=%s,确认信号=%s"
                                    % (ret1, lo, hi, s["entry_day"], UNVERIFIED, UNVERIFIED))
                    print("W4_2398 code=%s ret_prev2=%.4f ret_prev=%.4f limit_up=%s close_prev=%.2f "
                          "open_band=[%.2f,%.2f] open_entry=%s signal=未确认 hit=NA"
                          % (s["code"], ret2, ret1, ret1 >= 0.095, p1.close, lo, hi, UNVERIFIED))
                else:
                    ratio = ent.open / p1.close
                    confirmed = 0.96 <= ratio <= 0.97
                    r.update(action="W4确认" if confirmed else "W4未触发",
                             tradable=str(confirmed), entry_price="%.2f" % ent.open,
                             mark_date=s["entry_day"], mark_price="%.2f" % ent.close,
                             status="开盘/前收=%.4f" % ratio)
                    print("W4_2398 code=%s ret_prev=%.4f open_entry=%.2f ratio=%.4f confirmed=%s hit=NA(待次日收盘)"
                          % (s["code"], ret1, ent.open, ratio, confirmed))
        rows.append(r)

    fields = ["type", "signal_day", "code", "name", "action", "tradable", "entry_price", "shares",
              "mark_date", "mark_price", "gross", "net_025", "net_05", "net_1", "nav_05",
              "ew_same_window", "ew_diff_net05", "hit", "status", "note"]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(rows)
    n_w4_conf = sum(1 for r in rows if r["action"] == "W4确认")
    print("SETTLE2398 week=%s..%s rows=%d trades=%d skip=%d w4_candidates=%d w4_confirmed=%s "
          "completed=%d hits=%d hit_rate=%s formal_pass=0 csv=%s"
          % (a.week_start, a.week_end, len(rows), n_trade, n_skip, n_w4,
             n_w4_conf if latest >= a.week_end else UNVERIFIED, completed, hits,
             ("%.4f" % (hits / completed)) if completed else "NA(分母0;样本个位数无统计意义)",
             os.path.basename(out)))

if __name__ == "__main__":
    main()
