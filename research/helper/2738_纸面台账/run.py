#!/usr/bin/env python3
"""2738 纸面跟踪台账: 自动汇总脚本 (纸面 only, 不接 cron, 不下单).

用法:
  python3 run.py                 # 无台账输入 -> 首周空表 + 自检
  python3 run.py ledger.jsonl    # 汇总真实纸面台账 (每行一个 JSON 记录)

设计要点:
- 双轨并行: W4_MID (2734 中盘候选) 与 W4_ALL (合并 W4, 观察) 各记一行,
  同一信号可同时出现在两轨, 用 (track, signal_date, code) 去重, 不互相覆盖.
- fail-closed: isST 未知 (null/缺失/非0非1) 或 isST=1 -> 不出正式信号,
  只记 BLOCKED 行并计数, 永不进入结算与净值.
- 结算: 入场日开盘价买 (须落前收 [0.96,0.97]), 次一交易日收盘卖;
  跌停/停牌顺延至可卖日收盘; 三档成本 0.25%/0.5%/1% 往返一次扣除.
"""
import json, math, sys
from collections import Counter, defaultdict

TRACKS = ("W4_MID", "W4_ALL")
COSTS = (0.0025, 0.005, 0.01)
FIRST_WEEK = ["2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-21"]

SCHEMA = {
    "track": "W4_MID|W4_ALL (必填, 双轨并行)",
    "signal_date": "信号日=首板涨停日 YYYY-MM-DD (必填)",
    "code": "6位代码 (必填)",
    "log_time": "记录时刻, 入场日 09:32 Asia/Shanghai (必填)",
    "prev_close": "信号日收盘价 (必填, >0)",
    "entry_date": "入场日=信号日次一交易日",
    "entry_open": "入场日开盘价=纸面成交价 (09:32 已知)",
    "isST": "0/1/null; null或缺失=fail-closed 不出正式信号",
    "isST_source": "isST 来源与时点 (point-in-time, 必填才可正式)",
    "cap_yi": "流通市值(亿)=C[s-1]*liqaShare(pubDate<s), 2734口径",
    "cap_tier": "small|mid|large|null (当日合格宇宙三分位, PIT)",
    "cap_cut_lo_yi/cap_cut_hi_yi": "当日三分位切点(亿)",
    "rp60": "60日相对位置, 须<=0.5",
    "prior2_lu": "信号日前一日是否涨停, 须为 false (nolu=1)",
    "exit_date/exit_close": "离场日(入场次一交易日, 跌停/停牌顺延)与收盘价",
    "exit_deferred_days": "顺延交易日数, 默认0",
    "status": "FORMAL|BLOCKED_ISST_UNKNOWN|BLOCKED_ISST|BLOCKED_BAND|PENDING_EXIT|SETTLED|SKIPPED_DUP",
    "slippage_buy/slippage_sell": "纸面滑点记录(相对开盘/收盘), 缺失记 null 不填造",
    "note": "备注",
}

def classify(r):
    """fail-closed 分类; 返回 status. 不改输入."""
    if r.get("track") not in TRACKS: return "BLOCKED_TRACK"
    if r.get("isST") not in (0, 1) or not r.get("isST_source"):
        return "BLOCKED_ISST_UNKNOWN"
    if r["isST"] == 1: return "BLOCKED_ISST"
    if r["track"] == "W4_MID" and r.get("cap_tier") != "mid":
        return "BLOCKED_NOT_MID"
    pc, eo = r.get("prev_close"), r.get("entry_open")
    if not (isinstance(pc, (int, float)) and pc > 0 and isinstance(eo, (int, float)) and eo > 0):
        return "PENDING_ENTRY"
    if not (0.96 <= eo / pc <= 0.97): return "BLOCKED_BAND"
    if not (isinstance(r.get("exit_close"), (int, float)) and r["exit_close"] > 0):
        return "PENDING_EXIT"
    return "SETTLED"

def net_ret(entry, exit_, cost): return exit_ / entry * (1 - cost) - 1

def summarize(rows):
    seen, kept, dup = set(), [], 0
    for r in rows:
        k = (r.get("track"), r.get("signal_date"), r.get("code"))
        if k in seen: dup += 1; continue
        seen.add(k); r = dict(r); r["status"] = classify(r); kept.append(r)
    funnel = Counter(r["status"] for r in kept)
    per_track = {}
    for t in TRACKS:
        tr = [r for r in kept if r["track"] == t]
        settled = [r for r in tr if r["status"] == "SETTLED"]
        d = {"rows": len(tr), "settled": len(settled),
             "blocked_isst_unknown": sum(r["status"] == "BLOCKED_ISST_UNKNOWN" for r in tr)}
        for c in COSTS:
            rets = [net_ret(r["entry_open"], r["exit_close"], c) for r in settled]
            nav = math.prod(1 + x for x in rets) if rets else None
            d[f"cost_{c}"] = {"nav_single_slot": round(nav, 6) if nav is not None else None,
                              "mean_net": round(sum(rets) / len(rets), 6) if rets else None,
                              "win_rate": round(sum(x > 0 for x in rets) / len(rets), 4) if rets else None}
        per_track[t] = d
    by_day = defaultdict(Counter)
    for r in kept: by_day[r.get("entry_date")][r["status"]] += 1
    first_week = [{"entry_date": d, "rows": sum(by_day[d].values()),
                   "by_status": dict(by_day[d])} for d in FIRST_WEEK]
    return {"rows_in": len(rows), "rows_kept": len(kept), "dup_skipped": dup,
            "funnel": dict(funnel), "per_track": per_track, "first_week": first_week}

def selftest():
    base = {"signal_date": "2026-12-14", "code": "000001", "prev_close": 10.0,
            "entry_date": "2026-12-15", "entry_open": 9.65, "exit_close": 9.90,
            "isST": 0, "isST_source": "fixture", "cap_tier": "mid"}
    cases = [
        (dict(base, track="W4_MID"), "SETTLED"),
        (dict(base, track="W4_ALL"), "SETTLED"),                      # 双轨并行同信号
        (dict(base, track="W4_MID", isST=None), "BLOCKED_ISST_UNKNOWN"),  # fail-closed
        (dict(base, track="W4_MID", isST=1), "BLOCKED_ISST"),
        (dict(base, track="W4_MID", cap_tier="small"), "BLOCKED_NOT_MID"),
        (dict(base, track="W4_ALL", cap_tier="small"), "SETTLED"),    # 合并轨不限档
        (dict(base, track="W4_ALL", entry_open=9.80), "BLOCKED_BAND"),
        (dict(base, track="W4_ALL", exit_close=None), "PENDING_EXIT"),
    ]
    for r, want in cases:
        got = classify(r); assert got == want, (r, got, want)
    assert abs(net_ret(9.65, 9.90, 0.005) - (9.90 / 9.65 * 0.995 - 1)) < 1e-12
    s = summarize([dict(base, track="W4_MID"), dict(base, track="W4_ALL"),
                   dict(base, track="W4_MID")])  # 第三行同轨重复
    assert s["dup_skipped"] == 1 and s["per_track"]["W4_MID"]["settled"] == 1 \
        and s["per_track"]["W4_ALL"]["settled"] == 1
    return len(cases) + 2

def main():
    n_test = selftest()
    rows = []
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            rows = [json.loads(x) for x in f if x.strip()]
    s = summarize(rows)
    out = {"task": "2738 纸面跟踪台账设计", "paper_only": True, "cron_connected": False,
           "orders": 0, "schema": SCHEMA, "selftest_passed": n_test, "summary": s,
           "first_week_note": "首周 2026-12-15..2026-12-21 五个交易日(节假日未核实); "
                              "台账尚无真实信号行时各日为 0, 空表即空, 不填造",
           "baseline_2734": {"W4_MID_median_0.5pct": 2.7071, "W4_MID_odd_even": "5/5,5/5",
                             "W4_ALL_median_0.5pct": 3.7996, "W4_ALL_odd_even": "4/5,3/5 不过",
                             "note": "中盘为事后三档胜出、未多重校正, 纸面验证不动真钱"}}
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"2738 纸面台账汇总 paper_only=1 cron=0 orders=0 selftest={n_test}/{n_test}")
    print(f"漏斗 rows_in={s['rows_in']} kept={s['rows_kept']} dup={s['dup_skipped']} funnel={s['funnel']}")
    for t in TRACKS:
        d = s["per_track"][t]
        print(f"{t}: rows={d['rows']} settled={d['settled']} "
              f"blocked_isst_unknown={d['blocked_isst_unknown']} "
              f"nav@0.5%={d['cost_0.005']['nav_single_slot']}")
    print("首周表 (entry_date rows by_status):")
    for d in s["first_week"]:
        print(f"  {d['entry_date']} rows={d['rows']} {d['by_status'] or '空(无信号)'}")
    if not rows:
        print("台账为空: 尚无真实纸面信号, 首周表全空, 不填造; 正式过线新增=0")

if __name__ == "__main__":
    main()
