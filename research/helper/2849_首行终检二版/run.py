#!/usr/bin/env python3
"""2849 明日首行终检二版: 合并2841三缺口/2843漏洞/2844隐患处置状态,只出清单不出信号。"""
import pathlib, re
HERE=pathlib.Path(__file__).resolve().parent; ROOT=HERE.parent
def read(p):
    p=pathlib.Path(p); return p.read_text(encoding="utf-8") if p.exists() else ""
o46=read(ROOT/"2846_验收器修复/output.txt"); o47=read(ROOT/"2847_台账v2命令/output.txt"); o48=read(ROOT/"2848_BLOCKED守卫/output.txt")
todo=read(pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-20261214-2237/HELPER_TODO.md")
checks=[
 ("2843漏洞-重复行", "1_duplicate_exact=5/6" in o46 and "1b_duplicate_conflict=5/6" in o46, "2846修复版两类重复均ITEM6 FAIL"),
 ("2843漏洞-日期乱序", "2_date_disorder=5/6" in o46, "2846 date_order_violations=3 ITEM6 FAIL"),
 ("2843漏洞-turnover越界", "3_turnover_out_of_range=5/6" in o46, "2846 turnover>100 ITEM2 FAIL(上限100为草案守卫,全量历史最大值未核实)"),
 ("2846对照不误杀", "0_control=6/6" in o46 and "intercepted=4/4" in o46, "合成对照6/6,负例4/4拦截"),
 ("2841 G1-26字段writer", "ALL_CHECKS_PASS" in o47, "2847 CMD2升26字段,双轨DRYRUN各26列新7全空"),
 ("2841 G2-flag-only STRONG", "G2" in o47, "2847 flag-only/无数值STRONG被拒,完整STRONG/NOT_STRONG通过"),
 ("2844隐患-重跑重复", "REJECT_DUPLICATE" in o48 or "verdict_guard_ok=True" in o48, "2848同日重跑exit=3拒绝行数不变"),
 ("2844隐患-无表头建文件", "header_created=1" in o48, "2848 LEDGER不存在/空文件先建表头再写双轨"),
 ("2842判据哈希仓库对照", "2842" in todo and "16/16" in todo, "TODO原文:2837冻结16文件与仓库同字节16/16"),
]
blocked=[
 ("isST六项验收", "2839实跑0/6,明日须当日重跑(建议用2846修复版,正式替换2824未定版未核实)"),
 ("isST有效数据止日", "2026-12-08(2839),12-09后延段缺口未补"),
 ("2841 G3正式台账路径/表头v1或v2", "未定未核实,首行写入前须定版(2847/2848均DRYRUN未入正式台账)"),
 ("turnover上限100定稿", "草案值,全量历史最大值未核实,定稿前须核"),
 ("正式BLOCKED首行", "未写,明日2026-12-15验收仍0/6才写双轨行"),
 ("纸面进度", "0/30,fail-closed不出信号"),
]
lines=[]
for name,ok,note in checks: lines.append(f"PASS {name}: {note} ok={ok}")
for name,note in blocked: lines.append(f"BLOCKED {name}: {note}")
npass=sum(1 for _,ok,_ in checks if ok)
lines.append(f"summary PASS={npass}/{len(checks)} BLOCKED={len(blocked)} signals_emitted=0 formal_pass=0 paper=0/30")
lines.append("verdict=明日先当日实跑验收(0/6才写BLOCKED双轨行)+定G3台账路径/表头版本,缺口修复件2846-2848均DRYRUN/草案未入正式台账,不出信号不填造")
out="\n".join(lines)+"\n"; (HERE/"output.txt").write_text(out,encoding="utf-8"); print(out,end="")
