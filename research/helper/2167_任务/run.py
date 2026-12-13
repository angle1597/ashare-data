#!/usr/bin/env python3
"""2167 降级+B案叠加演练: 2162组合B降级下B案四账入账与对账器负测试.

只演练不真抓取不下单. 纯本地构造, 不联网.
源(PAT核实2026-12-14): 2162 report status200 sha52c667f; 2160 report status200 shabec712c.
2162要点: 组合B{G1,G2,G4,G5}, 四腿日8事件, 降级12条(按缺口2+4+2+4, 按腿62=4/W4=3/恐慌=2/正式=3),
 issued6=pre3+attempts3, attempts3=filled_verified0+filled_downgraded2+unfilled1,
 8=issued6+not_issued1+zero_verified0+zero_downgraded1, main_denom=0 record_only=8.
2160要点: B分腿四账+对账器R1版本矩阵/R2 signal_id跨账唯一/R3逐腿守恒/R4总行数守恒.
本演练逐腿事件分配为与2162总量一致的构造重构(62:3/W4:2/正式:2/恐慌:1), 逐腿真实分配未核实.
trials=0: 不扫阈值、不换分半、不改判别线. 正式过线0.
"""
import copy
from collections import Counter

# 降级矩阵 leg -> gaps (2162: G1={62,正式} G2=四腿 G4={62,W4} G5=四腿)
DOWNGRADE = {
    "62": ("G1", "G2", "G4", "G5"),
    "W4": ("G2", "G4", "G5"),
    "formal": ("G1", "G2", "G5"),
    "panic": ("G2", "G5"),
}
VERSIONS = {"62": "48-v2150", "W4": "2145-v1", "formal": "probe-v0", "panic": "probe-v0"}
# (signal_id, leg, terminal) terminal in pre_fail/attempt-filled_downgraded/attempt-unfilled/not_issued/zero_downgraded
EVENTS = [
    ("S2167-62-1", "62", "filled_downgraded"),
    ("S2167-62-2", "62", "unfilled"),
    ("S2167-62-3", "62", "pre_fail"),
    ("S2167-W4-1", "W4", "filled_downgraded"),
    ("S2167-W4-2", "W4", "pre_fail"),
    ("S2167-F-1", "formal", "pre_fail"),
    ("S2167-F-2", "formal", "not_issued"),
    ("S2167-P-1", "panic", "zero_downgraded"),
]
MILESTONES = (30, 43, 97, 385)  # 2162: 腿-里程碑对应未核实, 只用最小值判定

def build_ledgers():
    """B案四账: 每账只装本腿行; 每行带本账降级标记/版本/record_only, main_counted恒False(降级下)."""
    ledgers = {leg: {"version": VERSIONS[leg], "downgrade_gaps": DOWNGRADE[leg], "rows": []}
               for leg in DOWNGRADE}
    for sid, leg, term in EVENTS:
        ledgers[leg]["rows"].append({
            "signal_id": sid, "leg": leg, "terminal": term,
            "downgrade_gaps": DOWNGRADE[leg], "version": VERSIONS[leg],
            "record_only": True, "main_counted": False,
            "stop_label": "未达里程碑-只记录不判停不偷看",
        })
    return ledgers

def reconcile(ledgers):
    """对账器 R1-R4(2160) + D1降级标记逐账一致 + D2主判分母 + D3只记录不判停. 返回错误列表."""
    errs = []
    # R1 版本矩阵
    for leg, book in ledgers.items():
        if book["version"] != VERSIONS[leg]:
            errs.append(f"R1 version mismatch {leg}: {book['version']}!={VERSIONS[leg]}")
        for r in book["rows"]:
            if r["version"] != VERSIONS[leg]:
                errs.append(f"R1 row version mismatch {r['signal_id']}")
    # R2 signal_id 跨账唯一 + 行腿与账一致
    seen = {}
    for leg, book in ledgers.items():
        for r in book["rows"]:
            if r["signal_id"] in seen:
                errs.append(f"R2 duplicate signal_id {r['signal_id']} in {seen[r['signal_id']]} and {leg}")
            seen[r["signal_id"]] = leg
            if r["leg"] != leg:
                errs.append(f"R2 row leg {r['leg']} != ledger {leg} ({r['signal_id']})")
    # R3 逐腿守恒 (构造期望 62:3 W4:2 formal:2 panic:1)
    expect = {"62": 3, "W4": 2, "formal": 2, "panic": 1}
    for leg, n in expect.items():
        if len(ledgers[leg]["rows"]) != n:
            errs.append(f"R3 leg {leg} rows {len(ledgers[leg]['rows'])}!={n}")
    # R4 总行数守恒 =8
    total = sum(len(b["rows"]) for b in ledgers.values())
    if total != 8:
        errs.append(f"R4 total rows {total}!=8")
    # D1 降级标记逐账一致: 账头==矩阵 且 每行==账头; 合计12条无重复(腿,缺口)
    pairs = []
    for leg, book in ledgers.items():
        if tuple(book["downgrade_gaps"]) != DOWNGRADE[leg]:
            errs.append(f"D1 ledger {leg} downgrade {book['downgrade_gaps']}!={DOWNGRADE[leg]}")
        for r in book["rows"]:
            if tuple(r["downgrade_gaps"]) != tuple(book["downgrade_gaps"]):
                errs.append(f"D1 row {r['signal_id']} downgrade {r['downgrade_gaps']}!=ledger {book['downgrade_gaps']}")
        pairs += [(leg, g) for g in book["downgrade_gaps"]]
    if len(pairs) != 12 or len(set(pairs)) != 12:
        errs.append(f"D1 downgrade records {len(pairs)} unique {len(set(pairs))} !=12")
    # D2 主判分母: 只计 filled_verified 且 main_counted; 降级filled误计即捕获
    rows = [r for b in ledgers.values() for r in b["rows"]]
    denom = sum(1 for r in rows if r["terminal"] == "filled_verified" and r["main_counted"])
    bad = [r["signal_id"] for r in rows if r["main_counted"] and r["terminal"] != "filled_verified"]
    if bad:
        errs.append(f"D2 downgraded/non-verified counted in main denom: {bad}")
    if denom != 0:
        errs.append(f"D2 main_denom {denom}!=0 under downgrade (G5 unclosed)")
    # D3 只记录不判停: 全 record_only, cum_main=0<min里程碑, 判停标签齐, 不触发判停
    if not all(r["record_only"] for r in rows):
        errs.append("D3 non-record_only row under downgrade")
    if any("只记录不判停" not in r.get("stop_label", "") for r in rows):
        errs.append("D3 stop_label missing")
    if denom >= min(MILESTONES):
        errs.append("D3 stop-check would trigger (should not under downgrade)")
    return errs

def main():
    checks = []
    def chk(name, ok, detail=""):
        checks.append((name, bool(ok)))
        print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())

    ledgers = build_ledgers()
    rows = [r for b in ledgers.values() for r in b["rows"]]
    terms = Counter(r["terminal"] for r in rows)
    print("FUNNEL ledgers=4 events=8 downgrade_records=12 trials=0")
    for leg in ("62", "W4", "formal", "panic"):
        b = ledgers[leg]
        print(f"LEDGER {leg} version={b['version']} rows={len(b['rows'])} "
              f"downgrade={','.join(b['downgrade_gaps'])} terminals={[r['terminal'] for r in b['rows']]}")

    # 基线守恒 (2162总量复现)
    chk("baseline_reconcile_clean", reconcile(ledgers) == [], str(reconcile(ledgers)))
    chk("total_8_partition", len(rows) == 8 and terms["pre_fail"] == 3 and terms["not_issued"] == 1
        and terms["zero_downgraded"] == 1, dict(terms))
    chk("issued6_pre3_attempts3", 3 + (terms["filled_downgraded"] + terms["unfilled"]) == 6)
    chk("attempts3_filled_downgraded2_unfilled1_verified0",
        terms["filled_downgraded"] == 2 and terms["unfilled"] == 1 and terms["filled_verified"] == 0)
    chk("downgrade_by_gap_2_4_2_4",
        [sum(g in v for v in DOWNGRADE.values()) for g in ("G1", "G2", "G4", "G5")] == [2, 4, 2, 4])
    chk("downgrade_by_leg_4_3_3_2",
        [len(DOWNGRADE[l]) for l in ("62", "W4", "formal", "panic")] == [4, 3, 3, 2])
    chk("marks_consistent_per_ledger",
        all(tuple(r["downgrade_gaps"]) == DOWNGRADE[leg]
            for leg, b in ledgers.items() for r in b["rows"]))
    denom = sum(1 for r in rows if r["terminal"] == "filled_verified" and r["main_counted"])
    chk("main_denom_0_record_only_8", denom == 0 and sum(r["record_only"] for r in rows) == 8,
        f"main_denom={denom} record_only=8")
    chk("no_stop_trigger", denom < min(MILESTONES)
        and all("只记录不判停" in r["stop_label"] for r in rows),
        f"cum_main=0<min_milestone={min(MILESTONES)}")
    chk("signal_unique_8", len({r['signal_id'] for r in rows}) == 8)
    chk("versions_R1", all(b["version"] == VERSIONS[l] for l, b in ledgers.items()))

    # 负测试1: 降级标记单账缺失 (W4账头删G4, 行未改 -> D1捕获; 行+账头同删 -> 矩阵不符捕获)
    m = copy.deepcopy(ledgers); m["W4"]["downgrade_gaps"] = ("G2", "G5")
    e = reconcile(m); chk("neg_mark_missing_ledger_header", any(x.startswith("D1") for x in e), ";".join(e))
    m = copy.deepcopy(ledgers)
    m["62"]["rows"][0]["downgrade_gaps"] = ("G2", "G4", "G5")  # 单行缺G1
    e = reconcile(m); chk("neg_mark_missing_single_row", any(x.startswith("D1") for x in e), ";".join(e))
    # 负测试2: 分母误计降级filled (把filled_downgraded标main_counted)
    m = copy.deepcopy(ledgers)
    for b in m.values():
        for r in b["rows"]:
            if r["terminal"] == "filled_downgraded":
                r["main_counted"] = True
    e = reconcile(m); chk("neg_denom_counts_downgraded_filled", any(x.startswith("D2") for x in e), ";".join(e))
    # 负测试3: 重复入账 (同一signal_id再入另一账)
    m = copy.deepcopy(ledgers)
    dup = copy.deepcopy(m["62"]["rows"][0]); m["W4"]["rows"].append(dup)
    e = reconcile(m); chk("neg_duplicate_entry_cross_ledger",
        any(x.startswith("R2") for x in e) and any(x.startswith("R4") for x in e), ";".join(e))
    # 负测试4: 同账重复入账
    m = copy.deepcopy(ledgers); m["panic"]["rows"].append(copy.deepcopy(m["panic"]["rows"][0]))
    e = reconcile(m); chk("neg_duplicate_entry_same_ledger", any(x.startswith("R2") for x in e), ";".join(e))
    # 负测试5: 漏账一行 (守恒破)
    m = copy.deepcopy(ledgers); m["formal"]["rows"].pop()
    e = reconcile(m); chk("neg_missing_row", any(x.startswith(("R3", "R4")) for x in e), ";".join(e))
    # 负测试6: 版本不符
    m = copy.deepcopy(ledgers); m["W4"]["version"] = "2145-vX"
    e = reconcile(m); chk("neg_version_mismatch", any(x.startswith("R1") for x in e), ";".join(e))
    # 负测试7: 降级下偷开判停 (record_only关)
    m = copy.deepcopy(ledgers); m["62"]["rows"][0]["record_only"] = False
    e = reconcile(m); chk("neg_record_only_off", any(x.startswith("D3") for x in e), ";".join(e))

    n_pass = sum(ok for _, ok in checks)
    print(f"SUMMARY checks={len(checks)} pass={n_pass} fail={len(checks)-n_pass}")
    print("CONCLUSION downgrade+B four-ledger entry consistent, main_denom=0 record-only no stop trigger, "
          "reconciler catches mark-missing/denom-miscount/duplicate; formal_pass=0, no pass claim.")
    return 0 if n_pass == len(checks) else 1

if __name__ == "__main__":
    raise SystemExit(main())
