#!/usr/bin/env python3
"""961: merge gap/undecided items from 947/952/956 reports. Organize only, trials=0."""
import os, re
BASE = os.path.expanduser("~/workspace")
SRC = {947: f"{BASE}/helper947/report.md", 952: f"{BASE}/helper952/report.md", 956: f"{BASE}/helper956/report.md"}
KEYWORDS = ["未核实", "未定版", "缺口", "待定版", "provisional", "DRAFT"]
# (id, short name, sources, deadline_class)  deadline_class: PRE=12-14首记前, WEEK=首周内, EXP=到期/满20日判定前
ITEMS = [
    (1, "门时点A above[D] vs B above[D-1]", "947,952", "PRE"),
    (2, "纸面成交假设(D+1开盘 vs D收盘,B成交未定)", "947,952", "PRE"),
    (3, "947的17行转正式/作废与B的12-04三行补记", "952", "PRE"),
    (4, "eps_ttm过滤(875)", "947,952", "PRE"),
    (5, "free_slots_before/真实空槽与在持", "947,952", "PRE"),
    (6, "slot_id/pick_method/抽取seed记录", "947,952", "PRE"),
    (7, "12-09~11 isST占位False与elig虚增", "947,952", "PRE"),
    (8, "12-09~11 amount/turnover缺失", "947", "WEEK"),
    (9, "12-11四行次日开盘价与planned_exit_date面板外", "947", "WEEK"),
    (10, "exit_price/ret_gross/ret_net到期回填", "947,956", "EXP"),
    (11, "滑点/冲击与复权分红口径", "947", "EXP"),
    (12, "退市最后崩跌段完整性", "947,952", "EXP"),
    (13, "B口径逐年因子未打印", "952", "WEEK"),
    (14, "竞价工作流触发时刻/最近run结论(B1)", "956", "PRE"),
    (15, "63的seed candidates.csv实际路径(A1)", "956", "PRE"),
    (16, "120缓存止日与T-1是否为12-11(A2)", "956", "PRE"),
    (17, "真实9:25竞价快照接入(B3/B4)", "956", "WEEK"),
    (18, "回填标记规范:未核实不填0/竞价-代理标记/缺口%复算(C2/C3)", "956", "WEEK"),
    (19, "时序冲突:09:32记录 vs 9:20候选/9:25竞价/9:26判定/15:30生成", "947,956", "PRE"),
    (20, "rules_version仍为DRAFT未冻结", "947", "PRE"),
]
def main():
    for n, p in SRC.items():
        txt = open(p, encoding="utf-8").read()
        counts = {k: txt.count(k) for k in KEYWORDS}
        print(f"SRC961 item={n} chars={len(txt)} " + " ".join(f"{k}={v}" for k, v in counts.items()))
    pre = [i for i in ITEMS if i[3] == "PRE"]; week = [i for i in ITEMS if i[3] == "WEEK"]; exp = [i for i in ITEMS if i[3] == "EXP"]
    assert len(ITEMS) == len(pre) + len(week) + len(exp)
    assert [i[0] for i in ITEMS] == list(range(1, len(ITEMS) + 1))
    print(f"ITEMS961 total={len(ITEMS)} pre_1214={len(pre)} week1={len(week)} expiry_or_20d={len(exp)} trials=0")
    print("PRE961 ids=" + ",".join(str(i[0]) for i in pre))
    print("WEEK961 ids=" + ",".join(str(i[0]) for i in week))
    print("EXP961 ids=" + ",".join(str(i[0]) for i in exp))
    for i in ITEMS:
        print(f"ITEM961 id={i[0]} src={i[2]} deadline={i[3]} name={i[1]}")
    # anchors that must exist in sources (cross-check, no recompute)
    anchors = {947: ["17行", "sz001234", "2822", "2898"], 952: ["待定版清单", "0.996", "18行"], 956: ["13项", "B1", "未核实"]}
    for n, keys in anchors.items():
        txt = open(SRC[n], encoding="utf-8").read()
        print(f"ANCHOR961 item={n} " + " ".join(f"{k}={'OK' if k in txt else 'MISSING'}" for k in keys))
if __name__ == "__main__":
    main()
