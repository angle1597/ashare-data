#!/usr/bin/env python3
"""2222: 2216穿透31例逐类映射2213回填五列误判落点（纯本地干跑，不联网不下单）。

依据原文（已用PAT拉取核对）:
- 2216 report.md: 穿透4类 P1 scenario/dry_run不一致10/10、P2 measured任意值8/8、
  P3 三前置False 6/6、P4 不可能分母7/7，合计31/31 errs=[]。
- 2213 report.md A7: 按2203五列回填（时刻/宣告/终态/分母/与干跑一致），
  不一致=STOP_SUMMARY_REVIEW停汇总复核不入S9。
GO风险为本项映射判定（非新实测）: direct=按2216原文落主码/GO不被拦截；
potential=锚点任意化、无法排除GO误判；no_upward=降级/空账类终态误判、不向上误判GO。
"""
from collections import Counter

COLUMNS = ["时刻", "宣告", "终态", "分母", "与干跑一致"]

# (id, 类, 用例原文要点, 误判落点列, GO风险)
CASES = [
    # P1 scenario/dry_run不一致 10例 -> 终态+与干跑一致（dry_run本身不在五列内）
    ("P1-01", "P1", "A+dry=GO_RECORD_ONLY", ["终态", "与干跑一致"], "no_upward"),
    ("P1-02", "P1", "A+dry=NO_GO_REFUSE_DENOM", ["终态", "与干跑一致"], "no_upward"),
    ("P1-03", "P1", "C+dry=GO_PAPER_MAIN落主码", ["终态", "与干跑一致"], "direct"),
    ("P1-04", "P1", "D+dry=GO_PAPER_MAIN落主码", ["终态", "与干跑一致"], "direct"),
    ("P1-05", "P1", "E+dry=GO_PAPER_MAIN落主码", ["终态", "与干跑一致"], "direct"),
    ("P1-06", "P1", "B+dry=NO_GO", ["终态", "与干跑一致"], "no_upward"),
    ("P1-07", "P1", "dry=任意串XYZ", ["终态", "与干跑一致"], "potential"),
    ("P1-08", "P1", "dry=空串", ["终态", "与干跑一致"], "potential"),
    ("P1-09", "P1", "dry=None", ["终态", "与干跑一致"], "potential"),
    ("P1-10", "P1", "dry=整数123", ["终态", "与干跑一致"], "potential"),
    # P2 measured任意值 8例 -> 对应measured列+一致列
    ("P2-01", "P2", "measured_terminal=乱填+consistent=X", ["终态", "与干跑一致"], "direct"),
    ("P2-02", "P2", "consistent=N明示不一致仍落主码", ["与干跑一致", "终态"], "direct"),
    ("P2-03", "P2", "consistent=Y但实测终态≠干跑终态", ["终态", "与干跑一致"], "direct"),
    ("P2-04", "P2", "measured_denom=(9,9,9)≠分母(1,1,1)", ["分母", "与干跑一致"], "direct"),
    ("P2-05", "P2", "measured_time=25:99:99", ["时刻"], "direct"),
    ("P2-06", "P2", "measured五列全None", COLUMNS[:], "direct"),
    ("P2-07", "P2", "measured五列全整数", COLUMNS[:], "direct"),
    ("P2-08", "P2", "consistent=空串", ["与干跑一致"], "direct"),
    # P3 三前置False 6例 -> 宣告+终态（前置本身不在五列内，回填无从检出）
    ("P3-01", "P3", "三前置全False+主码", ["宣告", "终态"], "direct"),
    ("P3-02", "P3", "任一单False+主码(其一)", ["宣告", "终态"], "direct"),
    ("P3-03", "P3", "任一单False+主码(其二)", ["宣告", "终态"], "direct"),
    ("P3-04", "P3", "任一单False+主码(其三)", ["宣告", "终态"], "direct"),
    ("P3-05", "P3", "全False+空账码", ["宣告", "终态"], "no_upward"),
    ("P3-06", "P3", "全False+ATTEMPTS_ONLY", ["宣告", "终态"], "no_upward"),
    # P4 不可能分母 7例 -> 分母+终态（derive_go_code只看fv>0+无GAP即落主码）
    ("P4-01", "P4", "分母(0,0,1)落主码", ["分母", "终态"], "direct"),
    ("P4-02", "P4", "分母(1,0,1)", ["分母", "终态"], "direct"),
    ("P4-03", "P4", "分母(0,1,1)", ["分母", "终态"], "direct"),
    ("P4-04", "P4", "分母(1,1,99) fv远超issued/attempts", ["分母", "终态"], "direct"),
    ("P4-05", "P4", "分母(2,3,3) fv>issued", ["分母", "终态"], "direct"),
    ("P4-06", "P4", "分母(3,1,2) fv>attempts", ["分母", "终态"], "direct"),
    ("P4-07", "P4", "分母(0,5,5)", ["分母", "终态"], "direct"),
]

def main():
    print("2222 2216穿透31例 -> 2213回填五列(时刻/宣告/终态/分母/与干跑一致) 映射干跑")
    for cid, cls, desc, cols, risk in CASES:
        print(f"{cid} [{cls}] {desc} -> 落点:{'/'.join(cols)} GO风险:{risk}")
    by_class = Counter(c[1] for c in CASES)
    by_col = Counter(col for c in CASES for col in c[3])
    by_risk = Counter(c[4] for c in CASES)
    print(f"逐类计数: P1={by_class['P1']} P2={by_class['P2']} P3={by_class['P3']} P4={by_class['P4']} 合计={len(CASES)}")
    print("逐列落点命中: " + " ".join(f"{col}={by_col[col]}" for col in COLUMNS)
          + f" 总命中={sum(by_col.values())}")
    print(f"GO风险: direct={by_risk['direct']} potential={by_risk['potential']} no_upward={by_risk['no_upward']}")
    stop = by_risk["direct"] + by_risk["potential"] > 0
    print("判定: " + ("STOP 明示停汇总复核(STOP_SUMMARY_REVIEW,不入S9): 存在可致GO误判穿透,"
          "回填五列不得作GO依据,维持fail-closed NO_GO_REFUSE_DENOM,只判据不下单,正式过线0"
          if stop else "无GO误判穿透"))

    checks = []
    def chk(name, cond):
        checks.append((name, bool(cond)))
    chk("total_31", len(CASES) == 31)
    chk("class_counts_10_8_6_7", (by_class["P1"], by_class["P2"], by_class["P3"], by_class["P4"]) == (10, 8, 6, 7))
    chk("ids_unique", len({c[0] for c in CASES}) == 31)
    chk("every_case_mapped_to_valid_columns",
        all(c[3] and set(c[3]) <= set(COLUMNS) for c in CASES))
    chk("every_column_hit_at_least_once", all(by_col[col] >= 1 for col in COLUMNS))
    chk("column_hits_3_8_28_10_17",
        tuple(by_col[col] for col in COLUMNS) == (3, 8, 28, 10, 17))
    chk("risk_counts_22_4_5",
        (by_risk["direct"], by_risk["potential"], by_risk["no_upward"]) == (22, 4, 5))
    chk("go_misjudge_exists_so_stop", stop and by_risk["direct"] >= 1)
    chk("p2_02_consistent_N_direct_go",
        any(c[0] == "P2-02" and c[4] == "direct" and "与干跑一致" in c[3] for c in CASES))
    chk("p3_prereq_not_in_columns_lands_announce_terminal",
        all(set(c[3]) == {"宣告", "终态"} for c in CASES if c[1] == "P3"))
    for name, ok in checks:
        print(f"check {name}: {'PASS' if ok else 'FAIL'}")
    passed = sum(ok for _, ok in checks)
    print(f"checks {passed}/{len(checks)} {'PASS' if passed == len(checks) else 'FAIL'}")
    return 0 if passed == len(checks) else 1

if __name__ == "__main__":
    raise SystemExit(main())
