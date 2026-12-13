# 2213: first-window fail-closed declaration + 09:00 unique action sequence (final).
# Synthesis of 2208 action table + 2206 unjudgeable + 2207 not-adopted.
# Pure local construction, no network, no orders, criteria only.
# Source conclusions (2206/2207/2208 report+output, 2026-12-14):
#  2206 P1/P2/P3 all without verified data-source command -> first window
#       unjudgeable, filled_verified=None (not 0) -> NO_GO_REFUSE_DENOM.
#  2207 R1-R4 revision NOT adopted (2186/2183 unreplaced; verbatim 2200 still
#       misses D04/D05/D06), 120-combo conflicts 96 not cleared.
#  2208 one-page table: missing precondition overrides every GO; five dry-run
#       terminals A/B=GO_PAPER_MAIN C/E=NO_GO_REFUSE_DENOM D=GO_RECORD_ONLY.

PRECOND_OK = False      # 2206: P1/P2/P3 no verified command
ADOPTED = False         # 2207: R1-R4 not adopted, conflicts 96 uncleared
FILLED_VERIFIED = None  # 2206: missing is None, never filled with 0

DECLARATION = (
    "[首窗fail-closed宣告 09:00唯一宣告] 首窗不可判: 三前置明示位P1逐行分类/"
    "P2 main_counted/P3对账PASS均无真实已核实数据源命令(2206, 未核实不编命令), "
    "filled_verified=None不填0, 落NO_GO_REFUSE_DENOM; 2200的R1-R4修订稿未通过"
    "采纳验收(2207: 2186/2183原文未替换, 逐字替换仍漏D04-D06), R1-R4未生效, "
    "以原文为准, 120组合冲突96未清零, 不得宣称时序一致; 按2208动作表, 前置缺位"
    "fail-closed覆盖一切GO, A/B不得落GO_PAPER_MAIN、D不得落GO_RECORD_ONLY; "
    "冻结入账/分母/汇总, 降级前不停/暂缓判定不得沿用; 只判据不下单, 正式过线0。"
    "解除条件(缺一不解除, 解除后须重判不自动落GO): P1/P2/P3逐位真实命令核实"
    "+2207的28项采纳验收全过, 或人工裁决落记。"
)

SEQUENCE = [
    ("A1", "09:00", "按2208一页表步1核前置清单(生成器sha/三锚310-314-315/UNVERIFIED=4/三前置P1P2P3)"),
    ("A2", "09:00", "判三前置: P1/P2/P3均无已核实命令(2206)->首窗不可判, 不真抓取不编命令"),
    ("A3", "09:00", "判采纳态: R1-R4未采纳未生效(2207), 以2186/2183原文为准, 不宣称时序一致"),
    ("A4", "09:00", "只发一条宣告: 上文首窗fail-closed宣告原文照发, 不另发GO/不停宣告"),
    ("A5", "09:00", "落终态NO_GO_REFUSE_DENOM: filled_verified=None不填0, 覆盖一切GO(2208)"),
    ("A6", "09:00", "冻结入账/分母/汇总, 降级前不停/暂缓判定不沿用, 不临场分叉"),
    ("A7", "09:00", "按2203五列回填(时刻/宣告/终态/分母/与干跑一致), 不一致=STOP_SUMMARY_REVIEW停汇总复核不入S9"),
    ("A8", "09:00", "停在终态: 只判据不下单, 等解除条件齐备后重判, 不自动落GO"),
]

SCEN = [
    ("A全顺", "GO_PAPER_MAIN"), ("B首FAIL回退成功", "GO_PAPER_MAIN"),
    ("C二次FAIL", "NO_GO_REFUSE_DENOM"), ("D污染", "GO_RECORD_ONLY"),
    ("E同刻", "NO_GO_REFUSE_DENOM"),
]

def terminal(dry, precond_ok=PRECOND_OK, adopted=ADOPTED):
    # Deterministic single terminal: any missing gate blocks every GO.
    if not precond_ok or not adopted:
        return "NO_GO_REFUSE_DENOM"
    return dry

def main():
    lines = ["=== 2213 首窗fail-closed宣告与09:00唯一动作终版(2208+2206+2207) 只判据不下单 ===",
             "STATE precond_ok=%s adopted=%s filled_verified=%s" % (PRECOND_OK, ADOPTED, FILLED_VERIFIED),
             "[宣告文案终版]", DECLARATION,
             "[09:00唯一动作序列]"]
    for sid, t, act in SEQUENCE:
        lines.append("STEP %s %s %s" % (sid, t, act))
    lines.append("[五情形干跑: 当前态唯一终态]")
    results = {}
    for name, dry in SCEN:
        term = terminal(dry)
        results[name] = term
        lines.append("SCENARIO %s dry=%s final=%s" % (name, dry, term))
    again = {n: terminal(d) for n, d in SCEN}
    checks = [
        ("decl_has_2206_unjudgeable", "首窗不可判" in DECLARATION and "P1" in DECLARATION and "P2" in DECLARATION and "P3" in DECLARATION),
        ("decl_has_2207_not_adopted", "未通过采纳验收" in DECLARATION and "R1-R4未生效" in DECLARATION and "冲突96未清零" in DECLARATION and "D04-D06" in DECLARATION),
        ("decl_has_2208_override", "覆盖一切GO" in DECLARATION and "GO_PAPER_MAIN" in DECLARATION),
        ("decl_none_not_zero_no_order", "filled_verified=None不填0" in DECLARATION and "只判据不下单" in DECLARATION and "正式过线0" in DECLARATION),
        ("decl_release_not_auto_go", "缺一不解除" in DECLARATION and "不自动落GO" in DECLARATION),
        ("sequence_8_ordered_unique", [s for s, _, _ in SEQUENCE] == ["A%d" % i for i in range(1, 9)] and all(t == "09:00" for _, t, _ in SEQUENCE)),
        ("sequence_single_declaration", sum("只发一条宣告" in a for _, _, a in SEQUENCE) == 1),
        ("scenarios_5_each_one_terminal", len(results) == 5 and results == again),
        ("all_final_no_go", set(results.values()) == {"NO_GO_REFUSE_DENOM"}),
        ("no_go_survives_current_state", all(not terminal(d).startswith("GO") for _, d in SCEN)),
        ("gates_both_needed_logic_only", terminal("GO_PAPER_MAIN", True, True) == "GO_PAPER_MAIN" and terminal("GO_PAPER_MAIN", True, False) == "NO_GO_REFUSE_DENOM" and terminal("GO_PAPER_MAIN", False, True) == "NO_GO_REFUSE_DENOM"),
        ("filled_verified_is_none", FILLED_VERIFIED is None),
    ]
    for k, v in checks:
        lines.append("CHECK %s=%s" % (k, "PASS" if v else "FAIL"))
    p = sum(v for _, v in checks)
    lines.append("VERDICT FIRST_WINDOW_FAIL_CLOSED_FINAL: 五情形当前态唯一终态全NO_GO_REFUSE_DENOM, 09:00只发一条宣告走A1-A8, 只判据不下单, 正式过线0")
    lines.append("SUMMARY checks=%d pass=%d fail=%d" % (len(checks), p, len(checks) - p))
    out = "\n".join(lines) + "\n"
    print(out, end="")
    with open(__file__.rsplit("/", 1)[0] + "/output.txt", "w", encoding="utf-8") as f:
        f.write(out)

if __name__ == "__main__":
    main()
