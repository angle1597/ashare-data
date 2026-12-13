#!/usr/bin/env python3
"""1763 零直接格构成校验：1758矩阵5x9、N01-N22与非●位一一对应、C4/C5直接0、逐共同点4/0/0/9/9与逐九项2/2/2/2/3/3/3/3/2双向合计22、符号○4/◐2/—16、勾选全待勾选。只记录不替裁定。"""
import pathlib, sys
from collections import Counter
FIELDS=['signal_price','price_source','substitute_used','substitute_kind','dev_auction_signal_pct','prev_close（W4分列）','limit_price（W4分列）','recorder_signal_price','status/missing_reason/upstream_ref']
MATRIX=['DDDDGGGGD','DDDDDDDDD','DDDDDDDDD','-------UU','---------']
SYM={"D":"●","G":"○","U":"◐","-":"—"}
LABEL={"G":"○通用","U":"◐待核实联动","-":"—无直接"}
MATRIX_ROWS=['| C1 | ● | ● | ● | ● | ○ | ○ | ○ | ○ | ● |','| C2 | ● | ● | ● | ● | ● | ● | ● | ● | ● |','| C3 | ● | ● | ● | ● | ● | ● | ● | ● | ● |','| C4 | — | — | — | — | — | — | — | ◐ | ◐ |','| C5 | — | — | — | — | — | — | — | — | — |']
NONDIRECT=[(f"N{n:02d}",i,j) for n,(i,j) in enumerate([(i,j) for i in range(5) for j in range(9) if MATRIX[i][j]!="D"],1)]
def main():
    here=pathlib.Path(__file__).resolve().parent
    report=(here/"report.md").read_text(encoding="utf-8")
    p=pathlib.Path.home()/"workspace"/"1758_task"/"report.md"
    src=p.read_text(encoding="utf-8") if p.exists() else ""
    print(f"source_1758_task_loaded={'yes' if src else 'no (repo rerun: verbatim excerpts in report only)'}")
    checks=[]
    def ck(n,ok): checks.append((n,bool(ok)))
    cnt=Counter("".join(MATRIX))
    drows=[r.count("D") for r in MATRIX]
    nrows=[9-r.count("D") for r in MATRIX]
    ncols=[sum(1 for i in range(5) if MATRIX[i][j]!="D") for j in range(9)]
    dcols=[5-c for c in ncols]
    print("common=5 fields=9 cells=",sum(cnt.values()))
    for k in "DGU-": print(f"cell {SYM[k]}={cnt[k]}")
    print("direct_by_common=",drows,"sum=",sum(drows))
    print("nondirect_by_common=",nrows,"sum=",sum(nrows))
    print("nondirect_by_field=",ncols,"sum=",sum(ncols))
    print("zero_direct_common=C4,C5 nondirect_c4_c5=",nrows[3]+nrows[4])
    print("nondirect_cells="," ".join(f"{d}=C{i+1}x{j+1}{SYM[MATRIX[i][j]]}" for d,i,j in NONDIRECT))
    ck("matrix_5x9_45",len(MATRIX)==5 and all(len(r)==9 for r in MATRIX) and sum(cnt.values())==45)
    ck("cell_counts",cnt["D"]==23 and cnt["G"]==4 and cnt["U"]==2 and cnt["-"]==16)
    ck("nondirect_22_unique",len(NONDIRECT)==22 and len({(i,j) for _,i,j in NONDIRECT})==22)
    ck("zero_direct_c4_c5",drows==[5,9,9,0,0] and drows[3]==0 and drows[4]==0)
    ck("nondirect_by_common_4_0_0_9_9",nrows==[4,0,0,9,9] and sum(nrows)==22)
    ck("nondirect_by_field_2_2_2_2_3_3_3_3_2",ncols==[2,2,2,2,3,3,3,3,2] and sum(ncols)==22)
    ck("complement_direct_field",dcols==[3,3,3,3,2,2,2,2,3] and all(a+b==5 for a,b in zip(ncols,dcols)))
    ck("c4_c5_18_of_22",nrows[3]+nrows[4]==18 and "18/22" in report)
    ck("symbol_split_4_2_16",cnt["G"]+cnt["U"]+cnt["-"]==22 and "○4＋◐2＋—16" in report)
    ck("counts_in_report",all(s in report for s in ["非直接22格","4/0/0/9/9","2/2/2/2/3/3/3/3/2","23＋22=45格","N01–N22","C4/C5"]))
    for d,i,j in NONDIRECT:
        ck(f"nondirect_row:{d}",f"| {d} | C{i+1} | {j+1} | `{FIELDS[j]}` | {LABEL[MATRIX[i][j]]} |" in report)
    for i,row in enumerate(MATRIX_ROWS,1):
        ck(f"matrix_row:C{i}",row in report)
        if src: ck(f"matrix_row_in_1758:C{i}",row in src)
    if src: ck("counts_in_1758",all(s in src for s in ["●直接23格","C1=5/C2=9/C3=9/C4=0/C5=0","非直接合计22格"]))
    ck("half_pending_only_c4_8_9",[(i,j) for i in range(5) for j in range(9) if MATRIX[i][j]=="U"]==[(3,7),(3,8)] and "◐待核实联动仅C4第8/9项2格" in report)
    ck("all_pending_tick","全待勾选" in report and "☑" not in report and report.count("☐ 待勾选（12-14前冻结）")>=22)
    ck("no_ruling","不替裁定" in report and "已裁定" not in report and "推荐A" not in report and "推荐B" not in report)
    ck("no_readiness","不判定就绪" in report and "已就绪" not in report)
    ck("p2_na_unverified","N/A" in report.split("可复跑命令")[0] and "未核实" in report.split("可复跑命令")[0])
    ck("only_record_pending_freeze","只记录待12-14前冻结" in report and "不是已生效规则" in report)
    failed=[n for n,ok in checks if not ok]
    for n,ok in checks: print(("PASS " if ok else "FAIL ")+n)
    print(f"checks {len(checks)-len(failed)}/{len(checks)} {'PASS' if not failed else 'FAIL'}")
    return 1 if failed else 0
if __name__=="__main__": sys.exit(main())
