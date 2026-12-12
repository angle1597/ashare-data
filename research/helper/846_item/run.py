#!/usr/bin/env python3
"""846 冷门池纸面跟踪记录器（就绪模板 + 回放预演）。

今日 2026-12-12，未到正式起始日 2026-12-15：
- 只初始化 tracking.csv 表头（无数据行，禁伪造未来记录）；
- 合成自测在临时文件跑（不写 tracking.csv）；
- 回放预演用本地三年日线最后一个字段完整信号日，只打印漏斗/
  次日可买性/T+1收益统计，不写 tracking.csv，明确标注预演。

正式运行（12-15 起，每交易日收盘后）：
  python3 run.py append --signal-date YYYY-MM-DD --today YYYY-MM-DD \
      --candidates candidates.csv   # 62 定稿脚本产出的入选清单
  # 次日收盘后再补 entry/exit 字段：python3 run.py fill --bars bars.csv
candidates.csv 至少含 code,signal_close（可选 amt20_pct,r20_pct,off60_pct,gate_open）。
bars.csv 至少含 date,code,open,high,low,close,volume,prev_close。
守卫：正式行 signal_date < 2026-12-15 拒绝；signal_date > today 拒绝
（未来记录）；同 (signal_date,code) 重复拒绝；数值缺失写空并在 notes
标未核实，不猜数。纸面记录，不下单、不动真钱。

口径冻结（源：62 定稿 D+门 lag1 + 04_cold.py 文档规则）：
主板、close>=3、历史>=120日、20日均成交额分位<=0.2、20日涨幅分位>0.6、
距60日高分位<=0.2；信号日 T 收盘入选，T+1 入场，持有口径不在本项改。
本记录器只记入选/次日可买性/T+1收益，不重新定义选股；回放预演的
入选掩码为上述规则在本地三年日线上的近似复刻（isST 用点时 isST=0
代替 st_cnt<3、成交额用 amount 字段、门控 gate 未核实不施加），
预演数字不得当正式候选或收益证据。
T+1收益 = 入场日(T+1) close/open-1（描述性，T+1 当日不可卖）；
可执行收益另列 exit(T+2) close/entry open-1，净值列扣 0.5% 往返成本。
可买性：入场日有成交量且非开盘封死涨停（open>=prev_close*1.095
且 high==low）为可买；无行/无量标 no_data_未核实，不冒充停牌结论。
"""
import argparse
import csv
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TRACKING = os.path.join(HERE, "tracking.csv")
START = "2026-12-15"
TODAY = "2026-12-12"
DATA3Y = os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")

HEADER = [
    "signal_date", "entry_date", "code", "signal_close",
    "amt20_pct", "r20_pct", "off60_pct", "gate_open",
    "entry_open", "entry_prev_close", "buyable", "buyable_reason",
    "entry_close", "ret_t1_close_open_pct", "ret_t1_net05_pct",
    "exit_date", "exit_close", "ret_exec_net05_pct",
    "data_source", "recorded_at", "notes",
]


def init_tracking(path=TRACKING):
    """只写表头；已有数据行则拒绝覆盖。返回 (created, n_data_rows)。"""
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            rows = [r for r in csv.reader(f) if any(c.strip() for c in r)]
        if rows and rows[0] != HEADER:
            raise SystemExit(f"FAIL tracking.csv 表头与模板不一致: {rows[0]}")
        return False, max(len(rows) - 1, 0)
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(HEADER)
    return True, 0


def buyability(bar):
    """bar: dict(open,high,low,volume,prev_close) 或 None。返回 (buyable, reason)。"""
    if bar is None or not bar.get("volume"):
        return "", "no_data_未核实"
    o, h, l, pc = bar["open"], bar["high"], bar["low"], bar["prev_close"]
    if pc and o >= pc * 1.095 and h == l:
        return "0", "sealed_limit_up_open_买不进"
    if pc and o >= pc * 1.095:
        return "1", "limit_up_open_but_traded_涨停价可成交待核实"
    return "1", "normal"


def ret_pct(num, den):
    if num in (None, "") or den in (None, "", 0):
        return ""
    return f"{(float(num) / float(den) - 1) * 100:.4f}"


def append_rows(signal_date, today, candidates, path=TRACKING):
    """正式追加守卫。candidates: list[dict(code,signal_close,...)]。"""
    if signal_date < START:
        raise SystemExit(f"FAIL signal_date={signal_date} 早于正式起始 {START}，拒绝写入")
    if signal_date > today:
        raise SystemExit(f"FAIL signal_date={signal_date} 晚于 today={today}，未来记录拒绝写入")
    init_tracking(path)
    with open(path, newline="", encoding="utf-8") as f:
        existing = {(r["signal_date"], r["code"]) for r in csv.DictReader(f)}
    new = []
    for c in candidates:
        key = (signal_date, str(c["code"]).zfill(6))
        if key in existing:
            raise SystemExit(f"FAIL 重复记录 {key}，拒绝追加")
        row = {h: "" for h in HEADER}
        row.update(signal_date=signal_date, code=key[1],
                   signal_close=c.get("signal_close", ""),
                   amt20_pct=c.get("amt20_pct", ""), r20_pct=c.get("r20_pct", ""),
                   off60_pct=c.get("off60_pct", ""), gate_open=c.get("gate_open", ""),
                   data_source=c.get("data_source", "未核实"),
                   recorded_at=today, notes="paper_only_待次日补可买性与T+1收益")
        new.append(row)
    with open(path, "a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=HEADER).writerows(new)
    return len(new)


def selftest():
    """合成自测（临时文件，不碰 tracking.csv）。返回通过数/总数。"""
    checks = []
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "tracking.csv")
        created, n = init_tracking(p)
        checks.append(("init_header_only", created and n == 0))
        created2, n2 = init_tracking(p)
        checks.append(("init_idempotent", not created2 and n2 == 0))
        for sd, td_ in [("2026-12-14", "2026-12-14"), ("2026-12-16", "2026-12-15")]:
            try:
                append_rows(sd, td_, [{"code": "600000", "signal_close": "1"}], p)
                checks.append((f"guard_reject_{sd}", False))
            except SystemExit:
                checks.append((f"guard_reject_{sd}", True))
        k = append_rows("2026-12-15", "2026-12-15",
                        [{"code": "600000", "signal_close": "10.0"}], p)
        checks.append(("append_start_day", k == 1))
        try:
            append_rows("2026-12-15", "2026-12-15",
                        [{"code": "600000", "signal_close": "10.0"}], p)
            checks.append(("guard_duplicate", False))
        except SystemExit:
            checks.append(("guard_duplicate", True))
    checks.append(("buyable_normal",
                   buyability(dict(open=10, high=10.5, low=9.8, volume=100,
                                   prev_close=10)) == ("1", "normal")))
    checks.append(("buyable_sealed",
                   buyability(dict(open=11, high=11, low=11, volume=100,
                                   prev_close=10))[0] == "0"))
    checks.append(("buyable_no_data",
                   buyability(None) == ("", "no_data_未核实")))
    checks.append(("ret_t1", ret_pct(10.5, 10.0) == "5.0000"))
    checks.append(("ret_missing_blank", ret_pct("", 10.0) == ""))
    for name, ok in checks:
        print(f"selftest {name}: {'PASS' if ok else 'FAIL'}")
    passed = sum(ok for _, ok in checks)
    print(f"selftest_passed={passed}/{len(checks)}")
    return passed, len(checks)


def replay():
    """回放预演：近10个完整信号日入选数 + 最近有入选日的次日统计。"""
    import statistics as st
    import pandas as pd
    df = pd.read_csv(DATA3Y, dtype={"code": str})
    df["code"] = df["code"].str.zfill(6)
    piv = {c: df.pivot(index="date", columns="code", values=c)
           for c in ["open", "high", "low", "close", "volume", "amount",
                     "prev_close", "isST"]}
    close, high = piv["close"], piv["high"]
    amt20 = piv["amount"].rolling(20).mean()
    r20 = close / close.shift(20) - 1
    off60 = close / high.rolling(60).max() - 1
    bad60 = (close.pct_change(fill_method=None).abs() > 0.25).rolling(61).sum()
    nhist = close.notna().cumsum()
    complete = df.dropna(subset=["amount", "isST"]).groupby("date").size()
    full_days = complete[complete >= 3000].index.tolist()
    days = list(close.index)
    # 信号日须留出 entry(T+1)+exit(T+2) 两日
    cand_days = [d for d in full_days if days.index(d) + 2 < len(days)][-10:]

    def select(signal):
        m = ((piv["volume"].loc[signal] > 0) & (nhist.loc[signal] >= 120)
             & (close.loc[signal] >= 3) & (piv["isST"].loc[signal] == 0)
             & (bad60.loc[signal] == 0))
        elig = pd.DataFrame({"amt20": amt20.loc[signal], "r20": r20.loc[signal],
                             "off60": off60.loc[signal]})[m].dropna()
        for c in ["amt20", "r20", "off60"]:
            elig[c + "_pct"] = elig[c].rank(pct=True)
        sel = elig[(elig["amt20_pct"] <= 0.2) & (elig["r20_pct"] > 0.6)
                   & (elig["off60_pct"] <= 0.2)]
        return elig, sel

    print("replay_drill=true formal_record=false "
          f"latest_complete_signal={cand_days[-1]}")
    print("replay_note=预演近似复刻62掩码(isST=0代st_cnt<3,gate未核实不施加),"
          "不写tracking.csv,不得当正式候选")
    drill = None
    for signal in cand_days:
        elig, sel = select(signal)
        print(f"replay_day signal_date={signal} elig={len(elig)} selected={len(sel)}")
        if len(sel):
            drill = (signal, elig, sel)
    if drill is None:
        print("replay_drill_day=none_selected_in_last10")
        return
    signal, elig, sel = drill
    i = days.index(signal)
    entry, exit_ = days[i + 1], days[i + 2]
    print(f"funnel elig_complete_fields={len(elig)} selected={len(sel)} "
          f"drill_signal_date={signal} entry_date={entry} exit_date={exit_}")
    n_buy = n_sealed = n_nodata = 0
    rets, execs = [], []
    for code in sel.index:
        bar = None
        if code in piv["open"].columns and pd.notna(piv["open"].loc[entry, code]):
            bar = dict(open=piv["open"].loc[entry, code],
                       high=piv["high"].loc[entry, code],
                       low=piv["low"].loc[entry, code],
                       volume=piv["volume"].loc[entry, code],
                       prev_close=piv["prev_close"].loc[entry, code])
        buyable, _reason = buyability(bar)
        if buyable == "1":
            n_buy += 1
            rets.append(piv["close"].loc[entry, code]
                        / piv["open"].loc[entry, code] - 1)
            if pd.notna(piv["close"].loc[exit_, code]):
                execs.append(piv["close"].loc[exit_, code]
                             / piv["open"].loc[entry, code] - 1 - 0.005)
        elif buyable == "0":
            n_sealed += 1
        else:
            n_nodata += 1
    print(f"selected={len(sel)} buyable_next_day={n_buy} "
          f"sealed_limit_up={n_sealed} no_data={n_nodata}")
    if rets:
        print(f"ret_t1_close_open_pct mean={st.mean(rets)*100:.4f} "
              f"median={st.median(rets)*100:.4f} n={len(rets)} "
              f"(描述性,T+1当日不可卖)")
    if execs:
        print(f"ret_exec_t2close_vs_entryopen_net05_pct "
              f"mean={st.mean(execs)*100:.4f} median={st.median(execs)*100:.4f} "
              f"n={len(execs)}")
    print("replay_codes_sample=" + ",".join(sorted(sel.index)[:10]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", nargs="?", default="ready",
                    choices=["ready", "append"])
    ap.add_argument("--signal-date")
    ap.add_argument("--today", default=TODAY)
    ap.add_argument("--candidates")
    a = ap.parse_args()
    if a.mode == "append":
        with open(a.candidates, newline="", encoding="utf-8") as f:
            cands = list(csv.DictReader(f))
        k = append_rows(a.signal_date, a.today, cands)
        print(f"appended={k} signal_date={a.signal_date}")
        return 0
    print(f"item=846_cold_paper_tracking today={TODAY} formal_start={START} "
          f"formal_record_today=false paper_only=true")
    created, n = init_tracking()
    print(f"tracking_csv={TRACKING} header_cols={len(HEADER)} "
          f"created={str(created).lower()} data_rows={n}")
    print("tracking_header=" + ",".join(HEADER))
    passed, total = selftest()
    replay()
    ok = passed == total and n == 0
    print("note=verdict_PASS_means_recorder_ready_and_drill_ok_not_strategy_pass")
    print("verdict=" + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
