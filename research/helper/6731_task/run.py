#!/usr/bin/env python3
"""6731: W4 2026-12-21 observation - 16 candidates 2026-12-18 seal-approx & trigger prices.
Paper observation only, no orders, no buy recommendation. W4 downgraded to observation.
Seal-approx = close==high only; NOT verified real limit-up sealing (no order-book / seal data).
"""
import csv, gzip, os
from collections import OrderedDict

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
DATE = "2026-12-18"
CANDIDATES = ["603668","000635","002696","000566","600396","002617","000955","002682",
              "002320","002693","002119","605188","603163","603069","002163","000572"]

def fnum(x):
    try:
        if x is None or str(x).strip() == "":
            return None
        return float(x)
    except ValueError:
        return None

def fmt(x, nd=4):
    return "空缺" if x is None else f"{x:.{nd}f}"

def main():
    rows = {}
    max_date = ""
    total = 0
    with gzip.open(DATA, "rt", newline="") as fh:
        r = csv.DictReader(fh)
        cols = r.fieldnames
        for row in r:
            total += 1
            d = row.get("date","")
            if d > max_date:
                max_date = d
            if d == DATE and row.get("code","").zfill(6) in CANDIDATES:
                rows[row["code"].zfill(6)] = row
    lines = []
    def out(s=""):
        lines.append(s); print(s)

    out(f"6731 W4 12-21观察16只封板近似与触发价区间")
    out(f"data={DATA}")
    out(f"columns={cols}")
    out(f"total_rows_scanned={total} max_date_in_file={max_date} target_date={DATE}")
    out(f"funnel: candidates={len(CANDIDATES)} -> found_on_{DATE}={len(rows)} -> missing={len(CANDIDATES)-len(rows)}")

    results = []
    seal_count = 0
    amount_missing = 0
    turnover_missing = 0
    isst_missing = 0
    for code in CANDIDATES:
        row = rows.get(code)
        if row is None:
            results.append(dict(code=code, found=False))
            out(f"{code} NOT_FOUND on {DATE}")
            continue
        close = fnum(row.get("close")); high = fnum(row.get("high"))
        prev = fnum(row.get("prev_close")); vol = fnum(row.get("volume"))
        amount = fnum(row.get("amount")); turnover = fnum(row.get("turnover"))
        isst_raw = (row.get("isST") or "").strip()
        gain = (close/prev - 1) if (close is not None and prev) else None
        seal = (close is not None and high is not None and close == high)
        if seal: seal_count += 1
        if amount is None: amount_missing += 1
        if turnover is None: turnover_missing += 1
        if isst_raw == "": isst_missing += 1
        lo = 0.96*close if close is not None else None
        hi = 0.97*close if close is not None else None
        rec = dict(code=code, found=True, symbol=row.get("symbol",""), close=close, high=high,
                   prev_close=prev, gain=gain, seal=seal, volume=vol, amount=amount,
                   turnover=turnover, isST=isst_raw, trig_lo=lo, trig_hi=hi,
                   open=fnum(row.get("open")), low=fnum(row.get("low")), source=row.get("source",""))
        results.append(rec)
        out(f"{code} {rec['symbol']} close={fmt(close,2)} high={fmt(high,2)} prev_close={fmt(prev,2)} "
            f"gain={('空缺' if gain is None else f'{gain*100:+.2f}%')} close==high={seal} "
            f"volume={fmt(vol,0)} amount={fmt(amount,0)} turnover={fmt(turnover,4)} isST={isst_raw if isst_raw!='' else '空缺'} "
            f"trigger_12-21=[{fmt(lo,4)},{fmt(hi,4)}] source={rec['source']}")

    found = sum(1 for r in results if r["found"])
    out(f"summary: found={found}/{len(CANDIDATES)} seal_approx_close_eq_high={seal_count} "
        f"amount_missing={amount_missing} turnover_missing={turnover_missing} isST_missing={isst_missing}")
    out("note: close==high is seal approximation only, NOT verified real sealing (未核实, no order-book data).")
    out("note: paper observation only, no order, no buy recommendation; W4 downgraded to observation; formal_pass=0")

    with open(os.path.join(BASE, "output.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    # report.md
    md = []
    md.append("# 6731 W4 12-21观察16只封板近似与触发价区间\n")
    md.append("## 机制与口径\n")
    md.append("- 机制：W4观察须在2026-12-21开盘前备触发价；封板状态影响可执行性判定（封板/近封板次日低开3–4%的可得性与排队风险不同）。")
    md.append("- 候选（6727原式定版，16只）：`" + ",".join(CANDIDATES) + "`。")
    md.append(f"- 数据：`~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`，实查日期 {DATE}，文件内最大日期 {max_date}，扫描行数 {total}。")
    md.append("- 封板近似定义：`close == high`。**这不是真实封板，未核实**——无盘口/封单/涨停价字段，close==high 也可发生在未涨停时；真实封板状态未核实。")
    md.append("- 触发价区间：2026-12-21开盘比 [0.96, 0.97]，即 [0.96×close, 0.97×close]（以12-18 close为基准；若12-21 prev_close因除权等不同，须以当日prev_close重算，未核实）。")
    md.append("- 纸面观察，不下单、不报买入；W4已降级观察。`formal_pass=0`。\n")
    md.append("## 筛选漏斗（实测）\n")
    md.append(f"- 候选 {len(CANDIDATES)} 只 → {DATE} 有行 {found} 只 → 缺行 {len(CANDIDATES)-found} 只 → 封板近似（close==high）{seal_count} 只 → amount空缺 {amount_missing} 只、turnover空缺 {turnover_missing} 只、isST空缺 {isst_missing} 只。\n")
    md.append("## 逐只实测（2026-12-18）\n")
    md.append("| 代码 | symbol | close | high | prev_close | 涨幅 | close==high（封板近似，未核实） | volume | amount | turnover | isST | 12-21触发价区间[0.96,0.97]×close |")
    md.append("|---|---|---:|---:|---:|---:|---|---:|---:|---:|---|---|")
    for r in results:
        if not r["found"]:
            md.append(f"| {r['code']} | 未找到 | - | - | - | - | - | - | - | - | - | - |")
        else:
            gain_s = "空缺" if r["gain"] is None else f"{r['gain']*100:+.2f}%"
            md.append(f"| {r['code']} | {r['symbol']} | {fmt(r['close'],2)} | {fmt(r['high'],2)} | {fmt(r['prev_close'],2)} | {gain_s} | {'是' if r['seal'] else '否'} | {fmt(r['volume'],0)} | {fmt(r['amount'],0)} | {fmt(r['turnover'],4)} | {r['isST'] if r['isST']!='' else '空缺'} | [{fmt(r['trig_lo'],4)}, {fmt(r['trig_hi'],4)}] |")
    md.append("")
    md.append("## 汇总（实测）\n")
    md.append(f"- 封板近似（close==high）家数：**{seal_count} / {found}**（有行口径；真实封板未核实）。")
    md.append(f"- amount空缺家数：**{amount_missing} / {found}**；turnover空缺 {turnover_missing} / {found}；isST空缺 {isst_missing} / {found}。")
    if amount_missing or turnover_missing or isst_missing:
        md.append("- 存在字段空缺：涉及amount/turnover/isST的判定须fail-closed，不得以空缺当通过（与既有isST缺口HOLD口径一致）。")
    else:
        md.append("- 本批16只amount/turnover/isST均非空缺（仅限12-18当日字段完整性，不代表历史point-in-time完整性已核实）。")
    md.append("- 可执行性提示（观察口径）：12-21开盘落在触发区间内仅为纸面记录条件，不构成买入信号；封板近似为「是」者次日低开3–4%若发生，须先核实真实封板/消息面再谈可执行性，未核实前不下结论。\n")
    md.append("## P2固定表\n")
    md.append("| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |")
    md.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    md.append(f"| 0笔交易（{found}只观察）/1周 | 2026-12-18观察，2026-12-21触发价 | 主板候选16只（6727定版），isST实查见逐只表，退市口径不适用（单日观察） | 纸面观察无入场/离场；触发条件为12-21开盘比[0.96,0.97] | 不适用（无交易） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 无对照组 | 不适用 | 仅备触发价与封板近似，W4降级观察、formal_pass=0，不报买入。 |")
    md.append("")
    md.append("## 复跑\n")
    md.append("```bash\ncd ~/workspace/6731_task && python3 run.py\n```")
    md.append("产物：`report.md`（本文件）、`run.py`、`output.txt`。数字只报实测；未核实项已标注。")
    with open(os.path.join(BASE, "report.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")
    print(f"wrote {BASE}/report.md and {BASE}/output.txt")

if __name__ == "__main__":
    main()
