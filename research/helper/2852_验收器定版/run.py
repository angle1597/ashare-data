#!/usr/bin/env python3
"""2852 2846修复版 vs 2824原版 对照定版建议 (文本级对照+负例全集汇总).

只读两份 run.py 做关键守卫存在性检查, 汇总 2836/2843/2846 已实测负例结论
(出处见 HELPER_TODO 副本对应行与 2846 report/output), 给定版建议.
不替换正式验收器, 不联网, 不读真实行情数据, formal_pass=0.
退出码: 0=文本检查与预期一致; 1=任一预期不符 (须人工复核, fail-closed).
"""
import os, sys

P2824 = os.path.expanduser(
    "~/workspace/helper2846_2850/_inputs/research__helper__2824_isST验收器__run.py")
P2846 = os.path.expanduser(
    "~/workspace/helper2846_2850/2846_验收器修复/run.py")
HERE = os.path.dirname(os.path.abspath(__file__))

# (守卫, 2824应含子串或None, 2824应不含或None, 2846应含或None, 2846应不含或None, 说明)
CHECKS = [
    ("duplicate_key_guard", None, "duplicate_keys",
     "duplicate_keys", None, "G1: 2846新增重复键计数挂ITEM6; 2824 dict静默覆盖"),
    ("duplicate_silent_overwrite_2824", "supp[(x['date'], x['symbol'])] = x", None,
     None, None, "2824补数载入同键last-win无告警 (2843实测漏检)"),
    ("date_order_guard", None, "date_order_violations",
     "date_order_violations", None, "G3: 2846新增行序单调检查挂ITEM6; 2824行序不敏感"),
    ("turnover_cap", None, "TURNOVER_MAX",
     "TURNOVER_MAX_PCT = 100.0", None, "G2: 2846新增turnover上限100草案挂ITEM2; 2824无上限"),
    ("turnover_cap_applied", None, None,
     "0 <= nv <= TURNOVER_MAX_PCT", None, "2846 ITEM2 turnover有效须在[0,100]"),
    ("amount_negative_guard", "nv >= 0", None,
     "nv >= 0", None, "两版amount均查有限且>=0 (2843 amount负值两版逻辑均拦截)"),
    ("source_annotation", "_source", None,
     "_source", None, "两版均逐行源标注计数 (2836源空拦截逻辑保留)"),
    ("isst_bounds", "'0', '1'", None,
     '"0", "1"', None, "两版isST均限{0,1}等枚举 (2836 isST=2拦截逻辑保留)"),
    ("provenance_six_keys", "blocked_rows_not_formal", None,
     "blocked_rows_not_formal", None, "两版provenance六键+两承诺true (2836承诺false拦截保留)"),
    ("coverage_denominator_2824", "ext_keys = [(d, s) for (d, s) in rows", None,
     None, None, "2824延段分母=合并csv延段行(期望宇宙), 缺日/缺行即覆盖不足FAIL"),
    ("coverage_denominator_2846", None, None,
     "ext_keys = sorted(uniq)", None, "2846分母=补数自身唯一键, 缺日只缩分母=覆盖缺日回归风险(未实测,文本推断)"),
    ("panel_fallback_2824", "panel_map", None,
     None, "panel_map", "2824支持面板延段/合并csv回填(路径A); 2846草案无此回退"),
    ("liqa_pit_2824", "pub <= date", None,
     None, "pub <=", "2824 liqaShare按pubDate PIT取; 2846为静态dict无PIT"),
    ("real_io_cli_2824", "--supp-dir", None,
     None, "--supp-dir", "2824读真实面板/csv+--supp-dir一键判定; 2846仅合成validate()草案"),
    ("validate_draft_2846", None, "def validate(",
     "def validate(rows, prov", None, "2846是可移植校验函数草案, 非drop-in正式验收器"),
]

# 六项判据 diff: (项, 2824, 2846, 判定)
ITEM_DIFF = [
    ("ITEM1 isST", "isST∈{0,1}+逐行源+锚点变更有源; 取值补数>合并csv>bs面板",
     "同阈值同计数; 仅补数行+传入anchor_isst", "判据同, 取值面收窄"),
    ("ITEM2 amount/turnover", "有限>=0+逐行源, 无上限",
     "amount同; turnover加<=100.0草案上限(G2)", "新增守卫, 阈值待2851核"),
    ("ITEM3 Cf", "cf>0+源; 锚点|r-1|<0.001占比=1.0 (面板C/close_bs)",
     "同阈值; 锚点由传入dict", "判据同, 锚点来源不同"),
    ("ITEM4 valid", "finite(Cf)且|R|<=0.25, 无前值bad=False",
     "逐字同逻辑", "同"),
    ("ITEM5 close_bs/宇宙", "close_bs>0+源; 宇宙valid&非ST&Cf>=3&CAP>0, >=30/日; CAP用liqa PIT",
     "同阈值; liqa静态dict无PIT; 分母=补数键", "判据同, PIT/分母退化"),
    ("ITEM6 process", "provenance六键+两承诺true",
     "同 + G1重复键/G3日期乱序结构守卫", "增强"),
]

# 负例全集: (来源, 例, 2824实测, 2846实测/推断)
NEG = [
    ("2836", "源标注空", "FAIL 4/6 拦截", "未实测; 文本推断拦截(src_ok计数保留)"),
    ("2836", "isST=2越界", "FAIL 4/6 拦截", "未实测; 文本推断拦截(枚举保留)"),
    ("2836", "provenance承诺false", "FAIL 5/6 拦截", "未实测; 文本推断拦截(六键保留)"),
    ("2836", "覆盖缺日", "FAIL 1/6 拦截", "未实测; 文本推断不拦截(ext_keys=sorted(uniq)缩分母) 回归风险"),
    ("2843", "重复行精确", "6/6 漏检", "2846复测 FAIL 5/6 ITEM6 拦截"),
    ("2843", "重复行冲突(amount x10)", "6/6 漏检", "2846复测 FAIL 5/6 ITEM6 拦截"),
    ("2843", "日期乱序(全表逆序)", "6/6 漏检", "2846复测 FAIL 5/6 ITEM6 拦截"),
    ("2843", "amount=-1", "FAIL 5/6 ITEM2 拦截", "2846未复测此例; 文本推断拦截(nv>=0保留)"),
    ("2843", "turnover=10000", "6/6 漏检", "2846复测 FAIL 5/6 ITEM2 拦截(>100)"),
    ("对照", "合成全覆盖无篡改", "6/6 (2832/2836/2843)", "6/6 (2846自测, 40股x4日合成)"),
    ("真实", "当前真实数据自检", "0/6 全FAIL (2824)", "无真实数据运行 未核实 (仅合成)"),
]

PRECONDITIONS = [
    "P1 turnover单位/上限: 待2851核全量历史turnover最大值/分位, 确认100.0百分数上限不误杀真实行后才定稿; 温和口径混淆(分数误填)上限拦不住, 须靠源标注口径声明",
    "P2 以2824为骨架移植G1/G2/G3, 不以2846文件整体替换: 保留合并csv期望宇宙分母(覆盖缺日拦截)、面板/合并csv回填路径A、liqa PIT、--supp-dir CLI与exit语义(0=6/6)",
    "P3 移植后负例全集复跑: 2836四类+2843四类(重复拆2例共9例)+合成对照6/6+当前真实0/6, 全拦截才定版; 特别复测覆盖缺日不得回归",
    "P4 G1/G3守卫范围扩到合并csv载入行(2824 rows dict同样静默覆盖), 不只ext_fields; turnover上限对面板turn回退值同样适用",
    "P5 定版只改验收器不改六项判据数值; 替换动作另行确认, 本项只建议不擅自替换, BLOCKED不因此解除",
]


def main():
    lines = []
    def emit(s=""):
        lines.append(s); print(s)
    texts = {}
    for tag, p in (("2824", P2824), ("2846", P2846)):
        ok = os.path.exists(p)
        texts[tag] = open(p, encoding="utf-8").read() if ok else ""
        emit(f"INPUT {tag} path={p} exists={int(ok)} chars={len(texts[tag])}")
    emit("--- GUARD_TEXT_CHECKS ---")
    bad = []
    for name, a_has, a_not, b_has, b_not, note in CHECKS:
        res = []
        for tag, has, hasnot in (("2824", a_has, a_not), ("2846", b_has, b_not)):
            if has is not None:
                res.append(has in texts[tag])
            if hasnot is not None:
                res.append(hasnot not in texts[tag])
        met = all(res) and bool(texts["2824"]) and bool(texts["2846"])
        if not met:
            bad.append(name)
        emit(f"CHECK {name} met={int(met)} note={note}")
    emit("--- ITEM_DIFF_1_TO_6 ---")
    for item, a, b, verdict in ITEM_DIFF:
        emit(f"{item} | 2824: {a} | 2846: {b} | {verdict}")
    emit("--- NEGATIVE_MATRIX_2836_2843_2846 ---")
    for src, case, a, b in NEG:
        emit(f"NEG {src} {case} | 2824={a} | 2846={b}")
    emit("--- PRECONDITIONS ---")
    for p in PRECONDITIONS:
        emit(p)
    emit("VERDICT recommend=conditional_adopt_guards_not_direct_replace "
         "direct_replace=0 adopt_G1_G2_G3_into_2824_skeleton=1 "
         "pending_2851_turnover_cap=1 coverage_regression_risk=1 "
         "blocked_maintained=1 formal_pass=0 trials=0_new paper_only=1 no_network=1")
    emit(f"OVERALL text_checks={len(CHECKS)-len(bad)}/{len(CHECKS)} mismatches={bad} "
         f"neg_categories=8 neg_cases=9 control_both_6/6=1 formal_pass=0")
    with open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
