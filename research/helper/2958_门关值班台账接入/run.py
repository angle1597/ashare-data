#!/usr/bin/env python3
"""2958 门关值班台账接入：结构化校验2953复核结论已接入门关值班清单台账核对步骤(S1-S9)，只清单不回测。"""
import os, sys
HERE=os.path.dirname(os.path.abspath(__file__)); PARENT=os.path.dirname(HERE)
SRC=os.path.join(PARENT,"2953_门关台账演练复核","report.md")
FIELDS=["台账项","来源项","演练日期","场景组数","检查项数","检查结果","模板字段数","接入步数","FAIL分支数","判定-空模板","判定-合成填满","判定-任一字段未核实","判定-F1-F4","判定-改一字段","合成标注","formal_pass"]
EXPECTED_SRC=["16 项齐备","3+1+4+5+3=16","CHECKS 16/16 PASS","12字段","8步A1-A8","FAIL分支4项",
 "空模板未判定","模板完整-待判定","F1-F4停/人工核/不出信号","all_synthetic=1","formal_pass=0",
 "2027-01-01..2029-12-31","判定冻结成本0.5%","2948 门关归档演练入台账","2943 门关归档接入桌面演练","2026-12-15"]
STEPS=[f"S{i}" for i in range(1,10)]
def read(p):
    try:
        with open(p,encoding="utf-8") as f: return f.read()
    except OSError: return ""
def main():
    checks=[]
    def check(n,ok):
        checks.append((n,bool(ok))); print(f"CHECK {n}={'PASS' if ok else 'FAIL'}")
    src=read(SRC); rep=read(os.path.join(HERE,"report.md"))
    check("source_2953_exists",bool(src))
    check("source_2953_conclusion",all(s in src for s in EXPECTED_SRC))
    check("source_2953_ledger_fields_16",len(FIELDS)==16 and all(k in src for k in FIELDS))
    check("source_scene_split_sum",3+1+4+5+3==16 and "S1=3、S2=1、S3=4、S4=5、S5=3" in src)
    check("report_exists",bool(rep))
    check("report_p2_table","P2固定表" in rep and "| 项目 | 全宇宙 | 奇半 | 偶半 |" in rep)
    check("report_steps_S1_S9",all(f"| {s} " in rep for s in STEPS) and "台账核对步骤" in rep)
    check("report_ledger_fields_16",all(k in rep for k in FIELDS))
    check("report_counts","场景组数5" in rep and "检查项数16" in rep and "模板字段数12" in rep
          and "接入步数8（A1-A8）" in rep and "FAIL分支数4（F1-F4）" in rep and "3+1+4+5+3=16" in rep)
    check("report_verdicts","判定-空模板=未判定" in rep and "模板完整-待判定（非通过/不出信号）" in rep
          and "判定-任一字段未核实=未判定（12/12" in rep and "永不判策略通过" in rep)
    check("report_fail_hash","各触发停/人工核/不出信号" in rep and "哈希变（字段顺序/strip不影响）" in rep)
    check("report_access_A1_A8",all(f"A{i}" in rep for i in range(1,9))
          and "A7文件层验算与A8真实台账登记未做、未核实" in rep)
    check("report_synthetic","all_synthetic=1" in rep and "SYNTHETIC-DRYRUN" in rep and "非真实数据" in rep)
    check("report_unverified","未核实" in rep and "2027-01-01..2029-12-31" in rep and "不预填、不猜数" in rep)
    check("formal_pass_0_both",all("formal_pass=0" in t and "formal_pass=1" not in t for t in (src,rep)))
    check("report_only_checklist","只清单不回测" in rep and "不作过线判定" in rep and "不报过线候选" in rep)
    print("ledger_fields=16 scenario_groups=5 checks_total=16 template_fields=12 access_steps=8 fail_branches=4 all_synthetic=1 steps=S1-S9 formal_pass=0")
    print("conclusion=2953复核结论已接入门关值班清单台账核对步骤，只清单不回测、不作过线判定")
    p=sum(1 for _,ok in checks if ok)
    print(f"CHECKS {p}/{len(checks)} {'PASS' if p==len(checks) else 'FAIL'}")
    return 0 if p==len(checks) else 1
if __name__=="__main__": sys.exit(main())
