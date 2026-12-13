#!/usr/bin/env python3
"""1753 联动清单完整性校验：1748共同确认点5项原文逐字可寻于1748报告与本报告、九项确认点逐字可寻于1748/1743与本报告、5x9=45格矩阵行与九项反向清单在报告、格数分类合计45、勾选全待勾选。只记录不替裁定。"""
import pathlib, sys
from collections import Counter
FIELDS=['signal_price', 'price_source', 'substitute_used', 'substitute_kind', 'dev_auction_signal_pct', 'prev_close（W4分列）', 'limit_price（W4分列）', 'recorder_signal_price', 'status/missing_reason/upstream_ref']
CONFIRM=['勾A或B；若A确认三界原文；若B确认留空+missing/not_captured口径', '勾A或B；若B明示留空填法，空值校验口径随之确认', '勾A或B；若A列全白名单范围（含W4两字段与否）', '勾A或B；若B明示删字段或恒空二选一', '勾A或B；若A明示标记继承与否；若B确认upstream指向', '随主裁法明示含/不含白名单、同禁/不同禁', '随prev_close口径明示；另明示派生公式或标未核实', '明示随/不随signal_price口径及一致性校验要求', '勾A或B；若B明示not_captured拉伸承接范围']
COMMON=['无论哪种裁法：四码不变不新增、`route_unverified`不表已用替代源、冻结留痕、改定义=新编号（沿1718/1681）。', '状态列一律「☐ 待冻结（12-14前）」；冻结前首日该字段填法/校验口径不得据本表判过/判不过。', '二选一裁定本身（A或B），12-14前冻结留痕；未冻结则首日九项填法/校验分支无据，本表不替裁定、不判定就绪。', '`close_price`事后补录允许与否、1672记录器20字段是否已含公共字段（未核实，沿1713）——影响首日收盘后补录与公共字段落位，未核实。', '14项两裁法处理相同：首日该14项不因九项待冻结而改填法，本表不重列、不扩大分歧范围。']
MATRIX=['DDDDGGGGD', 'DDDDDDDDD', 'DDDDDDDDD', '-------UU', '---------']
SYM={"D":"●","G":"○","U":"◐","-":"—"}
MATRIX_ROWS=['| C1 | ● | ● | ● | ● | ○ | ○ | ○ | ○ | ● |', '| C2 | ● | ● | ● | ● | ● | ● | ● | ● | ● |', '| C3 | ● | ● | ● | ● | ● | ● | ● | ● | ● |', '| C4 | — | — | — | — | — | — | — | ◐ | ◐ |', '| C5 | — | — | — | — | — | — | — | — | — |']
REV=['C1●、C2●、C3●', 'C1●、C2●、C3●', 'C1●、C2●、C3●', 'C1●、C2●、C3●', 'C1○、C2●、C3●', 'C1○、C2●、C3●', 'C1○、C2●、C3●', 'C1○、C2●、C3●、C4◐', 'C1●、C2●、C3●、C4◐']
def main():
    here=pathlib.Path(__file__).resolve().parent
    report=(here/"report.md").read_text(encoding="utf-8")
    srcs={}
    for name in ("1743_task","1748_task"):
        p=pathlib.Path.home()/"workspace"/name/"report.md"
        srcs[name]=p.read_text(encoding="utf-8") if p.exists() else ""
        print(f"source_{name}_loaded={'yes' if srcs[name] else 'no (repo rerun: verbatim excerpts in report only)'}")
    checks=[]
    def ck(n,ok): checks.append((n,bool(ok)))
    cnt=Counter("".join(MATRIX))
    print("common=",len(COMMON),"fields=",len(FIELDS),"cells=",sum(cnt.values()))
    for k in "DGU-": print(f"cell {SYM[k]}={cnt[k]}")
    ck("matrix_5x9_45", len(MATRIX)==5 and all(len(r)==9 for r in MATRIX) and sum(cnt.values())==45)
    ck("cell_counts", cnt["D"]==23 and cnt["G"]==4 and cnt["U"]==2 and cnt["-"]==16)
    ck("counts_in_report", all(s in report for s in ["●直接23格","○通用4格","◐待核实联动2格","—无直接16格","合计45格","5×9=45格"]))
    for i,c in enumerate(COMMON,1):
        ck(f"common_in_report:C{i}", c in report)
        if srcs["1748_task"]: ck(f"common_in_1748:C{i}", c in srcs["1748_task"])
    for f,cf in zip(FIELDS,CONFIRM):
        ck(f"field:{f}", f in report)
        ck(f"confirm_in_report:{f}", cf in report)
        if srcs["1748_task"]: ck(f"confirm_in_1748:{f}", cf in srcs["1748_task"])
        if srcs["1743_task"]: ck(f"confirm_in_1743:{f}", cf in srcs["1743_task"])
    for i,row in enumerate(MATRIX_ROWS,1):
        ck(f"matrix_row:C{i}", row in report)
    for f,codes in zip(FIELDS,REV):
        ck(f"reverse:{f}", codes in report)
    # reverse completeness: each non-dash cell appears in that field's reverse codes
    for j,f in enumerate(FIELDS):
        expect=[f"C{i+1}{SYM[MATRIX[i][j]]}" for i in range(5) if MATRIX[i][j]!="-"]
        ck(f"reverse_complete:{f}", all(e in REV[j] for e in expect) and len(expect)==REV[j].count("C"))
    ck("all_pending_tick", "全待勾选" in report and "☑" not in report and report.count("☐ 待勾选（12-14前冻结）")>=9)
    ck("no_ruling", "不替裁定" in report and "已裁定" not in report and "推荐A" not in report and "推荐B" not in report)
    ck("no_readiness", "不判定就绪" in report and "已就绪" not in report)
    ck("p2_na_unverified", "N/A" in report.split("可复跑命令")[0] and "未核实" in report.split("可复跑命令")[0])
    ck("only_record_pending_freeze", "只记录待12-14前冻结" in report and "不是已生效规则" in report)
    ck("legend", all(s in report for s in ["●直接联动","○通用约束","◐待核实联动","—无直接字段联动"]))
    failed=[n for n,ok in checks if not ok]
    for n,ok in checks: print(("PASS " if ok else "FAIL ")+n)
    print(f"checks {len(checks)-len(failed)}/{len(checks)} {'PASS' if not failed else 'FAIL'}")
    return 1 if failed else 0
if __name__=="__main__": sys.exit(main())
