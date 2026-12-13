#!/usr/bin/env python3
"""1758 直接23格逐项校验：1753矩阵5x9格数、D01-D23逐格与矩阵●位一一对应、逐共同点5/9/9/0/0与逐九项3/3/3/3/2/2/2/2/3双向合计23、非直接22余数、勾选全待勾选。只记录不替裁定。"""
import pathlib, sys
from collections import Counter
FIELDS=['signal_price','price_source','substitute_used','substitute_kind','dev_auction_signal_pct','prev_close（W4分列）','limit_price（W4分列）','recorder_signal_price','status/missing_reason/upstream_ref']
MATRIX=['DDDDGGGGD','DDDDDDDDD','DDDDDDDDD','-------UU','---------']
SYM={"D":"●","G":"○","U":"◐","-":"—"}
MATRIX_ROWS=['| C1 | ● | ● | ● | ● | ○ | ○ | ○ | ○ | ● |','| C2 | ● | ● | ● | ● | ● | ● | ● | ● | ● |','| C3 | ● | ● | ● | ● | ● | ● | ● | ● | ● |','| C4 | — | — | — | — | — | — | — | ◐ | ◐ |','| C5 | — | — | — | — | — | — | — | — | — |']
# (格号, 共同点行0基, 九项列0基) 按共同点->九项序
DIRECT=[(f"D{n:02d}",i,j) for n,(i,j) in enumerate([(i,j) for i in range(5) for j in range(9) if MATRIX[i][j]=="D"],1)]
def main():
    here=pathlib.Path(__file__).resolve().parent
    report=(here/"report.md").read_text(encoding="utf-8")
    p=pathlib.Path.home()/"workspace"/"1753_task"/"report.md"
    src=p.read_text(encoding="utf-8") if p.exists() else ""
    print(f"source_1753_task_loaded={'yes' if src else 'no (repo rerun: verbatim excerpts in report only)'}")
    checks=[]
    def ck(n,ok): checks.append((n,bool(ok)))
    cnt=Counter("".join(MATRIX))
    rows=[r.count("D") for r in MATRIX]
    cols=[sum(1 for i in range(5) if MATRIX[i][j]=="D") for j in range(9)]
    print("common=5 fields=9 cells=",sum(cnt.values()))
    for k in "DGU-": print(f"cell {SYM[k]}={cnt[k]}")
    print("direct_by_common=",rows,"sum=",sum(rows))
    print("direct_by_field=",cols,"sum=",sum(cols))
    print("direct_cells="," ".join(f"{d}=C{i+1}x{j+1}" for d,i,j in DIRECT))
    ck("matrix_5x9_45",len(MATRIX)==5 and all(len(r)==9 for r in MATRIX) and sum(cnt.values())==45)
    ck("cell_counts",cnt["D"]==23 and cnt["G"]==4 and cnt["U"]==2 and cnt["-"]==16)
    ck("direct_23_unique",len(DIRECT)==23 and len({(i,j) for _,i,j in DIRECT})==23)
    ck("by_common_5_9_9_0_0",rows==[5,9,9,0,0] and sum(rows)==23)
    ck("by_field_3_3_3_3_2_2_2_2_3",cols==[3,3,3,3,2,2,2,2,3] and sum(cols)==23)
    ck("nondirect_22_total45",45-23==22 and cnt["G"]+cnt["U"]+cnt["-"]==22)
    ck("counts_in_report",all(s in report for s in ["●直接23格","C1=5/C2=9/C3=9/C4=0/C5=0","3/3/3/3/2/2/2/2/3","非直接合计22格","23＋22=45格","D01–D23"]))
    for d,i,j in DIRECT:
        ck(f"direct_row:{d}",f"| {d} | C{i+1} | {j+1} | `{FIELDS[j]}` |" in report)
    for i,row in enumerate(MATRIX_ROWS,1):
        ck(f"matrix_row:C{i}",row in report)
        if src: ck(f"matrix_row_in_1753:C{i}",row in src)
    if src: ck("counts_in_1753",all(s in src for s in ["●直接23格","○通用4格","◐待核实联动2格","—无直接16格"]))
    ck("c3_split_6plus3","直接勾A或B的1/2/3/4/5/9共6格＋随主裁法传导的6/7/8共3格" in report and "D20–D22为传导" in report)
    ck("all_pending_tick","全待勾选" in report and "☑" not in report and report.count("☐ 待勾选（12-14前冻结）")>=23)
    ck("no_ruling","不替裁定" in report and "已裁定" not in report and "推荐A" not in report and "推荐B" not in report)
    ck("no_readiness","不判定就绪" in report and "已就绪" not in report)
    ck("p2_na_unverified","N/A" in report.split("可复跑命令")[0] and "未核实" in report.split("可复跑命令")[0])
    ck("only_record_pending_freeze","只记录待12-14前冻结" in report and "不是已生效规则" in report)
    failed=[n for n,ok in checks if not ok]
    for n,ok in checks: print(("PASS " if ok else "FAIL ")+n)
    print(f"checks {len(checks)-len(failed)}/{len(checks)} {'PASS' if not failed else 'FAIL'}")
    return 1 if failed else 0
if __name__=="__main__": sys.exit(main())
