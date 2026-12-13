# 2208: merge 2198 execution card + 2203 backfill template + 2202 checklist
# into one-page first-window action table; any not-judgeable item fail-closed.
# Pure local construction, no network, no orders. Sources verified via PAT
# get-file 2026-12-14: 2198 report sha fe611707, 2202 dd93378c, 2203 f2976919.

# 2202 checklist: (item, judgeable, fail_closed_action)
CHECKLIST = [
    ("生成器sha与09:01基线逐字相等", True, "拉不到=DEGRADED_UNKNOWN,不落GO"),
    ("三锚310/314/315行GREEN", True, "AMBER重定位/REVIEW禁落码/RED规格失效"),
    ("UNVERIFIED计数=4", True, "不等禁落码待复核"),
    ("三前置明示位P1/P2/P3(classification/main_counted/reconciliation)", False,
     "FAIL_CLOSED:首窗不可判,filled_verified=None(不填0),落NO_GO_REFUSE_DENOM"),
]
# 2198 card rules; adopted=False -> explicit downgrade fail-closed
CARD = [
    ("停汇总=暂停待回退≠终态停记;二次FAIL才NO_GO_REFUSE_DENOM", True, "-"),
    ("值域层:归一化/折叠/嵌入拒入分母,id逐字命中", False,
     "FAIL_CLOSED:未采纳降级,污染情形停记处置,不得宣称生产生效"),
    ("排序R1-R4:降级连带停记/同刻降级>停>不停/无时点fail-closed", False,
     "FAIL_CLOSED:未采纳降级,同刻情形停记处置"),
    ("明示0:0入判停分母,fv=0不落GO_PAPER_MAIN", True, "-"),
]
# 2198 five scenarios = 2203 template rows
SCEN = [
    ("A全顺", "GO_PAPER_MAIN"), ("B首FAIL回退成功", "GO_PAPER_MAIN"),
    ("C二次FAIL", "NO_GO_REFUSE_DENOM"), ("D污染", "GO_RECORD_ONLY"),
    ("E同刻", "NO_GO_REFUSE_DENOM"),
]
FILL = ["时刻", "宣告", "终态", "分母(issued/attempts/filled_verified)", "与干跑一致(Y/N)"]

def merged_terminal(term, precond_ok):
    # 2202 gate overrides card: missing precondition blocks any GO
    if not precond_ok and term.startswith("GO"):
        return "NO_GO_REFUSE_DENOM(2202前置不可判fail-closed覆盖)"
    return term

def main():
    lines = ["=== 09:00首窗一页动作表(2198卡+2203回填+2202清单) 只判据不下单 ===",
             "[步1 09:00前置清单2202]"]
    for name, ok, fc in CHECKLIST:
        lines.append(f"CHECK {name} judgeable={ok} fail_closed={fc}")
    lines.append("[步2 执行卡2198]")
    for name, adopted, fc in CARD:
        lines.append(f"CARD {name} adopted_verified={adopted} downgrade={fc}")
    lines.append("[步3 五情形动作+回填2203] 回填列=" + "/".join(FILL)
                 + " 不一致=STOP_SUMMARY_REVIEW(停汇总暂停待回退,不入S9)")
    for name, term in SCEN:
        lines.append(f"SCENARIO {name} dry={term} "
                     f"merged_if_precond_missing={merged_terminal(term, False)} "
                     f"merged_if_precond_ok={merged_terminal(term, True)}")
    checks = []
    checks.append(("checklist_4_items", len(CHECKLIST) == 4))
    checks.append(("not_judgeable_all_fail_closed",
                   all("FAIL_CLOSED" in fc for _, ok, fc in CHECKLIST if not ok)))
    checks.append(("unadopted_all_downgrade_fail_closed",
                   all("FAIL_CLOSED" in fc for _, ad, fc in CARD if not ad)))
    checks.append(("missing_precond_blocks_all_GO",
                   all(not merged_terminal(t, False).startswith("GO") for _, t in SCEN)))
    checks.append(("scenarios_5_unique", len({n for n, _ in SCEN}) == 5))
    checks.append(("fill_fields_5", len(FILL) == 5))
    checks.append(("none_not_zero_for_missing",
                   any("filled_verified=None" in fc for _, _, fc in CHECKLIST)))
    for k, v in checks:
        lines.append(f"CHECK {k}={'PASS' if v else 'FAIL'}")
    p = sum(v for _, v in checks)
    lines.append("VERDICT FIRST_WINDOW_NOT_JUDGEABLE_UNTIL_P1P2P3_SOURCE: "
                 "三前置无已核实命令前A/B不得落GO_PAPER_MAIN,正式过线0")
    lines.append(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p}")
    out = "\n".join(lines) + "\n"
    print(out, end="")
    with open(__file__.rsplit("/", 1)[0] + "/output.txt", "w", encoding="utf-8") as f:
        f.write(out)

if __name__ == "__main__":
    main()
